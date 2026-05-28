---
name: ADR 0003 — Fargate, not AgentCore, as the runtime
summary: Deploy BHB AI products on ECS Fargate and consume Bedrock as APIs only (model inference, Knowledge Base, Guardrails). Do not use AWS Bedrock AgentCore as a runtime, because runtime-level coupling to AWS conflicts with the provider-portability requirement.
scope: All BHB AI services that deploy to AWS.
tags: [adr, fargate, bedrock, agentcore, runtime, portability]
---

# ADR 0003 — Fargate, not AgentCore, as the runtime

## Status

*Accepted, 2026-05-28.*

Accepted.

## Context

*Bedrock AgentCore is AWS's managed agent runtime; using it as the runtime would lock the platform to AWS at the runtime level. The team wants AWS-managed inference but provider-portable code.*

Two viable shapes were compared:

- **Bedrock AgentCore** — AWS-managed agent runtime; deep AWS integration; built-in tracing, memory, identity.
- **Direct execution on Fargate** — our code runs on Fargate; we call Bedrock as APIs; OTel + audit are first-party.

AgentCore couples agent code to AWS at the runtime contract (handler interface, memory, observability shape). Direct execution couples only at the model-API layer, which the `ChatModelFactory` profile abstraction already isolates.

## Decision

*Run every BHB AI product on ECS Fargate; consume Bedrock as managed APIs (model inference, Knowledge Base for RAG, Guardrails). Provider-portability via profile-based model selection is preserved.*

Bedrock usage limited to:

- `bedrock:InvokeModel*` for LLM inference (Claude via `ChatModelFactory` profiles).
- `bedrock-agent-runtime:Retrieve` for RAG (Knowledge Base).
- `bedrock:ApplyGuardrail` for input/output guarding.

Self-hosted vLLM / Ollama / etc. become viable swaps later by changing config, without rewriting agent code.

## Consequences

*Vendor-portable runtime, at the cost of operating our own ADOT/audit/HITL plumbing instead of using AgentCore's.*

- **Portability preserved**: leaving AWS is changing config, not rewriting agents.
- **More plumbing to own**: we run our own ADOT sidecar (ADR-0008), our own AuditSink (ADR-0009), our own HITL via LangGraph `interrupt`.
- **Predictable cost** vs AgentCore's pricing model.
- **AgentCore revisitable**: if portability priority ever drops and AgentCore's managed bits become compelling, re-evaluate.

## References

*Related specs, conventions, and prior decisions.*

- ai-base [05-persistence-and-deployment](../docs/specs/2026-05-27-ai-base-design/05-persistence-and-deployment.md)
- ADR-0005 (Bedrock APIs), ADR-0008 (observability)