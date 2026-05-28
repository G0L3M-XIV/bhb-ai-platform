---
name: ADR 0004 — Separate databases per product, Athena warehouse for cross-product analytics
summary: Each BHB AI product owns its operational Postgres database; cross-product analytics happens in an S3 + Athena warehouse fed by the audit pipeline (ADR-0009), not in a shared OLTP database.
scope: Persistence layout for all BHB AI products.
tags: [adr, databases, postgres, athena, warehouse, isolation, analytics]
---

# ADR 0004 — Separate databases per product, Athena warehouse for cross-product analytics

## Status

*Accepted, 2026-05-28.*

Accepted.

## Context

*Multi-product platform; products may have very different schemas, scale, and migration cadences; cross-product analytics still required (which customers do which things, joint patterns).*

A shared Postgres cluster was considered (schema-per-product). It would simplify cross-product joins but couples deploy cadence, migrations, and blast radius. The team wants product-owned databases for clean isolation.

## Decision

*Each product runs its own RDS Postgres for operational data; cross-product analytics happens in the S3 + Athena warehouse fed by the audit pipeline.*

- **Per-product RDS** — `bhb-assistant` and `bhb-agent-assist` each own their RDS instance (own credentials, own backup policy, own migrations).
- **Shared base** — `ai-base` ships a base Alembic chain (`customers`, `instances` config tables, `ScopedRepository`) that each product runs in its own DB.
- **Cross-product analytics** — every meaningful step emits an `AuditEvent` (ADR-0009) that lands in S3 + Athena; warehouse joins do the cross-product work.

## Consequences

*Clean ownership and blast-radius separation; cross-product analytics adds one indirection through the warehouse; per-product DB cost (small at v1 volume).*

- **Independent deploy and scale** per product.
- **No shared-DB outage propagation**.
- **Cross-product analysis goes through Athena** rather than SQL joins — different ergonomics, equivalent capability.
- **Two RDS instances to operate** at v1 (one each for the two products); cost is modest.

## References

*Related specs, conventions, and prior decisions.*

- ai-base [05-persistence-and-deployment](../docs/specs/2026-05-27-ai-base-design/05-persistence-and-deployment.md)
- ai-base [04-observability](../docs/specs/2026-05-27-ai-base-design/04-observability.md)
- ADR-0009 (audit pipeline)