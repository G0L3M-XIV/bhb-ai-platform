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
| `CLAUDE.md` + `.agentmd/` + `docs/logging-conventions.md` + `docs/testing-conventions.md` | Vendored from [agentmd](https://bitbucket.org/buchhaltungsbutler/agentmd/src/v0.1.0/) at the pinned tag (currently `v0.1.0`). Source of truth for project rules and the AM.* doc format. |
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

## Current release plan

*The cross-repo v0.2 execution plan (critical path, parallel tracks, coordination items, pre-work checklist) lives in [`docs/release-plan-v0.2.md`](docs/release-plan-v0.2.md). It's the entry point for understanding where the next release cycle goes and how the 7 repos coordinate.*

## Layout of decisions

*Reading order for someone joining the platform.*

1. Skim [`adrs/_INDEX.md`](adrs/_INDEX.md) for the list of decisions.
2. Read [`standards/cross-repo-spec-references.md`](standards/cross-repo-spec-references.md) and [`standards/repo-partition-manifest.md`](standards/repo-partition-manifest.md) for cross-cutting conventions.
3. Browse [`docs/historical/2026-05-05-bhb-assistent-design/`](docs/historical/2026-05-05-bhb-assistent-design/) only for design evolution context — these documents are superseded by the per-product specs in the other repos.

## Domain context

*Working in any of the BHB AI repos assumes familiarity with German bookkeeping / accounting terminology. This section names that assumption explicitly so a new contributor (or a Claude session) doesn't try to explain or re-derive standard vocabulary.*

The BHB AI products are built **for** BuchhaltungsButler — a German accounting/bookkeeping SaaS — and **by** people fluent in its domain. Treat the following terms as known vocabulary; do not expand or explain them when they appear in specs, ADRs, or code:

| Term | What it refers to |
|---|---|
| **Buchung** | A bookkeeping entry (a single journal posting). |
| **Beleg** | A receipt / source document attached to a Buchung. |
| **Belegerfassung** | Capturing / recording a Beleg into the books, typically with OCR + classification + posting. |
| **Konto** | A bookkeeping account (in the chart-of-accounts sense — SKR03 / SKR04 in DE). |
| **Mandant** | A "client" tenant in the accountant's sense — i.e., one of the bookkeeping firm's customers. |
| **DATEV** | The dominant German accounting software / data-exchange standard; export/import compatibility is often required. |
| **Mahnung / Mahnwesen** | A dunning notice / the dunning process for overdue invoices. |
| **USt / UStVA** | Umsatzsteuer (VAT) / Umsatzsteuer-Voranmeldung (periodic VAT pre-return). |
| **Jahresabschluss** | Year-end financial close — a multi-step, multi-day workflow. |
| **SKR03 / SKR04** | The two standard German chart-of-accounts schemes. |

Customer-facing strings are German; identifiers in code and docs use English (e.g., `BookingActionSubgraph`, not `BuchungAktionsteilgraph`) unless a German term is the canonical product name (e.g., "Belegerfassung-Batch" as a feature name).

Region: EU data residency required (eu-central-1). Per [ADR-0005](adrs/0005-bedrock-for-models-knowledge-base-guardrails.md) and [ADR-0014](adrs/0014-single-vendor-bedrock-for-agent-assist.md), this drives the single-vendor-Bedrock choice.