---
name: bhb-ai-platform schemas
summary: Canonical, versioned JSON Schemas for cross-product contracts (currently just AuditEvent v1). Every product validates its serialized records against these schemas in CI; schema bumps are coordinated platform-wide.
scope: bhb-ai-platform/schemas/ — the canonical contract registry.
tags: [schemas, json-schema, audit-event, contracts, platform]
---

# bhb-ai-platform schemas

Canonical, versioned JSON Schemas for cross-product contracts. Products consume these via vendored copy (current) or via a download step in CI (later); schema evolution is coordinated platform-wide.

## audit-event-v1.json

*Shape of the canonical AuditEvent that every BHB AI product emits via the AuditSink. Identity is the operator/scope pair from ai-base 03-identity.md.*

The schema is consumed by:

- **Producers** (each product) — Pydantic models in `ai_base.providers.audit.events` are kept in sync with the JSON Schema; CI tests serialize representative events and validate against the schema.
- **Consumers** (Athena, BI tools, the future ETL into a warehouse) — the schema is the durable contract the warehouse can rely on across storage backend swaps.

Version evolution: additive changes within `v1` keep the file name; breaking changes ship as `audit-event-v2.json` and bump every producer's `schema_version` field in lockstep.

## Future schemas

*Other cross-product contracts land here as they emerge.*

- `customer-master-v1.json` — when the BHB API customer shape is confirmed and the resolver settles.
- `feedback-event-v1.json` — when the agent-assist accept/edit/discard outcome pipeline ships.
- `pricing-table-v1.json` — when the per-model cost tracking is formalized.