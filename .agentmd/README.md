---
name: agentmd
summary: Drop-in agent-optimized markdown ruleset plus its lint pipeline. Self-contained — copy this folder into any project to get the same AM.* rules and end-of-turn lint.
scope: Any project that wants agent-optimized markdown discipline.
tags: [agentmd, install, conventions, lint, hook]
---

# agentmd

Self-contained, project-agnostic package for **agent-optimized markdown documentation**: rules, lint, and Claude Code hook integration. Drop this folder into any project to apply the same discipline.

## What's in here

*Files in this folder and what each one does.*

| File | Purpose |
|---|---|
| `conventions.md` | Full spec for agent-optimized markdown (AM.* rules with examples). Stand-alone authoritative source. |
| `CLAUDE-snippet.md` | The agentmd ruleset formatted for insertion into a project's CLAUDE.md. Canonical source for `install.sh`. |
| `install.sh` | Inserts/updates the agentmd section in CLAUDE.md between `<!-- agentmd:start -->` / `<!-- agentmd:end -->` markers. Creates a minimal CLAUDE.md if absent. |
| `settings-snippet.json` | Claude Code hook entries (PostToolUse sentinel + Stop hook) to merge into `.claude/settings.json`. |
| `tools/lint.py` | The AM.* lint script. Project-agnostic; accepts paths as arguments. |
| `tools/stop-hook.sh` | End-of-turn orchestrator. Sentinel-gated, attempt-counter, exempt-file support. Uses `/tmp/agentmd-lint-*-<project-hash>` so multiple projects don't collide. |

## Install in a new project

*Three steps; the install.sh script handles the CLAUDE.md surgery.*

1. **Copy `.agentmd/` into the new project's root**:
   ```bash
   cp -r /path/to/source-project/.agentmd /path/to/new-project/
   chmod +x /path/to/new-project/.agentmd/install.sh
   chmod +x /path/to/new-project/.agentmd/tools/stop-hook.sh
   ```

2. **Run `install.sh`** to insert the agentmd ruleset into CLAUDE.md:
   ```bash
   cd /path/to/new-project
   bash .agentmd/install.sh
   ```
   If CLAUDE.md doesn't exist yet, this creates a minimal one with the agentmd section already wrapped in markers. If CLAUDE.md exists with markers, content between them is replaced. If CLAUDE.md exists without markers, the script prints instructions and exits without modifying.

3. **Merge `settings-snippet.json` into `.claude/settings.json`**:
   Open `.agentmd/settings-snippet.json` and copy the `PostToolUse` and `Stop` hook entries into your project's `.claude/settings.json`, merging with any existing hooks arrays. If `.claude/settings.json` doesn't exist, create one with the snippet's `hooks` object at the top level.

4. **Reload hooks** in Claude Code: run `/hooks` once to pick up the new configuration, or restart the session.

That's it. After this, every Claude Code session in the project enforces AM.* on every `.md` edit at end-of-turn.

## Update agentmd in an existing project

*Re-run install.sh after pulling agentmd changes.*

When you pull a newer version of agentmd into a project (e.g., updated rules in `CLAUDE-snippet.md`), re-run `install.sh`:

```bash
bash .agentmd/install.sh
```

The script substitutes content between the markers in CLAUDE.md, so any project-specific rules outside the markers are preserved.

## Per-file exemptions

*How to suppress lint findings on specific files without disabling the whole lint. Three stackable sources; all unioned.*

The Stop hook stacks three exempt files (each optional; any combination works):

| File | Location | Committed? | Lifetime | Use for |
|---|---|---|---|---|
| `agentmd-exempt-paths` | project root | **yes** (committed) | persistent | team-wide known exemptions (legacy docs, vendor imports) |
| `agentmd-exempt-paths.local` | project root | **no** (gitignored) | persistent (per-developer) | personal "I'm aware, leave me alone" overrides |
| `/tmp/agentmd-lint-exempt-<project-hash>` | `/tmp/` | **no** (volatile) | single session | ad-hoc one-off suppressions |

Each file: one entry per line, `#` comments allowed. Entries are either exact paths (absolute or relative to the exempt-file's directory) **or** glob patterns. Globs use Python's `glob.glob` with `recursive=True`, so `**` matches across directories.

```
# example agentmd-exempt-paths
docs/legacy/**/*.md
vendor/imported.md
/absolute/path/to/one-off.md
```

The `<project-hash>` in the /tmp path is a 12-char SHA-256 of the project root, so multiple Claude sessions in different repos never collide. The PostToolUse sentinel-touch command and the Stop hook compute the hash identically.

When you run the lint manually, pass `--exempt-from` once per file (multiple uses are allowed; results are unioned):

```bash
python3 .agentmd/tools/lint.py . \
  --exempt-from agentmd-exempt-paths \
  --exempt-from agentmd-exempt-paths.local
```

## Running the lint manually

*Useful for CI, pre-commit, or ad-hoc verification.*

```bash
python3 .agentmd/tools/lint.py <path>                   # default mode: PASS/FAIL per check
python3 .agentmd/tools/lint.py <path> --strict          # exit 1 on any failure (CI use)
python3 .agentmd/tools/lint.py <path> --silent          # no output when all checks pass
python3 .agentmd/tools/lint.py <path> --check AM.L      # one check only
python3 .agentmd/tools/lint.py --list                   # list available checks
python3 .agentmd/tools/lint.py <path> --exempt-from FILE  # skip listed paths
```

## Composing with project-specific lints

*agentmd is project-agnostic. Domain-specific rules (e.g., a project corpus) get their own lint that runs alongside.*

Projects often have additional rules beyond AM.* — e.g., the Cyclus project has a `corpus/CONVENTIONS.md` that extends the schema with `name`, `status`, `tags` requirements for idea entries, plus a corpus-specific lint at `corpus/tools/lint-corpus.py`. agentmd doesn't conflict with such extensions; both lints run independently. The corpus lint extends agentmd by adding constraints (never subtracting). If a real override conflict arises, the agent should surface both findings and stop to ask the user (per the "Detail-doc conflict" rule pattern).

To stack two lints at end-of-turn, add a second `Stop` hook entry in `.claude/settings.json` pointing at the project-specific orchestrator script.