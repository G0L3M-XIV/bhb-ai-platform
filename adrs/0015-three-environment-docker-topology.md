---
name: ADR 0015 — Three-environment Docker topology with provider-seam swap
summary: One immutable image per service deployed unchanged to local / staging / production; environment differences expressed only as injected configuration; cloud-vs-local difference is the concrete ai-base provider adapter chosen at startup; single AWS account today, structured as if two accounts for a low-cost future migration.
scope: How bhb-assistant and bhb-agent-assist are containerized, configured, and deployed across local / staging / production.
tags: [adr, docker, three-environment, deployment, provider-seam, terraform, eu-central-1, fargate, account-migration]
---

# ADR 0015 — Three-environment Docker topology with provider-seam swap

## Status

*Accepted, 2026-05-29.*

Accepted.

## Context

*Docker is required immediately so local development behaves like staging and production. Three configurations are needed; the architecture has to make them as similar as possible because every difference is a place a bug can hide in only one env. The current AWS footprint is a single account; two accounts are a future state we cannot afford today.*

The three configurations:

- **Local** — every cloud dependency runs in containers on the developer machine (or in CI for integration tests). Bedrock is the one external dependency without a local emulator; the LLM choice for local is addressed in [ADR-0016](0016-llm-provider-portability.md).
- **Staging** — fully cloud, separated from production for end-to-end testing. Same image as local. Behavior identical to production where the difference would be observable to a tester.
- **Production** — the same image, the same dependency shape, different scale and isolation.

The architectural request behind the three envs: maximize behavioral similarity so "works locally" predicts "works in staging" and "passes staging" predicts "passes production."

## Decision

*One image per service per git SHA, deployed unchanged across all three environments; environment-only configuration; cloud-vs-local difference is which ai-base provider adapter is selected at startup; single AWS account today with per-env naming, separate VPCs, and separate Terraform state so a future split into two accounts is a Terraform-provider swap, not a re-architecture.*

Five rules govern the topology:

1. **One Dockerfile per service, one image per git SHA.** Each BHB AI service has a single multi-stage Dockerfile. CI builds the image once and tags it `<repo>:<git-sha>`. Floating tags `:staging` and `:prod` track the last successful deploy. The image never includes environment-specific values.
2. **Same image, all three environments.** Local docker-compose, staging Fargate, and production Fargate all run identical image bytes. Configuration is injected at start via environment variables.
3. **Provider seam at the ai-base Protocols.** `LlmProvider`, `EmbeddingsProvider`, `KnowledgeBaseProvider`, `AuditEmitter`, `BhbGateway`, `PiiFilter` are the swap point. Local uses local adapters (`PgvectorKnowledgeBase`, `S3CompatibleAuditEmitter`, `StubBhbGateway`); staging/prod use cloud adapters (`BedrockKnowledgeBase`, `FirehoseAuditEmitter`, `RestBhbGateway`). Application code never branches on environment.
4. **Configuration via environment variables only.** A single `Settings` schema in ai-base defines every variable the apps consume. The same image becomes "local" or "prod" by what gets injected at start. The canonical variable list lives in [`standards/runtime-environment-contract.md`](../standards/runtime-environment-contract.md).
5. **Single account today; structured as if two.** Every AWS resource is prefixed by env (`bhb-ai-staging-<x>`, `bhb-ai-prod-<x>`); separate VPCs per env; separate Terraform state per env; separate IAM roles per env. When a second account is created later, migration is an AWS-provider `assume_role` swap plus a maintenance-window destroy+recreate of the env's stateful resources — not a re-architecture.

Supporting choices:

- **IaC**: Terraform, in a new repo `bhb-ai-infra` — see [ADR-0019](0019-infra-modules-consumed-by-apps.md).
- **Region**: `eu-central-1` only for v1, per EU residency and ADR-0014. Multi-region is a future ADR.
- **Cost containment in the shared account**: separate ALBs per env (the small $ is worth the blast-radius reduction); Fargate Spot for staging tasks; NAT *Instance* (not Gateway) for staging; smaller RDS instance class for staging; lifecycle of staging S3 audit data to Glacier at 30 days.
- **Bedrock model access** is account-level — usable for both envs today; the new account must request access independently when split.

## Consequences

*Apps depend on ai-base Protocols; ai-base v0.2 must ship cloud and local adapters; the migration to two accounts is a planned event with a clear runbook, not a rewrite.*

- **ai-base v0.2 becomes the gating release.** Provider Protocols, cloud adapters, and local adapters all have to ship before Docker delivers value. The roadmap promotes v0.2 to "next release on the critical path."
- **Apps grow a deploy surface**: `Dockerfile`, `compose.local.yml`, and `deploy/terraform/main.tf` calling bhb-ai-infra modules at a pinned tag (per ADR-0019). The work lands in v0.2 alongside the FastAPI scaffolding.
- **Configuration is one place** — the `Settings` schema in ai-base. New env vars require a coordinated PR to ai-base, the runtime-environment-contract standard, and the infra Terraform outputs.
- **The future account migration is a known, scoped event**: roughly half a day of SRE-fluent work with a runbook, instead of weeks of accidental re-architecture. The discipline cost of the single-account state (per-env names, separate VPCs, separate state) must keep being paid.
- **Bedrock TPM/RPM quotas are shared today.** Staging traffic competes with production for capacity in the single account; quota raises must consider both. After the account split, quotas separate.
- **No multi-region in scope for v1**, per ADR-0014. Multi-region DR is a future ADR.
- **The Dockerfile pattern uses BuildKit SSH** (`--mount=type=ssh`) to clone the ai-base pin without baking keys into the image.

## References

*Related specs, conventions, and prior decisions.*

- ADR-0001 — Polyrepo over monorepo
- ADR-0003 — Fargate not AgentCore as runtime
- ADR-0005 — Bedrock for models, Knowledge Base, Guardrails
- ADR-0014 — Single-vendor Bedrock for agent-assist
- ADR-0016 — LLM provider portability via capability-typed protocol
- ADR-0019 — Infra repo publishes Terraform modules; apps consume them at pinned tag
- [`standards/runtime-environment-contract.md`](../standards/runtime-environment-contract.md)
- ai-base [`07-local-stack-and-providers.md`](https://bitbucket.org/buchhaltungsbutler/bhb-ai-base/src/v0.1.0/docs/specs/2026-05-27-ai-base-design/07-local-stack-and-providers.md)