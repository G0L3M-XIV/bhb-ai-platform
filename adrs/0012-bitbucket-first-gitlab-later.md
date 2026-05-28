---
name: ADR 0012 — Bitbucket-first, GitLab-later
summary: All v1 decisions are VCS-agnostic — git-tag distribution (no registry), script-based CI invoked by a thin Bitbucket Pipelines wrapper, VCS-parameterized doc URLs. The eventual GitLab switch rewrites only the thin per-repo CI wrapper and re-runs the link tool with a new URL template.
scope: How the BHB AI polyrepo handles the current Bitbucket → future GitLab migration.
tags: [adr, vcs, bitbucket, gitlab, ci, distribution, portability]
---

# ADR 0012 — Bitbucket-first, GitLab-later

## Status

*Accepted, 2026-05-28.*

Accepted.

## Context

*The team is currently on Bitbucket and plans to switch to GitLab. v1 has to ship on Bitbucket without architecturally locking the platform to either VCS. GitLab Package Registry was the original choice for `bhb-ai-base` distribution but is unavailable on Bitbucket — so the distribution mechanism is the largest source of potential coupling.*

A monolithic dependency on GitLab Package Registry would force a redo at switch time. A VCS-coupled CI shape (`gitlab-ci.yml`) likewise would. Both have VCS-agnostic alternatives.

## Decision

*Every v1 decision is VCS-agnostic; the VCS becomes a swappable detail.*

- **Distribution** (ADR-0002): SemVer git tags — works on any VCS, no registry.
- **CI**: pipeline logic lives in scripts in `bhb-ai-platform/ci/`; each repo's CI YAML is a thin wrapper that invokes the script. Bitbucket Pipelines for v1; GitLab CI later is rewriting only the thin wrapper.
- **Doc URLs** (ADR-0011): VCS-parameterized in the rewrite tool. Switching VCS = re-run the tool with a new `--vcs-base-template`.

## Consequences

*The Bitbucket → GitLab switch costs a few days, not a quarter.*

- **Switch cost** (per repo, with the design in place):
  - Distribution: zero (git-tags work on both).
  - CI: rewrite the thin wrapper YAML.
  - Doc URLs: re-run the link tool.
  - Repo migration: standard Bitbucket → GitLab git history transfer.
- **Bitbucket-side limitations** vs GitLab: weaker cross-repo CI sharing (mitigated by script-based CI); no package registry (sidestepped by git tags); CODEOWNERS exists on Premium.
- **Future-proofing decision**: locked in even though it has a small ongoing cost (the YAML wrapper duplication across repos).

## References

*Related specs, conventions, and prior decisions.*

- ADR-0002 (git-tag distribution), ADR-0011 (cross-repo references)
- ai-base [05-persistence-and-deployment](../docs/specs/2026-05-27-ai-base-design/05-persistence-and-deployment.md)