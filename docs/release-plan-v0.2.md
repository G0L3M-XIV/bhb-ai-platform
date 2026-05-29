---
name: BHB AI release plan v0.1.0 → v0.2.0
summary: Cross-repo execution plan for moving the 7 BHB AI repos from v0.1.0 (design-only) to v0.2.0 (Docker-deployable end to end). Critical path + parallel tracks + coordination items + pre-work. Self-contained — a cold session reading this plus per-repo READMEs/ROADMAPs has the context to continue v0.2 work in any repo.
scope: All 7 BHB AI repos; the v0.2 release cycle. Per-repo milestone detail stays in each repo's ROADMAP.md.
tags: [release-plan, v0.2, critical-path, coordination, cross-repo, v0.1.0-pushed]
---

# BHB AI release plan — v0.1.0 → v0.2.0

This document is the cross-repo execution plan for the v0.2 cycle. Each repo's per-repo milestone list lives in its own `ROADMAP.md`; this plan adds the cross-cutting ordering, dependencies, and coordination items.

## Where we are (v0.1.0)

*All 7 repos tagged v0.1.0; pushed to bitbucket.org/buchhaltungsbutler/ as of 2026-05-29. Content is design + skeleton only — no runtime code, no Terraform, no connectors. The next release cycle (v0.2) makes the system deployable end-to-end.*

| Repo | Tag | Content at v0.1.0 |
|---|---|---|
| `agentmd` | v0.1.0 | Doc-framework (CLAUDE.md template, AM.* lint, install.sh, conventions). Stable. |
| `bhb-ai-platform` | v0.1.0 | 18 ADRs (0017 superseded via _INDEX footer), 5 standards, 2 schemas, tooling, historical archive. |
| `bhb-ai-base` | v0.1.0 | 8-file spec, ROADMAP, empty Python package skeleton. Pins agentmd standards. |
| `bhb-assistant` | v0.1.0 | 7-file spec, ROADMAP, empty Python package skeleton. Pins bhb-ai-base@v0.1.0. |
| `bhb-agent-assist` | v0.1.0 | 7-file spec, ROADMAP, SKRIPTS reference under historical/, M6b configs in config/. Pins bhb-ai-base@v0.1.0. |
| `bhb-ai-infra` | v0.1.0 | 8-file spec, ROADMAP, `modules/` + `environments/` placeholders. |
| `bhb-ai-kb-pipeline` | v0.1.0 | 8-file spec, ROADMAP, empty Python package skeleton. Pins bhb-ai-base@v0.1.0. |

## What v0.2 delivers (per repo, brief)

*Detailed milestone lists live in each repo's `ROADMAP.md`; this is the summary.*

- **bhb-ai-base v0.2** — Provider Protocols (`LlmProvider` with `LlmCapabilities`, `EmbeddingsProvider`, `KnowledgeBaseProvider`, `AuditEmitter`, `PiiFilter`, `BhbGateway`); cloud adapters (`BedrockClaudeLlm`, `BedrockEmbeddings`, `BedrockKnowledgeBase`, `FirehoseAuditEmitter`, `RestBhbGateway`); local adapters (`PgvectorKnowledgeBase`, `S3CompatibleAuditEmitter`, `StubBhbGateway`, `MockLlm`); PII filter v1 (regex); identity primitives; `Settings` + `build_providers` bootstrap; contract test packs; `local/compose.yml` (the local stack); observability scaffolding; LangGraph primitives; BHB gateway with DTO codegen; import-linter rules.
- **bhb-ai-infra v0.2** — Terraform backend + state isolation; `environments/{staging,prod}/` (VPC, ECS cluster, ALB, audit pipeline, AMP/AMG, KBs, IAM root, ECR repos, Secrets Manager); 6 reusable modules (`ecs-service`, `rds-postgres`, `app-s3-bucket`, `app-secret`, `app-iam-policy`, `connector-lambda`); Pipelines wiring (plan-on-PR + apply-on-merge for env-level).
- **bhb-assistant v0.2** — FastAPI app + SSE; AuthMiddleware populating `RequestContext`; front-door agent + intent classifier; RAG subgraph; Booking ActionSubgraph (first action); persistence + Alembic; `Dockerfile` (BuildKit) + `compose.local.yml` + `deploy/terraform/` consuming bhb-ai-infra modules; audit emit wiring.
- **bhb-agent-assist v0.2** — FastAPI + service-to-service JWT; LangGraph subgraph refactor of SKRIPTS (resolve → sanitize → retrieve → decide → compose); M6b reranker port (logic verbatim, constants re-tuned for Bedrock per R6.G.1); Bedrock wiring; audit emit wiring; `Dockerfile` + `compose.local.yml` + `deploy/terraform/`.
- **bhb-ai-kb-pipeline v0.2** — Canonical schema validator (`kb-document-v1.json`); Confluence connector (first source); shared S3 writer (upsert + manifest + quarantine + audit); BKB `StartIngestionJob` glue with debounce + cooldown; EventBridge schedulers (poll + nightly replay); `deploy/terraform/` consuming `modules/connector-lambda`; policy resolver for `pii_policy`.

## Critical path (numbered)

*The order that unblocks the most work. Steps 1-2 are immediate; 3-5 are the v0.2 dev phase.*

1. **CI / SSH wiring** — required before any consumer build can resolve the `bhb-ai-base` git+ssh pin. Per [bitbucket-pipelines-ci-secrets](https://bitbucket.org/buchhaltungsbutler/bhb-ai-platform/src/v0.1.0/standards/bitbucket-pipelines-ci-secrets.md): generate Pipelines SSH key in each consumer (`bhb-assistant`, `bhb-agent-assist`, `bhb-ai-kb-pipeline`); add each public key as a read-only Access key on `bhb-ai-base` (and later `bhb-ai-infra`). Verify the AM-lint Pipelines step runs green.
2. **Bedrock model access** in eu-central-1 — request Claude 3.5 Sonnet + Cohere Embed Multilingual v3. Takes minutes to days; do it immediately so it's ready by the time staging deploys begin.
3. **`bhb-ai-base` v0.2** — the gating release for the apps. Within v0.2, prioritize in this order so consumers can start writing code as early as possible:
   1. Provider Protocols + `LlmCapabilities` + `Settings` schema + `build_providers`. *(Once shipped, consumers can write code against the public surface; concrete adapters can lag.)*
   2. PII filter v1 (regex).
   3. Identity primitives + `ScopedRepository`.
   4. Observability scaffolding.
   5. Cloud adapters (Bedrock*, Firehose, RestBhbGateway).
   6. Local adapters (Pgvector, S3-compatible, Stub).
   7. `local/compose.yml`.
   8. LangGraph primitives.
   9. BHB gateway + DTO codegen.
   10. Contract test packs + import-linter rules.

   Tag `v0.2.0-alpha.N` for early consumer trials; tag `v0.2.0` when full Protocol + cloud + local + tests are complete.

4. **`bhb-ai-infra` v0.2** — Terraform; can run in parallel with `bhb-ai-base` v0.2. Within v0.2:
   1. Terraform backend (S3 + DynamoDB lock; one bucket; separate state keys per env).
   2. `modules/ecs-service` (load-bearing — consumers need this to define their service).
   3. `environments/staging/` (VPC, ECS cluster, ALB, IAM root, ECR repos).
   4. `modules/rds-postgres`, `modules/app-secret`, `modules/app-iam-policy`.
   5. Audit pipeline + AMP/AMG/CloudWatch.
   6. Bedrock KBs.
   7. `modules/app-s3-bucket`, `modules/connector-lambda`.
   8. `environments/prod/`.
   9. Pipelines wiring (plan-on-PR + apply-on-merge for env-level state).

   Tag `v0.2.0` when both envs + all v0.2 modules are stable.

5. **Consumer v0.2** (`bhb-assistant`, `bhb-agent-assist`, `bhb-ai-kb-pipeline`) — each bumps its `bhb-ai-base` pin to v0.2.0, authors `deploy/terraform/` calling `bhb-ai-infra` modules, ships its Dockerfile + compose + tests. Can start once bhb-ai-base ships its alpha (step 3.1-3.4) and bhb-ai-infra ships `modules/ecs-service` (step 4.2). Order within each consumer is per its own ROADMAP. `bhb-ai-kb-pipeline` additionally needs `modules/connector-lambda` (step 4.7).

## Parallel tracks (what can run alongside)

*The team can split work across these tracks without serialized waits.*

- **Infra (SRE)** — bhb-ai-infra v0.2 (step 4), independent of bhb-ai-base.
- **Library (backend dev)** — bhb-ai-base v0.2 (step 3), gates 5 but otherwise independent.
- **AWS account setup** — Bedrock model access (step 2), Terraform state bucket, hosted zone, ACM cert. Can happen any time after the AWS account exists.
- **Content team briefing** — once `bhb-ai-kb-pipeline` v0.2 begins the Confluence connector, brief the content team on `kb-document-v1.json` + the `Connector` Protocol shape. They contribute future connectors per [06-onboarding-a-new-source](https://bitbucket.org/buchhaltungsbutler/bhb-ai-kb-pipeline/src/v0.1.0/docs/specs/2026-05-29-kb-pipeline-design/06-onboarding-a-new-source.md).
- **M6b re-tune** (bhb-agent-assist R6.G.1) — calibration set construction can start in parallel with v0.2 dev; the boost-constant sweep needs the Bedrock embeddings, so runs once retrieval is wired.

## Pre-work checklist (before v0.2 dev starts)

*Operational items that gate the build.*

- [ ] Pipelines SSH keys configured per [bitbucket-pipelines-ci-secrets](https://bitbucket.org/buchhaltungsbutler/bhb-ai-platform/src/v0.1.0/standards/bitbucket-pipelines-ci-secrets.md).
- [ ] Bedrock model access requested in the AWS account (Claude 3.5 Sonnet, Cohere Embed Multilingual v3, eu-central-1).
- [ ] Terraform state S3 bucket + DynamoDB lock table created (one of each, region eu-central-1).
- [ ] OIDC trust between Bitbucket Pipelines and AWS deploy roles configured.
- [ ] Route 53 hosted zone for `bhb-ai.<your-domain>` exists; ACM cert in eu-central-1.
- [ ] SRE-fluent reviewer identified for `terraform plan`-on-PR.
- [ ] Cost-monitoring alarm threshold decided (recommend €500/mo staging per ADR-0016; this triggers consideration of LLM fallback B).

## Coordination items (during v0.2)

*Cross-repo touch-points that need a heads-up across multiple PRs.*

- **Three-place env-var lint** — when new env vars are added during v0.2, the coordinated PR touches three sources: ai-base `Settings`, the runtime-environment-contract standard, and the relevant Terraform output. Per [07-environment-contract-mechanics](https://bitbucket.org/buchhaltungsbutler/bhb-ai-infra/src/v0.1.0/docs/specs/2026-05-29-infra-design/07-environment-contract-mechanics.md). The CI lint to enforce this lands as part of platform CI in v0.2.
- **bhb-ai-base alpha tags** — to unblock consumers early, tag intermediate alphas (`v0.2.0-alpha.1`, `…-alpha.2`, …) as the Protocol surface stabilizes. Consumers pin alphas during their own development.
- **Module bumps** — bhb-ai-infra publishes SemVer tags; consumers pin a tag in their `deploy/terraform/main.tf`. Per [infra-module-consumption](https://bitbucket.org/buchhaltungsbutler/bhb-ai-platform/src/v0.1.0/standards/infra-module-consumption.md). Each consumer should pin the same tag across staging and prod envs.
- **M6b re-tune is production-gating** for bhb-agent-assist per R6.G.1. The calibration protocol is in [bhb-agent-assist ROADMAP](https://bitbucket.org/buchhaltungsbutler/bhb-agent-assist/src/v0.1.0/ROADMAP.md). It must complete before any production staging-promotion of bhb-agent-assist.

## Open items from v0.1.0

*Small gaps surfaced during the v0.1.0 audit; not blocking but worth closing.*

- **Baseline `/Users/almi/bhb-assistent/` redirect** — the pre-split working tree exists; a future session opened there has no clear pointer to "the project moved to /Users/almi/BHB/". Either rename to `bhb-ai-platform` per [`repo-partition-manifest`](https://bitbucket.org/buchhaltungsbutler/bhb-ai-platform/src/v0.1.0/standards/repo-partition-manifest.md), or drop a `NOTICE.md` at the baseline root with the redirect.
- **Auto-memory `user_role.md` body** — at `/Users/almi/.claude/projects/-Users-almi-bhb-assistent/memory/user_role.md`. Body lists 5 polyrepo members (the original split); should be updated to 7 to include `bhb-ai-infra` and `bhb-ai-kb-pipeline`. The footer's canonical pointer to `repo-partition-manifest.md` is already correct.
- **CHANGELOGs** — each repo has `CHANGELOG.md` stub. As v0.2 work lands, populate entries.
- **agentmd v0.2** — no specific changes planned. If agentmd evolves (new AM.* rules, etc.), bump and re-sync via the platform's `sync-standards.sh`.

## Risk & mitigations

*Top risks that could slip v0.2 and the planned mitigation for each.*

| Risk | Likelihood | Mitigation |
|---|---|---|
| bhb-ai-base v0.2 slips → all consumers slip | high | Ship Protocol + Settings + bootstrap as `-alpha.1` early; consumers code against the surface while concrete adapters lag |
| Bedrock model access takes days | medium | Request immediately (pre-work checklist), parallel to other work |
| Terraform apply errors in early v0.2 | medium | Staging-first; plan-on-PR with SRE reviewer; per-env state isolation already in place |
| M6b re-tune required before bhb-agent-assist production | high | Calibration protocol documented in agent-assist ROADMAP; build calibration set in parallel with v0.2 dev |
| Confluence connector PII handling drift | medium | `pii_policy` resolver is a pure function with truth-table tests; the policy default is `tag_based`; quarantine catches schema failures |
| Cost overrun on Bedrock during dev | low-medium | Cost monitoring threshold + alarm wired per ADR-0016; fallback to local Ollama documented but stubbed |
| Single AWS account today → staging incident affects production | low (with discipline) | Per-env naming + per-env Terraform state + per-env VPCs (already in v0.1.0 design); migration runbook documented at [06-single-to-two-account-migration](https://bitbucket.org/buchhaltungsbutler/bhb-ai-infra/src/v0.1.0/docs/specs/2026-05-29-infra-design/06-single-to-two-account-migration.md) |

## Where to find more

*Canonical doc pointers; nothing in this plan is decision-of-record — it's an orchestration view.*

- **Per-repo v0.2 milestones**: each repo's `ROADMAP.md`.
- **Architectural decisions**: [`bhb-ai-platform/adrs/`](https://bitbucket.org/buchhaltungsbutler/bhb-ai-platform/src/v0.1.0/adrs/) — especially ADR-0015 (3-env Docker), ADR-0016 (LLM portability), ADR-0018 (KB pipeline), ADR-0019 (infra modules).
- **Standards / conventions**: [`bhb-ai-platform/standards/`](https://bitbucket.org/buchhaltungsbutler/bhb-ai-platform/src/v0.1.0/standards/) — env-var contract, infra-module-consumption, CI secrets, cross-repo refs, repo-partition manifest.
- **Schemas**: [`bhb-ai-platform/schemas/`](https://bitbucket.org/buchhaltungsbutler/bhb-ai-platform/src/v0.1.0/schemas/) — AuditEvent v1, kb-document v1.
- **Operational runbooks**: [`bhb-ai-infra/docs/specs/.../06-single-to-two-account-migration`](https://bitbucket.org/buchhaltungsbutler/bhb-ai-infra/src/v0.1.0/docs/specs/2026-05-29-infra-design/06-single-to-two-account-migration.md), [`bhb-ai-kb-pipeline/docs/specs/.../07-trigger-mechanics-and-runbooks`](https://bitbucket.org/buchhaltungsbutler/bhb-ai-kb-pipeline/src/v0.1.0/docs/specs/2026-05-29-kb-pipeline-design/07-trigger-mechanics-and-runbooks.md).

## How to resume in any repo (cold-session protocol)

*If you open this plan first, you have the cross-cutting view. Then drill into the specific repo.*

1. Read this plan to know where the overall release is.
2. Open the relevant repo; its `CLAUDE.md` auto-loads (§6 has the rules).
3. Read its `ROADMAP.md` for that repo's v0.2 milestones.
4. Drill into `docs/specs/.../` for the design.
5. Cross-repo references in any of the above are v0.1.0-pinned Bitbucket URLs; click through.