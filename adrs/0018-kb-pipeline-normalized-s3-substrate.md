---
name: ADR 0018 — KB pipeline normalized S3 substrate with custom connectors
summary: A versioned canonical document schema (kb-document-v1.json) is emitted by per-source connectors to an S3 layout per (env, kb_id); Bedrock Knowledge Base indexes the S3 layout; one KB per content type, not per source; PII policy is per-document enum (filter_at_connector / tag_based / trusted_internal); the pipeline code lives in a new repo bhb-ai-kb-pipeline.
scope: How KB content from multiple, evolving sources is normalized, delivered to Bedrock Knowledge Base, and kept indexed under content-team-controlled update cadences.
tags: [adr, knowledge-base, kb, bedrock, confluence, s3, schema, connectors, pii, multi-source, reindex]
---

# ADR 0018 — KB pipeline normalized S3 substrate with custom connectors

## Status

*Accepted, 2026-05-29.*

Accepted.

## Context

*KB content is curated by a separate content team on an independent cadence. Today it lives in Confluence; tomorrow it may live somewhere else. Multiple KBs from multiple sources with different data structures are anticipated. The pipeline must ingest and re-index after every update, without coupling to Confluence-specifics, without making the content team learn AI internals, and without letting source content swap force a rewrite.*

Bedrock provides built-in connectors (Confluence, SharePoint, Salesforce, Web Crawler) that could index source systems directly. They tempt skipping the pipeline entirely. The trade-off: those connectors give no pre-processing hook (no PII filtering, no metadata enrichment, no structural normalization), they lock into Bedrock-specific configuration, and a future source-system swap means redoing Bedrock config rather than swapping a connector.

## Decision

*Interpose a normalization substrate. Per-source connectors transform source content into a canonical document shape on S3; Bedrock Knowledge Base indexes the S3 layout. One KB per content type, not per source. PII policy is a per-document enum with three modes. The pipeline code lives in a new repo bhb-ai-kb-pipeline; the AWS resources (S3 buckets, Lambdas, EventBridge schedules, IAM, BKB itself) live in bhb-ai-infra.*

Eight choices:

1. **Canonical document schema** — versioned JSON Schema `kb-document-v1.json` in [`platform/schemas/`](../schemas/kb-document-v1.json). Required fields: `schema_version`, `doc_id`, `kb_id`, `source` (kind/system_id/native_id/revision/url), `title`, `body`, `pii_policy`, `last_modified_at`. Optional: `sections` (heading + body), `metadata` (open-ended), `retention`. Every connector emits this shape; every downstream consumer reads it.
2. **S3 layout** — one bucket per `(env, kb_id)`: `s3://bhb-ai-<env>-kb-<kb_id>/`. Within: `docs/<source-kind>/<native-id>.json` (one object per logical document); `_index/manifest.json` (current `{doc_id: revision}`); `_quarantine/` (validation failures, kept for content-team inspection). Object versioning enabled.
3. **Custom connectors over native Bedrock connectors.** The native Confluence connector is rejected because it gives no pre-processing hook (PII filtering, metadata enrichment, structural normalization) and locks Bedrock config to the source system. Custom connectors emit the canonical schema; switching source systems is one connector swap, S3 layout unchanged.
4. **One KB per content type, not per source.** `product-docs` KB consumes from Confluence + future-Notion + git-markdown via different connectors but the same canonical schema. `ticket-history` KB consumes from Zendesk. Sources sharing a content type write to the same bucket under different `source-kind` prefixes.
5. **Three re-index granularities**, each with infra support:
   - **Per-doc upsert** (default): connector detects change, updates one S3 object, BKB ingestion job picks it up on the next sync (or via `StartIngestionJob` API).
   - **Per-source replay**: connector runs a full crawl; only changed embeddings re-compute.
   - **Per-KB rebuild**: new KB created with new chunking / new embedding model; shadow indexed; atomically swapped. Required event for M6b re-tune (bhb-agent-assist `R6.G.1`) and any embedding-model change.
6. **Trigger model**: scheduled poll (EventBridge → connector Lambda every 5-15 min) as default; manual force-sync API endpoint for content-team-initiated refreshes; nightly full replay as self-healing baseline. No webhooks in v1 (their reliability against Confluence is poor).
7. **PII policy is a per-document enum**: `filter_at_connector` (content may never touch the AI — PII removed before S3 write), `tag_based` (raw stored; `metadata.contains_pii` flag set; consumer filters at retrieve time), `trusted_internal` (raw stored; PII filter runs in audit mode to spot misclassification). Policy is resolved per-document via source-level default + label/tag override + front-matter override; the resolver is a small testable function in the connector.
8. **Code lives in `bhb-ai-kb-pipeline`** (new polyrepo member). Connectors (per source), canonical schema validation, ingestion (BKB `StartIngestionJob`, manifest management), and the schedulers (EventBridge / Lambda entrypoints) live there. The AWS resources that *run* this code — S3 buckets, Lambdas, IAM, EventBridge schedules, BKB itself — live in `bhb-ai-infra`.

## Consequences

*Polyrepo grows from 6 to 7 members; PII handling has three operational modes; M6b re-tune becomes a per-KB rebuild event with shadow indexing; the content team has a typed contract to PR against.*

- **Polyrepo grows to 7.** Seventh member is `bhb-ai-kb-pipeline`. Same vendoring + spec convention as the other repos.
- **Canonical schema is a versioned contract.** Additive changes in v1; breaking changes bump to v2 with a coordinated migration. Connectors and consumers reference `kb-document-v1.json`.
- **Three PII modes change the operational story.** Each mode needs a runbook: classification rule changes, mode upgrades (e.g., raising `tag_based` to `filter_at_connector` if a leak is detected), and quarantine handling. Mode downgrades are not supported (would require re-fetching from source after raw was discarded).
- **M6b re-tune is shadow-indexed.** Per-KB rebuild path supports running a new KB beside the live one, validating against the M6b calibration set, and atomically swapping when boost constants converge. The bhb-agent-assist rule `R6.G.1` formalizes this as a production-gating event.
- **Content team has a typed contract.** Connectors are the surface they (or a Python-fluent person on their side) PR against. The canonical schema and the policy-resolver function are the safe boundaries.
- **Bedrock-native connectors are off-limits.** A short-circuit "use the native Confluence connector to demo something next week" is permitted as a bootstrap, but content does not flow that way in any pinned release. The substrate must be the contract.
- **Cost back-of-envelope**: per-doc upsert is cents; per-source replay is dollars; per-KB rebuild is single-digit dollars for a 5k-page corpus (Cohere Embed Multilingual v3 ~$0.10/M tokens). Throughput is the constraint, not money.

## References

*Related specs, conventions, and prior decisions.*

- ADR-0005 — Bedrock for models, Knowledge Base, Guardrails
- ADR-0007 — PII filter strategy: redact and keep
- ADR-0014 — Single-vendor Bedrock for agent-assist (the M6b re-tune driver)
- ADR-0015 — Three-environment Docker topology
- ADR-0019 — Infra repo publishes Terraform modules; apps consume them at pinned tag
- [`schemas/kb-document-v1.json`](../schemas/kb-document-v1.json)
- bhb-agent-assist [`03-retrieval-and-m6b.md`](https://bitbucket.org/buchhaltungsbutler/bhb-agent-assist/src/v0.1.0/docs/specs/2026-05-27-agent-assist-design/03-retrieval-and-m6b.md) — M6b re-tune motivation