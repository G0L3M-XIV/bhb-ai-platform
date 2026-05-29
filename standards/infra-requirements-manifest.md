---
name: infra-requirements.yaml manifest schema (DEPRECATED)
summary: DEPRECATED — the manifest-reading model from ADR-0017 has been superseded by the module-consumption model in ADR-0019. Apps no longer declare infrastructure needs in deploy/infra-requirements.yaml; they own deploy/terraform/ that consumes bhb-ai-infra's reusable modules directly. The new contract is documented in standards/infra-module-consumption.md.
scope: Historical only. This standard is preserved as decision-history; do not author new content here.
tags: [standard, deprecated, infra-requirements, manifest, superseded]
deprecated: true
superseded-by: infra-module-consumption.md
---

# infra-requirements.yaml manifest schema (DEPRECATED)

> [!WARNING]
> **This standard is DEPRECATED.** It documented a manifest-reading interface that was superseded before any code shipped. **Do not author against this file.** The current contract is in [`infra-module-consumption.md`](infra-module-consumption.md) per [ADR-0019](../adrs/0019-infra-modules-consumed-by-apps.md).

## Status

*Deprecated 2026-05-29. Superseded by [`infra-module-consumption.md`](infra-module-consumption.md) per [ADR-0019](../adrs/0019-infra-modules-consumed-by-apps.md).*

This standard documented the manifest-reading interface between consumer apps and `bhb-ai-infra` under [ADR-0017](../adrs/0017-infra-repo-separate-from-apps.md). The model was: apps declare resource needs in `deploy/infra-requirements.yaml`; `bhb-ai-infra/apps/<app>/main.tf` read each manifest and provisioned the matching resources.

[ADR-0019](../adrs/0019-infra-modules-consumed-by-apps.md) inverted the dependency direction: `bhb-ai-infra` now publishes reusable Terraform modules at SemVer git tags; each app's `deploy/terraform/main.tf` consumes them with a pinned `?ref=<tag>` source. The manifest is unnecessary — the app's own Terraform is the declaration.

## What replaced this

*Pointers to current docs.*

- The decision and rationale: [ADR-0019 — Infra repo publishes Terraform modules; apps consume them at pinned tag](../adrs/0019-infra-modules-consumed-by-apps.md).
- How modules are versioned and consumed: [`infra-module-consumption.md`](infra-module-consumption.md).
- The env-var contract (unchanged): [`runtime-environment-contract.md`](runtime-environment-contract.md).

## Why this file is preserved

*Decision-history. The manifest design is part of the audit trail of how the infra architecture evolved.*

Standards files are not strictly append-only (only ADRs are, per platform `CLAUDE.md` §6 R6.A). The original manifest schema content is preserved in git history. This file's current content is a redirect to the superseding standard so external references (links from old PRs, conversations, dashboards) resolve to a meaningful destination instead of a 404.