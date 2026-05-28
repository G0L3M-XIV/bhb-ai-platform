---
name: ADR 0011 — Cross-repo spec references convention
summary: Within a repo, relative markdown links; across repos, absolute version-pinned VCS URLs sourced from the pinned bhb-ai-base tag in pyproject.toml. Two CI guards enforce drift; a split-time rewrite tool converts relative links at the moment specs move out of the co-located baseline.
scope: All cross-repo doc references between BHB AI repos.
tags: [adr, spec-references, links, versioning, ci-lint, vcs-agnostic]
---

# ADR 0011 — Cross-repo spec references convention

## Status

*Accepted, 2026-05-28.*

Accepted.

## Context

*Specs live with their code (Model 1; see partition manifest). Relative markdown links work in a single tree but break when the spec sets move into separate repos. AM.K forbids unanchored prose references, so the cross-repo link form has to be a real URL — but at drafting time the destination repos and their tags do not exist.*

The convention has to (a) keep relative links during the co-located drafting phase, (b) become valid cross-repo URLs at the moment of split, (c) survive a VCS migration (Bitbucket → GitLab) without rewriting all docs again.

## Decision

*Three layers: relative links within a repo; version-pinned URLs across repos; CI guards + a split-time rewrite tool.*

- **Within a repo**: relative markdown links (unchanged).
- **Cross-repo** (consumer → ai-base contract): absolute URL into the ai-base repo at the tag the consumer pins in `pyproject.toml`. Format VCS-parameterized:
  - Bitbucket (v1): `https://bitbucket.org/<workspace>/bhb-ai-base/src/{tag}/docs/specs/2026-05-27-ai-base-design/<file>.md`
  - GitLab (later): `https://<host>/bhb-ai/bhb-ai-base/-/blob/{tag}/docs/specs/2026-05-27-ai-base-design/<file>.md`
- **Two CI guards**: (1) no `../` repo-escaping links; (2) every ai-base doc URL uses the pinned tag and resolves. Both lint scripts land in v0.2.
- **Split-time rewrite tool**: `tooling/rewrite-spec-links.py` (this repo) — runs at the moment a consumer spec set is moved out; takes `--pinned-tag` and `--vcs-base-template`.
- **Binding contract** is the package (its typed API) + `schemas/audit-event-v1.json`. Prose links are navigational — a stale link is a CI failure, never a runtime break.

## Consequences

*Specs travel with code; doc links match the contract version code depends on; the VCS switch is a one-flag re-run.*

- **Drift between code and doc** caught by CI (the pinned-tag guard).
- **Bitbucket→GitLab** swap: rewrite tool re-runs with a new `--vcs-base-template`; nothing else changes.
- **One-time mechanical step** at split (the rewrite tool), then static cross-repo URLs forever.

## References

*Related specs, conventions, and prior decisions.*

- [standards/cross-repo-spec-references.md](../standards/cross-repo-spec-references.md)
- [tooling/rewrite-spec-links.py](../tooling/rewrite-spec-links.py)
- ADR-0001, ADR-0002, ADR-0012