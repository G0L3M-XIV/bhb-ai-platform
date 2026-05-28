# 06 — Audit & observability

> Part of the **bhb-assistent** v1 design spec, drafted 2026-05-05. See [`00-overview.md`](00-overview.md) for context. The provider port is mentioned in [`02-infra.md`](02-infra.md); persistence schema is in [`05-identity-api-persistence.md`](05-identity-api-persistence.md).

## 1. Why this is its own subsystem

Audit and monitoring in `bhb-assistent` are **first-class**, not a sidecar of logging. The team uses them not only for compliance and debugging but as an **analytical asset** to improve the service over time:

- *Which booking proposals get rejected?* → prompt or model needs work.
- *Which proposals get edited and how?* → prompt under-specifies a constraint.
- *How long do users take to confirm?* → UX friction.
- *Which tool calls are universally accepted?* → candidates to flip to `auto_execute=true`.
- *Which model + profile combinations are cheapest per successful action?* → routing/optimization.

This drives several design choices:
- A storage-agnostic `AuditSink` so we can swap Postgres → analytical storage (S3 + ClickHouse / BigQuery) without rewriting call sites.
- A canonical, versioned `AuditEvent` schema that survives storage migrations.
- A redaction layer that strips PII before persistence while preserving structure for analytics.
- Tight coupling with OpenTelemetry traces (via `trace_id`) so latency analysis joins to behavioral analysis.

## 2. Three planes — kept distinct

| Plane | Purpose | Storage | Retention | Sampled? | PII handling |
|---|---|---|---|---|---|
| **Audit** | What did the assistant do, who triggered it, what data flowed, what did the user decide. Source of truth for compliance + analytics. | Pluggable (`AuditSink`); Postgres v1; S3/ClickHouse/Kafka later. | Default unlimited; per-customer override. | **Never** — every meaningful event is recorded. | Redacted at write. |
| **Tracing** | Request-scoped spans for debugging latency / failures. | OpenTelemetry → OTLP collector. | Days–weeks. | Sampled (head-based). | No raw PII in span attributes. |
| **Logs** | Free-form operational lines. | stdout → container log. | Days. | None (everything logged). | Redacted by structlog processor. |

All three share `trace_id`, so a single trace ID can pivot across audit-events, traces, and logs.

## 3. `AuditSink` interface (storage-agnostic)

```python
# src/bhb_assistent/infra/providers/audit/__init__.py

class AuditSink(Protocol):
    async def record(self, event: AuditEvent) -> None: ...
    async def record_batch(self, events: list[AuditEvent]) -> None: ...
    async def flush(self) -> None: ...
    async def aclose(self) -> None: ...
```

**Write-only**. Reading is out of scope for the interface. Different storage backends (Postgres, S3+Athena, ClickHouse, Kafka, warehouse) have radically different query semantics, and any unifying reader would be lossy. Analytics consumers (BI tools, dashboards, the team's analyses) talk to the underlying storage with its native tooling. The contract that survives storage swaps is the `AuditEvent` schema.

## 4. `AuditEvent` schema (canonical, versioned)

```python
# src/bhb_assistent/infra/providers/audit/events.py

class AuditEventBase(BaseModel):
    event_id: UUID = Field(default_factory=uuid4)
    event_type: Literal[<see catalog below>]
    schema_version: int = 1
    timestamp: datetime
    trace_id: str                          # joins to OTel
    user_id: str                           # BHB-issued user identifier (verbatim)
    customer_id: str                       # equals BHB api_key (verbatim)
    conversation_id: UUID | None = None
    action_run_id: UUID | None = None
    correlation: dict = Field(default_factory=dict)
                                           # gate_id, tool_call_id, run_step_id, etc.
```

`user_id` and `customer_id` are **opaque strings**, not UUIDs. They are stored verbatim — `customer_id` equals BHB's `api_key`; `user_id` is BHB's stable user identifier transmitted by the UI. Both are non-sensitive and logged in plain. Future OAuth keeps the same fields, just sourced from token claims.

**Identity is always the pair.** `user_id` alone is not globally unique — BHB issues `user_id` per (customer, user). All audit-event consumers must filter on `(customer_id, user_id)` together for "this person's history". A bare `user_id` filter mixes records across different natural persons.

`schema_version` lets us evolve payloads additively. Consumers tolerate unknown fields.

`user_id` and `customer_id` are **non-optional** — there is no audit event without both. Enforced at the Pydantic model level.

## 5. Event-type catalog (v1)

| Event type | When emitted | Key payload (added to base) |
|---|---|---|
| `conversation.started` | new conversation | `customer_id`, `scopes` |
| `conversation.message_received` | user message arrives | `message_redacted`, `length` |
| `intent.classified` | intent classifier returns | `intent`, `confidence`, `rationale_redacted` |
| `action.routed` | action router chooses | `action_name | null`, `confidence`, `rationale_redacted` |
| `model.invoked` | every LLM call | `profile`, `provider`, `model_id`, `token_usage`, `cost_estimate`, `latency_ms`, `prompt_hash`, `prompt_redacted`, `system_prompt_hash` |
| `tool.proposed` | model emits a tool call | `tool_name`, `args (redacted)`, `model_rationale_redacted` |
| `tool.executed` | tool ran (auto or after confirm) | `tool_name`, `args (redacted)`, `result_summary (redacted)`, `latency_ms`, `success` |
| `tool.failed` | tool raised | `tool_name`, `error_class`, `error_message_redacted`, `traceback_hash`, `retry_count` |
| `hitl.opened` | HITL gate created (any kind) | `gate_id`, `kind` (`tool`/`structural`/`clarify`), `proposed_args (redacted)`, `rationale_redacted`, `gate_descriptor (redacted)` |
| `hitl.resolved` | user resolved a gate | `gate_id`, `decision` (`accept`/`edit`/`reject`/`provide`/`cancel`/`redirect`), `edited_args_diff (redacted)`, `reason_redacted`, `resolution_latency_ms` |
| `action.started` | subgraph entered | `action_name`, `entry_args (redacted)`, `expected_duration` |
| `action.progressed` | meaningful progress | `step_name`, `step_data (redacted)` |
| `action.completed` | finished | `result_summary (redacted)`, `total_steps`, `total_hitl_count`, `total_duration_ms` |
| `action.cancelled` | cancelled or aborted | `reason` (`user_cancelled`/`redirected`/`error`), `cancelled_by` |
| `action.redirected` | clarify→redirect; emitted alongside `action.cancelled(reason=redirected)` | `redirect_hint_redacted`, `suggested_action_name`, `original_action_name` |
| `feedback.received` | user thumbs/rating | `scope` (`turn` / `action`), `rating`, `comment_redacted` |
| `retrieval.queried` | RAG retrieval | `top_k`, `chunk_ids`, `top_score`, `latency_ms` |
| `guardrail.checked` | input/output guardrail call | `direction` (`input`/`output`), `blocked`, `reasons` |
| `error.unhandled` | unexpected exception | `error_class`, `error_message_redacted`, `traceback_hash`, `where` |

"`(redacted)`" indicates a structured field (dict / list) passes through the redaction layer (§7) — values inside are scrubbed via `PiiFilter` while structure is preserved. "`<field>_redacted`" indicates a free-form text field stored after `PiiFilter.scrub(...)`. "`<field>_hash`" indicates SHA-256 over canonicalized content for join/dedup purposes (rare; reserved for fields with explicit grouping use cases).

## 6. Cost-estimate

Every `model.invoked` event carries a `cost_estimate` in cents (or fractions thereof). Computation:

```python
# src/bhb_assistent/infra/providers/audit/pricing.py

def estimate_cost(provider: str, model_id: str, usage: TokenUsage) -> CostEstimate | None:
    entry = pricing_table.get((provider, model_id))
    if entry is None:
        return None    # unpriced model — counter increments; alert if rate too high
    return CostEstimate(
        input_cents=Decimal(usage.input_tokens) / 1000 * entry.input_per_1k_cents,
        output_cents=Decimal(usage.output_tokens) / 1000 * entry.output_per_1k_cents,
        currency="USD",     # converted/normalized analytics-side
    )
```

Pricing table at `config/pricing.yaml`:

```yaml
pricing:
  - provider: bedrock
    model_id: anthropic.claude-sonnet-4-6-v1:0
    input_per_1k_cents:  0.30
    output_per_1k_cents: 1.50
  - provider: bedrock
    model_id: anthropic.claude-haiku-4-5-20251001-v1:0
    input_per_1k_cents:  0.10
    output_per_1k_cents: 0.50
  - provider: openai_compat
    model_id: meta-llama/Llama-3.1-70b-instruct
    input_per_1k_cents:  0.0
    output_per_1k_cents: 0.0     # self-hosted; cost lives elsewhere (infra)
```

Updates to pricing are config-only; no code changes when AWS adjusts prices.

## 7. Redaction (`infra/providers/audit/redaction.py`)

The redaction layer is built on top of the dedicated `PiiFilter` provider (see [`02-infra.md`](02-infra.md) §5b). The strategy is **filter-and-keep**, not blanket-hash: we strip PII patterns out of free-form text and store the rest as readable text. This preserves analytical signal that hashing would destroy.

### Rules

- **Pseudonymize, do not strip:** `user_id` and `customer_id` are stable identifiers; they are non-PII in this context and stay verbatim (see [`05-identity-api-persistence.md`](05-identity-api-persistence.md) §1 — `customer_id` equals `api_key`, both logged plain).
- **PII-filter free-form text:** every text field — model rationales, error messages, parsed Receipt text, comments, descriptions — passes through `PiiFilter.scrub(text)` before write. The result is stored as `<field>_redacted` (text). PII patterns (emails, IBANs, BICs, German tax IDs, phones, addresses) are replaced with placeholders; non-PII content survives. This makes it possible to read "the model proposed Konto 4900 because the Receipt mentions Bürobedarf [EMAIL]" rather than seeing only a hash.
- **Hash only when joinable identity is the goal:** `prompt_hash`, `traceback_hash` — sha256 over a canonicalization, used for dedup ("how many turns hit this exact prompt?") or grouping errors ("how many incidents share this stack trace?"). Hashing is *not* the default; it's reserved for fields with explicit join semantics. Where both make sense, keep both: `prompt_hash` *and* `prompt_redacted`.
- **Preserve structure** in result fields. A list of Postings becomes `{count: 12, total_amount: "REDACTED", currency: "EUR"}` — useful for "how many results did this query return on average?" without exposing values.
- **Diffs over snapshots** for `edited_args_diff`. We record what changed, with values redacted via the same PII filter. Useful for analyzing edits without inflating the storage footprint.

### Pluggable

The PII filter is a swappable port (see [`02-infra.md`](02-infra.md) §5b). v1 ships regex-based; an NER- or LLM-based implementation drops in via config without changing call sites.

### Tests

- `tests/unit/infra/pii/test_regex_filter.py` — golden-file tests with crafted inputs covering each PII class.
- `tests/unit/infra/audit/test_redaction.py` — exercises the audit-layer redactor against synthesized events, asserts every free-form field passes through `PiiFilter.scrub`.
- `tests/unit/infra/audit/test_no_pii_leakage.py` — property-style: generate fake events with random PII (German formats), run them through the sink, assert nothing matching PII regexes is in the persisted output.

## 8. Storage options

### v1 default — `PostgresAuditSink`

`audit_events` table, **yearly-partitioned** by `timestamp`:

```sql
CREATE TABLE audit_events (
    event_id          UUID PRIMARY KEY,
    event_type        TEXT NOT NULL,
    schema_version    INTEGER NOT NULL,
    timestamp         TIMESTAMPTZ NOT NULL,
    trace_id          TEXT NOT NULL,
    user_id           TEXT NOT NULL,        -- BHB-issued, verbatim
    customer_id       TEXT NOT NULL,        -- equals api_key, verbatim
    conversation_id   UUID,
    action_run_id     UUID,
    correlation       JSONB NOT NULL DEFAULT '{}'::jsonb,
    payload           JSONB NOT NULL
) PARTITION BY RANGE (timestamp);

CREATE INDEX ON audit_events (customer_id, timestamp);
CREATE INDEX ON audit_events (customer_id, user_id, timestamp);  -- "this person's history"
CREATE INDEX ON audit_events (event_type, timestamp);
CREATE INDEX ON audit_events (action_run_id) WHERE action_run_id IS NOT NULL;
CREATE INDEX ON audit_events (conversation_id) WHERE conversation_id IS NOT NULL;
CREATE INDEX ON audit_events (trace_id);
```

A migration creates yearly partitions ahead of time (`audit_events_2026`, `audit_events_2027`, …); a scheduled job (cron, separate from the app) ensures the next year's partition exists before the rollover.

### Reliability — `ReliableSink`

Wrap the primary with a fallback so audit is never silently lost:

```python
ReliableSink(
    primary=PostgresAuditSink(...),
    fallback=JsonlFileAuditSink(path="/var/log/bhb/audit/"),
)
```

If `primary.record()` fails (DB unreachable, lock timeout), the event is written to the fallback (append-only JSONL on local disk). A separate ingestor process catches up the JSONL into the primary later. This is mandatory in production.

### Future sinks (interfaces in place; impls land when needed)

- `S3JsonlAuditSink` — date-prefixed JSONL objects (`s3://bucket/year=YYYY/month=MM/day=DD/...`); lifecycle policies handle retention.
- `ClickHouseAuditSink` — flattened columnar table for OLAP. Backfills from S3 if the production path is "live to S3, batched to ClickHouse".
- `KafkaAuditSink` — push events onto a topic, fan out to consumers (warehouse, ML pipelines, alerting).
- `CompositeAuditSink` — write-to-many (e.g., `Postgres + Kafka` during a migration window).

`ReliableSink`, `CompositeAuditSink`, `S3JsonlAuditSink` etc. are independent — composability is by design.

## 9. Retention

- **Default: unlimited.** `audit_events` is not truncated.
- **Per-customer override** stored in `customers.audit_retention_days` (NULL = unlimited).
- **Postgres v1**: a scheduled job (cron, runs nightly) drops partitions older than the maximum customer-configured retention; per-customer deletes within partitions are out of v1 scope (and would invalidate analytics at fine granularity — generally a better path is to migrate older years to S3 and apply lifecycle there).
- **Future S3 sink**: lifecycle policies do this naturally.

## 10. OpenTelemetry tracing

### Setup (`src/bhb_assistent/obs/tracing.py`)

OTel SDK initialized at app startup. Exporter is **OTLP** (HTTP or gRPC) — endpoint configurable per environment (`OTEL_EXPORTER_OTLP_ENDPOINT`). Vendor-neutral: works with Grafana Tempo, Honeycomb, Datadog, New Relic, etc.

### Spans

- `http.request` (per HTTP request)
- `agent.invoke` (per graph invocation)
- `agent.node.<name>` (per node)
- `tool.<tool_name>` (per tool call)
- `bhb.<operation>` (per `BhbGateway` method call)
- `model.invoke.<profile>` (per LLM call)
- `retrieval.query` (per RAG retrieval)

Each span's `trace_id` matches the audit event `trace_id`; this is the single most valuable correlation in the system.

### Attributes

Attributes are scrubbed of raw PII (same redactor as audit). Numeric values (latency, token counts, cost) are unredacted.

## 11. Metrics (`src/bhb_assistent/obs/metrics.py`)

Emitted via OTel meters; exported alongside traces.

| Metric | Type | Labels |
|---|---|---|
| `model.tokens` | counter | `provider`, `model_id`, `profile`, `direction` (`input`/`output`) |
| `model.cost_estimate` | counter (cents) | `provider`, `model_id`, `profile` |
| `model.latency_ms` | histogram | `provider`, `model_id`, `profile` |
| `model.unpriced_calls` | counter | `provider`, `model_id` |
| `tool.calls` | counter | `tool_name`, `success` |
| `tool.latency_ms` | histogram | `tool_name`, `success` |
| `hitl.opened` | counter | `kind`, `tool_name?`, `action_name?` |
| `hitl.resolved` | counter | `kind`, `decision` |
| `hitl.duration_ms` | histogram | `kind`, `decision` |
| `action.duration_ms` | histogram | `action_name`, `outcome` |
| `errors.unhandled` | counter | `where`, `error_class` |
| `audit.write_failures` | counter | `sink` |

`hitl.duration_ms` is the metric the team will watch most — it's the closest signal to user friction at the gate.

## 12. Structured logs (`src/bhb_assistent/obs/logging_.py`)

`structlog` configured to emit JSON with stable keys: `timestamp`, `level`, `trace_id`, `user_id`, `customer_id`, `event`, plus arbitrary `key=value`. Output to stdout; container log shipper picks them up.

A processor in the chain runs `PiiFilter.scrub` over every string value before emission (see [`02-infra.md`](02-infra.md) §5b). Because the filter is exhaustive and applied uniformly, **logging raw text is safe by default** — application code calls `log.info("model proposed", rationale=text)` without thinking about PII; the filter handles it. The filter sits at the structlog boundary, so no log path can bypass it.

### CLAUDE.md compliance

> "Log every major processing step. Error paths must always log — no silent failures."

Operationalized via two decorators:

- `@logged_node(name=...)` — wraps a LangGraph node function. Logs entry + exit + exception (then re-raises).
- `@logged_gateway_method` — wraps `BhbGateway` methods. Logs entry + exit + exception, with latency.

A custom `ruff` rule (or, fallback, a unit test that walks each module's AST) flags any `agents/` or `infra/bhb/` function defined without one of these decorators and not on a small allowlist (e.g., simple data transformations).

## 13. Operational concerns

- **Audit at startup/shutdown**: at startup, `audit.record(SystemBoot)`; at shutdown, `audit.flush()` then `aclose()`. SIGTERM handler gives the sink a graceful drain window before exit.
- **Health**: `/health/ready` checks the primary audit sink (write a heartbeat row, read it back). If the primary is down, the app stays "ready" (audit writes go to the fallback) but a metric (`audit.write_failures` against the primary) goes up so alerting fires.
- **Cardinality**: avoid putting high-cardinality strings (user message text, IDs we don't already track elsewhere) into metric labels. Hash where needed.
- **Schema evolution**: adding a new event type requires (1) adding to the `Literal` in `events.py`, (2) defining its payload model, (3) bumping `schema_version` if existing event payloads change. Removing a field is a major version bump.

## 14. Open items

- **PII filter implementation roadmap.** v1 ships regex-based (`infra/providers/pii/regex.py`) covering structured PII patterns. NER (German names, addresses) is a follow-up; LLM-based as a deeper fallback. The order in which these land depends on what the regex filter misses in real audit data — drive by metric `pii_filter.miss_candidates` if/when defined.
- **Sampling on traces** — head-based sampler at 100% in dev/staging, lower in prod once traffic warrants. Concrete rate is operations decision.
- **Concrete observability backend** — OTLP-compatible; specific vendor (Tempo? Honeycomb? Datadog?) is a BHB ops decision and configured via env, not code.
