---
name: Repo Partition Manifest — Splitting the Working Tree into Four Repos
summary: Exact file-by-file mapping from the current bhb-assistent working tree into the four target repos (bhb-ai-platform, bhb-ai-base, bhb-assistant, bhb-agent-assist) — including re-homing moves, new bootstrap files per repo, deletions, and the recommended source-repo fate.
tags: [repo-split, manifest, partition, polyrepo, bootstrap, ai-base, bhb-assistant, agent-assist, ai-platform]
scope: The one-time split of the current single-tree repo into four polyrepo repositories.
related:
  - cross-repo-spec-references.md
  - ../superpowers/specs/2026-05-27-ai-base-design/00-overview.md
---

# Repo Partition Manifest — Splitting the Working Tree into Four Repos

## Source-repo fate (assumption to confirm)

*The recommended path is to rename the current repo's git remote to `bhb-ai-platform` rather than archive it; this preserves the brainstorming history and the agent memory, since the local working directory path can stay the same.*

The current repo at `/Users/almi/bhb-assistent` carries the spec history, `CLAUDE.md`, the agentmd framework, the conventions, and the historical 2026-05-05 spec — most of which lives in the platform meta-repo anyway. The cleanest split is:

1. **Rename the git remote** of this repo to `bhb-ai-platform` (e.g., `bitbucket.org/<workspace>/bhb-ai-platform`).
2. **Keep the local working directory path unchanged** (`/Users/almi/bhb-assistent`). This avoids breaking the agent memory at `~/.claude/projects/-Users-almi-bhb-assistent/`, which is keyed by the local directory path.
3. **Create three fresh repos** (`bhb-ai-base`, `bhb-assistant`, `bhb-agent-assist`) and migrate files into them per the manifest below.
4. **Remove migrated files** from `bhb-ai-platform` once they have a home elsewhere.

This document assumes that path. Two alternatives — archive this repo + four fresh repos, or treat this repo as one of the products — change *where files come from*, not the partition itself.

## Identity of each target repo

*One line each on what each repo is and whether it deploys. Rows 5 and 6 were added after the initial four-way split per ADR-0017 and ADR-0018 respectively; the manifest below covers only the original four-way partition of the working-tree.*

| Repo | Role | Deployed? | Added |
|---|---|---|---|
| `bhb-ai-platform` | Meta-repo: standards, ADRs, schemas, CI scripts, tooling, dashboards, link-rewrite tool, historical spec archive. | No (governance + tooling). | initial split |
| `bhb-ai-base` | Python library: provider ports, BHB gateway, identity, observability, framework primitives. Distributed via SemVer git tags. | No (library). | initial split |
| `bhb-assistant` | Customer-facing chat + guided booking. FastAPI service. | Yes — own Fargate service, own RDS. | initial split |
| `bhb-agent-assist` | Support-side ticket drafting. FastAPI service. | Yes — own Fargate service, own RDS. | initial split |
| `bhb-ai-infra` | Terraform IaC for the three-environment topology (ADR-0015). Env-level resources + reusable modules consumed by apps from their own deploy/terraform/ at a pinned tag per ADR-0019 (which supersedes the original manifest-reading approach from ADR-0017). | No (IaC). | ADR-0017 → ADR-0019 |
| `bhb-ai-kb-pipeline` | KB ingestion pipeline. Per-source connectors normalize content into kb-document-v1.json on S3; Bedrock KB indexes from there. | No (Lambda runtime, code). | ADR-0018 |

## Partition by current source path

*Every file currently in the working tree is accounted for: which repo it lands in, at what destination path, with re-naming where applicable. Files marked* "remove" *are migrated artifacts to delete from `bhb-ai-platform` once the migration is verified.*

### Stays in `bhb-ai-platform` (current repo, after the moves out)

| Current path | Destination path (within bhb-ai-platform) | Notes |
|---|---|---|
| `CLAUDE.md` | `CLAUDE.md` | Source of truth for the project rules; each consumer repo gets a thin CLAUDE.md that *references* this one. |
| `.agentmd/CLAUDE-snippet.md` | `.agentmd/CLAUDE-snippet.md` | Unchanged. |
| `.agentmd/README.md` | `.agentmd/README.md` | Unchanged. |
| `.agentmd/conventions.md` | `.agentmd/conventions.md` | Unchanged; treated as a standard. |
| `.agentmd/install.sh` | `.agentmd/install.sh` | Unchanged. |
| `.agentmd/settings-snippet.json` | `.agentmd/settings-snippet.json` | Unchanged. |
| `.agentmd/tools/lint.py` | `.agentmd/tools/lint.py` | Unchanged. |
| `.agentmd/tools/stop-hook.sh` | `.agentmd/tools/stop-hook.sh` | Unchanged. |
| `.agentmd/tools/__pycache__/lint.cpython-314.pyc` | — | **Delete** before split (bytecode; gitignored anyway). |
| `.gitignore` | `.gitignore` | Keep; broaden for platform-repo needs (Terraform state, etc.). |
| `docs/conventions/cross-repo-spec-references.md` | `standards/cross-repo-spec-references.md` | **Move** within platform repo to `standards/` (the canonical home). |
| `docs/conventions/repo-partition-manifest.md` | `standards/repo-partition-manifest.md` | **Move** within platform repo to `standards/` (this file). |
| `docs/superpowers/specs/2026-05-05-bhb-assistent-design/*` (8 files) | `docs/historical/2026-05-05-bhb-assistent-design/*` | **Move** into a `historical/` subtree to preserve the brainstorming archive; it informs ADRs. |

### Moves to `bhb-ai-base`

| Current path | Destination path (within bhb-ai-base) | Notes |
|---|---|---|
| `docs/superpowers/specs/2026-05-27-ai-base-design/00-overview.md` | `docs/specs/2026-05-27-ai-base-design/00-overview.md` | The spec stays grouped under its dated directory. |
| `docs/superpowers/specs/2026-05-27-ai-base-design/01-providers.md` | `docs/specs/2026-05-27-ai-base-design/01-providers.md` | |
| `docs/superpowers/specs/2026-05-27-ai-base-design/02-graph-and-hitl.md` | `docs/specs/2026-05-27-ai-base-design/02-graph-and-hitl.md` | |
| `docs/superpowers/specs/2026-05-27-ai-base-design/03-identity.md` | `docs/specs/2026-05-27-ai-base-design/03-identity.md` | |
| `docs/superpowers/specs/2026-05-27-ai-base-design/04-observability.md` | `docs/specs/2026-05-27-ai-base-design/04-observability.md` | |
| `docs/superpowers/specs/2026-05-27-ai-base-design/05-persistence-and-deployment.md` | `docs/specs/2026-05-27-ai-base-design/05-persistence-and-deployment.md` | |
| `docs/superpowers/specs/2026-05-27-ai-base-design/06-testing.md` | `docs/specs/2026-05-27-ai-base-design/06-testing.md` | |
| `docs/superpowers/specs/2026-05-27-ai-base-design/_INDEX.md` | `docs/specs/2026-05-27-ai-base-design/_INDEX.md` | |
| `contracts/bhb/openapi.json` | `contracts/bhb/openapi.json` | Re-home. The gateway lives in ai-base; the OpenAPI spec lives next to it for codegen. |
| `contracts/bhb/README.md` | `contracts/bhb/README.md` | Re-home with the spec. |
| `contracts/bhb/CHANGELOG.md` | `contracts/bhb/CHANGELOG.md` | Re-home with the spec. |

After this move, **remove** `docs/superpowers/specs/2026-05-27-ai-base-design/` and `contracts/bhb/` from `bhb-ai-platform`.

### Moves to `bhb-assistant`

| Current path | Destination path (within bhb-assistant) | Notes |
|---|---|---|
| `docs/superpowers/specs/2026-05-27-bhb-assistant-design/_INDEX.md` | `docs/specs/2026-05-27-bhb-assistant-design/_INDEX.md` | |
| `docs/superpowers/specs/2026-05-27-bhb-assistant-design/00-overview.md` | `docs/specs/2026-05-27-bhb-assistant-design/00-overview.md` | |
| `docs/superpowers/specs/2026-05-27-bhb-assistant-design/01-identity-auth.md` | `docs/specs/2026-05-27-bhb-assistant-design/01-identity-auth.md` | |
| `docs/superpowers/specs/2026-05-27-bhb-assistant-design/02-agents-and-rag.md` | `docs/specs/2026-05-27-bhb-assistant-design/02-agents-and-rag.md` | |
| `docs/superpowers/specs/2026-05-27-bhb-assistant-design/03-booking-subgraph.md` | `docs/specs/2026-05-27-bhb-assistant-design/03-booking-subgraph.md` | |
| `docs/superpowers/specs/2026-05-27-bhb-assistant-design/04-api-ui-persistence.md` | `docs/specs/2026-05-27-bhb-assistant-design/04-api-ui-persistence.md` | |
| `docs/superpowers/specs/2026-05-27-bhb-assistant-design/05-deployment.md` | `docs/specs/2026-05-27-bhb-assistant-design/05-deployment.md` | |

After this move, **remove** `docs/superpowers/specs/2026-05-27-bhb-assistant-design/` from `bhb-ai-platform`.

### Moves to `bhb-agent-assist`

| Current path | Destination path (within bhb-agent-assist) | Notes |
|---|---|---|
| `docs/superpowers/specs/2026-05-27-agent-assist-design/_INDEX.md` | `docs/specs/2026-05-27-agent-assist-design/_INDEX.md` | |
| `docs/superpowers/specs/2026-05-27-agent-assist-design/00-overview.md` | `docs/specs/2026-05-27-agent-assist-design/00-overview.md` | |
| `docs/superpowers/specs/2026-05-27-agent-assist-design/01-service-auth.md` | `docs/specs/2026-05-27-agent-assist-design/01-service-auth.md` | |
| `docs/superpowers/specs/2026-05-27-agent-assist-design/02-pipeline-subgraph.md` | `docs/specs/2026-05-27-agent-assist-design/02-pipeline-subgraph.md` | |
| `docs/superpowers/specs/2026-05-27-agent-assist-design/03-retrieval-and-m6b.md` | `docs/specs/2026-05-27-agent-assist-design/03-retrieval-and-m6b.md` | |
| `docs/superpowers/specs/2026-05-27-agent-assist-design/04-decision-composer.md` | `docs/specs/2026-05-27-agent-assist-design/04-decision-composer.md` | |
| `docs/superpowers/specs/2026-05-27-agent-assist-design/05-api-deployment.md` | `docs/specs/2026-05-27-agent-assist-design/05-api-deployment.md` | |
| `SKRIPTS/changes-updates/CHANGELOG.md` | `historical/skripts-2026-05-20/CHANGELOG.md` | Preserve as reference for the refactor. |
| `SKRIPTS/changes-updates/agent_assist/config/rerank_v2.yaml` | `config/agent_assist/rerank_v2.yaml` | **Active config** — the M6b reranker tuning carries forward verbatim. |
| `SKRIPTS/changes-updates/agent_assist/config/decision_v1.yaml` | `config/agent_assist/decision_v1.yaml` | **Active config** — the decision-layer tuning. |
| `SKRIPTS/changes-updates/agent_assist/config/composer_v1.yaml` | `config/agent_assist/composer_v1.yaml` | **Active config** — the composer tuning. |
| `SKRIPTS/changes-updates/agent_assist/handlers.py` | `historical/skripts-2026-05-20/handlers.py` | Reference during refactor; delete once the LangGraph subgraph is verified equivalent. |
| `SKRIPTS/changes-updates/agent_assist/services/answer_composer.py` | `historical/skripts-2026-05-20/services/answer_composer.py` | Reference. |
| `SKRIPTS/changes-updates/agent_assist/services/decision_layer.py` | `historical/skripts-2026-05-20/services/decision_layer.py` | Reference. |
| `SKRIPTS/changes-updates/agent_assist/services/rag_retriever.py` | `historical/skripts-2026-05-20/services/rag_retriever.py` | Reference. |
| `SKRIPTS/changes-updates/agent_assist/services/rerank_m6b.py` | `historical/skripts-2026-05-20/services/rerank_m6b.py` | Reference; the *logic* is preserved in the refactor (with re-tuned constants per the spec). |
| `SKRIPTS/changes-updates/agent_assist/services/sanitizer.py` | `historical/skripts-2026-05-20/services/sanitizer.py` | Reference; PII regex patterns move into ai-base's `PiiFilter`. |
| `SKRIPTS/old reference/` (15 files) | `historical/skripts-old-reference/` | Bulk move; preserved for evolutionary context. Contains the Flask `server.py`, Lambda variant, the `MockCustomerDB`, and the original `DEPLOYMENT_OPTIONS.md`. |

After this move, **remove** `docs/superpowers/specs/2026-05-27-agent-assist-design/` and `SKRIPTS/` from `bhb-ai-platform`.

## New files to create at bootstrap

*Files that don't exist in the current tree and must be created at split time. These are skeletons / minimum-viable contents; they grow during the bootstrap phase.*

### In `bhb-ai-platform`

| Path | Purpose |
|---|---|
| `README.md` | What this repo is; pointer to standards/. |
| `bitbucket-pipelines.yml` | Runs the platform repo's own lints (the link-rewrite tool's tests, schema validation). |
| `standards/logging-conventions.md` | Detail doc referenced by `CLAUDE.md` §3 (`R3.L`). |
| `standards/testing-conventions.md` | Detail doc referenced by `CLAUDE.md` §4. |
| `standards/pii-redaction-policy.md` | Canonical PII policy referenced by audit/observability. |
| `standards/audit-event-schema.md` | Companion prose for the JSON Schema. |
| `adrs/0001-polyrepo-over-monorepo.md` | One markdown per decision: context / decision / consequences. |
| `adrs/0002-git-tag-distribution-for-v1.md` | … |
| `adrs/0003-fargate-not-agentcore-as-runtime.md` | … |
| `adrs/0004-separate-databases-per-product-warehouse-via-athena.md` | … |
| `adrs/0005-bedrock-for-models-knowledge-base-guardrails.md` | … |
| `adrs/0006-identity-operator-and-scope-no-credentials.md` | … |
| `adrs/0007-pii-filter-strategy-redact-and-keep.md` | … |
| `adrs/0008-observability-otel-adot-x-ray-amp-cw-amg.md` | … |
| `adrs/0009-firehose-s3-parquet-athena-for-audit.md` | … |
| `adrs/0010-metric-cardinality-discipline.md` | … |
| `adrs/0011-cross-repo-spec-references-convention.md` | Points at `standards/cross-repo-spec-references.md`. |
| `adrs/0012-bitbucket-first-gitlab-later.md` | Captures the VCS decision and its mitigations. |
| `schemas/audit-event-v1.json` | Canonical JSON Schema for `AuditEvent`. |
| `tooling/rewrite-spec-links.py` | The relative→version-pinned-URL link rewriter. |
| `tooling/lints/check_metric_discipline.py` | Forbids direct `meter.create_*()` calls. |
| `tooling/lints/check_tool_decorators.py` | Stub. |
| `tooling/lints/check_no_repo_escaping_links.py` | Forbids `../` links escaping a repo root. |
| `tooling/lints/check_pinned_tag_in_doc_urls.py` | Asserts ai-base doc URLs match the pinned tag. |
| `ci/python-quality.sh` | The actual lint+test+coverage logic; per-repo Bitbucket Pipelines is a thin wrapper. |
| `ci/docker-fargate-deploy.sh` | Build → ECR → Fargate task-definition update. |
| `ci/alembic-migrate.sh` | One-shot migration entry. |
| `cookiecutters/new-product/...` | Scaffold for a new BHB AI product. |
| `infrastructure/vpc/` `infrastructure/ecr/` `infrastructure/audit-pipeline/` `infrastructure/grafana-stack/` | Terraform skeletons. |
| `dashboards/` | Grafana JSON (populated as products land). |
| `alerting/rules/` | AMP rules. |

### In `bhb-ai-base`

| Path | Purpose |
|---|---|
| `README.md`, `LICENSE`, `CHANGELOG.md`, `CONTRIBUTING.md`, `CODEOWNERS` | Standard boilerplate. |
| `CLAUDE.md` | Thin file pointing at `bhb-ai-platform`'s standards. |
| `.gitignore`, `.pre-commit-config.yaml`, `.importlinter` | Inherited from platform templates. |
| `bitbucket-pipelines.yml` | Thin wrapper invoking `bhb-ai-platform/ci/python-quality.sh`. |
| `pyproject.toml` | uv + hatchling; package metadata; dev deps. |
| `uv.lock` | Generated. |
| `Makefile` | Targets: `codegen-dtos`, `lint`, `test`, `fmt`. |
| `src/ai_base/__init__.py` | Empty package marker. |
| `src/ai_base/providers/{__init__,pii,audit,retrieval,guardrails,memory,models}.py` | Empty Protocol stubs (the *contract* — see ADR-0006). |
| `src/ai_base/bhb/{__init__,gateway,rest,dtos}.py` | Gateway Protocol stub + DTOs stub. |
| `src/ai_base/graph/{__init__,state,actions,registry,hitl}.py` | LangGraph primitives stubs. |
| `src/ai_base/auth/{__init__,middleware}.py` | `AuthMiddleware` Protocol stub. |
| `src/ai_base/obs/{__init__,tracing,metrics,logging_}.py` | OTel/structlog initializers stubs. |
| `src/ai_base/persistence/{__init__,db,models,repos}.py` + `alembic/` | Persistence base stubs + Alembic init. |
| `src/ai_base/testing/{__init__,fakes,fixtures}.py` | Shared test doubles stubs. |
| `src/ai_base/config.py` | Pydantic Settings root stub. |
| `tests/conftest.py`, `tests/unit/`, `tests/integration/`, `tests/e2e/` | Test layout. |

### In `bhb-assistant`

| Path | Purpose |
|---|---|
| `README.md`, `LICENSE`, `CHANGELOG.md`, `CODEOWNERS`, `CLAUDE.md` | Boilerplate (thin CLAUDE.md). |
| `.gitignore`, `.pre-commit-config.yaml` | Inherited templates. |
| `bitbucket-pipelines.yml` | Thin wrapper. |
| `Dockerfile` | Multi-stage; uv → app. |
| `pyproject.toml` | Pins `bhb-ai-base @ git+ssh://…@v0.x.0`. |
| `src/bhb_assistant/{__init__,agents,api,ui,auth,retrieval,persistence}/__init__.py` | Empty subpackages. |
| `config/{models,tools,pricing,retention}.yaml` | Stubs (per ai-base config loading order). |
| `alembic/` | Empty migration chain ready for `conversations`/`action_runs`. |
| `tests/conftest.py`, `tests/{unit,integration,e2e}/` | Test layout. |

### In `bhb-agent-assist`

| Path | Purpose |
|---|---|
| `README.md`, `LICENSE`, `CHANGELOG.md`, `CODEOWNERS`, `CLAUDE.md` | Boilerplate. |
| `.gitignore`, `.pre-commit-config.yaml` | Inherited templates. |
| `bitbucket-pipelines.yml` | Thin wrapper. |
| `Dockerfile` | Multi-stage. |
| `pyproject.toml` | Pins `bhb-ai-base @ git+ssh://…@v0.x.0`. |
| `src/agent_assist/{__init__,pipeline,api,auth,retrieval,composer,decision,persistence}/__init__.py` | Empty subpackages. |
| `alembic/` | Empty (for `ticket_history`, `feedback_events`). |
| `tests/conftest.py`, `tests/{unit,integration,e2e}/` | Test layout. |

## Cross-cutting deletions and clean-ups

*Items that disappear at split.*

- `.agentmd/tools/__pycache__/` — bytecode, delete before move (already gitignored).
- `docs/superpowers/specs/2026-05-27-{ai-base,bhb-assistant,agent-assist}-design/` — moved out of platform.
- `contracts/bhb/` — moved to ai-base.
- `SKRIPTS/` — split between agent-assist (configs + historical/) and oblivion.
- The current `docs/conventions/` — its two files move into `bhb-ai-platform/standards/`.

## Agent memory note

*The agent's project memory (`~/.claude/projects/-Users-almi-bhb-assistent/memory/`) is keyed by the local working-directory path; keeping the local path unchanged preserves the memory without copying.*

The memory dir contains six files (`MEMORY.md`, `user_role.md`, `feedback_audit_priority.md`, `feedback_pii_filter_strategy.md`, `feedback_user_id_pair.md`, `project_actions.md`, `project_auth_model.md`) that are load-bearing across future sessions. If the local working directory is renamed, the memory must be copied to the new path. Renaming only the **git remote** (not the local directory) avoids the copy entirely.

If a copy becomes necessary later: `cp -a ~/.claude/projects/-Users-almi-bhb-assistent ~/.claude/projects/<new-slug>`.

## Execution order (after this manifest is approved)

*The order that makes the split mechanical; the link rewrite sits late, not first.*

1. Commit the current spec tree as-is (committed-state baseline for the split).
2. **bhb-ai-platform**: rename remote; remove the four directories that move out (after step 5 below). Add new bootstrap files (`adrs/`, `tooling/`, `schemas/`, `ci/`).
3. **bhb-ai-base**: create repo; move in ai-base spec + `contracts/bhb/`; add package skeleton + `pyproject.toml` + `bitbucket-pipelines.yml`; first commit; cut tag `v0.1.0` (a doc-only tag is fine while the package is stub-only).
4. **bhb-assistant**, **bhb-agent-assist**: create repos; move in their specs + configs (agent-assist); add product skeletons; pin `bhb-ai-base==v0.1.0` (git-tag form).
5. **Run `rewrite-spec-links.py`** in each consumer repo: relative cross-repo links → version-pinned Bitbucket URLs at `v0.1.0`. Then turn on the two CI guards.
6. Clean up `bhb-ai-platform`: remove migrated directories; verify nothing broken.
7. Bootstrap CI per repo: each `bhb-assistant`/`bhb-agent-assist`/`bhb-ai-base` runs the platform's `python-quality.sh` via Bitbucket Pipelines.

## Open items for confirmation before execution

*Three small confirmations before the partition is run.*

- **Source-repo fate**: confirm "rename current remote → `bhb-ai-platform`, keep local directory path" (recommended), or pick an alternative.
- **Bitbucket workspace name** + final repo names. Manifest uses `bhb-ai-platform` / `bhb-ai-base` / `bhb-assistant` / `bhb-agent-assist`; confirm or substitute.
- **First ai-base tag** for cross-repo doc URLs: a doc-only `v0.1.0` is fine since the package is stub-only at split time; consumers pin that tag, the rewrite tool uses it.