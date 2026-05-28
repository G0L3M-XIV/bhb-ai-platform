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