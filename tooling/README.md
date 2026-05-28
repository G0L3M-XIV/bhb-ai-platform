---
name: bhb-ai-platform tooling
summary: Cross-repo scripts the platform owns — sync-standards.sh (vendor agentmd content into a consumer) and rewrite-spec-links.py (relative→version-pinned doc URLs at split time). Lint scripts referenced in ADRs land in v0.2.
scope: bhb-ai-platform/tooling/ scripts invoked by consumer-repo bootstraps and CI.
tags: [tooling, sync, link-rewrite, scripts]
---

# bhb-ai-platform tooling

Scripts that operate on multiple repos in the BHB AI polyrepo. Each script is self-contained and idempotent; consumers (or operators) run them deliberately.

## sync-standards.sh

*Vendors the platform-managed CLAUDE.md + .agentmd/ + §3/§4 detail-docs into a consumer repo.*

```bash
bash tooling/sync-standards.sh <consumer-repo-path>
```

Behavior: copies files from this platform repo to the consumer, then runs the consumer's own `.agentmd/install.sh` to re-inject the §2 snippet between markers. v0.1.0 refuses to clobber non-empty `<!-- project-extras:start --> / <!-- project-extras:end -->` content; v0.2 will auto-preserve.

The platform repo has itself vendored these files from [agentmd](https://bitbucket.org/buchhaltungsbutler/agentmd/src/v0.1.0/) — see ADR-0013 for the *Model X* mediation rationale.

## rewrite-spec-links.py

*Rewrites relative ai-base spec references to version-pinned VCS URLs when a consumer's spec set is moved out of the co-located baseline.*

```bash
python3 tooling/rewrite-spec-links.py \
  --spec-dir /Users/almi/BHB/bhb-ai/<consumer>/docs/specs \
  --pinned-tag v0.1.0 \
  --vcs-base-template 'https://bitbucket.org/<workspace>/bhb-ai-base/src/{tag}'
```

Idempotent; finds every `../2026-05-27-ai-base-design/<file>.md[#anchor]` link in body or frontmatter `related:` and substitutes the configured URL template. Bitbucket and GitLab base templates differ only in the path component (`src/<tag>/` vs `-/blob/<tag>/`).

## Lint scripts (deferred to v0.2)

*The metric-discipline / repo-escaping-links / pinned-tag-in-doc-URLs lints referenced in ADR-0010 and ADR-0011 land alongside the first consumer Bitbucket pipeline that runs them.*

Planned for v0.2:

- `lints/check_metric_discipline.py` — forbids direct `meter.create_*()` calls outside `ai_base.obs.metrics`.
- `lints/check_no_repo_escaping_links.py` — fails on `../` markdown links that escape the repo root.
- `lints/check_pinned_tag_in_doc_urls.py` — asserts every ai-base doc URL uses the pinned tag from `pyproject.toml`.