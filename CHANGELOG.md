---
name: bhb-ai-platform changelog
summary: Release history of the BHB AI platform meta-repo. One H2 per SemVer tag (newest first), Keep-a-Changelog style. Records the pinned agentmd version per tag.
scope: bhb-ai-platform release history.
tags: [changelog, releases, semver, platform]
---

# Changelog

All notable changes to bhb-ai-platform here. Format: [Keep a Changelog](https://keepachangelog.com/). SemVer git tags.

## v0.1.0 — 2026-05-28

*Initial platform repo split out of the bhb-assistent baseline; vendors agentmd v0.1.0 and ships the first set of standards, ADRs, schemas, and tooling.*

### Pinned dependencies

- **agentmd** at `v0.1.0` (vendored: `CLAUDE.md`, `.agentmd/`, `docs/logging-conventions.md`, `docs/testing-conventions.md`).

### Included

- **Standards**: `cross-repo-spec-references.md` and `repo-partition-manifest.md` (moved from the baseline's `docs/conventions/`).
- **ADRs 0001 through 0014**: institutional record of the decisions taken during brainstorming — polyrepo, git-tag distribution, Fargate not AgentCore, separate DBs with Athena warehouse, Bedrock-only inference, operator/scope identity with no-credentials boundary, PII filter strategy, observability stack, Firehose→S3→Athena audit pipeline, metric cardinality discipline, cross-repo spec references, Bitbucket-first/GitLab-later, agentmd as separate project, single-vendor Bedrock for agent-assist.
- **Schemas**: `schemas/audit-event-v1.json` — the canonical `AuditEvent` JSON Schema every product validates against.
- **Tooling**: `tooling/sync-standards.sh` (vendors agentmd content into a consumer), `tooling/rewrite-spec-links.py` (rewrites relative cross-repo links to version-pinned URLs at split time).
- **CI**: `ci/python-quality.sh` — placeholder; consumers invoke it from a thin `bitbucket-pipelines.yml` wrapper. To be fleshed out as the first product code lands.
- **Historical**: `docs/historical/2026-05-05-bhb-assistent-design/` — the 8-file brainstorming archive preserved as evidence of design evolution.

### Notes

- The lint scripts (metric-discipline, repo-escaping-links, pinned-tag-in-doc-URLs) referenced in ADRs land in v0.2 alongside the first consumer pipeline that runs them.
- Cookiecutter scaffolds, Terraform infrastructure modules, Grafana dashboards, and alerting rules are deferred to subsequent versions; placeholders intentionally not created.