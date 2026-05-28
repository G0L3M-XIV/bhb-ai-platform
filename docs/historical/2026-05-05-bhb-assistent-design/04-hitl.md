# 04 — Human-in-the-loop (HITL)

> Part of the **bhb-assistent** v1 design spec, drafted 2026-05-05. See [`00-overview.md`](00-overview.md) for context and [`03-agent-core.md`](03-agent-core.md) for the agent topology.

## 1. Purpose and rules

The framework requires explicit user confirmation before any tool/API call by default. Concretely:

- Every tool declares `auto_execute: bool`. **The default is always `False`.**
- The default may be overridden **per environment, per tool** via `config/tools.yaml` (e.g., reads in `development` get `auto_execute: true` to keep the loop snappy).
- Confirmations support three decisions: **`accept`**, **`edit`**, **`reject`**. The API contract supports `edit` from day 1; the v1 test UI ships with accept/reject buttons only and adds edit later.
- The **same primitive** powers per-tool gates and structural gates inside action subgraphs.

These rules exist because of what a wrong booking means in a customer's books: a non-trivial cleanup at best, a financial-statement error at worst.

## 2. Mechanism — LangGraph `interrupt`

We use LangGraph's built-in `interrupt(...)` and `Command(resume=...)` machinery.

When a node calls `interrupt(payload)`:
1. LangGraph snapshots the full graph state to the configured `PostgresSaver` checkpointer.
2. The runtime returns control to the caller (the `EventSink` consumer in `api/messages.py`).
3. The API layer emits an SSE event (`hitl_pending` for `tool`/`structural` gates, `clarify_pending` for `clarify` gates) with `payload` and closes the stream cleanly.
4. The user's client either calls `POST /v1/conversations/{id}/confirm` (for `tool`/`structural` gates) or sends the next user message via `POST /v1/conversations/{id}/messages` (for `clarify` gates).
5. The route resumes the graph: `runtime.invoke(Command(resume=user_input), config={...})`.
6. The interrupted node receives `user_input` and continues.

LangGraph guarantees idempotency on resume: the same checkpoint can be resumed multiple times safely.

## 3. The three HITL flavors share one primitive

### 3.1 Per-tool gate (`agents/hitl/tool_gate.py`)

Used by the front-door's tool loop. When the model emits a tool call:

1. Resolve the tool's effective `auto_execute` (`config/tools.yaml` override + decorator default).
2. If `True` → execute directly, audit `tool.executed`.
3. If `False` → emit `interrupt(HitlGate(kind="tool", tool_name=…, args=…, rationale=…))`, audit `hitl.opened`. On resume, audit `hitl.resolved`, then act on the decision (run, run-with-edits, or skip with reason fed back to the model).

### 3.2 Structural gate (inside subgraphs)

Used by action subgraphs at deliberate review points. The booking subgraph's `confirm_node` is an example:

```python
async def confirm_node(state: BookingState, config: RunnableConfig) -> BookingState:
    audit = config["configurable"]["deps"].audit
    gate_id = uuid4()
    await audit.record(HitlOpened(
        gate_id=gate_id, kind="structural",
        action_name="booking", proposed=state.proposal,
        rationale=state.proposal.rationale,
    ))

    decision = interrupt(
        HitlGate(
            kind="structural",
            gate_id=gate_id,
            subject="buchung",
            proposal=state.proposal.model_dump(),
            allowed_decisions=["accept", "edit", "reject"],
        )
    )
    # decision is the resume value: HitlDecision (accept|edit|reject + payload)
    state.user_decision = decision.kind
    state.edited_draft = decision.edited_payload  # validated by API before resume
    state.rejection_reason = decision.reason
    await audit.record(HitlResolved(gate_id=gate_id, decision=decision))
    return state
```

**Structural gates are not gated by `auto_execute`** — the action subgraph designs them in deliberately. Future actions declare more gates as needed (Mahnwesen has gates for draft + recipient list; UStVA has a final filing gate).

### 3.3 Clarify gate (`agents/hitl/clarify_gate.py`)

Used **inside every action subgraph** (contract requirement; see [`03-agent-core.md`](03-agent-core.md) §7). Whenever a node needs information or disambiguation it emits a clarify gate. Three outcomes:

- **`provide`** — the user supplied what was missing. Resume value carries the parsed clarification; subgraph continues.
- **`cancel`** — the user aborts the action. Subgraph closes with status `cancelled`.
- **`redirect`** — the user's response reveals that the *wrong subgraph* was selected. Resume value carries a free-form `redirect_hint`. Subgraph closes with status `redirected`. The front-door re-runs the action router with the hint and HITL-confirms a switch (see [`03-agent-core.md`](03-agent-core.md) §8 *Redirect from clarification*).

Clarify gates **resume on the next user message** (`POST /messages`), not on `POST /confirm`. The API distinguishes by inspecting `state.pending_hitl.kind`:
- `tool` / `structural` → `POST /messages` returns `409`; `POST /confirm` resumes.
- `clarify` → `POST /messages` resumes (the message body becomes the resume value); `POST /confirm` returns `409`.

Implementation: `clarify_node` runs a small classification of the user's response (cheap model profile) into `provide | cancel | redirect`, then routes accordingly.

## 4. Data shapes

```python
# src/bhb_assistent/agents/hitl/gate.py

class HitlGate(BaseModel):
    gate_id: UUID = Field(default_factory=uuid4)
    kind: Literal["tool", "structural", "clarify"]

    # For tool gates:
    tool_name: str | None = None
    tool_args: dict | None = None
    args_schema_ref: str | None = None    # tool decorator name to validate edits

    # For structural gates:
    subject: str | None = None            # e.g., "posting", "mahnung_draft"
    proposal: dict | None = None
    proposal_schema_ref: str | None = None

    # For clarify gates:
    question: str | None = None           # what the subgraph needs the user to answer
    missing_fields: list[str] | None = None  # optional structured hint for the UI

    # Common:
    rationale: str                        # the model's reasoning, in its own words
    allowed_decisions: list[
        Literal["accept", "edit", "reject", "provide", "cancel", "redirect"]
    ] = ["accept", "edit", "reject"]


class Actor(BaseModel):
    """Identity pair. user_id alone is not globally unique — always paired with customer_id."""
    user_id: str
    customer_id: str


class HitlDecision(BaseModel):
    """Used for tool and structural gates (resolved via POST /confirm)."""
    kind: Literal["accept", "edit", "reject"]
    edited_payload: dict | None = None    # required when kind == "edit"
    reason: str | None = None             # optional for reject; required if rejecting
                                          #   based on policy you set later
    decided_by: Actor                     # always the (user_id, customer_id) pair
    decided_at: datetime


class ClarifyResolution(BaseModel):
    """Used for clarify gates (resolved via the next POST /messages)."""
    kind: Literal["provide", "cancel", "redirect"]
    user_message: str                     # the user's verbatim response
    extracted: dict | None = None         # parsed inputs if kind == "provide"
    redirect_hint: str | None = None      # required if kind == "redirect"
    decided_by: Actor
    decided_at: datetime
```

## 5. Validation of edits

When the user submits `edit`, the `edited_payload` must validate against the same schema the tool/proposal declared:

- For tool gates: the decorator's `args_schema` (Pydantic).
- For structural gates: `proposal_schema_ref` resolves to a Pydantic model in `infra/bhb/dtos.py` (e.g., `PostingDraftFromReceipt`).

Validation runs in `api/routes/confirm.py` before resuming the graph. Invalid edits return `400 Bad Request` with field-level errors; the gate stays open. This means **a bad edit cannot reach a tool/gateway call** — the type system protects the customer's data.

## 6. API surface for HITL

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/v1/conversations/{id}/confirm` | Resolve a pending gate. Body: `HitlDecision`. |
| `POST` | `/v1/conversations/{id}/cancel` | Cancel pending gate **and** the in-flight action (if any). Body: `{ reason?: string }`. |

Detailed in [`05-identity-api-persistence.md`](05-identity-api-persistence.md).

## 7. Concurrency rules

- **One in-flight gate per conversation**. `state.pending_hitl` is `None` or one gate; never a list.
- **Routing by kind** when a new user request arrives:
  - `kind="tool" | "structural"`: `POST /messages` → `409 Conflict`; `POST /confirm` resumes.
  - `kind="clarify"`: `POST /messages` resumes (the message becomes the resolution input); `POST /confirm` → `409 Conflict`.
- Re-submitting the same decision (idempotent client retry) → API checks if the gate is still open with the same `gate_id`; if already resolved, returns the prior result; otherwise resumes once.
- Cancellation (`/cancel`) closes any open gate (regardless of kind), marks the run `cancelled`, audits `hitl.resolved` with `decision: cancel`, and ends the action subgraph cleanly.

## 8. Audit linkage (HITL is heavily mined for learnings)

Every gate emits two events, joinable by `gate_id`:

- `hitl.opened` — proposed args/proposal, model rationale, classifier confidence (if applicable), action context.
- `hitl.resolved` — decision, edits (as a redacted diff), reason, **resolution latency** (ms between opened and resolved).

Why this matters: the team mines these to learn:
- Which proposals get rejected most? (signal: prompt or model needs fixing)
- Which proposals get edited and how? (signal: prompt under-specifies or model misses a constraint)
- How long do users take to confirm? (signal: UX friction)
- Which tools' confirmations are clearly noise? (signal: candidate to flip `auto_execute=true`)

Free-form fields (model rationale, user reason) are PII-filtered and stored as readable redacted text — not hashed — so the team can actually read why a proposal was rejected. See [`06-audit-observability.md`](06-audit-observability.md) §7 for the filter rules.

## 9. UI cues (informative; UI design is out of scope)

For the test UI and any external client:

- `hitl_pending` SSE event payload includes:
  - `gate_id`, `kind`, `subject` (or `tool_name`),
  - the proposed args/proposal (PII unredacted because the user can see their own data),
  - the model `rationale` (helps the user judge),
  - `allowed_decisions`,
  - `expected_duration` (when inside a long-running action — informs the user that they can come back later).

The v1 test UI renders this as a card with three buttons (accept/reject; edit later). External UI implements a richer flow.

## 10. Recovery semantics

- **Crash mid-gate.** State is checkpointed before `interrupt` returns; on restart the gate is still open and resumes when the user calls `/confirm`. No work is lost.
- **User abandons gate.** The run remains `paused`. A retention/cleanup policy (configurable; not in v1) may close stale gates after N days. For v1 we keep gates open indefinitely; the user can cancel explicitly.
- **Two clients racing on the same conversation.** One wins; the other gets `409`. The resume is single-shot; the second resume returns the cached result.

## 11. Per-tool override config (recap)

```yaml
# config/tools.yaml (excerpt)
defaults:
  auto_execute: false

env_overrides:
  development:
    list_postings:        { auto_execute: true }
    list_receipts:        { auto_execute: true }
    get_receipt:          { auto_execute: true }
    list_postingaccounts: { auto_execute: true }
  staging:
    list_postings:        { auto_execute: true }
  production: {}
```

The decorator's resolution at runtime:

```python
def effective_auto_execute(tool_name: str, decorator_default: bool, env: str) -> bool:
    overrides = config.tools.env_overrides.get(env, {})
    return overrides.get(tool_name, {}).get("auto_execute", decorator_default)
```

Production *never* overrides reads to auto-execute by default. Promotion of any tool to auto-execute in production is a deliberate action driven by data ("after 30 days of zero rejections, we flipped read tools to auto").

## 12. Open items

- **Reason-on-reject policy.** Optional in v1. We may make it required for write-tool rejections after first use, since a reason makes the audit dataset more useful for learning.
- **Edit support in test UI.** Deferred — accept/reject only at first cut, edit added once a stable schema exists for proposals.
- **Bulk gates.** Future actions like Belegerfassung-Batch may need a "confirm all that meet criterion X" gate. Out of v1; the gate model is extensible (`kind="batch"` later).
