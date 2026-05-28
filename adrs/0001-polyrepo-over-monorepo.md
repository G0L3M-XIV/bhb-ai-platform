---
name: ADR 0001 — Polyrepo over monorepo
summary: Adopt a polyrepo structure (one Bitbucket repo per product / library) instead of a uv-workspaces monorepo, anticipating multiple products and a growing team.
scope: All BHB AI repositories and how they are organized.
tags: [adr, polyrepo, monorepo, repo-structure, scaling]
---

# ADR 0001 — Polyrepo over monorepo

## Status

*Accepted, 2026-05-28.*

Accepted.

## Context

*Multiple BHB AI products plus a shared library are anticipated; the team will grow; monorepo vs polyrepo trade-offs were compared against this projection.*

The BHB AI platform starts with `bhb-ai-base` (a shared library), `bhb-assistant` (customer-facing chat + booking), and `bhb-agent-assist` (support-side ticket drafting). More products are anticipated, and the team will grow from 2-3 engineers to more.

A uv-workspaces monorepo was considered. At small N (≤ 3 packages, ≤ 3 engineers) it offers atomic cross-cuts, single CI, and easy refactoring. As N grows it incurs lockfile contention, CI runtime growth, weak ownership boundaries via `CODEOWNERS`, and release-cadence coupling — all the problems documented for Python monorepos at scale.

## Decision

*Polyrepo: one Bitbucket repository per product / library, plus a meta-repo (`bhb-ai-platform`) for cross-product standards, ADRs, schemas, CI scripts, and tooling. `agentmd` is its own separate repository (ADR-0013).*

The active repositories are:

- `agentmd` — project-agnostic agent-doc framework.
- `bhb-ai-platform` — meta-repo (this).
- `bhb-ai-base` — shared Python library.
- `bhb-assistant`, `bhb-agent-assist` — product services.

Shared standards propagate via `tooling/sync-standards.sh` (Model X — platform mediates the agentmd sync). The shared Python library distributes via SemVer git tags (ADR-0002). Cross-repo doc references use version-pinned URLs (ADR-0011).

## Consequences

*Cleaner ownership and scaling at the cost of more bootstrap and a sync mechanism for shared content.*

- **Scaling cleanly** with team and product count; per-repo CODEOWNERS, branch policies, CI cost.
- **No lockfile contention** — each repo owns its `uv.lock`.
- **Bootstrap overhead** — five repos, vendored standards, sync tooling.
- **Cross-cutting changes** require coordination (release ai-base, consumers pull) — bounded and predictable.

## References

*Related specs, conventions, and prior decisions.*

- [partition manifest](../standards/repo-partition-manifest.md)
- ADR-0002, ADR-0011, ADR-0013