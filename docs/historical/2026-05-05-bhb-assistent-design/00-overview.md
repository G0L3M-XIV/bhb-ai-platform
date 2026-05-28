# BHB Assistant — Design Overview

**Document set:** v1 design spec for `bhb-assistent`, drafted 2026-05-05.

This is the entry point for an eight-document spec. Each section is a self-contained file; together they describe what we are building and why.

| # | File | Topic |
|---|---|---|
| 00 | [`00-overview.md`](00-overview.md) | This document. Project context, scope, framework choice, glossary, top-level architecture, open decisions. |
| 01 | [`01-architecture.md`](01-architecture.md) | Three-layer architecture, module layout, isolation discipline. |
| 02 | [`02-infra.md`](02-infra.md) | Infrastructure adapters: chat-model factory, providers, `BhbGateway`, tool decorator. |
| 03 | [`03-agent-core.md`](03-agent-core.md) | Front-door agent, intent classifier, RAG subgraph, action subgraphs, registry. |
| 04 | [`04-hitl.md`](04-hitl.md) | Human-in-the-loop mechanism, decisions, gates, audit linkage. |
| 05 | [`05-identity-api-persistence.md`](05-identity-api-persistence.md) | Identity model (customer / user, M:N), HTTP API, SSE, persistence schema. |
| 06 | [`06-audit-observability.md`](06-audit-observability.md) | Audit subsystem (storage-agnostic), tracing, metrics, logs. |
| 07 | [`07-testing-deployment.md`](07-testing-deployment.md) | Test layout & coverage gate, lint contracts, tooling, deployment. |

---

## 1. What we are building

`bhb-assistent` is an AI assistant for **BuchhaltungsButler** (BHB), a German bookkeeping/accounting SaaS. The assistant helps end users (bookkeepers, accountants, business owners working in BHB) accomplish two kinds of work:

- **Q&A over BHB knowledge** — domain-knowledge questions like "what's the right SKR account for travel expenses?", "how does VAT apply here?", "explain this DATEV export concept".
- **Guided actions on a customer's books** — multi-step structured operations like booking a Beleg (proposing a Buchung, confirming, writing), with explicit user confirmation at every API call.

The framework is built so that, over time, additional complex actions are added (Mahnwesen, batch Belegerfassung, UStVA-Vorbereitung, customer email drafting, Jahresabschluss, Liquidity analysis, and more). It must also be reusable from a future **automation backbone** — the same agent core driving background workflows (e.g., incoming-Beleg pipelines) without a chat UI.

### v1 scope (what we actually ship in the prototype)

In scope:
- **Chat-side delivery only** (HTTP API + minimal browser test UI; production-grade UI is a separate effort).
- **Two end-user capabilities**:
  1. Information queries answered via a **RAG subgraph** over **domain knowledge** (DATEV, SKR, German tax, BHB product help).
  2. **Booking** — the first complex action subgraph (Beleg → propose Buchung → HITL confirm → write → audit).
- **Identity, audit, and observability subsystems**, fully wired (these must be production-shaped from day one because they’re also the team’s instrument for learning from assistant behavior).
- **Provider portability** abstractions so that switching from AWS Bedrock to a self-hosted model stack is a config change.

Deferred to later versions:
- Automation backbone (background workflow execution without a chat).
- Other action subgraphs (Mahnwesen, batch Belegerfassung, UStVA, email drafting, Jahresabschluss, Liquidity analysis).
- Per-Customer data RAG (Mandant data is *not* indexed; it is always queried via `BhbGateway` structured calls).
- Production UI (the v1 test UI is a throwaway).

### Team and delivery

- 2–3 engineers.
- Incremental delivery — design must accommodate growth without rewrites.
- Greenfield repo (`/Users/almi/bhb-assistent`); no legacy code to integrate.

---

## 2. Constraints

### Compliance and data residency

- **EU data residency required.** Bedrock region is `eu-central-1` (or `eu-west-*`); models that exist only in US regions are out.
- **Customer financial data flows through prompts and tool results.** Logs and persisted conversations must be PII-redacted; raw values such as IBANs, tax IDs, emails, phone numbers, and free-form Beleg content must not appear in stdout or in audit storage.
- **Auditability is mandatory.** Every meaningful step must be reconstructable later: who (user), on whose data (customer), when, which model + version, what input, what was actually written or proposed, what the user decided.

### Identity and authorization

The BHB API uses **HTTP Basic auth** for general authentication, plus an **`api_key` body parameter** on every request that identifies the customer scope. BHB issues a `(username, password, api_key)` triplet per (customer, user) pair, and a separate stable **`user_id`** for the natural person.

In **v1**:
- The assistant has **no user database**. Identity arrives on each request.
- The end-user enters `(username, password, api_key)` *and* `user_id` in the UI. v1 = manual entry; future = OAuth-style flow auto-fills.
- The credentials triplet is **not persisted server-side**. The client keeps it locally (localStorage in v1's test UI); the server uses it only within request scope.
- **`customer_id = api_key`** — the api_key itself is the customer identifier. Stored and logged verbatim. *Not* a secret.
- **`user_id`** is a separate value transmitted by the UI on every call. It is **not** derived from `username` and is **not** equal to `username`. Stored and logged verbatim.
- Multi-tenant isolation is by `customer_id` (= `api_key`); attribution everywhere is the **pair** `(user_id, customer_id)`.
- A user with access to multiple customers transmits a different `(api_key, user_id)` pair per customer.

**Convention — identity is always a pair.** `user_id` alone is **not** a globally unique identifier. BHB issues `user_id` per (customer, user), so the same value can refer to different natural persons across customers. Anywhere attribution is captured (audit events, HITL decisions, action runs, repository scoping, indexes) the pair `(user_id, customer_id)` is used together. Code uses an `Actor` value object (`{ user_id, customer_id }`) wherever attribution is part of a structure.

Of the four identity fields, only `bhb_password` is secret. `bhb_username`, `api_key` (= `customer_id`), and `user_id` are logged in plain text.

### Human-in-the-loop

- Every tool call requires explicit user confirmation by default. The framework treats this as a **per-tool flag** (`auto_execute`); the default is always `False`. A configuration file overrides to `True` per environment when it makes sense (e.g., read tools in dev).
- Confirmations support three decisions: **accept**, **edit-then-execute**, **reject**. Edits are validated against the tool's typed schema before execution.

### Provider portability

- Code in agent layers must not import provider-specific modules. Only `infra/` may. This is enforced by an `import-linter` contract in CI.
- The chat-model layer uses **profiles** (e.g., `front_door`, `intent_classifier`, `booking_extractor`); agent code references profiles, never concrete model IDs.
- Migration target is **self-hosted models** (vLLM / TGI / Ollama via OpenAI-compatible APIs). The framework is built so migration touches a config map, not agent code.

### Project conventions (from `CLAUDE.md`)

1. **Socratic process first** — every task begins with clarifying dialogue (this design is a product of that).
2. **Log every major processing step** — error paths must always log; no silent failures.
3. **100% test coverage of new/changed code.**

---

## 3. Framework choice — LangGraph

**Selected:** LangGraph (LangChain's graph-based agent orchestration), Python.

**Why LangGraph specifically** (vs. Strands, OpenAI Agents SDK, CrewAI, AutoGen):

- **Complex, incremental multi-agent topology.** LangGraph's `StateGraph` + subgraphs cleanly express our front-door + N action subgraphs structure. Add a new action by dropping a new subgraph and registering it; no router rewrite.
- **Durable execution.** LangGraph checkpointers persist full graph state. Critical for long-running actions (Jahresabschluss spans days) and for HITL pauses (a user might confirm hours later).
- **Parallel fan-out via `Send`.** Needed for batch actions like Belegerfassung-Batch.
- **Provider-agnostic via `init_chat_model`.** Bedrock today, OpenAI-compatible endpoints (vLLM/TGI/Ollama) later — same factory, different config.
- **Mature `interrupt()` primitive** for human-in-the-loop, with checkpoint resume — the foundation of our confirmation flow.

**What we deliberately don't take from the LangChain ecosystem:** we use LangGraph and `init_chat_model`, but agent-side code does not depend on `langchain_*` provider integrations directly. Those are wrapped in `infra/`.

**Why not the alternatives:**
- **Strands Agents SDK (AWS):** good fit for Bedrock, but durable-execution and graph-based composition are weaker, and it's tied more closely to the AWS ecosystem. Migration story to self-hosted is config-level but the framework itself is AWS-shaped.
- **OpenAI Agents SDK:** elegant and lightweight, but multi-agent primitives (handoffs) are thinner than LangGraph's graph/subgraph model. Bedrock support is via LiteLLM bridge — works, but second-class.
- **CrewAI:** highest abstraction (roles/tasks/crews), good for prototypes, but the role/task model caps complexity sooner than LangGraph and is awkward when you actually want a single agent or fine-grained control.

---

## 4. Top-level architecture

Three layers, each with a single responsibility. See [`01-architecture.md`](01-architecture.md) for the full module tree.

```
┌─────────────────────────────────────────────────────────────┐
│  Layer 3: Delivery — api/ (FastAPI), ui/ (test UI)          │
│  HTTP + SSE; identity middleware; thin pass-through to core │
└──────────────────────────────────┬──────────────────────────┘
                                   │
┌──────────────────────────────────▼──────────────────────────┐
│  Layer 2: Agent core — agents/                              │
│  Front-door agent · Intent classifier · RAG subgraph        │
│  Action registry · Booking subgraph (and future actions)    │
│  Tools (BhbGateway-backed) · State                          │
│  *** No provider-specific imports here ***                  │
└──────────────────────────────────┬──────────────────────────┘
                                   │
┌──────────────────────────────────▼──────────────────────────┐
│  Layer 1: Infrastructure — infra/                           │
│  ChatModelFactory (profiles) · BhbGateway (REST→MCP)        │
│  RetrievalProvider · GuardrailProvider · MemoryProvider     │
│  AuditSink (storage-agnostic) · Persistence                 │
│  Configuration · Pricing                                    │
└─────────────────────────────────────────────────────────────┘
                       Cross-cutting
       obs/ (OpenTelemetry) · audit (provider in infra)
       structured logs (JSON, PII-redacted) · health checks
```

**Discipline that makes this work:**
- `agents/`, `api/`, `ui/` cannot `import boto3`, `langchain_aws`, or any other provider-specific module. Only `infra/` does. Enforced by an `import-linter` contract checked in CI.
- The agent core takes inputs through typed `UserContext` / `AgentState` only; never reaches into HTTP request objects or environment variables directly.
- The same agent core will be invoked in v2 by an automation backbone (no HTTP/UI layer) — this is *the* test of the layering.

---

## 5. Glossary

| Term | Meaning |
|---|---|
| **Customer** | A tenant company. Pays for BHB. The data-isolation key. |
| **User** | A natural person with login credentials. Belongs to one or more customers (M:N). |
| **`UserContext`** | Per-request identity passed through the agent: `{ bhb_username, bhb_password (Secret), bhb_api_key, user_id, customer_id }`. Only `bhb_password` is secret; `customer_id` equals `bhb_api_key`. |
| **`Actor`** | The pair `{ user_id, customer_id }`. Use as a value object whenever attribution is captured in a structure (e.g., `HitlDecision.decided_by`). |
| **Conversation** | A chat session. Locked to a single `(user_id, customer_id)` for its lifetime. |
| **`user_id`** | A stable identifier for the natural person, transmitted by the UI on every call. **Not** derived from anything; **not** equal to `username`. Logged verbatim. **Not unique on its own** — always paired with `customer_id`. |
| **`customer_id`** | Equals `api_key` literally. The customer-scoping identifier; not a secret. Logged verbatim. |
| **Action subgraph** | A LangGraph subgraph implementing a structured multi-step operation (e.g., booking). Has its own state machine and HITL gates. Registered in `ActionRegistry`. |
| **Action run** | A specific in-flight or completed execution of an action subgraph. Identified by `action_run_id`. State is durable and resumable across conversations. |
| **Front-door agent** | The top-level LangGraph agent that classifies user-turn intent and dispatches to either the RAG subgraph or an action subgraph (or runs a free tool loop). |
| **Intent** | The dispatcher's binary classification of a user turn: `INFORM` (read-only knowledge query → RAG) or `ACT` (something to do → action router → action subgraph or direct tools). |
| **HITL gate** | A pause point where the agent waits for user input. Three flavors: **tool** (per-tool gate, any tool with `auto_execute=False`); **structural** (a deliberate review node inside a subgraph); **clarify** (a node asking for missing/ambiguous info). All share the same `interrupt`-based primitive. |
| **Clarification redirect** | Outcome of a `clarify` gate where the user's response reveals the wrong subgraph was chosen. The current action closes with status `redirected`; the front-door re-routes to a better-fitting action and HITL-confirms the switch. |
| **`BhbGateway`** | The domain-shaped port through which the agent reads and writes BHB data. REST-backed for v1; MCP-backed later. Same interface either way. |
| **Profile** | A named role used to look up a chat model: `front_door`, `intent_classifier`, `booking_extractor`, `rag_synth`, etc. Decouples agent code from model IDs. |
| **`AuditSink`** | The write-only port where `AuditEvent`s land. Storage-agnostic (Postgres v1; later S3, ClickHouse, Kafka, etc.). |
| **`AuditEvent`** | A canonical, versioned, redacted record of a meaningful step (model call, tool call, HITL gate, action lifecycle). The schema is the contract that survives storage swaps. |
| **`EventSink`** | The transport-agnostic outbound channel from the agent runtime to the client. SSE adapter for v1; WebSocket adapter is a drop-in later. |
| **Mandant** | German bookkeeping concept (a tax advisor's client). **For v1 we assume BHB does not have a Mandant sub-layer under customer.** This is an open decision; see §7. |
| **Beleg** | German for *receipt/document*. Maps to `Receipt` in the BHB API. Source for receipt-based postings. |
| **Buchung** | German for *posting/booking entry*. Maps to `Posting` in the BHB API. The result of a booking action. |
| **Receipt / Posting / Transaction / Invoice** | English domain terms used by the BHB API. **Code and DTOs use English** (matching the contract); user-facing assistant text uses German equivalents (Beleg, Buchung, Bankbewegung, Rechnung). |
| **`Postingaccount`** | A chart-of-accounts entry (Sachkonto / Kontenrahmen-Eintrag). Different from `Account` (which is a bank account). |
| **`Debtor` / `Creditor`** | Customer/vendor master data (Debitor / Kreditor). |
| **`CostLocation`** | Kostenstelle. Optional dimension on a Posting. |
| **`id_by_customer`** | Stable BHB-side identifier scoped to a customer. Several endpoints accept either an internal id or `id_by_customer`. |
| **DATEV / SKR03 / SKR04** | German bookkeeping standards / chart-of-accounts. Domain content for the RAG corpus. |

---

## 6. End-to-end request flow (mental model)

1. Client (test UI or external chat UI) sends `POST /v1/conversations/{id}/messages` with the user's turn. The request carries three identity headers: `Authorization: Basic <b64(username:password)>`, `X-BHB-Customer-Key: <api_key>` (= `customer_id`), and `X-BHB-User-Id: <user_id>`.
2. FastAPI middleware extracts these and constructs a `UserContext`. The conversation's stored `customer_id`/`user_id` are checked against the request values; mismatches return `403`. Credentials are validated against BHB on conversation creation only (a cheap probe call); subsequent calls trust the headers.
3. The route opens an SSE stream and invokes the front-door agent (`agents/front_door.py`) via the LangGraph runtime, passing `AgentState { messages, user_ctx, current_action, pending_hitl, ... }`.
4. The front-door:
   - If `state.current_action` is set, dispatches into that subgraph.
   - Else, runs the **intent classifier** (cheap profile) → `INFORM` or `ACT`.
   - `INFORM` → RAG subgraph (retrieve from domain knowledge → synthesize → cite).
   - `ACT` → action router (registry-driven) picks an action subgraph, or runs the front-door tool loop directly for simple reads/writes.
5. Tool calls go through `BhbGateway` (REST in v1). Any tool with `auto_execute=False` triggers a HITL interrupt; the runtime emits a `hitl_pending` SSE event, snapshots state to the Postgres checkpointer, and returns. The user resolves via `POST /v1/conversations/{id}/confirm` (`accept` / `edit` / `reject`) which resumes the graph.
6. Throughout, `AuditSink.record(...)` is called for every meaningful event, and OpenTelemetry spans are emitted; logs go to stdout. All three planes share `trace_id` so they're joinable.
7. On completion, SSE emits `done` and closes; conversation state is checkpointed; audit closes the turn.

---

## 7. Open decisions and assumed defaults

These are noted here so a fresh reviewer can challenge them.

- **No Mandant sub-layer.** Assumed: BHB's data model exposes data per-customer, without a `Mandant` layer underneath. If incorrect, `UserContext` gets a `mandant_id` and conversation scope adds it; architecture is otherwise unchanged.
- **BHB auth model confirmed:** Basic auth (`username:password`) + `api_key` body parameter per request. Both per-customer-per-user, issued by BHB. v1 is manual entry; OAuth migration planned (out of v1 scope).
- **Domain vocabulary in code is English** (matching BHB's API: Receipt, Posting, Transaction, Invoice). User-facing strings stay German.
- **Postings have three flavors** in BHB's API (receipt-based, transaction-based, free). v1 implements the receipt-based booking subgraph only; the others are added as separate or parametrized action subgraphs later.
- **Default `auto_execute = False` everywhere.** No exceptions in code; environment-specific overrides via `config/tools.yaml`.
- **RAG corpus = domain knowledge only.** Mandant data is queried via `BhbGateway` structured calls, never via vector retrieval. This is a deliberate decision (financial queries want exact answers, not fuzzy retrieval).
- **Edit-in-API from day 1.** The HITL `confirm` endpoint accepts edited args; the v1 test UI ships with accept/reject only and adds edit later.
- **SSE for v1, WebSocket-ready abstraction.** Outbound `EventSink` is transport-agnostic; HITL responses stay POST-based regardless.
- **Postgres for everything in v1**, including `AuditSink`'s default implementation, even though the audit storage *contract* is non-relational-friendly.
- **Audit retention = unlimited by default**, partitioned yearly in Postgres impl, configurable per customer.
- **EU residency = `eu-central-1`** unless models force otherwise.
- **Deployment target = AWS ECS Fargate.** Bedrock is used as managed APIs only (model inference, Knowledge Base, Guardrails); Bedrock AgentCore is **not** used as a runtime, to preserve provider portability. Detailed in [`07-testing-deployment.md`](07-testing-deployment.md) §8.

---

## 8. References

- Project conventions: `/CLAUDE.md` (Socratic, log every step, 100% coverage).
- LangGraph: <https://langchain-ai.github.io/langgraph/>
- Bedrock model availability per region: AWS console / docs.
- This spec lives at `docs/superpowers/specs/2026-05-05-bhb-assistent-design/`.
