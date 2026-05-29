---
name: infra-requirements.yaml manifest schema (HISTORICAL, DEPRECATED)
summary: Historical record only. This standard documented a manifest-reading interface that was deprecated before any code shipped. The original content is preserved in git history.
scope: Historical only. Not actionable. Preserved as a tombstone so cross-repo links and decision-history queries still resolve.
tags: [historical, deprecated, tombstone, standard]
---

# infra-requirements.yaml manifest schema (HISTORICAL, DEPRECATED)

> [!WARNING]
> **This file is a tombstone.** The standard it represents was deprecated by [ADR-0019](../../../adrs/0019-infra-modules-consumed-by-apps.md) before any code shipped. **Do not author against this file.**
>
> No prescriptive content remains in this file. The original manifest schema (`deploy/infra-requirements.yaml` with kinds for s3-bucket, iam-statement, secrets-manager-entry, ecr-repo, rds-extension) is preserved in git history.

## Reading the original content

To inspect the standard as it was originally written, run from the repo root:

```
git log --follow -p docs/historical/superseded-standards/infra-requirements-manifest.md
```

## Current contract

The current contract for how apps consume bhb-ai-infra resources is [`infra-module-consumption.md`](../../../standards/infra-module-consumption.md). Apps own their `deploy/terraform/` and call bhb-ai-infra modules at a pinned SemVer tag.