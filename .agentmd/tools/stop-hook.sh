#!/bin/bash
# Stop-hook handler for the agentmd lint pipeline.
#
# Project-agnostic. Drop this file (and `lint.py` next to it) into any
# project's `.agentmd/tools/` and wire the matching hook entries into
# `.claude/settings.json` — the script needs no per-project changes.
#
# Reads /tmp/agentmd-lint-pending-<project-hash> sentinel (touched by
# PostToolUse when a `.md` file is edited). When present: runs the agentmd
# lint, applies attempt-counter loop-break, and emits the appropriate JSON
# for Claude Code's Stop hook contract.
#
# State files (each /tmp path is suffixed with a hash of the project root
# to avoid cross-project collisions when multiple Claude sessions run in
# different repos):
#
#   /tmp/agentmd-lint-pending-<hash>   sentinel marker (touched by PostToolUse)
#   /tmp/agentmd-lint-attempts-<hash>  block-attempt counter
#
# Exempt sources (unioned via repeated --exempt-from; each line may be an
# exact path or a glob pattern; ** matches across directories):
#
#   <project-root>/agentmd-exempt-paths        committed, project-wide
#   <project-root>/agentmd-exempt-paths.local  gitignored, per-developer
#   /tmp/agentmd-lint-exempt-<hash>            ad-hoc, session-only
#
# Behavior:
#   - No pending sentinel         → exit 0 silently
#   - Lint clean                  → reset counter, exit 0 silently
#   - Lint dirty + <3 attempts    → emit decision:"block" with findings
#   - Lint dirty + 3rd attempt    → reset counter, downgrade to
#                                   additionalContext (loop-break)
set -e

TOOLS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AGENTMD_ROOT="$(cd "$TOOLS_DIR/.." && pwd)"
PROJECT_ROOT="$(cd "$AGENTMD_ROOT/.." && pwd)"
HASH="$(printf '%s' "$PROJECT_ROOT" | shasum -a 256 | cut -c1-12)"

PENDING="/tmp/agentmd-lint-pending-$HASH"
ATTEMPTS="/tmp/agentmd-lint-attempts-$HASH"

# Three exempt sources, unioned in this order (later doesn't override; lint
# stacks them all via repeated --exempt-from):
#   1. Committed project-wide exemptions (visible to teammates).
#   2. Per-developer local exemptions (gitignored).
#   3. Ad-hoc session exemptions in /tmp (volatile, single-session).
COMMITTED_EXEMPT="$PROJECT_ROOT/agentmd-exempt-paths"
LOCAL_EXEMPT="$PROJECT_ROOT/agentmd-exempt-paths.local"
SESSION_EXEMPT="/tmp/agentmd-lint-exempt-$HASH"

# 1. Gate: only run when a .md file was edited this turn.
if [ ! -f "$PENDING" ]; then
  exit 0
fi
rm -f "$PENDING"

# 2. Stack whichever exempt files exist into repeated --exempt-from flags.
EXEMPT_FLAGS=()
for f in "$COMMITTED_EXEMPT" "$LOCAL_EXEMPT" "$SESSION_EXEMPT"; do
  if [ -f "$f" ]; then
    EXEMPT_FLAGS+=(--exempt-from "$f")
  fi
done

# 3. Run the agentmd lint in --silent mode against the entire project tree.
out=$(python3 "$TOOLS_DIR/lint.py" "$PROJECT_ROOT" --silent "${EXEMPT_FLAGS[@]}" 2>&1)

# 4. Clean state.
if [ -z "$out" ]; then
  rm -f "$ATTEMPTS"
  exit 0
fi

# 5. Dirty state.
attempts=$(cat "$ATTEMPTS" 2>/dev/null || echo 0)
if [ "$attempts" -lt 3 ]; then
  echo $((attempts + 1)) > "$ATTEMPTS"
  jq -n --arg msg "$out" '{decision: "block", reason: $msg}'
else
  rm -f "$ATTEMPTS"
  full="agentmd lint still failing after 3 attempts. Surfacing for review instead of blocking. To suppress specific files, add them (one path per line, globs OK) to one of:\n  $COMMITTED_EXEMPT  (committed, project-wide)\n  $LOCAL_EXEMPT  (gitignored, personal)\n  $SESSION_EXEMPT  (session-only)\n\n$out"
  jq -n --arg msg "$full" '{hookSpecificOutput: {hookEventName: "Stop", additionalContext: $msg}}'
fi