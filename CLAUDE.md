---
name: Project Rules
summary: Top-level rules for AI agents in this repo — clarification (§1), agent-optimized docs (§2), logging (§3), testing (§4). User instructions take precedence; non-negotiables in §0.
scope: All work in this repo by AI agents. Humans adapt to the agent-optimized format defined by agentmd.
tags: [rules, project-conventions, clarification, agent-docs, logging, testing, tdd]
triggers:
  §1: at the start of every user task
  §2: when proposing a text artifact for approval (not exploratory sketches)
  §3: when implementing or modifying code
  §4: when changing behavior of code
detail-docs:
  §2: .agentmd/conventions.md
  §3: docs/logging-conventions.md
  §4: docs/testing-conventions.md
---

# Project Rules

## §0 Precedence and Overrides

*Two rule classes — non-negotiable and negotiable — and the waiver protocol for each.*

### Non-negotiable rules

These rules cannot be waived under any circumstance. The only path to change them is to update this file.

- **AM.\*** — agent-optimized format for all text artifacts.
- **R3.E** — error paths must always log.
- **R4.T** — tests precede implementation.

**R0.W (Refuse non-negotiable waiver)** — if the user instructs a waiver of a non-negotiable rule, surface the conflict and refuse.

### Negotiable rules

All other rules in this file are negotiable.

- **R0.S (Waiver scope)** — a waiver is valid for **one use** of the rule. It does not propagate to other rules, other uses of the same rule, or future turns.

## §0.1 Blocking Conditions

*Conditions that require the agent to halt and ask before proceeding. Refusal cases live in §0.*

- **R1.W** — start of any task → ask clarifying questions.
- **R3.K** — before adding a log statement → ask which parameters need redaction or omission.
- **R3.C** — no project correlation/request ID infrastructure → ask before introducing one.
- **R3.L** — no project logger (greenfield) → propose a choice based on language/stack, ask for confirmation.
- **R4.T.2** — failing test written but not yet verified by user → ask user to verify and confirm before implementing.
- **R4.X** — claim of exemption from coverage → ask for explicit confirmation.
- **R4.I** — 100% unreachable → stop, ask before lowering the bar.
- **Detail-doc conflict** — CLAUDE.md and a detail-doc disagree → stop and ask; do not pick a side.

## §1 Socratic Clarification

*When and how to ask clarifying questions before taking action.*

- **R1.W (When)** — every task.
- **R1.A (Ask)** — ask clarifying questions before proposing or writing code. State explicitly: assumptions, requirements, constraints.
- **R1.F (Format)** — structured question tool (e.g., AskUserQuestion) when choices are discrete; prose for genuinely open questions.
- **R1.E (End)** — only on a *go-equivalent*. Presenting a plan is not consent.

## §2 Docs Optimized for Agents

<!-- agentmd:start -->
*Frontmatter for triage, section discipline for navigation, agent-readable shape throughout.*

- **AM.S (Scope)** — applies by default to **every markdown file in the repo**. Explicit exemptions:
  - Verbatim external copies (e.g., `**/sources/*` — modifying voids evidentiary value).
  - Supplementary files paired with a primary doc (e.g., an idea's `examples.md` paired with `description.md`; frontmatter lives on the primary).
  - Navigation indexes (`_INDEX.md` — has its own shape per AM.N).
  - **Skill files** (`.claude/skills/*/SKILL.md`) — governed by the Claude Code skill convention (platform-required `name` and `description` frontmatter; section shape per skill convention). agentmd does not apply.
  - External vendor docs (`node_modules/**/*.md`, similar).

  Domain specs (e.g., a project's `<corpus>/CONVENTIONS.md`) may declare further exemptions specific to their artifact type. Document any extension in that spec.
- **AM.F (Frontmatter)** — declare metadata at the top of every standalone doc.
  - **Required**: `summary` (1-2 sentences for triage).
  - **Recommended**: `tags` (free-form keywords for grep/embedding surfacing); `scope` (what the doc applies to — useful even in descriptive docs).
  - **Conditional**: `name` (when display name ≠ filename or slug); `related` (when cross-refs exist); `parent`, `load-when`, `on-conflict` (detail-docs only).
  - Domain specs may extend the schema with additional structured fields. Extensions don't override standard fields.
- **AM.P (Predictable section shape)** — standalone docs follow a predictable H2 ordering per doc type. Always required. Detail-docs use the section pattern in `.agentmd/conventions.md`; skill files follow the skill convention.
- **AM.H (Heading specificity)** — H2 and H3 names state what the section covers, specifically. Forbidden generic headings: "Overview", "Introduction", "Background", "Notes", "Misc", "Other", "Information", "Details".
- **AM.L (Targeted loading)** — every doc supports section-level navigation.
  - **Always required**: H2-level sections + 1-line italic TLDR at the start of each H2 stating what the section covers.
  - **> 1000 lines is forbidden** — split into a folder-of-files with an `_INDEX.md` (per AM.N). Big monoliths are not allowed regardless of how tightly the sections are coupled.
  - **Coupling between split docs**: declare via `related:` in frontmatter — don't reach for a monolith because sections cross-reference.
- **AM.C (Self-contained sections)** — each H2 reads on its own. Dependencies are stated explicitly: cross-doc via `[name](path#anchor)` link; intra-doc via bare rule ID (`R3.C`) or §-ID (`§5`) — both greppable in the same file. Forbidden: "as discussed above" without any anchor.
- **AM.R (Read discipline)** — agents load economically:
  - Read targeted sections (`offset`/`limit`) when only a section is needed; don't load whole docs by default.
  - Don't re-Read what's already in conversation context. Trust the harness's `"file state is current"` hints after Edit.
  - Re-Read only after external modification or after context compaction summarized the earlier Read.
- **AM.N (Navigation indexes)** — collections of related docs get an `_INDEX.md` listing members with one-line summaries lifted from each member's `summary:` field. `_INDEX.md` has no frontmatter (navigation, not content).
- **AM.D (Defined terms)** — block for any fuzzy vocabulary.
- **AM.E (Inline emphasis)** — consistent semantics: **bold** for rule IDs (`**AM.X**`) and file/section names; *italic* for defined terms (paired with AM.D); `inline code` for paths, identifiers, syntax; fenced code blocks for multi-line code or examples.
- **AM.M (Markdown for source)** — source carries data and semantic intent, not visual decoration.
  - **Always**: headings, lists, tables, code blocks, links, **bold**, *italic*, `inline code`.
  - **Semantic markers**: GFM alerts (`> [!NOTE]`, `> [!WARNING]`, etc.), footnotes (`[^1]`) — encode meaning the agent and the presentation pipeline can both act on.
  - **Data blocks**: fenced code blocks like ` ```mermaid ` or ` ```dot ` if the pipeline renders them.
  - **Forbidden**: raw HTML embeds (`<details>`, `<iframe>`, `<div>`); decorative emoji clusters; ASCII art used as decoration (ASCII art *as* a diagram is fine).
- **AM.K (Cross-references)** — link external references; intra-doc rule/§-IDs may be bare.
  - **Cross-doc**: `[descriptive name](path)` or `[name](path#anchor)`. No bare paths, no unlinked prose.
  - **Intra-doc**: bare `R3.C`, `§0.1`, `§2.4` — greppable in the same file.
  - **Forbidden everywhere**: "see above" / "covered earlier" / unanchored prose.
- **AM.W (WHEN/DO/SKIP triggers)** — prescriptive rules state activation, action, and exceptions explicitly. (See AM.X for examples.)
- **AM.X (Examples)** — concrete do-this / not-this examples for prescriptive rules, EXCEPT rules that:
  - specify an explicit allow/deny list (e.g., "Forbidden: Overview, Introduction, …"), OR
  - name specific syntax (e.g., `[name](path#anchor)`), OR
  - reference a well-known standard (e.g., GFM alerts, standard markdown emphasis).

  Examples may live in the linked detail-doc.
- **DETAIL** — [.agentmd/conventions.md](.agentmd/conventions.md).
<!-- agentmd:end -->

*Non-negotiable per §0. Project-specific extensions (e.g., a project's domain conventions) live in their own domain spec files. The rules above are managed by `.agentmd/install.sh` — re-run that script to pull updates from `.agentmd/CLAUDE-snippet.md`.*

## §3 Log Every Significant Step

*What to log (entry/exit, I/O, branches, errors), with the project's logger and correlation ID. Halt-and-ask before introducing logging infrastructure.*

- **R3.F (Functions)** — log entry and exit of public functions/methods, with *key inputs* on entry and outcome on exit.
- **R3.I (I/O)** — log before and after every I/O boundary (DB, network, filesystem, external APIs).
- **R3.B (Branches)** — log every *significant branch*.
- **R3.E (Errors)** — log every error path at error level with structured context: exception, inputs, state, *correlation ID*. No silent failures.
- **R3.L (Logger)** — use the project's existing logger; do not introduce a new logging stack. If the project has none, propose a choice based on language/stack and ask.
- **R3.K (Redaction)** — before adding any log statement, ask which parameters require redaction or omission.
- **R3.C (Correlation)** — use the project's existing correlation/request/trace ID infrastructure. If none exists, ask before introducing one.
- **DETAIL** — [docs/logging-conventions.md](docs/logging-conventions.md).

## §4 100% Test Coverage on New/Changed Code

*Strict TDD; meaningful behavioral assertions; explicit exemption protocol when coverage is genuinely infeasible.*

- **R4.M.1 (Coverage)** — branch coverage on all new/changed code, verifiable by tooling.
- **R4.M.2 (Assertion quality)** — every test makes a *meaningful behavioral assertion*.
- **R4.T (TDD order)** — strict TDD:
  - **R4.T.1** — write failing test.
  - **R4.T.2** — confirm it fails because of missing implementation; user verifies and confirms the test before R4.T.3.
  - **R4.T.3** — implement until the test passes.
  - **R4.T.4** — refactor.
- **R4.X (Exemptions)** — none by default. Any claim of exemption requires explicit human confirmation before tests are skipped or written.
- **R4.I (Infeasibility)** — when 100% is genuinely unreachable due to an *untestable external system*, stop and ask. Do not silently lower the bar.
- **DETAIL** — [docs/testing-conventions.md](docs/testing-conventions.md).

## §5 Defined Terms

*Canonical definitions for vocabulary used elsewhere in this file.*

- **go-equivalent** — any unambiguous affirmative directive to act: "go", "proceed", "do it", "apply", "yes", "approved", "✓". Soft signals ("sounds good", "interesting", "makes sense", "🤔") do **not** count.
- **key inputs** — every parameter passed to the function.
- **significant branch** — a branch that changes observable behavior or downstream calls. Pure formatting and local-computation branches are not significant.
- **correlation ID** — the project's existing correlation/request/trace ID (per R3.C).
- **meaningful behavioral assertion** — an assertion that (a) checks observable outcome, (b) references the requirement under test, and (c) covers all failure-path types (invalid input, error condition, edge value).
- **untestable external system** — an external dependency with no test double available AND for which mocking would invalidate the test's purpose.

## §6 Project-Specific Rules

*Project-specific rules added by the adopting project. Content between the project-extras markers below is preserved across agentmd syncs; everything else in this file is canonical agentmd content and is overwritten on sync.*

<!-- project-extras:start -->

*Rules specific to working in `bhb-ai-platform` (this meta-repo). Consumer products have their own §6 with the cross-cutting BHB AI rules; here the focus is on the integrity of standards, ADRs, schemas, and tooling.*

### R6.A (ADR immutability)

- ADRs in `adrs/` are **append-only**. Editing an accepted ADR is forbidden; a decision is changed by writing a new ADR that supersedes the prior one (and recording `supersedes:` / `superseded-by:` in frontmatter).
- **Why:** decision history is the only audit trail for *why* the architecture is shaped this way; editing it destroys the trail.

### R6.S (Schema versioning)

- Cross-repo JSON Schemas under `schemas/` are versioned by filename (`audit-event-v1.json`, `audit-event-v2.json`, …). A breaking change is a new file, never an in-place edit to a published version.
- **Why:** consumers pin to a schema version (or a platform tag that pins it); silent edits break consumers.

### R6.T (Tooling stability)

- Scripts in `tooling/` are consumed by sibling repos. Breaking changes require a platform tag bump and a CHANGELOG entry; flag-name changes are breaking.
- **How to apply:** treat `sync-standards.sh`, `rewrite-spec-links.py`, and `ci/*.sh` as a public contract.

### R6.V (Vendored standards drift)

- `CLAUDE.md`, `.agentmd/`, and `docs/{logging,testing}-conventions.md` in this repo are vendored from [agentmd](https://bitbucket.org/buchhaltungsbutler/agentmd/src/v0.1.0/) at a pinned tag. Do not edit them directly here — fix upstream in agentmd, bump the pinned tag, and re-vendor via `.agentmd/install.sh`.
- **Why:** edits here are silently overwritten on the next agentmd sync, masking the real fix.

<!-- project-extras:end -->