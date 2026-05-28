---
name: bhb-ai-platform CI scripts
summary: Pipeline logic shared by all consumer repos — each consumer's bitbucket-pipelines.yml is a thin wrapper that invokes scripts here. v0.1.0 ships a stub python-quality.sh; the real pipeline lands in v0.2 with the first consumer code.
scope: bhb-ai-platform/ci/ scripts invoked by consumer-repo Bitbucket Pipelines.
tags: [ci, bitbucket-pipelines, scripts, quality-gate]
---

# bhb-ai-platform CI scripts

Pipeline *logic* lives here as scripts; the per-repo `bitbucket-pipelines.yml` is a thin wrapper that invokes them. This decouples the CI specifics from the VCS (Bitbucket today, GitLab later — only the wrapper changes; see ADR-0012).

## python-quality.sh

*Standard lint+test+coverage gate for every Python product repo (ai-base, bhb-assistant, bhb-agent-assist, future products). v0.1.0 ships as a stub; full pipeline lands in v0.2 with the first consumer package skeleton.*

A consumer's `bitbucket-pipelines.yml`:

```yaml
image: python:3.12
pipelines:
  default:
    - step:
        name: quality
        script:
          - bash $BITBUCKET_CLONE_DIR/../bhb-ai-platform/ci/python-quality.sh
```

(Assumes sibling-checkout of `bhb-ai-platform` in the runner — Bitbucket Pipelines `pipe` or `git clone` to a known path. The exact mechanism is wired in v0.2.)

## Other scripts (deferred to v0.2)

*Per the partition manifest, additional CI scripts land alongside the products that need them.*

- `docker-fargate-deploy.sh` — build the container image, push to ECR, update the Fargate task definition.
- `alembic-migrate.sh` — run `alembic upgrade head` as a one-shot Fargate task before app rollout.