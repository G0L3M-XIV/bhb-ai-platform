---
name: bhb-ai-platform
summary: Meta-repo for the BHB AI polyrepo — vendors agentmd, ships shared standards / ADRs / schemas / CI scripts / tooling (sync-standards, rewrite-spec-links). Not a deployed service.
scope: All BHB AI products that depend on the platform's standards, schemas, and tooling.
tags: [bhb-ai, platform, meta-repo, standards, adrs, schemas, tooling, ci]
---

# bhb-ai-platform

Meta-repo for the BHB AI polyrepo. It holds **everything cross-product that is not Python code consumers execute at runtime**: shared standards, architectural decision records, the canonical `AuditEvent` schema, CI scripts, link/lint tooling, and the historical brainstorming archive. It is **not deployed** as a service.

## What's in here

*Top-level directories and what each one is for.*

| Directory | Contents |
|---|---|
| `CLAUDE.md` + `.agentmd/` + `docs/logging-conventions.md` + `docs/testing-conventions.md` | Vendored from [agentmd](../agentmd/) at the pinned tag (currently `v0.1.0`). Source of truth for project rules and the AM.* doc format. |
| `standards/` | Cross-product conventions authored here (cross-repo references, the partition manifest). |
| `adrs/` | Architectural Decision Records — one file per decision; immutable history of why the platform is shaped this way. |
| `schemas/` | Versioned JSON Schemas for cross-product contracts (e.g., the canonical `AuditEvent`). |
| `tooling/` | Cross-repo scripts: `sync-standards.sh` (vendor agentmd content into a consumer), `rewrite-spec-links.py` (relative→version-pinned doc URLs at split time), lint scripts. |
| `ci/` | Pipeline scripts (`python-quality.sh`, etc.) that consumer repos' Bitbucket Pipelines invoke as thin wrappers. |
| `docs/historical/` | Brainstorming archive (preserved from the bhb-assistent baseline). |

## How consumer repos use it

*Adopters vendor specific files from this repo at a pinned tag; no submodules, no runtime fetches.*

- **At bootstrap**: a consumer runs `bash tooling/sync-standards.sh <consumer-path>` from this repo to vendor CLAUDE.md + `.agentmd/` + `docs/{logging,testing}-conventions.md` into its own tree. The consumer commits the vendored copy.
- **For updates**: re-run `sync-standards.sh` against the consumer; review the diff; commit. The platform's pinned `agentmd` version determines what consumers receive.
- **For CI**: a consumer's `bitbucket-pipelines.yml` is a thin wrapper that calls `bash <path-to-platform>/ci/python-quality.sh` — pipeline logic lives here, not duplicated per repo.

## Versioning

*SemVer git tags. Consumers pin a tag.*

`bhb-ai-platform` releases by SemVer git tags. A platform tag transitively pins an agentmd version (recorded in `standards/VENDORED.md` once that file lands). Updates are deliberate: bump the platform tag, consumers sync.

## Layout of decisions

*Reading order for someone joining the platform.*

1. Skim [`adrs/_INDEX.md`](adrs/_INDEX.md) for the list of decisions.
2. Read [`standards/cross-repo-spec-references.md`](standards/cross-repo-spec-references.md) and [`standards/repo-partition-manifest.md`](standards/repo-partition-manifest.md) for cross-cutting conventions.
3. Browse [`docs/historical/2026-05-05-bhb-assistent-design/`](docs/historical/2026-05-05-bhb-assistent-design/) only for design evolution context — these documents are superseded by the per-product specs in the other repos.