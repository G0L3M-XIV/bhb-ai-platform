---
name: ADR 0010 — Metric cardinality discipline
summary: Metrics go through a centralized MetricRegistry in ai-base that declares per-metric allowed_labels and enforces them at runtime + via CI lint. A denylist forbids high-cardinality identifiers (users_id, api_key, operator_id, trace_id, …) as labels; per-customer analysis happens in Athena (audit), not in metric labels.
scope: All metric emission across BHB AI products.
tags: [adr, metrics, prometheus, amp, cardinality, registry, lint]
---

# ADR 0010 — Metric cardinality discipline

## Status

*Accepted, 2026-05-28.*

Accepted.

## Context

*AMP cost scales with the count of active Prometheus time series. A single bad metric (adding `customer_id` or `user_id` as a label) can multiply series count by orders of magnitude and explode the bill silently.*

The discipline is preventive — once high-cardinality series exist, the cost lingers for ~30 days regardless of remediation. The fix has to be at the schema (declaration) level, not at review time.

## Decision

*Centralized MetricRegistry; per-metric `allowed_labels` declared at definition time; runtime + CI enforcement.*

- **`MetricRegistry`** in `ai_base.obs.metrics`. Every metric is a `MetricSpec` with `name`, `type`, `description`, `unit`, `allowed_labels: frozenset[str]`.
- **`FORBIDDEN_LABEL_KEYS`** denylist enforced both at `MetricSpec.__post_init__` (catalog declaration) and `_BoundInstrument.add` (call site): `users_id`, `customers_id`, `api_key`, `operator_id`, `conversation_id`, `action_run_id`, `trace_id`, `request_id`, `gate_id`, `tool_call_id`, `correlation_id`, `session_id`, `data`, `message`, `raw_text`, `prompt`, `comment`, `error_message`, plus PII keys (`email`, `phone`, `iban`, `bic`, `tax_id`, `vat_id`).
- **Allowed exceptions**: `instance_id` and `operator_kind` (both bounded enums; useful for per-instance dashboards).
- **CI lint** in `bhb-ai-platform/tooling/lints/check_metric_discipline.py` (v0.2): forbids direct `meter.create_*()` outside the registry.

Per-customer dashboards are built from Athena queries over the audit data, not from metric labels.

## Consequences

*Predictable AMP cost; new metrics require explicit allowed_labels review; per-customer analysis is one Athena query away, not a metric label.*

- **No silent cardinality explosions**: PRs fail at the catalog or call site.
- **Per-metric documentation by construction**: every `MetricSpec` declares what it carries.
- **The registry is a single source of truth** for what we measure — easy to audit.

## References

*Related specs, conventions, and prior decisions.*

- ai-base [04-observability](../docs/specs/2026-05-27-ai-base-design/04-observability.md) §MetricRegistry
- ADR-0008