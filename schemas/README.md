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

## kb-document-v1.json

*The canonical document shape every connector in bhb-ai-kb-pipeline emits to S3; Bedrock Knowledge Base indexes the S3 layout from there. PII handling mode is per-document via the pii_policy enum.*

The schema is consumed by:

- **Producers** (connectors in `bhb-ai-kb-pipeline`) — per-source connectors validate their normalized output against this schema before writing the S3 object; failures land in `_quarantine/` for content-team inspection.
- **Consumers** (Bedrock Knowledge Base ingestion + downstream retrieval) — BKB reads `docs/<source-kind>/<native-id>.json` objects and chunks/embeds the `body` + `sections`; retrieval results carry `metadata` + `source.url` for citation.

Version evolution: additive changes within v1 keep the file name (e.g., new optional metadata fields); breaking changes (a renamed required field, a removed enum value, a semantic change to `pii_policy` modes) ship as `kb-document-v2.json` with a coordinated connector + consumer migration.

Defined in [ADR-0018](../adrs/0018-kb-pipeline-normalized-s3-substrate.md).

## Future schemas

*Other cross-product contracts land here as they emerge.*

- `customer-master-v1.json` — when the BHB API customer shape is confirmed and the resolver settles.
- `feedback-event-v1.json` — when the agent-assist accept/edit/discard outcome pipeline ships.
- `pricing-table-v1.json` — when the per-model cost tracking is formalized.