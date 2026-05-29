---
name: ADR 0019 — Infra repo publishes Terraform modules; apps consume them at pinned tag
summary: Supersedes ADR-0017 — flips the dependency direction. bhb-ai-infra publishes reusable Terraform modules (SemVer-tagged) and provisions only env-level resources. Each app owns deploy/terraform/ that consumes infra modules from its own repo. The infra-requirements.yaml manifest is removed; the app's Terraform IS the declaration. Same direction as bhb-ai-base library consumption.
scope: Where Terraform code lives, who runs apply for which resources, and how apps depend on infra modules. Replaces the manifest-reading model.
tags: [adr, infra, terraform, modules, semver, fan-out, supersedes-adr-0017]
supersedes: ../docs/historical/superseded-adrs/0017-infra-repo-separate-from-apps.md
---

# ADR 0019 — Infra repo publishes Terraform modules; apps consume them at pinned tag

## Status

*Accepted, 2026-05-29. Supersedes ADR-0017 (manifest-reading model).*

Accepted.

## Context

*ADR-0017 chose a manifest-reading model: apps declare needs in `deploy/infra-requirements.yaml`; `bhb-ai-infra/apps/<app>/` reads the manifest and provisions matching resources. On review the dependency direction is wrong — infra has to know about every app (fan-in). Adding a new app means modifying bhb-ai-infra; infra's Terraform needs the app manifests at apply time (either via git-clone or vendoring); the natural direction (apps depend on infra building blocks, not the reverse) is inverted.*

The fix is to make the infra repo a library, the same way `bhb-ai-base` is a library:

- `bhb-ai-base` ships Python code consumed by apps via `pip install bhb-ai-base @ git+ssh://...@v0.1.0`. Direction: app → library.
- `bhb-ai-infra` should ship Terraform code consumed by apps via `module "ecs_service" { source = "git::ssh://...//modules/ecs-service?ref=v0.2.0" }`. Direction: app → modules.

ADR-0017's instinct (apps don't write Terraform; infra owns all apply) sacrificed dependency cleanliness for app-team simplicity. The trade-off was wrong — basic Terraform fluency in app teams is a small cost; the fan-in dependency is a large cost.

## Decision

*bhb-ai-infra publishes Terraform modules and provisions env-level resources only; each app owns `deploy/terraform/` that consumes infra modules at a pinned SemVer tag; the infra-requirements.yaml manifest is removed (apps' Terraform IS the declaration); the env-var contract from ADR-0017 carries over unchanged.*

Components:

1. **bhb-ai-infra owns**:
   - **Env-level resources**, provisioned directly under `environments/{staging,prod}/`:
     - VPC, subnets, NAT, security groups, ALB, ACM, Route 53 (per ADR-0015).
     - ECS cluster (shared).
     - Audit pipeline (Firehose + S3 + Glue + Athena, shared per env, per ADR-0009).
     - Observability platform (AMP workspace, AMG workspace, CloudWatch root config).
     - Bedrock model access enablement (account-level).
     - Bedrock Knowledge Bases per (env, kb_id) (shared across apps; per ADR-0018).
     - IAM root (org-level roles, OIDC trust policies for Pipelines).
     - Secrets Manager service-level entries (shared infra secrets).
   - **Reusable Terraform modules**, in `modules/`, that apps consume:
     - `modules/ecs-service` — registers a task definition + ECS service + ALB listener rule.
     - `modules/rds-postgres` — per-app DB with declared extensions.
     - `modules/app-s3-bucket` — encrypted, versioned, lifecycle-aware per-app bucket.
     - `modules/app-secret` — Secrets Manager entry slot per app.
     - `modules/app-iam-policy` — IAM policy statement attached to the app's task role.
     - `modules/connector-lambda` — Lambda + EventBridge + IAM for `bhb-ai-kb-pipeline` connectors.
2. **Each app repo owns** `deploy/terraform/`:
   - `deploy/terraform/main.tf` — calls infra modules (`module "ecs_service" { source = "git::ssh://..bhb-ai-infra.git//modules/ecs-service?ref=v0.2.0" }`).
   - `deploy/terraform/<env>.tfvars` — per-env inputs.
   - `deploy/terraform/backend.tf` — per-app per-env state backend (separate from infra state).
   - The app's CI runs `terraform plan` on PR (posted as PR artifact for SRE review) and `terraform apply` on merge (staging) / tag (prod).
3. **Module versioning** — bhb-ai-infra publishes SemVer git tags. Apps pin a tag (e.g., `?ref=v0.2.0`). A module's input/output signature is the public API; signature changes are breaking and bump the SemVer major.
4. **Env-var contract carries over unchanged** — the [runtime-environment-contract](../standards/runtime-environment-contract.md) still defines the interface between infra (now via env-level outputs) and apps (via Settings). What changes is *who renders the task definition* — the app's own Terraform, not a deploy.sh script reading infra outputs.
5. **The infra-requirements.yaml manifest is removed**. The app's own Terraform is the declaration. The [`infra-requirements-manifest`](../standards/infra-requirements-manifest.md) standard is marked deprecated.

## Consequences

*App teams gain a small Terraform-fluency cost and the responsibility for app-level applies; the polyrepo gains a clean dependency direction; infra adds no per-app code.*

- **App teams write Terraform.** The cost is real but bounded: each app has ~50-150 lines of HCL calling infra modules, no raw resource definitions. SRE-fluent review via plan-on-PR on every change.
- **Apps own their deploy lifecycle.** Adding a new resource is an app PR — no coordinated PR across two repos to wait on. SRE still reviews the plan but doesn't write it.
- **No fan-in dependency.** Adding a new BHB AI product = the new app calls modules. Zero changes in bhb-ai-infra.
- **No `apps/` directory in bhb-ai-infra.** Removed. Manifest-reading machinery (terraform-yaml data sources, vendoring scripts) is also unneeded.
- **Module SemVer becomes the coordination point.** Apps pin a tag. A breaking module change bumps major; apps consume on their own schedule. Tag drift is visible (each app's pinned tag is greppable in its Terraform).
- **Per-app Terraform state** lives separately from per-env infra state. Two backends per env (one for env-level, N for app-level). State isolation survives the future account split.
- **CI changes**: each app gets a `terraform-plan` job on PR + `terraform-apply` on merge/tag. The bhb-ai-infra CI runs only for env-level resources.
- **The `infra-requirements-manifest.md` standard is deprecated**. Apps that previously would have declared in YAML now declare in HCL. Cleaner mental model: code declares; code applies.

## References

*Related specs, conventions, and prior decisions.*

- ADR-0001 — Polyrepo over monorepo
- ADR-0002 — Git-tag distribution (this is the same pattern for Terraform modules)
- ADR-0011 — Cross-repo spec references convention
- ADR-0015 — Three-environment Docker topology
- ADR-0017 — **Superseded.** Documents the prior manifest-reading model.
- [`standards/runtime-environment-contract.md`](../standards/runtime-environment-contract.md) — Carries over unchanged.
- [`standards/infra-module-consumption.md`](../standards/infra-module-consumption.md) — How apps consume the modules (new standard, replaces the deprecated manifest standard).