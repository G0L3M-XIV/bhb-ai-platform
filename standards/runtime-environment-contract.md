---
name: Runtime environment contract
summary: Canonical list of environment variables that BHB AI services consume at startup. Infra (bhb-ai-infra) produces env-level outputs (KB ids, audit Firehose name, ALB DNS, etc.); apps' own deploy/terraform/ consumes infra modules and renders the task definition with these values; ai-base Settings reads them at boot. The contract is the typed boundary between infra modules / env outputs and the app's runtime per ADR-0019.
scope: Every BHB AI product service deployed via Docker. Defines the env-var interface between Terraform (producer) and ai-base Settings (consumer).
tags: [standard, runtime, environment, configuration, env-vars, terraform, ai-base, settings, infra-contract]
---

# Runtime environment contract

This standard defines the canonical list of environment variables that BHB AI product services consume at startup. The variables flow through three layers:

- **Env-level outputs** — `bhb-ai-infra/environments/<env>/outputs.tf` exposes shared values (KB ids, audit Firehose name, ALB DNS, AMP endpoint, …). These are read by every app's Terraform in that env.
- **App-level Terraform** — each app's `deploy/terraform/main.tf` consumes infra modules + env-level remote state; renders the ECS task definition; injects env vars (some from env outputs, some from app config, some from Secrets Manager).
- **App boot** — the container starts; `ai-base.config.Settings` reads the env vars; the app runs.

Per [ADR-0019](../adrs/0019-infra-modules-consumed-by-apps.md), this contract is the typed boundary. New variables require a coordinated change in three places: the ai-base `Settings` schema, this document, and either an env-level Terraform output (in `bhb-ai-infra/environments/<env>/`) or an app-level Terraform value (in the app's `deploy/terraform/`). CI for the platform repo lints that the names align.

## Naming convention

*All variables share a single prefix and a category infix; no per-app secret prefixes.*

- All env vars use SCREAMING_SNAKE_CASE.
- Prefix `BHB_AI_` is reserved for variables defined by this contract. Variables outside this contract (third-party SDK defaults like `AWS_REGION`, standard OTel env vars) do not use the prefix.
- The category infix comes after the prefix (`BHB_AI_DB_`, `BHB_AI_KB_`, `BHB_AI_AUDIT_`, `BHB_AI_OBS_`, `BHB_AI_LLM_`, `BHB_AI_PII_`, `BHB_AI_APP_`).
- Per-environment differences are values, never names. The same variable name exists in every environment; only its value differs.

## Variable categories

*The categories partition the contract by purpose; each category has an owner in the infra-or-app split.*

| Category | Prefix | Source | Owner | Purpose |
|---|---|---|---|---|
| App | `BHB_AI_APP_*` | mixed | app | Env name, log level, service name, feature flags |
| Database | `BHB_AI_DB_*` | infra | infra | RDS connection details (DSN, credential ARN, schema name) |
| Knowledge Base | `BHB_AI_KB_*` | mixed | mixed | BKB ids (infra), KB selection (app), region (infra) |
| Audit | `BHB_AI_AUDIT_*` | infra | infra | Firehose delivery stream name, S3 bucket, region |
| Observability | `BHB_AI_OBS_*` | infra | infra | OTel collector endpoint, log group, service name |
| LLM | `BHB_AI_LLM_*` | app | app | Provider selection, profile registry, capability overrides |
| PII | `BHB_AI_PII_*` | app | app | Filter version, mode flags |
| BHB Gateway | `BHB_AI_BHB_*` | mixed | mixed | Gateway base URL (per env), gateway provider selection (app) |

## Variables (v1)

*The initial set of variables; this list grows as ai-base v0.2 implementation lands.*

| Name | Type | Source | Required | Notes |
|---|---|---|---|---|
| `BHB_AI_APP_ENV` | enum | infra | yes | `local` / `staging` / `prod`; selects adapter group at startup |
| `BHB_AI_APP_LOG_LEVEL` | enum | app | yes | `DEBUG` / `INFO` / `WARN` / `ERROR`; default `INFO` |
| `BHB_AI_APP_SERVICE_NAME` | string | app | yes | `bhb_assistant` or `agent_assist`; populates OTel `resource.service.name` |
| `BHB_AI_DB_DSN` | string (secret) | infra | yes | Postgres connection string; pulled from Secrets Manager at task start |
| `BHB_AI_KB_IDS` | csv | app | yes | KBs this service queries (e.g., `product-docs,bhb-domain-knowledge`) |
| `BHB_AI_KB_REGION` | string | infra | yes | Always `eu-central-1` for v1 |
| `BHB_AI_KB_PROVIDER` | enum | app | yes | `bedrock` (cloud) / `pgvector` (local); selects KnowledgeBase adapter |
| `BHB_AI_AUDIT_PROVIDER` | enum | app | yes | `firehose` (cloud) / `s3-compatible` (local — MinIO) / `stdout` (CI) |
| `BHB_AI_AUDIT_FIREHOSE_NAME` | string | infra | conditional | Required iff provider=firehose |
| `BHB_AI_AUDIT_S3_BUCKET` | string | infra | conditional | Required iff provider=s3-compatible (MinIO bucket name) |
| `BHB_AI_OBS_OTLP_ENDPOINT` | url | infra | yes | OTel collector OTLP endpoint (sidecar in cloud; collector container in local) |
| `BHB_AI_LLM_PROVIDER` | enum | app | yes | `bedrock` / `ollama` / `mock`; per ADR-0016 |
| `BHB_AI_LLM_BEDROCK_REGION` | string | app | conditional | Required iff provider=bedrock; always `eu-central-1` for v1 |
| `BHB_AI_LLM_OLLAMA_BASE_URL` | url | app | conditional | Required iff provider=ollama; deferred per ADR-0016 (stub fails fast) |
| `BHB_AI_PII_FILTER_VERSION` | string | app | yes | Version string of the bundled regex set; bumps in lockstep with the filter |
| `BHB_AI_BHB_API_BASE_URL` | url | mixed | yes | Where the BHB backend lives (per-env); injected from infra in cloud, from .env locally |
| `BHB_AI_BHB_GATEWAY_PROVIDER` | enum | app | yes | `rest` (cloud or against real BHB dev API) / `stub` (canned responses) |

## Lifecycle: adding a new variable

*Three-place PR; lint checks consistency.*

1. Author the variable in `bhb-ai-base`'s `Settings` schema with a docstring and a default where appropriate.
2. Add a row to the table above with the same name, type, source, and notes.
3. Add a Terraform output (or app-config injection) in `bhb-ai-infra` exposing the variable in the task definition.
4. The platform repo's CI runs a lint that the three sources agree (variable names + types). PRs that don't line up fail CI.

## Lifecycle: deprecating a variable

*Mark deprecated in this table; remove from infra last.*

- Mark a row `[deprecated since YYYY-MM-DD]` in this table.
- Apps stop reading the variable; ai-base `Settings` accepts but warns.
- Once no consumer reads it for one release cycle, the Terraform output is removed.
- Removal from this contract requires a major bump in the contract version (see next section).

## Contract versioning

*Additive within v1; breaking changes bump the major version of this standard.*

- v1 (this version): additive only.
- A future v2 is required if (a) a variable's semantics change, (b) the prefix scheme changes, or (c) a category disappears.
- The contract version is independent of repo SemVer; track it in the frontmatter when bumped.