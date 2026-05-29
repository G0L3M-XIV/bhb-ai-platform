# Standards

Cross-product conventions authored in the platform meta-repo. Consumers reference these documents by version-pinned URL; the rewrite tool resolves URLs at split time.

| File | Summary |
|---|---|
| [cross-repo-spec-references.md](cross-repo-spec-references.md) | How design specs reference each other once they live in separate repos — within-repo relative links, cross-repo version-pinned URLs sourced from the pinned bhb-ai-base version, two CI guards, and a split-time rewrite tool. |
| [repo-partition-manifest.md](repo-partition-manifest.md) | Exact file-by-file mapping from the bhb-assistent baseline into the four target repos (bhb-ai-platform, bhb-ai-base, bhb-assistant, bhb-agent-assist) — re-homing moves, new bootstrap files per repo, deletions, recommended source-repo fate. |
| [runtime-environment-contract.md](runtime-environment-contract.md) | Canonical list of env vars BHB AI services consume at startup; the interface between bhb-ai-infra Terraform outputs and ai-base's Settings schema per ADR-0017. |
| [infra-requirements-manifest.md](infra-requirements-manifest.md) | YAML schema for the deploy/infra-requirements.yaml file each app ships to declare its infrastructure needs (S3 buckets, IAM statements, Secrets Manager entries, ECR repos, RDS extensions) which bhb-ai-infra implements. |
| [bitbucket-pipelines-ci-secrets.md](bitbucket-pipelines-ci-secrets.md) | How CI authenticates to clone the bhb-ai-base git+ssh:// pin — Pipelines SSH keys, per-consumer deploy keys on bhb-ai-base, BuildKit --mount=type=ssh for Docker builds, HTTPS-with-app-password fallback, rotation cadence. |