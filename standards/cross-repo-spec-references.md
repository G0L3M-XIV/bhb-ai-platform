---
name: Cross-Repo Spec Reference Convention
summary: How design specs reference each other once they live in separate repos — within-repo relative links, cross-repo version-pinned URLs sourced from the pinned bhb-ai-base version, two CI guards, and a split-time rewrite tool. Destined for bhb-ai-platform/standards/.
tags: [conventions, specs, cross-repo, polyrepo, ci, documentation, ai-base]
scope: All BHB AI product repos whose design specs reference the shared ai-base contract.
related:
  - ../superpowers/specs/2026-05-27-ai-base-design/00-overview.md
---

# Cross-Repo Spec Reference Convention

## Why this convention exists

*Design specs live with their code (one spec set per product repo), so a consumer spec referencing the ai-base contract crosses a repo boundary; relative markdown links cannot span repos, and AM.K forbids unanchored prose references.*

The platform is polyrepo: `bhb-ai-base`, `bhb-assistant`, `bhb-agent-assist`, and future products each carry their own design spec under `docs/specs/`. Consumer specs reference the **ai-base contract** pervasively (`UserContext`, `AuditEvent`, `ActionSubgraph`, port signatures, `resolve_customer`). A relative link like `../2026-05-27-ai-base-design/01-providers.md` resolves only while specs are co-located; it breaks the moment they split into repos. This convention defines how those references work across repos so they stay valid and version-correct.

## Within-repo references use relative links

*References between files in the same repo stay relative — nothing special needed.*

ai-base's own spec files referencing each other, and a consumer's files referencing each other, use ordinary relative links (`[booking subgraph](03-booking-subgraph.md)`). These never cross a repo boundary and need no special handling.

## Cross-repo references use version-pinned URLs

*A consumer→ai-base reference is an absolute URL into the ai-base repo at the exact tag the consumer depends on.*

Format (the host/path template is VCS-specific and is a parameter of the rewrite tool):

```
# Bitbucket (v1):
https://bitbucket.org/<workspace>/bhb-ai-base/src/v<X.Y.Z>/docs/specs/2026-05-27-ai-base-design/<file>.md#<anchor>
# GitLab (after the move):
https://<gitlab-host>/bhb-ai/bhb-ai-base/-/blob/v<X.Y.Z>/docs/specs/2026-05-27-ai-base-design/<file>.md#<anchor>
```

The tag `v<X.Y.Z>` is **the same git tag the consumer pins** in its `pyproject.toml` (`bhb-ai-base @ git+ssh://…@v<X.Y.Z>`). The prose spec therefore references the precise contract version the code is built against. When a consumer upgrades its ai-base dependency, the doc URLs move in lockstep (see the rewrite tool below).

This applies to both the link bodies and the frontmatter `related:` entries.

## The binding contract is the package, not the prose

*Prose links are navigational aids for humans; what code depends on is the versioned package and schemas, so a stale link is a lint failure rather than a silent runtime break.*

The authoritative, machine-checkable contract is:
- the `bhb-ai-base` package at the pinned git tag (its typed public API), and
- the JSON Schemas in `bhb-ai-platform/schemas/` (e.g., `audit-event-v1.json`), versioned independently.

The prose specs explain that contract. If a doc URL points at the wrong contract version, CI flags it; code is never bound by a prose link.

## Two CI guards

*The platform CI template enforces that cross-repo references are proper version-pinned URLs and that they match the pinned dependency, in every product repo.*

1. **No repo-escaping relative links.** A product repo's specs may not contain a relative link using `../` to escape the repo root. This forces every cross-repo reference to be an absolute version-pinned URL and catches any un-rewritten relative link left over from co-located drafting.
2. **Pinned-version match + resolution.** Extract the pinned `bhb-ai-base` tag from `pyproject.toml`; assert every `bhb-ai-base` doc URL in the specs uses that exact tag and resolves (HTTP 200 against the VCS at that tag — Bitbucket for v1, GitLab later). Catches drift between the documented contract version and the depended-upon version.

Both guards ship as scripts in `bhb-ai-platform`, invoked by the per-repo CI (Bitbucket Pipelines for v1).

## Split-time rewrite tool

*A one-pass script converts the co-located relative links into version-pinned URLs when specs move into their repos, so the rewrite is mechanical and not manual.*

Until the repos are split, all specs are co-located and use relative links — they resolve, contain no placeholder URLs, and are correct for review. At split time, `bhb-ai-platform/tooling/rewrite-spec-links.py`:

1. Reads the target repo's pinned `bhb-ai-base` tag from `pyproject.toml`.
2. Finds every link (body and frontmatter `related:`) targeting `…/2026-05-27-ai-base-design/<file>.md[#anchor]`.
3. Rewrites it to the version-pinned URL using the configured VCS base template (Bitbucket `src/<tag>/` for v1; GitLab `-/blob/<tag>/` later — the base is a tool parameter, so the VCS switch is a one-flag re-run).
4. Leaves within-repo relative links untouched.

After the rewrite, the two CI guards keep the references honest on every subsequent change.

## Status and placement

*This convention is accepted; the file belongs in the platform meta-repo's standards once it exists.*

Accepted as part of the polyrepo decision (specs-with-their-code). This file currently lives in the active repo under `docs/conventions/`; on platform-repo bootstrap it moves to `bhb-ai-platform/standards/` (or becomes an ADR in `bhb-ai-platform/adrs/`), and the rewrite tool lands in `bhb-ai-platform/tooling/`.