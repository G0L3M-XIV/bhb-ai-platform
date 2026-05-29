---
name: Bitbucket Pipelines CI secrets and the bhb-ai-base deploy-key flow
summary: How CI authenticates to clone the bhb-ai-base git+ssh:// pin from the bhb-assistant and bhb-agent-assist pipelines, how Docker builds forward SSH credentials at build time without baking keys into images, and the HTTPS-with-app-password fallback when SSH is impractical.
scope: bhb-assistant and bhb-agent-assist (and future BHB AI product service repos) — their bitbucket-pipelines.yml + Dockerfile + container build flow. Not the local-dev story (which uses the developer's own SSH key).
tags: [standard, ci, bitbucket-pipelines, ssh, deploy-key, buildkit, docker, secrets, rotation]
---

# Bitbucket Pipelines CI secrets and the bhb-ai-base deploy-key flow

Per [ADR-0002](../adrs/0002-git-tag-distribution-for-v1.md), `bhb-ai-base` is distributed as a `git+ssh://` pin. CI in the product repos (`bhb-assistant`, `bhb-agent-assist`) needs to clone `bhb-ai-base` at build time. This standard pins down the three places that need SSH authentication to work and the exact mechanism for each.

The three places:

- **Local development** — uses the developer's own Bitbucket SSH access; no setup needed.
- **Bitbucket Pipelines CI** — needs a deploy key per consumer.
- **Docker build inside CI** — forwards the Pipelines SSH agent at build time via BuildKit, without baking keys into the image.

## Local development

*The developer's normal Bitbucket SSH key is used automatically; no per-repo setup needed if they can already clone via SSH.*

`uv pip install -e .` and `pip install -e .` both use `~/.ssh/id_*` and `~/.ssh/known_hosts` transparently. Onboarding a new developer = giving them Bitbucket access to the `buchhaltungsbutler` workspace; `bhb-ai-base` then resolves for free because it's another repo under the same workspace they already have access to. No per-repo deploy keys are needed for local dev.

## Bitbucket Pipelines deploy-key flow

*Each consumer repo generates a Pipelines SSH key; the public key is registered as a read-only Access key on bhb-ai-base; Pipelines mounts the private key at ~/.ssh/id_rsa automatically.*

For each consumer (`bhb-assistant`, `bhb-agent-assist`):

1. In the consumer repo's Bitbucket settings: **Repository settings → Pipelines → SSH keys → Generate keys.** Bitbucket creates a key pair, stores the private key encrypted in Pipelines, and shows the public key.
2. Copy the public key.
3. In `bhb-ai-base`'s Bitbucket settings: **Repository settings → Access keys → Add key.** Paste the public key, mark **read-only**, name it after the consumer (e.g., `bhb-assistant pipelines deploy key`). One Access key per consumer; per-consumer attribution + per-consumer revocation.
4. In the consumer's `bitbucket-pipelines.yml`: nothing further. Pipelines mounts the private key at `~/.ssh/id_rsa` automatically once SSH keys are configured.
5. In the consumer's Pipelines SSH settings: **Known hosts** → ensure `bitbucket.org` is added. Pipelines does this for `bitbucket.org` automatically by default; if you ever target a different host, add it explicitly.

After this, `uv pip install` / `pip install` in the CI container resolves the `git+ssh://` pin without any per-pipeline secret juggling. The `bitbucket-pipelines.yml` does not need to reference the key — Pipelines mounts it for you.

## Docker build inside CI — BuildKit SSH forwarding

*Docker builds need SSH to clone bhb-ai-base, but the key must not end up in any image layer. BuildKit's --mount=type=ssh forwards the agent socket at build time only.*

The Dockerfile pattern:

```dockerfile
# syntax=docker/dockerfile:1.7
FROM python:3.12-slim AS deps
RUN apt-get update && apt-get install -y --no-install-recommends git openssh-client \
    && mkdir -p -m 700 /root/.ssh \
    && ssh-keyscan bitbucket.org >> /root/.ssh/known_hosts
COPY pyproject.toml uv.lock ./
RUN --mount=type=ssh uv pip install --system --no-cache .
```

The build invocation in Pipelines (which already has the SSH key configured per the section above):

```bash
docker buildx build --ssh default -t "$BHB_AI_ECR_REPO:$BITBUCKET_COMMIT" .
```

The `--ssh default` flag forwards the agent socket into the build; nothing ends up in the final image layer. The `ssh-keyscan bitbucket.org >> known_hosts` line is what avoids "Host key verification failed" inside the build container. Verify post-build with `docker history` — no `~/.ssh/` should appear.

## HTTPS fallback (when SSH is impractical)

*If a CI runtime cannot be coaxed into doing SSH, the same pin works over HTTPS with a Bitbucket app password or repository access token.*

```toml
"bhb-ai-base @ git+https://x-token-auth:${BB_APP_PASSWORD}@bitbucket.org/buchhaltungsbutler/bhb-ai-base.git@v0.1.0"
```

`BB_APP_PASSWORD` is a Bitbucket app password (or repository access token; the newer option) with read access to `bhb-ai-base`. Inject as a **secured** Pipelines environment variable. The trade-off: tokens leak more easily into URL surfaces and CI logs than SSH keys; rotation must be done carefully. Reserve as a fallback when a particular CI runtime cannot do SSH.

## Pre-deploy checklist

*Before the first staging deploy, verify each item.*

- [ ] `bhb-ai-base`: a read-only Access key registered per consumer (so revocation is independently possible).
- [ ] `bhb-assistant` Pipelines: SSH key generated; public half added to `bhb-ai-base` as an Access key.
- [ ] `bhb-agent-assist` Pipelines: same.
- [ ] `bitbucket.org` is in each consumer's Pipelines Known hosts (default — verify).
- [ ] Dockerfiles use the BuildKit `--mount=type=ssh` pattern; CI builds use `docker buildx build --ssh default`.
- [ ] Container images do NOT contain SSH keys (`docker history` shows no `~/.ssh/` layer additions).

## Rotation

*Pipelines SSH keys rotate per-repo without touching others; app passwords rotate at the workspace level.*

- **Rotate a consumer's Pipelines SSH key**: Bitbucket UI generates a new pair on the consumer repo; copy the new public key into the corresponding Access key on `bhb-ai-base`; remove the old Access key once the new one is verified working in a CI run.
- **Rotate an app password / repository access token**: generate a new one in the workspace settings; update the secured Pipelines variable in every consumer that uses it; revoke the old token.
- **Cadence**: at least annually; on personnel change; immediately on any credential exposure incident.

## References

*Related conventions and prior decisions.*

- [ADR-0002](../adrs/0002-git-tag-distribution-for-v1.md) — Git-tag distribution rationale (the source of the `git+ssh://` pin)
- [ADR-0012](../adrs/0012-bitbucket-first-gitlab-later.md) — Bitbucket-first decision
- [ADR-0015](../adrs/0015-three-environment-docker-topology.md) — Docker topology that runs through this CI flow