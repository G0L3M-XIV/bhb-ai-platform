---
name: ADR 0002 — Git-tag distribution for v1
summary: Distribute the shared Python library (bhb-ai-base) and the agentmd framework via SemVer git tags rather than a package registry, because the team is on Bitbucket (no native PyPI registry) and tag-based distribution is VCS-agnostic.
scope: How bhb-ai-base and agentmd are distributed and consumed.
tags: [adr, distribution, packaging, git-tag, semver, bitbucket]
---

# ADR 0002 — Git-tag distribution for v1

## Status

*Accepted, 2026-05-28.*

Accepted.

## Context

*Bitbucket Cloud has no native Python package registry; AWS CodeArtifact and GitLab Package Registry are valid alternatives but add infra; the team wants the simplest distribution that works on Bitbucket today and survives a future VCS switch.*

`bhb-ai-base` needs a distribution mechanism for two consumer products (and more later). Options considered:

- **AWS CodeArtifact** — AWS-native PyPI registry, IAM-controlled, VCS-agnostic. Requires provisioning.
- **GitLab Package Registry** — works once the team moves to GitLab; unusable on Bitbucket.
- **Git-tag dependencies** — pin via `bhb-ai-base @ git+ssh://...@vX.Y.Z`. Zero infra. Works on any VCS.

## Decision

*Pin via SemVer git tags from a consumer's `pyproject.toml`; no package registry in v1.*

`bhb-ai-base` releases by SemVer git tags (`v0.1.0`, `v1.0.0`, …). A consumer's `pyproject.toml`:

```toml
[project]
dependencies = [
  "bhb-ai-base @ git+ssh://git@bitbucket.org/<workspace>/bhb-ai-base.git@v0.1.0",
]
```

CI installs via a repo deploy key; local dev via the developer's VCS access. `agentmd` follows the same model (consumed via `sync-standards.sh`, also pinned by tag). Bootstrap exception: path dependencies (`{ path = "../bhb-ai-base" }`) are allowed until the public API stabilizes.

## Consequences

*Zero registry infra; bounded weaker dependency resolution; clean future migration to a registry.*

- **Zero registry infra** to provision, secure, or pay for.
- **Works on Bitbucket today**; the same approach works on GitLab after the VCS switch (ADR-0012).
- **Bounded downside**: dependency resolution is slower and less informative than a real PyPI index; acceptable at the project scale.
- **Future migration** to AWS CodeArtifact (or GitLab Package Registry once on GitLab) is a non-breaking, additive change — same SemVer contract, just a different install source.

## References

*Related specs, conventions, and prior decisions.*

- ai-base [05-persistence-and-deployment](../docs/specs/2026-05-27-ai-base-design/05-persistence-and-deployment.md) §Packaging-and-distribution (in the bhb-ai-base repo)
- ADR-0012 (Bitbucket-first, GitLab-later)