# Standards

Cross-product conventions authored in the platform meta-repo. Consumers reference these documents by version-pinned URL; the rewrite tool resolves URLs at split time.

| File | Summary |
|---|---|
| [cross-repo-spec-references.md](cross-repo-spec-references.md) | How design specs reference each other once they live in separate repos — within-repo relative links, cross-repo version-pinned URLs sourced from the pinned bhb-ai-base version, two CI guards, and a split-time rewrite tool. |
| [repo-partition-manifest.md](repo-partition-manifest.md) | Exact file-by-file mapping from the bhb-assistent baseline into the four target repos (bhb-ai-platform, bhb-ai-base, bhb-assistant, bhb-agent-assist) — re-homing moves, new bootstrap files per repo, deletions, recommended source-repo fate. |