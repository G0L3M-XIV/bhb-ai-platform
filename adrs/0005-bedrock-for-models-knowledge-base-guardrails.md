---
name: ADR 0005 — Bedrock for models, Knowledge Base, and Guardrails
summary: Both BHB AI products use AWS Bedrock in eu-central-1 as the single inference vendor — Claude for LLMs (via ChatModelFactory profiles), Bedrock Knowledge Base for RAG, Bedrock Guardrails for input/output guarding. Self-hosted endpoints remain a future swap via the profile abstraction.
scope: All inference, RAG, and content-guarding for BHB AI products.
tags: [adr, bedrock, claude, knowledge-base, guardrails, eu-residency, inference]
---

# ADR 0005 — Bedrock for models, Knowledge Base, and Guardrails

## Status

*Accepted, 2026-05-28.*

Accepted.

## Context

*Multiple LLM provider options exist (Bedrock, OpenAI, Gemini, self-hosted vLLM); EU data residency required (`eu-central-1`); both products need models, RAG, and guardrails.*

OpenAI was rejected on EU residency (US-only routing for many models). Gemini was rejected on cross-cloud egress (Google APIs). Self-hosted vLLM is the natural future swap but adds operational burden the team doesn't want at v1. Bedrock provides Claude in `eu-central-1` plus Knowledge Base and Guardrails as managed services.

## Decision

*Bedrock in eu-central-1 is the single inference vendor for v1. agent-assist's earlier Qdrant+Gemini stack also moves to Bedrock (ADR-0014). Provider portability is preserved via the ChatModelFactory profile abstraction in ai-base — switching a profile to a self-hosted endpoint is a config edit.*

Concretely:

- **Models** — Claude Sonnet 4.6 (or later) via `ChatModelFactory.get("<profile>")`. Profiles include `front_door`, `intent_classifier`, `rag_synth`, `booking_extractor`, `agent_assist_composer`.
- **Knowledge Base** — Bedrock Knowledge Base over S3-sourced documents, queried through the `RetrievalProvider` port.
- **Guardrails** — Bedrock Guardrails for PII and jailbreak detection, accessed via `GuardrailProvider`.

## Consequences

*Single vendor for the inference path; portability preserved via profile abstraction; cross-cloud egress eliminated.*

- **EU residency clean**: data stays in AWS `eu-central-1`.
- **Operationally simple**: managed services for inference, retrieval, guardrails.
- **Portability preserved**: profile-based selection means a self-hosted swap doesn't touch agent code.
- **Vendor concentration risk**: mitigated by the portability abstraction.

## References

*Related specs, conventions, and prior decisions.*

- ai-base [01-providers](../docs/specs/2026-05-27-ai-base-design/01-providers.md)
- ADR-0003 (Fargate not AgentCore), ADR-0014 (single-vendor Bedrock for agent-assist)