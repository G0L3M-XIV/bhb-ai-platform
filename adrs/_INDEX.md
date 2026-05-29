# Architectural Decision Records

Numbered, immutable records of architectural decisions for the BHB AI platform. Each ADR captures the context, the decision, and the consequences. ADRs are append-only — to revise a decision, write a new ADR that supersedes the previous one.

| # | Title | Status |
|---|---|---|
| [0001](0001-polyrepo-over-monorepo.md) | Polyrepo over monorepo | Accepted |
| [0002](0002-git-tag-distribution-for-v1.md) | Git-tag distribution for v1 | Accepted |
| [0003](0003-fargate-not-agentcore-as-runtime.md) | Fargate not AgentCore as runtime | Accepted |
| [0004](0004-separate-databases-per-product-warehouse-via-athena.md) | Separate databases per product, Athena warehouse | Accepted |
| [0005](0005-bedrock-for-models-knowledge-base-guardrails.md) | Bedrock for models, Knowledge Base, Guardrails | Accepted |
| [0006](0006-identity-operator-and-scope-no-credentials.md) | Identity: Operator and Scope, no credentials | Accepted |
| [0007](0007-pii-filter-strategy-redact-and-keep.md) | PII filter strategy: redact and keep | Accepted |
| [0008](0008-observability-otel-adot-x-ray-amp-cw-amg.md) | Observability stack: OTel + ADOT + X-Ray + AMP + CloudWatch + AMG | Accepted |
| [0009](0009-firehose-s3-parquet-athena-for-audit.md) | Firehose → S3 (Parquet) → Athena audit pipeline | Accepted |
| [0010](0010-metric-cardinality-discipline.md) | Metric cardinality discipline | Accepted |
| [0011](0011-cross-repo-spec-references.md) | Cross-repo spec references convention | Accepted |
| [0012](0012-bitbucket-first-gitlab-later.md) | Bitbucket-first, GitLab-later | Accepted |
| [0013](0013-agentmd-as-separate-project.md) | agentmd as separate project | Accepted |
| [0014](0014-single-vendor-bedrock-for-agent-assist.md) | Single-vendor Bedrock for agent-assist | Accepted |
| [0015](0015-three-environment-docker-topology.md) | Three-environment Docker topology with provider-seam swap | Accepted |
| [0016](0016-llm-provider-portability.md) | LLM provider portability via capability-typed protocol | Accepted |
| [0018](0018-kb-pipeline-normalized-s3-substrate.md) | KB pipeline normalized S3 substrate with custom connectors | Accepted |
| [0019](0019-infra-modules-consumed-by-apps.md) | Infra repo publishes Terraform modules; apps consume them at pinned tag (supersedes 0017) | Accepted |

## Adding a new ADR

Pick the next number, copy the shape of any existing ADR (frontmatter + Status / Context / Decision / Consequences / References sections, each with an italic TLDR), and add a row to this index. Do not edit accepted ADRs except to add a `Supersedes` reference once a follow-up ADR exists.

## Superseded decisions

*ADRs that were accepted and later superseded. Names are preserved here so the lineage is discoverable from the natural index lookup; original content lives in git history only. Treat these as historic — they are NOT current decisions.*

| # | Title | Superseded by | Find the original content |
|---|---|---|---|
| 0017 | Infra repo separate from app repos; manifest-reading interface | [ADR-0019](0019-infra-modules-consumed-by-apps.md) | `git log --all -p -- adrs/0017-infra-repo-separate-from-apps.md` |