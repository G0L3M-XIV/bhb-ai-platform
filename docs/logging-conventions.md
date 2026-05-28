---
name: Logging Conventions
summary: Detail-doc for §3 of CLAUDE.md — granularity, structured field schema, redaction protocol, examples.
scope: All code that emits log output.
tags: [logging, observability, conventions, detail-doc, redaction, correlation-id]
parent: ../CLAUDE.md §3
load-when: when implementing or modifying code
on-conflict: stop and ask (per CLAUDE.md §0.1)
---

# Logging Conventions

## §3.1 Granularity examples

*Concrete DO/NOT-DO examples for R3.F, R3.I, R3.B, R3.E — one example per rule.*

### R3.F — Function entry/exit

DO:

```python
def verify_token(token: Token) -> bool:
    logger.info(
        "auth.verify_token: enter",
        token_id=token.id, scope=token.scope, request_id=ctx.request_id,
    )
    result = _check_signature(token) and not _is_expired(token)
    logger.info("auth.verify_token: exit", token_id=token.id, valid=result)
    return result
```

NOT DO:

```python
def verify_token(token):
    return _check_signature(token) and not _is_expired(token)
```

(Agent reading logs cannot reconstruct who called this, with what, when.)

### R3.I — I/O boundaries

DO:

```python
logger.info(
    "billing.charge_provider: request",
    provider="stripe", invoice_id=inv.id, amount_cents=inv.amount_cents,
)
response = stripe.charge(...)
logger.info(
    "billing.charge_provider: response",
    provider="stripe", invoice_id=inv.id, status=response.status, latency_ms=elapsed,
)
```

NOT DO: calling external APIs without before/after logs.

### R3.B — Significant branches

DO:

```python
if feature_flags.use_v2_pricing(tenant_id):
    logger.info("pricing.path_chosen", path="v2", tenant_id=tenant_id)
    price = _v2_price(item)
else:
    logger.info("pricing.path_chosen", path="v1", tenant_id=tenant_id)
    price = _v1_price(item)
```

NOT DO: branching on a feature flag with no log entry — observability blind spot.

### R3.E — Error paths (NON-NEGOTIABLE)

DO:

```python
try:
    _check_signature(token)
except SignatureError as e:
    logger.error(
        "auth.verify_token: invalid signature",
        token_id=token.id,
        request_id=ctx.request_id,
        error=str(e),
        error_type=type(e).__name__,
    )
    raise
```

NOT DO:

```python
try:
    _check_signature(token)
except SignatureError:
    return False
```

(Silent failure — violates R3.E.)

## §3.2 Structured field schema

*Required fields on every log entry, indexed by when each applies.*

Every log entry carries the following fields when applicable:

| Field          | When                       | Example              |
|----------------|----------------------------|----------------------|
| `request_id` / `trace_id` | always when in request scope | `req_01HX...`        |
| `tenant_id`    | always when tenant-scoped  | `tnt_acme`           |
| `error`        | error-level entries        | `"signature mismatch"` |
| `error_type`   | error-level entries        | `"SignatureError"`   |
| `latency_ms`   | I/O exit logs              | `123`                |

## §3.3 Redaction protocol (R3.K)

*The halt-and-ask script for clarifying which logged parameters need redaction or omission.*

**Before adding any log statement**, the agent halts (per CLAUDE.md §0.1 R3.K) and asks the user:

> "I'm about to log [function/IO/branch X]. The parameters in scope are: [a, b, c]. Do any need to be redacted, omitted, or transformed (e.g., hashed) before logging?"

Common patterns once confirmed:

```python
logger.info(
    "user.update: enter",
    user_id=user.id,
    fields_changed=list(diff.keys()),  # keys only — values may contain free-form user text
)
```

## §3.4 Logger facility (R3.L)

*What to do when the project has no existing logger — propose a stack-appropriate choice and wait for confirmation.*

Use the project's existing logger. If none exists:

1. Halt (per §0.1 R3.L).
2. Propose a choice based on stack: Python → `structlog`; Node → `pino`; Go → `slog`; etc.
3. Wait for user confirmation before any §3-scope code is written.

## §3.5 Correlation ID (R3.C)

*What to do when the project has no existing correlation/request/trace ID infrastructure.*

Use the project's existing correlation/request/trace ID. If none exists:

1. Halt (per §0.1 R3.C).
2. Surface the gap and propose options: thread an existing request ID, adopt OpenTelemetry trace IDs, generate per-error UUIDs.
3. Wait for user direction.

## Defined Terms

*Canonical definitions for vocabulary used in this file.*

- **request scope** — code reachable from a request handler (HTTP, message consumer, scheduled task) where a `request_id` exists.
- **tenant-scoped** — code that operates on data belonging to a specific customer/tenant.
- **structured logging** — log calls that emit named fields, not interpolated message strings.