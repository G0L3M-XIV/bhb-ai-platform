# 05 — Identity, API surface, and persistence

> Part of the **bhb-assistent** v1 design spec, drafted 2026-05-05. See [`00-overview.md`](00-overview.md) for context. The agent core consumes the identity model defined here; see [`03-agent-core.md`](03-agent-core.md) and [`04-hitl.md`](04-hitl.md).

## 1. Identity model

### Concepts

- **Customer** — a tenant company. Pays for BHB. The data-isolation key. Identified to BHB by an `api_key`.
- **User** — a natural person. Has BHB-issued credentials `(username, password)` for each customer they access, plus a stable BHB-side `user_id` (separate field, transmitted by the UI on every call).
- **Many-to-many.** A user can have access to multiple customers; a customer has multiple users. Each (customer, user) pair gets its own `(username, password, api_key, user_id)`.
- **Credentials triplet** — `(username, password, api_key)`. Used for HTTP Basic auth (`username:password`) plus customer scoping (`api_key`) when calling BHB.
- **`user_id`** — separate from the credentials. Not derived. Not equal to `username`. The UI transmits it on every call.
- **Future:** OAuth-style delegation replaces manual credential entry; `user_id` becomes the OAuth subject claim.

### `UserContext`

The single per-request identity object that flows through every layer:

```python
@dataclass(frozen=True)
class UserContext:
    bhb_username: str               # natural-person handle for BHB Basic auth (not secret)
    bhb_password: SecretStr         # the only secret field
    bhb_api_key: str                # = customer_id; not secret; included in BHB call bodies

    user_id: str                    # separate, UI-transmitted, BHB-side stable id
    customer_id: str                # exactly equal to bhb_api_key (kept as a separate
                                    # field for clarity; same value)
```

- Only `bhb_password` is secret. `bhb_username`, `bhb_api_key`, `customer_id`, and `user_id` are logged verbatim.
- `user_id` and `customer_id` are *both* required on every request. The agent never operates without both.
- They are **opaque strings**, with whatever shape BHB issues. Persistence columns are `TEXT`, no length cap.
- There are **no scopes** in v1. BHB's permission model rejects unauthorized writes at the API; we don't pre-gate.
- When OAuth lands, `user_id` is supplied by the OAuth subject claim and `customer_id` by whatever scope the flow yields. Schema and downstream code are unchanged.

### Identity transport

Client → server uses three headers per request:

| Header | Value | Purpose |
|---|---|---|
| `Authorization` | `Basic <b64(username:password)>` | HTTP Basic credentials. Forwarded verbatim into BHB calls. |
| `X-BHB-Customer-Key` | `<api_key>` | Customer scope. Equals `customer_id`. Included as a body parameter on each BHB call by `BhbGateway`. |
| `X-BHB-User-Id` | `<user_id>` | Stable identifier for the natural person. Logged verbatim. |

All three are required on every chat / confirm / cancel / action-run request after conversation creation. The test UI stores them in `localStorage` (with a clear "for development only" notice); external clients hold them however they like.

### Conversation scope is locked

A conversation is created with the four identity values supplied via headers. At creation time:
1. The middleware reads the three headers and constructs a `UserContext`.
2. The auth middleware probes BHB once with the credentials (a cheap call such as `/postings/get` with `rows=0`) to validate; on failure → `401`.
3. The conversation row is created with `(user_id, customer_id)` written verbatim.

For subsequent turns, the request must carry headers whose `(user_id, customer_id)` match the conversation row; a mismatch is `403`. The conversation is locked to that `(user_id, customer_id)` for its lifetime.

A user with multiple accessible customers transmits different `(api_key, user_id)` pairs per customer (BHB issues these per (customer, user)).

### Auth middleware steps

The middleware:

1. Reads `Authorization`, `X-BHB-Customer-Key`, and `X-BHB-User-Id`. Any missing → `401`.
2. Parses Basic credentials into `(username, password)`. Builds `UserContext` with `bhb_api_key` and `customer_id` set to the same string.
3. Stamps `UserContext` onto `request.state.user_ctx`.
4. **On conversation creation**, probes BHB to validate the triplet; on failure → `401`. On success, the `customers` and `conversations` rows are written.
5. **On other routes**, asserts the request's `(user_id, customer_id)` match the conversation's stored values. Otherwise: `403`.
6. The password is never logged or persisted. `user_id`, `customer_id` (= `api_key`), and `username` are routinely included in log context.

### Customer record

A `customers` row exists per `customer_id` (i.e., per `api_key`). Provisioned on first conversation creation for that customer. Stores configuration (`audit_retention_days`, flags, optional display name) — **not** the password. The display name can be supplied by the user at creation or fetched from BHB on first connection.

## 2. API surface (v1)

All routes under `/v1`. JSON bodies; `application/json` request/responses except SSE which uses `text/event-stream`.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/v1/conversations` | Create a conversation for `customer_id`. |
| `GET` | `/v1/conversations` | List the user's conversations across customers. Supports `customer_id` filter. |
| `GET` | `/v1/conversations/{id}` | Conversation detail (messages, latest state, pending HITL if any). |
| `POST` | `/v1/conversations/{id}/messages` | Send a user message; **returns SSE stream** of events. |
| `POST` | `/v1/conversations/{id}/confirm` | Resolve a pending HITL gate (`HitlDecision`). |
| `POST` | `/v1/conversations/{id}/cancel` | Cancel pending gate and any in-flight action. |
| `GET` | `/v1/action-runs` | List the user's action runs (active, paused, completed). |
| `POST` | `/v1/action-runs/{id}/resume` | Resume a paused action run inside a (new or specified) conversation. |
| `GET` | `/v1/health/live` | Process liveness. |
| `GET` | `/v1/health/ready` | DB reachable, BHB API reachable, primary audit sink reachable. |

### Conversation creation

```http
POST /v1/conversations
Authorization: Basic <b64(username:password)>
X-BHB-Customer-Key: <api_key>
X-BHB-User-Id: <user_id>
Content-Type: application/json

{ "title": "optional", "display_name": "optional — customer name for display" }
→ 201 Created
{ "id": "uuid", "customer_id": "<api_key>", "user_id": "<user_id>", "created_at": "..." }
```

Customer scope is the `api_key`; the body does not specify it. On first creation for a new `customer_id`, a `customers` row is provisioned.

### Sending a message — SSE stream

```http
POST /v1/conversations/{id}/messages
Authorization: Basic <b64(username:password)>
X-BHB-Customer-Key: <api_key>
X-BHB-User-Id: <user_id>
Content-Type: application/json

{ "content": "Bitte buche diese Rechnung von Telekom." }
→ 200 OK
Content-Type: text/event-stream

event: token
data: {"trace_id":"...","delta":"Ich werde "}

event: tool_call_started
data: {"trace_id":"...","tool":"start_booking","args":{...}}

event: action_started
data: {"trace_id":"...","action":"booking","run_id":"..."}

event: hitl_pending
data: {"trace_id":"...","gate_id":"...","kind":"structural","subject":"buchung","proposal":{...},"rationale":"..."}

event: done
data: {"trace_id":"..."}
```

When the graph hits an `interrupt`, the route emits `hitl_pending` and closes the stream cleanly. The next user action is `POST /confirm` (a new HTTP request).

### Confirm

```http
POST /v1/conversations/{id}/confirm
Authorization: Basic <b64(username:password)>
X-BHB-Customer-Key: <api_key>
X-BHB-User-Id: <user_id>
Content-Type: application/json

{
  "gate_id": "uuid",
  "decision": "accept" | "edit" | "reject",
  "edited_payload": { ... },     # required iff decision=="edit"
  "reason": "string"             # optional (reject)
}
→ 200 OK
Content-Type: text/event-stream
# stream resumes, replays from the resumed node, ends with "done"
```

The server validates `edited_payload` against the gate's referenced schema before resuming. Invalid edits return `400` with field errors; the gate stays open.

### Action run resume

```http
POST /v1/action-runs/{id}/resume
Authorization: Basic <b64(username:password)>
X-BHB-Customer-Key: <api_key>
X-BHB-User-Id: <user_id>
Content-Type: application/json

{ "conversation_id": "optional-uuid" }
→ 200 OK
Content-Type: text/event-stream
```

If `conversation_id` is omitted, the server creates a new conversation in the same `customer_id` as the action run.

## 3. SSE event vocabulary

| Event | Payload (excerpt) |
|---|---|
| `token` | `{trace_id, delta}` — streamed model output token. |
| `tool_call_started` | `{trace_id, tool, args}` |
| `tool_call_succeeded` | `{trace_id, tool, summary, latency_ms}` |
| `tool_call_failed` | `{trace_id, tool, error_class, message}` |
| `hitl_pending` | Tool/structural gate. `{trace_id, gate_id, kind, subject?, tool_name?, proposal/args, rationale, allowed_decisions, expected_duration?}`. Resume via `POST /confirm`. |
| `clarify_pending` | Clarify gate. `{trace_id, gate_id, action, question, missing_fields?, rationale}`. Resume via the next `POST /messages`. |
| `action_started` | `{trace_id, action, run_id, expected_duration}` |
| `action_progress` | `{trace_id, action, run_id, step, percent?}` |
| `action_completed` | `{trace_id, action, run_id, summary}` |
| `action_cancelled` | `{trace_id, action, run_id, reason}` |
| `action_redirected` | `{trace_id, action, run_id, redirect_hint, suggested_action?}` — emitted just before `action_cancelled` when a clarify gate resolved with `redirect`. |
| `done` | `{trace_id}` — turn complete. |
| `error` | `{trace_id, error_class, message}` |

**Note on PII in events:** events delivered to the user *can* include their own data unredacted (they own it). The redaction concern is for *audit storage*, not the live SSE stream.

## 4. Outbound transport abstraction (SSE now, WebSocket-ready)

```
agents/runtime ──publishes──► EventSink (Protocol)
                              ├── SseEventSink   (v1, FastAPI StreamingResponse)
                              └── WsEventSink    (later, WebSocket)
```

```python
class EventSink(Protocol):
    async def emit(self, event: AgentEvent) -> None: ...
    async def close(self, *, reason: str | None = None) -> None: ...
```

Agent code never references `text/event-stream` or any HTTP type. The route hands the appropriate `EventSink` impl to the runtime; switching to WebSocket = adding `WsEventSink` and changing one wiring line in the route.

Inbound (HITL responses) stays POST-based regardless of outbound transport — it's idempotent, recoverable, and works the same way under SSE or WS.

## 5. Persistence — Postgres (v1, single database)

We use Postgres for everything in v1: LangGraph checkpoints, conversations, action runs, customers config, audit (default sink), memory entries.

### Tables

#### `customers`
Configuration per customer (settings the assistant cares about; *not* BHB's customer record). Provisioned on first conversation creation for a given `customer_id`.

| Column | Type | Notes |
|---|---|---|
| `id` | `TEXT` PK | `customer_id` — equals `api_key` verbatim |
| `display_name` | `TEXT` NULL | optional, user-supplied or fetched from BHB |
| `audit_retention_days` | `INTEGER` NULL | NULL = unlimited |
| `flags` | `JSONB` | feature flags / overrides |
| `created_at` | `TIMESTAMPTZ` |  |

**No credentials columns.** The credentials triplet is never persisted; it lives only in request scope.

#### `conversations`

| Column | Type | Notes |
|---|---|---|
| `id` | `UUID` PK |  |
| `user_id` | `TEXT` not null | natural person (attribution); BHB-issued, transmitted by client |
| `customer_id` | `TEXT` not null FK→customers | equals `api_key` verbatim; scope (isolation) |
| `title` | `TEXT` NULL |  |
| `status` | `TEXT` (`active`, `archived`) |  |
| `active_action_run_id` | `UUID` NULL | mirrors `state.action_run_id` for fast lookup |
| `created_at` | `TIMESTAMPTZ` |  |
| `updated_at` | `TIMESTAMPTZ` |  |

Indexes: `(user_id, updated_at desc)`, `(customer_id, updated_at desc)`.

#### `action_runs`

| Column | Type | Notes |
|---|---|---|
| `id` | `UUID` PK |  |
| `user_id` | `TEXT` not null |  |
| `customer_id` | `TEXT` not null FK→customers |  |
| `action_name` | `TEXT` not null |  |
| `status` | `TEXT` (`active`, `paused`, `completed`, `cancelled`) |  |
| `started_at` | `TIMESTAMPTZ` |  |
| `last_activity_at` | `TIMESTAMPTZ` |  |
| `completed_at` | `TIMESTAMPTZ` NULL |  |
| `expected_duration` | `TEXT` (`short`, `medium`, `long`) |  |
| `result_summary` | `JSONB` NULL | small redacted summary on completion |
| `cancellation_reason` | `TEXT` NULL |  |

Indexes: `(user_id, status, last_activity_at desc)`, `(customer_id, status, last_activity_at desc)`, `(action_name, status)`.

#### `langgraph_checkpoints`

Owned by LangGraph's `PostgresSaver`. We do not manage the schema directly. Used both for conversation graphs (`thread_id = conversation_id`) and for action subgraphs (`thread_id = action_run_id`).

#### `memory_entries`

| Column | Type | Notes |
|---|---|---|
| `user_id` | `TEXT` not null |  |
| `customer_id` | `TEXT` not null |  |
| `key` | `TEXT` not null |  |
| `value` | `JSONB` |  |
| `updated_at` | `TIMESTAMPTZ` |  |

Primary key: `(user_id, customer_id, key)`.

#### `audit_events` (Postgres impl of `AuditSink`)

Detailed in [`06-audit-observability.md`](06-audit-observability.md). Yearly partitioned.

### Migrations — Alembic

- Migrations live under `infra/persistence/alembic/`.
- A separate command `bhb-assistent migrate` (entry point) runs `alembic upgrade head`.
- Compose runs migrations as a one-shot service before the app starts.
- LangGraph's checkpointer schema is initialized on first use (LangGraph manages it); our migration depends on the database existing but not on its tables.

### Multi-tenant isolation pattern

`CustomerScopedRepository` is the base for all repositories that access tenant-bearing tables. The repository takes a `UserContext` at construction; every method internally adds `WHERE user_id = ... AND customer_id = ...` (or just `customer_id` for tables not user-scoped). Constructing without a `UserContext` is a programmer error caught by mypy.

```python
class ConversationsRepo(CustomerScopedRepository):
    async def create(self, *, title: str | None) -> Conversation: ...
    async def get(self, conversation_id: UUID) -> Conversation: ...     # 404 if scope mismatch
    async def list(self) -> list[Conversation]: ...
```

There is **no method that queries without scope** in the base class. A tiny number of admin operations need cross-customer access; they live in a separate `AdminRepository` that is never exposed to API routes serving end users.

## 6. Errors

Standard FastAPI `HTTPException` patterns:

| Status | When |
|---|---|
| `400` | Bad request body, invalid `edited_payload` for HITL edit, schema validation. |
| `401` | Missing/invalid token. |
| `403` | Token valid but user lacks scope or customer access. |
| `404` | Conversation / action-run not found in the user's scope. |
| `409` | New message during pending HITL; double-confirm of resolved gate. |
| `422` | Pydantic validation. |
| `500` | Unhandled — emits `error.unhandled` audit event before responding. |
| `503` | Upstream unhealthy (BHB API down, audit sink unhealthy). |

Errors include a `trace_id` so the client can quote it to support and the team can join logs/audit.

## 7. Security notes

- Of the four identity values, only `bhb_password` is secret. `bhb_username`, `customer_id` (= `api_key`), and `user_id` are routinely included in logs and audit records — they are identifiers, not credentials.
- `bhb_password` is `SecretStr`; `UserContext.__repr__` masks it. It is never logged, never persisted, and lives only in:
  - the inbound request,
  - the `UserContext` for the duration of the chat turn,
  - the outbound `BhbGateway` Basic auth header,
  - and (for the test UI) the user's `localStorage`. The test UI is dev-only; the v1 design accepts the residual XSS risk because the UI is throwaway. Future OAuth eliminates this.
- TLS termination is at the edge (load balancer); the app trusts `Authorization`, `X-BHB-Customer-Key`, and `X-BHB-User-Id` headers from there.
- Rate-limiting and quota are out of v1 scope (BHB's edge does this) but the API is structured so a future middleware fits cleanly.

## 8. Test UI (`ui/`)

Minimal browser client for exercising the API. Vanilla HTML/JS, no build step. Served as static assets by FastAPI at `/ui/`.

Capabilities (v1):
- Identity form: enter `(username, password, api_key, user_id)`. Stored in `localStorage` (clear "dev/test only" notice — XSS-vulnerable; eliminated by future OAuth).
- Switch identity button — clears localStorage and reloads.
- Create / select a conversation. The active customer is implicit in the entered `api_key`.
- Type a message, see streaming SSE events.
- HITL UI: a confirmation card with Accept and Reject buttons (Edit added later — backend supports it from day 1).
- Action runs panel: list paused runs, click to resume.

The UI is for testing only and will be replaced; we do not invest in full auth UX.

## 9. Open items

- **Conversation listing pagination.** Default page size 50; cursor-based pagination scaffolded but only used when needed.
- **Conversation deletion.** Out of v1 (audit must remain). A future "archive" flag is sufficient.
- **Idempotency-Key header on `confirm`.** Useful for client retries; design supports it (we already gate on `gate_id`); implement when first client retry behavior surfaces.
- **WebSocket migration.** Add `WsEventSink`, wire into a `WS /v1/conversations/{id}/stream` route; messages still go via POST. Estimated effort: a few hundred lines.
