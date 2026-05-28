# 03 — Agent core

> Part of the **bhb-assistent** v1 design spec, drafted 2026-05-05. See [`00-overview.md`](00-overview.md) for project context and [`01-architecture.md`](01-architecture.md) for layering. Provider interfaces consumed here are defined in [`02-infra.md`](02-infra.md).

## 1. Purpose

Define the LangGraph composition that *is* the assistant: the front-door agent, intent classification, the RAG subgraph for informational queries, the action layer for structured operations, and the per-conversation state shape. This document covers the topology and contracts; the HITL primitive is detailed in [`04-hitl.md`](04-hitl.md).

## 2. Topology

The selected topology (see overview §3) is **front-door agent + dedicated subgraphs**:

```
                User turn
                   │
                   ▼
         ┌─────────────────────┐
         │  Front-door agent   │
         │  (state dispatcher) │
         └─────────┬───────────┘
                   │
         is current_action set?
              ┌────┴─────┐
              │ yes      │ no
              ▼          ▼
        ┌──────────┐  Intent classifier
        │  Action  │   ┌──────┴──────┐
        │ subgraph │   │             │
        │ (resume) │ INFORM         ACT
        └──────────┘   │             │
                       ▼             ▼
                ┌────────────┐  Action router
                │   RAG      │   ┌────┴────┐
                │  subgraph  │   │         │
                └────────────┘  matched  unmatched
                                │         │
                                ▼         ▼
                           Action      Front-door
                          subgraph     tool loop
                          (e.g.        (free reads /
                          booking)     simple writes)
```

**Conversation lock-in.** When a user enters an action subgraph, `state.current_action` and `state.action_run_id` are set. Subsequent turns skip intent classification and dispatch directly into the running subgraph. Only the subgraph's completion or an explicit user cancellation clears these fields and returns control to the front-door dispatcher.

## 3. State shape

```python
# src/bhb_assistent/agents/state.py
class AgentState(TypedDict):
    # Conversation messages — LangGraph appends via reducer
    messages: Annotated[list[BaseMessage], add_messages]

    # Identity and scope (carried through every node)
    user_ctx: UserContext            # bhb_username, bhb_password (Secret), bhb_api_key,
                                     # user_id, customer_id (= bhb_api_key)
    conversation_id: UUID

    # Routing and action lifecycle
    current_action: str | None       # "booking" | "mahnung" | ... | None
    action_run_id: UUID | None       # set when an action subgraph is active

    # HITL
    pending_hitl: HitlGate | None    # set when graph is paused for confirmation

    # Audit / observability correlation
    audit_trace_id: str              # one per turn; joins to OTel trace
    turn_index: int

    # User feedback captured mid-conversation
    feedback_buffer: list[FeedbackEvent]
```

`UserContext` is built once by the API layer and is **never mutated** within the graph. Nodes that need scope read it; nodes that perform actions hand it to `BhbGateway`.

## 4. Front-door agent (`agents/front_door.py`)

The front-door is itself a small LangGraph `StateGraph` whose first node is the dispatcher.

### Nodes

- `dispatcher_node` — chooses the next path based on `state.current_action`:
  - if set → routes into the corresponding action subgraph (re-entry).
  - else → calls the intent classifier and routes to RAG or to the action router.
- `intent_node` — wraps `agents/routing/intent.py`'s classifier. Output: `INFORM` or `ACT` plus a brief justification string (kept for audit).
- `tool_loop_node` — a ReAct-style loop the front-door uses when ACT did not match a registered action subgraph. Read-tool-only by config-default; write tools go through HITL (and typically through a registered action subgraph instead).
- `respond_node` — produces the model's user-visible reply when no further tool calls are needed.
- `audit_node` — emits per-turn audit events at start and finish.

### Entry / exit

The graph has a single entry from `api/` (`runtime.invoke(state, config)`) and emits events to the configured `EventSink` along the way (see [`05-identity-api-persistence.md`](05-identity-api-persistence.md)).

### Profile usage

- `intent_classifier` (cheap) for `intent_node`.
- `front_door` (balanced) for `tool_loop_node` and `respond_node`.

## 5. Intent classification

```python
# src/bhb_assistent/agents/routing/intent.py
class Intent(StrEnum):
    INFORM = "INFORM"
    ACT = "ACT"

class IntentClassification(BaseModel):
    intent: Intent
    confidence: float
    rationale: str

async def classify_intent(state: AgentState, deps: AgentDeps) -> IntentClassification: ...
```

Implementation: a single LLM call against the `intent_classifier` profile with a small system prompt and the most recent user message. The classifier is conservative: when unsure, it returns `ACT` (so the user can refine via tools rather than getting a hallucinated knowledge answer).

The `rationale` is captured in audit (`hitl.opened` / `tool.proposed` events depend on it).

## 6. RAG subgraph (`agents/rag/`)

Used for `INFORM` intents. **Domain knowledge only** — never customer/Mandant data.

### Nodes

1. `retrieve_node` — calls `RetrievalProvider.query(text=user_message, top_k=8)`.
2. `synthesize_node` — calls the `rag_synth` profile with the user query + retrieved chunks; produces an answer with inline citations (`[source_id]`).
3. `cite_node` — post-processes citations into a structured `Sources` list returned to the UI.
4. `audit_node` — records the retrieval (chunk IDs, scores) and synthesis metadata.

### Failure modes
- No relevant chunks (low max score) → emit a graceful "I don't have a confident answer in my knowledge base; you may want to ask BHB support" reply, audit event `rag.no_match`.
- Guardrail blocks the synthesized output → re-emit a safe refusal; audit event `guardrail.blocked`.

### v1 corpus
DATEV documentation, SKR03/SKR04 charts, German tax rules (UStG-relevant excerpts), BHB product help. Indexed via Bedrock Knowledge Base (S3-backed). The RAG subgraph does not maintain or modify the index.

## 7. Action layer (`agents/actions/`)

### Why a layer

Several distinct **complex** actions are anticipated; see [`MEMORY: Anticipated action subgraphs`](../../../../../.claude/projects/-Users-almi-bhb-assistent/memory/project_actions.md) (and overview §1):
Booking, Mahnwesen, Belegerfassung-Batch, UStVA-Vorbereitung, Customer email drafting, Jahresabschluss, Liquidity analysis, and more. Their shapes vary widely (single-mutation vs. batch vs. read-only-report; minutes vs. days; one HITL gate vs. many). The layer accommodates this diversity through a thin contract.

### `ActionSubgraph` Protocol

```python
# src/bhb_assistent/agents/actions/base.py
class ActionSubgraph(Protocol):
    name: str
    """Stable identifier, e.g., 'booking'."""

    classifier_hint: str
    """One-paragraph description used by the action router's prompt:
    'use when the user wants to book a Beleg / asks to record an invoice / ...'"""

    entry_state_schema: type[BaseModel]
    """Validated before the subgraph is entered."""

    expected_duration: Literal["short", "medium", "long"]
    """Drives UI cues and operator expectations.
    short  ≈ seconds-to-minutes
    medium ≈ minutes-to-hours
    long   ≈ hours-to-days, designed to span sessions."""

    def build_graph(self, deps: AgentDeps) -> CompiledStateGraph: ...
```

**No `requires_user_confirmation` flag.** HITL is a per-node concern *inside* the subgraph; a single boolean would over-simplify actions like Mahnwesen (multiple gates) or Liquidity analysis (read-only with a final review gate).

**Contract: every subgraph supports clarification.** Subgraphs use one or more `clarify_node`s wherever they need to ask the user for missing or ambiguous information. This is a hard requirement of the contract — checked at registration time by walking the compiled graph for at least one node tagged `kind="clarify"`. Without it the subgraph fails to register.

A `clarify_node` produces a `ClarifyGate` (a HITL gate of `kind="clarify"`; see [`04-hitl.md`](04-hitl.md) §3.3). On resolution, three outcomes are possible:

- **`provide`** — the user supplied what was missing. The subgraph continues.
- **`cancel`** — the user wants to abort the action. The subgraph closes with status `cancelled`.
- **`redirect`** — clarification revealed that the *wrong* subgraph was chosen. The subgraph closes with status `redirected` and emits a hint (free-form text describing what the user actually wants). The front-door picks up the hint and proposes a switch (see *Redirect from clarification* below).

### `ActionRegistry`

```python
# src/bhb_assistent/agents/actions/registry.py
class ActionRegistry:
    def register(self, action: ActionSubgraph) -> None: ...
    def all(self) -> list[ActionSubgraph]: ...
    def get(self, name: str) -> ActionSubgraph: ...
    def classifier_prompt(self) -> str:
        """Builds the action-router prompt by concatenating each
        registered action's name + classifier_hint."""
```

Actions self-register at app startup (`agents/actions/__init__.py` imports each action module which registers via decorator or explicit call). Adding a new action = drop a module, register it. **No router code changes.**

### Action router (`agents/routing/action_router.py`)

```python
class ActionRoute(BaseModel):
    action_name: str | None        # None = "no complex action; use front-door tool loop"
    confidence: float
    rationale: str

async def route_action(
    state: AgentState, deps: AgentDeps, registry: ActionRegistry
) -> ActionRoute: ...
```

Single LLM call against `action_router` profile. The system prompt is built from `registry.classifier_prompt()`, so adding actions automatically updates classification.

### Action runs are first-class

Each action invocation is an **action run** with an `action_run_id` (globally unique UUID). LangGraph's checkpointer keys subgraph state by `action_run_id`, **not by conversation** — that's what makes Jahresabschluss resumable across days/sessions. The `action_runs` table separately stores `(user_id, customer_id, action_run_id)` so the action belongs to a uniquely identified person; identity is always the pair, never `user_id` alone.

`action_runs` table (see [`05-identity-api-persistence.md`](05-identity-api-persistence.md) §6) tracks lifecycle (`active | paused | completed | cancelled`).

A user can have multiple paused action runs across customers. The front-door, on session start, can ask `gateway.action_runs.list_active(user_id, customer_id)` and surface them ("You have a Jahresabschluss in progress for Customer X — resume?").

## 8. Booking subgraph (`agents/actions/booking/`) — v1 reference action

The first and (in v1) only registered action. Demonstrates the `ActionSubgraph` contract.

### State schema

The booking subgraph (v1) implements **receipt-based posting**: `Receipt` → proposed `PostingDraftFromReceipt` → HITL → `add_posting_for_receipt`. Transaction-based and free-posting flavors are added as separate (or parametrized) subgraphs in later releases.

```python
class BookingState(BaseModel):
    customer_id: str                # equals BHB api_key, verbatim
    user_id: str                    # BHB-issued user id, verbatim
    action_run_id: UUID

    # Inputs — BHB returns string ids (often id_by_customer)
    receipt_id: str
    user_hints: BookingHints | None = None

    # Working values produced as the graph runs
    receipt: Receipt | None = None
    proposal: PostingProposal | None = None       # agent-constructed; not a gateway type
    edited_draft: PostingDraftFromReceipt | None = None

    # Outputs
    created_posting: Posting | None = None
    user_decision: Literal["accept", "edit", "reject"] | None = None
    rejection_reason: str | None = None
```

`PostingProposal` is an **agent-internal** type (lives in `agents/actions/booking/types.py`) — there is no `propose_posting` endpoint in the BHB API. It carries the agent's suggested `Postingaccount`, amounts, dates, confidence, and rationale; on accept it converts to a real `PostingDraftFromReceipt` (a generated DTO) before the gateway call.

### Nodes

1. `clarify_node` (entry-side) — runs when required inputs are missing or ambiguous (e.g., the user said "book this" without specifying which Receipt). Emits a `ClarifyGate` describing what is missing; resolves via the next user message. Outcome routes to:
   - `provide` → loop back to validate inputs / continue to step 2.
   - `cancel` → close with status `cancelled`.
   - `redirect` → close with status `redirected`; the front-door takes over (see *Redirect from clarification* below).
2. `parse_receipt_node` — fetches the Receipt via `gateway.get_receipt(ctx, receipt_id)`. May call the `booking_extractor` profile to extract structured fields beyond what BHB returns (e.g., line items from raw text).
3. `propose_posting_node` — **agent-internal proposal**. Combines the parsed Receipt, retrieved `Postingaccount` candidates (from `gateway.list_postingaccounts`), and a `booking_extractor`-profile model call to produce a `PostingProposal`. No gateway call. May loop back to `clarify_node` if confidence is low or required fields are unresolved.
4. `confirm_node` — **structural HITL gate**. Emits `interrupt(...)` carrying the proposal. Always interrupts; not gated by `auto_execute`. User accepts / edits / rejects via the `/confirm` API.
5. `apply_decision_node` — depending on decision:
   - `reject` → end the run with status `cancelled`; record reason.
   - `accept` → convert proposal to `PostingDraftFromReceipt`; call `gateway.add_posting_for_receipt(ctx, draft)`.
   - `edit` → validate edited draft against `PostingDraftFromReceipt` (Pydantic); call `gateway.add_posting_for_receipt(ctx, draft=state.edited_draft)`.
6. `audit_node` — emits the final `action.completed`, `action.cancelled`, or `action.redirected` (the last with the redirect hint and proposed target action) with the user decision and any edits (redacted).

### Entry from the front-door

When the action router selects `booking`, the front-door:
1. allocates a fresh `action_run_id`,
2. constructs `BookingState` from the user's message and (when available) the inferred `receipt_id`,
3. records `action.started`,
4. invokes the booking subgraph,
5. sets `state.current_action = "booking"` and `state.action_run_id`.

If the user did not specify a `receipt_id`, the booking subgraph's `clarify_node` immediately asks. The dispatcher handles re-entry on the next user turn — this is the standard clarification path, identical for any subgraph.

### Redirect from clarification

If the user's response to a clarification turn reveals that the *wrong subgraph* was selected (e.g., the user picked booking but actually wants to draft a Mahnung), the `clarify_node` sets `state.user_decision = "redirect"` and `state.redirect_hint = "<free-form description>"`, and the subgraph closes with status `redirected`. The front-door then:

1. Records `action.cancelled` with `reason="redirected"` and the hint, and `action.redirected` with the proposed target.
2. Re-runs the action router using the original user request **plus** `redirect_hint` as additional context.
3. Two outcomes:
   - **A different registered action matches.** The front-door surfaces an `INFO`-style respond turn: *"I think you actually want to do {new_action}. Should I switch?"* with accept/reject. On `accept`, starts the new action subgraph (new `action_run_id`); on `reject`, falls back to free-form chat.
   - **No registered action matches.** The front-door responds in free-form chat using the hint, no new subgraph started.

Redirects are explicit and HITL-confirmed — the framework never silently swaps actions. The original action's audit trail is preserved (cancelled, not deleted).

### `expected_duration = "short"`

A typical booking is seconds; even with HITL it's minutes. Set accordingly.

## 9. Tools (`agents/tools/`)

Tools are the BhbGateway-backed actions available to the front-door agent's tool loop *and* to subgraph nodes that prefer the tool abstraction over a direct gateway call.

### Initial v1 tool catalog

Read tools (auto_execute config-flippable in dev/staging):

- `list_postings` — paginated, filterable by period and posting-account.
- `list_receipts` — paginated, filterable by period, type, status.
- `get_receipt` — fetch one by id (or `id_by_customer`).
- `list_transactions` — paginated bank-transaction listing.
- `get_transaction` — fetch one by id.
- `list_postingaccounts` — chart of accounts for the active customer.
- `list_debtors`, `list_creditors` — counterparties.
- `search_receipts_by_text` — text search on Receipt metadata (counterparty, invoice number). Heuristic; not full RAG.

Write/structured tools:

- `start_booking` — handoff tool. Argument: `receipt_id` (and optional hints). Causes the front-door to enter the booking subgraph (receipt-flavor in v1).
- `add_posting_for_receipt` — used **inside** the booking subgraph; not advertised to the front-door agent (it sees `start_booking` instead).

Tools live in `agents/tools/reads.py` and `agents/tools/handoff.py` (or domain-grouped files as the catalog grows).

## 10. Profiles, models, and where they're chosen

Profiles (defined in `config/models.yaml`, listed in [`02-infra.md`](02-infra.md) §3):

- `intent_classifier` — `intent_node` and `route_action` (reuses or has its own profile name `action_router`).
- `front_door` — `tool_loop_node`, `respond_node`.
- `rag_synth` — RAG `synthesize_node`.
- `booking_extractor` — `parse_receipt_node`, `propose_posting_node`.

Every profile reference is by string in agent code; concrete model selection is config-only.

## 11. Audit and logging integration

Every node:
- enters via `@logged_node` (logs entry, exit, exception).
- on entry: emits `audit.record(...)` for the per-step event when meaningful.
- pre-LLM: emits `model.invoked` after the call (with `cost_estimate`, latency, token counts).
- pre-tool: emits `tool.proposed`; post-tool: `tool.executed` or `tool.failed`.
- on graph error: `error.unhandled` plus log-then-raise.

Trace correlation: `state.audit_trace_id` is set at the start of every user turn; the same id is on every emitted audit event and OTel span. Allowing later joins like "show me every booking proposal that took >5s and was rejected".

## 12. Conversation entry behaviors

On `POST /conversations/{id}/messages`:

1. Load `AgentState` from the LangGraph checkpointer keyed by `conversation_id`.
2. If `state.pending_hitl` is set → reject with `409 Conflict` (the user must resolve the gate via `/confirm` first).
3. Otherwise append the new user message and invoke the front-door.
4. Stream events to the `EventSink`.
5. On graph completion or `interrupt`, persist state via the checkpointer and close the SSE stream.

## 13. Open items

- **Multi-Beleg booking.** v1 booking handles one Receipt per run. Belegerfassung-Batch (a future action) handles many.
- **Action lifecycle UX.** "Resume in-flight Jahresabschluss?" is sketched in §7 but the exact UX (proactive on conversation start vs. on user mention) is left to UI design later.
- **Detecting redirect intent inside `clarify_node`.** The subgraph's clarify_node has to recognize "user actually wants something else" vs "user is genuinely clarifying". A small classifier (cheap profile) on the user's response is the v1 approach: classify into `provide | cancel | redirect`, with `redirect` triggering the hint capture. Tune as data on rejection patterns accumulates.
