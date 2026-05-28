#!/bin/bash
# install or update the agentmd ruleset in this project's CLAUDE.md.
#
# Usage:
#   bash .agentmd/install.sh
#
# Behavior:
#   - If CLAUDE.md does not exist, creates a minimal one containing
#     the agentmd ruleset wrapped in <!-- agentmd:start --> / <!-- agentmd:end --> markers.
#   - If CLAUDE.md exists and contains both markers, replaces content between them
#     with the current contents of .agentmd/CLAUDE-snippet.md.
#   - If CLAUDE.md exists but lacks markers, prints instructions and exits without
#     modifying anything.
#
# Re-run this script after pulling agentmd updates to re-apply the snippet
# into CLAUDE.md.
set -e

AGENTMD_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$AGENTMD_DIR/.." && pwd)"
CLAUDE_MD="$PROJECT_ROOT/CLAUDE.md"
SNIPPET="$AGENTMD_DIR/CLAUDE-snippet.md"

START_MARKER='<!-- agentmd:start -->'
END_MARKER='<!-- agentmd:end -->'

if [ ! -f "$SNIPPET" ]; then
  echo "ERROR: snippet not found at $SNIPPET" >&2
  exit 1
fi

# Case 1: CLAUDE.md absent → create minimal scaffold with markers + snippet.
if [ ! -f "$CLAUDE_MD" ]; then
  echo "CLAUDE.md not found; creating minimal scaffold at $CLAUDE_MD"
  PROJECT_BASENAME="$(basename "$PROJECT_ROOT")"
  {
    echo "---"
    echo "name: ${PROJECT_BASENAME} project rules"
    echo "summary: Top-level rules for AI agents in this repo. Includes the agentmd ruleset for agent-optimized markdown; extend below the markers with project-specific rules."
    echo "scope: All work in this repo by AI agents."
    echo "tags: [rules, agentmd]"
    echo "---"
    echo
    echo "# ${PROJECT_BASENAME} project rules"
    echo
    echo "## Agent-optimized markdown documentation"
    echo
    echo "$START_MARKER"
    cat "$SNIPPET"
    echo "$END_MARKER"
    echo
    echo "<!-- Add project-specific rule sections below this comment. -->"
  } > "$CLAUDE_MD"
  echo "Done. Open $CLAUDE_MD and extend with project-specific rules as needed."
  exit 0
fi

# Case 2: CLAUDE.md exists but lacks markers → instruct user.
if ! grep -qF "$START_MARKER" "$CLAUDE_MD" || ! grep -qF "$END_MARKER" "$CLAUDE_MD"; then
  cat >&2 <<EOF
ERROR: $CLAUDE_MD exists but does not contain the agentmd markers.

To install the agentmd section, add this block somewhere in CLAUDE.md
(typically as a top-level H2 like '## Agent-optimized documentation'):

  $START_MARKER
  $END_MARKER

Then re-run: bash .agentmd/install.sh
EOF
  exit 1
fi

# Case 3: CLAUDE.md exists with markers → replace content between them.
TMP="$(mktemp)"
python3 - "$CLAUDE_MD" "$SNIPPET" "$START_MARKER" "$END_MARKER" > "$TMP" <<'PY'
import sys
claude_path, snippet_path, start, end = sys.argv[1:5]
text = open(claude_path).read()
snippet = open(snippet_path).read()
if not snippet.endswith("\n"):
    snippet += "\n"
s = text.find(start)
e = text.find(end)
if s < 0 or e < 0 or e < s:
    sys.stderr.write("markers found by grep but not by python; aborting\n")
    sys.exit(2)
new = text[: s + len(start)] + "\n" + snippet + text[e:]
sys.stdout.write(new)
PY
mv "$TMP" "$CLAUDE_MD"
echo "Updated $CLAUDE_MD between agentmd markers."