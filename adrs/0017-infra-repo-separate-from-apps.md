---
name: ADR 0017 — Infra repo separate from app repos; env-var contract as interface
summary: AWS Terraform lives in a new repo bhb-ai-infra, separate from the product app repos. The interface is a typed runtime environment contract — infra outputs become app env vars at deploy time; apps declare new infra needs via deploy/infra-requirements.yaml that bhb-ai-infra implements. Superseded by ADR-0019 (modules-consumed-by-apps).
scope: Where the BHB AI Terraform lives, how it interfaces with app code, and how new infrastructure needs propagate from apps to infra.
tags: [adr, infra, terraform, polyrepo, env-var-contract, infra-requirements-manifest, separation-of-concerns, superseded]
superseded-by: 0019-infra-modules-consumed-by-apps.md
---

# ADR 0017 — Infra repo separate from app repos; env-var contract as interface

> [!WARNING]
> **This ADR is SUPERSEDED by [ADR-0019](0019-infra-modules-consumed-by-apps.md).**
> The model described below is preserved as decision history only. **Do not implement against this ADR.** Read ADR-0019 for the current architecture (modules-consumed-by-apps, with a clean app → infra dependency direction).

## Status

*Superseded by [ADR-0019](0019-infra-modules-consumed-by-apps.md), 2026-05-29.*

Superseded. The "apps declare needs in `infra-requirements.yaml`; infra reads and provisions" model has been replaced by the module-consumption model (apps own `deploy/terraform/` calling infra modules at a pinned tag). See ADR-0019 for the current decision and rationale; this file remains for decision-history per the ADR immutability rule.

## Context

*ADR-0015 requires Terraform for the staging and production environments. Two structural options exist: keep it inside bhb-ai-platform under infra/, or split into a new polyrepo member bhb-ai-infra. The deciding factors are cadence, review gates, and ownership boundary.*

Differences between infra and app changes:

- **Cadence**: app code merges daily; infra changes weekly or less. Co-located, infra noise pollutes app PRs (every PR shows a Terraform plan that didn't change).
- **Review gate**: infra changes deserve `terraform plan` output as a PR artifact and an SRE-fluent reviewer; app changes need a code reviewer.
- **Deploy pipeline**: infra applies via OIDC + Terraform Cloud or pipelines-runner with a long-lived state lock; apps deploy via ECR push + ECS rev-bump.
- **Ownership**: even if one person owns both today, the boundary is what makes future delegation possible.

The polyrepo precedent has already been paid (ADR-0001); one more member is a small cost.

## Decision

*A new repo `bhb-ai-infra` holds all Terraform; product app repos hold the Dockerfile, the docker-compose stack, and a small deploy/ directory; the interface is a typed env-var contract documented in `standards/runtime-environment-contract.md`; apps declare new infra needs via `deploy/infra-requirements.yaml`.*

The split:

- **`bhb-ai-infra`** holds:
  - Terraform modules (`modules/`) — network, ECS cluster, ECS service, RDS, Bedrock KB, audit pipeline, observability, IAM, secrets-manager-entry-slots, ALB ingress.
  - Per-env root configs (`environments/staging/`, `environments/prod/`) calling those modules with environment-specific tfvars.
  - Per-app glue (`apps/bhb-assistant/`, `apps/bhb-agent-assist/`) that reads each app's `infra-requirements.yaml` and provisions the declared resources.
  - Spec set (`docs/specs/...`) covering network, ECS topology, Bedrock-and-KB, audit pipeline, observability, single-to-two-account migration, env-var-contract mechanics.
  - Pipelines wiring that runs `terraform plan` on PR, `terraform apply` on merge to main (staging) and on tag (prod).
- **App repos** hold:
  - `Dockerfile` (multi-stage, BuildKit SSH for the ai-base pin).
  - `docker-compose.yml` + `compose.local.yml` (the local-stack composition — Postgres+pgvector, MinIO, OTel Collector + Jaeger + Prometheus + Grafana, optional stub services).
  - `deploy/task-definition.tpl.json` — ECS task definition template; CI substitutes `${IMAGE_TAG}` and `${ENV_VARS}` at deploy time.
  - `deploy/infra-requirements.yaml` — the app's declared infra needs (new S3 buckets, additional IAM policy statements, additional Secrets Manager entries). Schema defined in [`standards/infra-requirements-manifest.md`](../standards/infra-requirements-manifest.md).
  - `deploy/deploy.sh` — reads infra outputs via `terraform output` (or `aws` CLI by name), renders the task-def template, updates the ECS service.
- **Interface between them**: the typed env-var contract in [`standards/runtime-environment-contract.md`](../standards/runtime-environment-contract.md). Infra produces outputs; apps consume them as env vars. Both sides reference the standard; changes to it are PRs reviewed by both.

## Consequences

*Polyrepo grows from 5 to 6 members (and to 7 with the kb-pipeline repo per ADR-0018); cross-repo references use the existing convention; new vars require coordinated PRs in three places.*

- **Polyrepo grows.** Sixth member is `bhb-ai-infra`. The platform's `sync-standards.sh` vendors agentmd into it; the rewrite-spec-links convention extends to it.
- **Three-place PR for new env vars**: ai-base `Settings` schema + `standards/runtime-environment-contract.md` + Terraform output in `bhb-ai-infra`. Tooling can lint that they're in sync — a CI check that compares the standard against the Settings field names and Terraform outputs is a v0.3 candidate.
- **Apps don't import Terraform modules.** Infra doesn't know about the app's Python code. The contract is the only coupling.
- **App-declared infra needs live with the app.** When an app gains a new S3 bucket dependency, the manifest entry travels with the app's PR; infra applies the matching Terraform in a follow-up. This makes the "infra surface" of each app self-documenting.
- **Different deploy pipelines coexist.** Infra applies on its own cadence; app deploys are independent of infra applies most of the time. When an app deploy depends on a new infra resource, the infra PR lands first.

## References

*Related specs, conventions, and prior decisions.*

- ADR-0001 — Polyrepo over monorepo
- ADR-0011 — Cross-repo spec references convention
- ADR-0015 — Three-environment Docker topology
- ADR-0018 — KB pipeline normalized S3 substrate (adds the seventh polyrepo member)
- [`standards/runtime-environment-contract.md`](../standards/runtime-environment-contract.md)
- [`standards/infra-requirements-manifest.md`](../standards/infra-requirements-manifest.md)
- [`standards/repo-partition-manifest.md`](../standards/repo-partition-manifest.md) — gets updated to list the new member