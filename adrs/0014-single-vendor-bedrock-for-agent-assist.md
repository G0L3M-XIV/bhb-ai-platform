---
name: ADR 0014 — Single-vendor Bedrock for agent-assist (drops Qdrant + Gemini)
summary: The agent-assist SKRIPTS reference used Qdrant Cloud (europe-west3) for vector storage and Gemini for embeddings and composition; this ADR adopts single-vendor Bedrock in eu-central-1 — Bedrock Knowledge Base for retrieval, Bedrock embedding model for index, Bedrock Claude for the composer. The M6b reranker logic is preserved verbatim; its tuned boost constants are re-calibrated against the new embedding score distribution.
scope: bhb-agent-assist's retrieval and composer stack.
tags: [adr, agent-assist, bedrock, qdrant, gemini, embeddings, m6b, eu-residency]
---

# ADR 0014 — Single-vendor Bedrock for agent-assist (drops Qdrant + Gemini)

## Status

*Accepted, 2026-05-28.*

Accepted.

## Context

*The SKRIPTS reference implementation used a three-vendor stack — Qdrant Cloud (`europe-west3`, GCP), Gemini (Google APIs) for embeddings and composition, and Bedrock (`eu-central-1`) for some calls. Customer ticket data — which contains PII even after redaction — flowing across three providers' EU regions raised a compliance review that the team preferred to avoid.*

Two paths were considered: thread the three-vendor compliance review (slow, ongoing), or collapse to a single vendor (one-time migration cost, durable compliance posture).

## Decision

*All inference, embeddings, and retrieval on Bedrock in eu-central-1; M6b reranker logic preserved verbatim, constants re-tuned for the new embedding score distribution.*

- **Retrieval** — Bedrock Knowledge Base replaces Qdrant. Index ingested from S3-sourced documents; metadata (KB v2.2 fields) carried via `.metadata.json` sidecars.
- **Embeddings** — a Bedrock embedding model replaces Gemini. **Cohere Embed Multilingual v3** is recommended for German recall quality; Titan Text Embeddings V2 is the alternative. Sub-decision deferred to the implementation phase.
- **Composer LLM** — Bedrock Claude replaces Gemini 2.5 Flash; the long German `SYSTEM_PROMPT_V1` is re-tuned for Claude.
- **M6b reranker** — *logic* preserved verbatim (modes, tier boosts, chunk-type boosts, temporal penalty, permanent_intern age decay). **Boost constants re-tuned** against the new embedding score distribution using the 50-ticket A/B harness from the reference.

## Consequences

*Single-vendor EU residency; one-time re-index + re-tune cost; standardizes with bhb-assistant's Bedrock stack.*

- **Residency review collapses to one vendor**; no cross-cloud egress.
- **Re-index cost** (one-time): re-embed the full corpus on the chosen Bedrock model.
- **Re-tune cost** (one-time): re-fit M6b boost constants against the new score scale.
- **Loses Gemini-specific prompt tuning**; gains alignment with bhb-assistant's profile-based model selection.
- **Both products now use Bedrock Knowledge Base via the `RetrievalProvider` port** — opens the door to a shared `BedrockKnowledgeBaseRetrieval` helper in ai-base if the two impls prove a common shape.

## References

*Related specs, conventions, and prior decisions.*

- bhb-agent-assist [03-retrieval-and-m6b](../docs/specs/2026-05-27-agent-assist-design/03-retrieval-and-m6b.md)
- bhb-agent-assist [00-overview](../docs/specs/2026-05-27-agent-assist-design/00-overview.md) (resolved decisions)
- ADR-0005 (Bedrock for inference)