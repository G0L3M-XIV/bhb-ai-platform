---
name: ADR 0013 — agentmd as a separate project
summary: The agent-doc framework (CLAUDE.md template, AM.* conventions, logging/testing detail-docs, install tooling) is extracted into its own Bitbucket repository, SemVer-tagged. The platform repo vendors it at a pinned tag and re-distributes to consumers via sync-standards.sh (Model X — platform mediates the agentmd sync).
scope: Where the agentmd framework lives and how it propagates to BHB AI products.
tags: [adr, agentmd, framework, vendoring, sync, model-x]
---

# ADR 0013 — agentmd as a separate project

## Status

*Accepted, 2026-05-28.*

Accepted.

## Context

*The .agentmd toolset plus the CLAUDE.md template are project-agnostic — usable beyond BHB AI. Keeping them inside bhb-assistent (or any one product repo) couples updates to that repo's release cadence and prevents reuse elsewhere. Three propagation models were considered: each consumer vendors agentmd directly (Y); platform mediates the sync (X); single canonical CLAUDE.md in platform with agentmd's content inlined (rejected as merging two concerns).*

The CLAUDE.md content is also itself project-agnostic (per analysis: only "the ideas corpus" example was project-specific; cleaned up at extraction). The §3 and §4 detail-docs are likewise generic.

## Decision

*agentmd is its own repository at `/Users/almi/BHB/agentmd/`, SemVer-tagged. Model X — bhb-ai-platform vendors agentmd at a pinned tag and re-distributes via sync-standards.sh to consumers.*

- **agentmd repo** holds the canonical CLAUDE.md template, `.agentmd/` toolset, and `docs/{logging,testing}-conventions.md` — its working tree IS the install layout.
- **Platform** vendors agentmd at a pinned tag (currently `v0.1.0`). The platform's `sync-standards.sh` copies these files into a consumer; consumers do not vendor agentmd independently.
- **Project extensions** in CLAUDE.md go between `<!-- project-extras:start --> / <!-- project-extras:end -->` markers; sync-standards.sh preserves them across updates (v0.2; v0.1 refuses to clobber).
- **Versioning**: agentmd@vA.B.C → platform pins it → platform@vX.Y.Z → consumer pins platform → consumer pulls full stack via sync.

## Consequences

*agentmd is reusable across BHB software projects; updates propagate via deliberate sync; one mediation step keeps consumer-side simple.*

- **Reusable**: other BHB software projects (current or future, AI or not) can adopt agentmd.
- **Two-hop propagation**: agentmd → platform → consumers. Each hop is a deliberate version bump and sync.
- **Single upstream for consumers**: they only sync from the platform; agentmd is the platform's concern.

## References

*Related specs, conventions, and prior decisions.*

- [agentmd repo](https://bitbucket.org/buchhaltungsbutler/agentmd) (once pushed)
- [tooling/sync-standards.sh](../tooling/sync-standards.sh)
- ADR-0001 (polyrepo)