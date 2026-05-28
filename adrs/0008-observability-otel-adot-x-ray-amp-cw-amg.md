---
name: ADR 0008 — Observability stack — OTel + ADOT + X-Ray + AMP + CloudWatch + AMG
summary: Four telemetry planes (audit, traces, metrics, logs) all OTel-native via an ADOT collector sidecar; AWS-managed sinks (X-Ray, Amazon Managed Prometheus, CloudWatch Logs); unified visualization through Amazon Managed Grafana. Audit pipeline is separate (ADR-0009).
scope: All BHB AI services' observability instrumentation, transport, and visualization.
tags: [adr, observability, otel, x-ray, amp, cloudwatch, grafana, adot]
---

# ADR 0008 — Observability stack — OTel + ADOT + X-Ray + AMP + CloudWatch + AMG

## Status

*Accepted, 2026-05-28.*

Accepted.

## Context

*The platform needs traces, metrics, and logs in addition to behavioral audit. EU residency required. The team wants OTel-native instrumentation so vendor swaps are bounded, but managed sinks for v1 ops simplicity. Grafana for unified visualization.*

OpenTelemetry is the wire protocol regardless of backend. AWS Distro for OpenTelemetry (ADOT) bundles the SDK with AWS exporters. Bedrock-AgentCore was rejected as runtime (ADR-0003), so observability is first-party.

## Decision

*OTel via an ADOT sidecar in every Fargate task; AWS-managed sinks for v1; Amazon Managed Grafana to visualize all four data sources.*

- **Traces** — app → ADOT → AWS X-Ray.
- **Metrics** — app → ADOT → Amazon Managed Prometheus (AMP).
- **Logs** — app stdout → CloudWatch Logs (FireLens optional).
- **Audit** — separate pipeline (Firehose → S3 → Athena, ADR-0009).
- **Visualization** — Amazon Managed Grafana (AMG) workspace with X-Ray, AMP, CloudWatch Logs, and Athena as data sources.
- **Sampling** — 100% traces for v1; documented escalation playbook (head-based, then tail-based at the collector) when X-Ray costs cross thresholds.

Migration to Grafana Cloud later: 1.5-2 weeks (Flavor-A keeps data in AWS, just re-points Grafana).

## Consequences

*Managed sinks reduce v1 ops burden; OTel keeps vendor choice open; one Grafana workspace correlates all four planes via `trace_id`.*

- **trace_id correlation** across all four planes is the key property.
- **Cost escalation playbook documented** (drop INFO logs first, then tail-sample traces, then logs to S3+Athena, then metric cardinality review).
- **Switch to Grafana Cloud** is bounded and well-understood.
- **AgentCore as runtime would have given some of this for free** — but ADR-0003 trumps it for portability reasons.

## References

*Related specs, conventions, and prior decisions.*

- ai-base [04-observability](../docs/specs/2026-05-27-ai-base-design/04-observability.md)
- ADR-0003, ADR-0009, ADR-0010