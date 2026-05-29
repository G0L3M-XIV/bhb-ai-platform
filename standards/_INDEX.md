# Standards

Cross-product conventions authored in the platform meta-repo. Consumers reference these documents by version-pinned URL; the rewrite tool resolves URLs at split time.

| File | Summary |
|---|---|
| [cross-repo-spec-references.md](cross-repo-spec-references.md) | How design specs reference each other once they live in separate repos — within-repo relative links, cross-repo version-pinned URLs sourced from the pinned bhb-ai-base version, two CI guards, and a split-time rewrite tool. |
| [repo-partition-manifest.md](repo-partition-manifest.md) | Exact file-by-file mapping from the bhb-assistent baseline into the four target repos (bhb-ai-platform, bhb-ai-base, bhb-assistant, bhb-agent-assist) — re-homing moves, new bootstrap files per repo, deletions, recommended source-repo fate. |
| [runtime-environment-contract.md](runtime-environment-contract.md) | Canonical list of env vars BHB AI services consume at startup; the typed interface between bhb-ai-infra Terraform outputs (env-level) + app Terraform locals (app-level) and ai-base's Settings schema per ADR-0019. |
| [infra-module-consumption.md](infra-module-consumption.md) | How bhb-ai-infra publishes reusable Terraform modules (SemVer-tagged) and how consumer apps pin and consume them in their own deploy/terraform/. Replaces the deprecated infra-requirements-manifest standard per ADR-0019. |
| [bitbucket-pipelines-ci-secrets.md](bitbucket-pipelines-ci-secrets.md) | How CI authenticates to clone the bhb-ai-base git+ssh:// pin — Pipelines SSH keys, per-consumer deploy keys on bhb-ai-base, BuildKit --mount=type=ssh for Docker builds, HTTPS-with-app-password fallback, rotation cadence. |

## Superseded standards

*Standards that were deprecated before any consumer code shipped. Names are preserved here so the lineage is discoverable; original content lives in git history only.*

| Name | Superseded by | Find the original content |
|---|---|---|
| `infra-requirements-manifest.md` | [`infra-module-consumption.md`](infra-module-consumption.md) | `git log --all -p -- standards/infra-requirements-manifest.md` |