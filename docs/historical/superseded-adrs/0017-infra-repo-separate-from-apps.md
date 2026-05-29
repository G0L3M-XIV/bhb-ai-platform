---
name: ADR 0017 — Infra repo separate from app repos (HISTORICAL, SUPERSEDED)
summary: Historical record only. This ADR was superseded by ADR-0019 before any implementation. The original decision content is preserved in git history.
scope: Historical only. Not actionable. Preserved as a tombstone so cross-repo links and decision-history queries still resolve.
tags: [historical, superseded, tombstone, adr]
---

# ADR 0017 — Infra repo separate from app repos (HISTORICAL, SUPERSEDED)

> [!WARNING]
> **This file is a tombstone.** The ADR it represents was superseded by [ADR-0019](../../../adrs/0019-infra-modules-consumed-by-apps.md) before any implementation. **Do not implement against this ADR.**
>
> No prescriptive content remains in this file. The original decision (manifest-reading model: apps declared needs in `deploy/infra-requirements.yaml`; `bhb-ai-infra/apps/<app>/` read each manifest and provisioned matching resources) is preserved in git history.

## Reading the original content

To inspect the ADR as it was originally written, run from the repo root:

```
git log --follow -p docs/historical/superseded-adrs/0017-infra-repo-separate-from-apps.md
```

## Current decision

The current architecture is documented in [ADR-0019 — Infra repo publishes Terraform modules; apps consume them at pinned tag](../../../adrs/0019-infra-modules-consumed-by-apps.md). It flips the dependency direction: bhb-ai-infra publishes reusable Terraform modules (SemVer-tagged) and consumer apps consume them from their own `deploy/terraform/` at a pinned tag.