#!/usr/bin/env bash
# sync-standards.sh — vendor platform-managed standards into a consumer repo.
#
# Copies CLAUDE.md, .agentmd/, and the §3/§4 detail-docs from this platform
# repo into a consumer repo. The platform repo has itself vendored these from
# agentmd at a pinned tag (Model X — platform mediates the agentmd sync).
#
# v0.1.0 — bootstrap version. Refuses to clobber non-empty project-extras
# content in the consumer's CLAUDE.md; auto-preservation lands in v0.2.
#
# Usage:
#   bash tooling/sync-standards.sh <consumer-repo-path>
set -e

PLATFORM_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONSUMER="${1:-}"

if [ -z "$CONSUMER" ] || [ ! -d "$CONSUMER" ]; then
  echo "Usage: $0 <consumer-repo-path>" >&2
  exit 1
fi

# If the consumer's CLAUDE.md has non-empty project-extras content, refuse —
# v0.1 does not auto-preserve. Operator should back up and re-merge manually.
if [ -f "$CONSUMER/CLAUDE.md" ]; then
  EXTRAS=$(awk '
    /<!-- project-extras:start -->/{flag=1;next}
    /<!-- project-extras:end -->/{flag=0}
    flag {print}
  ' "$CONSUMER/CLAUDE.md" | grep -v '^[[:space:]]*$' || true)
  if [ -n "$EXTRAS" ]; then
    echo "ERROR: $CONSUMER/CLAUDE.md has non-empty project-extras content." >&2
    echo "       v0.1 sync would overwrite it. Back up, then re-apply after sync, or wait for v0.2." >&2
    exit 2
  fi
fi

# Copy vendored standards into the consumer.
cp "$PLATFORM_ROOT/CLAUDE.md" "$CONSUMER/CLAUDE.md"
mkdir -p "$CONSUMER/.agentmd"
rsync -a --delete "$PLATFORM_ROOT/.agentmd/" "$CONSUMER/.agentmd/"
mkdir -p "$CONSUMER/docs"
cp "$PLATFORM_ROOT/docs/logging-conventions.md" "$CONSUMER/docs/logging-conventions.md"
cp "$PLATFORM_ROOT/docs/testing-conventions.md" "$CONSUMER/docs/testing-conventions.md"

# Make scripts executable in case the cp dropped flags.
chmod +x "$CONSUMER/.agentmd/install.sh" "$CONSUMER/.agentmd/tools/stop-hook.sh" 2>/dev/null || true

# Re-run the consumer's own install.sh so the §2 marker block in CLAUDE.md
# stays in sync with the snippet. install.sh is idempotent.
bash "$CONSUMER/.agentmd/install.sh"

echo "Synced platform standards into: $CONSUMER"