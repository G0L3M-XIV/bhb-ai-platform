---
name: agentmd conventions
summary: Authoritative spec for agent-optimized markdown — frontmatter, predictable section shape, lazy loading, cross-reference discipline. Stand-alone and portable across projects.
scope: Every non-code text artifact in any project that adopts agentmd, plus prose-bearing parts of code (comments, docstrings).
tags: [agentmd, documentation, frontmatter, conventions, section-discipline, lazy-loading]
load-when: when proposing or modifying a text artifact in an agentmd-adopting project
on-conflict: when a project's local rules (e.g., a domain spec like ideas/CONVENTIONS.md) conflict with these rules, stop and ask the user; do not silently choose either side
---

# agentmd conventions

## AM.S Scope and exemptions

*agentmd applies by default to all markdown in the repo. This section lists exemptions and how domain specs declare further ones.*

**Default**: every `*.md` file in the repo is in scope for AM.F (frontmatter), AM.P (predictable shape), AM.L (targeted loading), and AM.A (agent format).

**Explicit exemptions** (frontmatter not required, but AM.A still applies where relevant):

| Exemption | Reason |
|---|---|
| Verbatim external copies (`**/sources/*` and similar) | Files are intentionally preserved as faithful records; adding frontmatter voids evidentiary value. |
| Supplementary files paired with a primary doc (e.g., `examples.md` paired with `description.md`) | The primary doc carries the frontmatter; supplements are loaded transitively. |
| Navigation indexes (`_INDEX.md`) | These are navigation, not content. See AM.N for their shape. |
| Skill files (`.claude/skills/*/SKILL.md`) | Governed by the Claude Code skill convention (platform-required `name` and `description`); agentmd does not apply. |
| External vendor docs (`node_modules/**/*.md`, similar) | Not authored in this repo. |

**Domain extensions**: a domain spec (e.g., `ideas/CONVENTIONS.md`) may declare further exemptions specific to its artifact type. Document the exemption + rationale in the domain spec; agents reading that spec will pick it up.

## AM.F Frontmatter

*The metadata block at the top of every standalone doc. Required, recommended, and conditional fields plus DO/NOT-DO examples.*

Frontmatter is the **pre-load triage layer** — agents inspect it (cheap: `grep` or `Read limit=10`) to decide whether to load the body. Rich, predictable fields cut down on whole-doc reads.

### Field schema

| Field | Status | When to include |
|---|---|---|
| `summary` | required | Always. 1-2 sentences for triage. |
| `tags` | recommended | Almost always. Free-form keywords for grep/embedding surfacing. |
| `scope` | recommended | What the doc applies to. Useful even in descriptive docs; required-in-spirit for prescriptive ones. |
| `name` | conditional | When the display name differs from filename or slug. |
| `related` | conditional | When cross-refs to other docs exist. Omit if empty. |
| `parent` / `load-when` / `on-conflict` | conditional | Detail-docs only. |

`status` is **not** part of the agentmd schema. Git tracks the working-tree version as the current one; "status: current" everywhere is noise. Domain specs may declare their own lifecycle vocabulary as an extension (e.g., the ideas corpus uses `proposed | keep | reject` because rejected ideas stay in the tree as historical record — git deletion would lose them).

Domain specs may extend the schema with additional structured fields (e.g., the ideas corpus adds `phases` for cross-cutting ideas and `merged_into` for rejected-because-folded ideas). Extensions don't override standard fields.

### DO

```yaml
---
name: Logging Conventions
summary: How and when to emit log entries; structured field schema; redaction protocol.
scope: All code in /src that produces log output.
tags: [logging, observability, conventions]
parent: ../CLAUDE.md §3
load-when: when implementing or modifying code
on-conflict: stop and ask (per CLAUDE.md §0.1)
---
```

## AM.P Predictable section shape

*Standalone docs follow a known H2 ordering per doc type. Agents jump to sections by predictable name.*

Each doc type defines its section shape. Agents learn the shape; loading is selective; deviation breaks navigation.

### Detail-docs (this file, logging-conventions.md, testing-conventions.md)

H2 ordering:
1. `## §X.Y <topic>` sections — one per rule or topic, in the order rules appear in CLAUDE.md.
2. `## Defined Terms` — at the bottom.

### Idea-corpus entries (`ideas/<phase>/<slug>/description.md`)

H2 ordering (per `ideas/CONVENTIONS.md`):
1. `## Idea`
2. `## Mechanics`
3. Optional: `## Tradeoffs`, `## Open questions`, `## Variants`, `## Alternatives considered`, etc.

### Skill files (`.claude/skills/*/SKILL.md`)

Per skill convention: `## When to use`, `## Procedure`, etc.

### Other docs

Top-level READMEs, plans, and specs may define their own shape. Document the shape in the doc's first section or in a parent spec.

## AM.L Targeted loading

*Every doc supports section-level navigation. TLDRs, size cap, and coupling rules.*

### Section TLDR — always required

Every H2 starts with a 1-line italic TLDR stating what the section covers. Agents scan TLDRs to decide whether to load the section body.

### Size cap — > 1000 lines is forbidden

A single doc may not exceed ~1000 lines. Past that, split into a folder-of-files with an `_INDEX.md` (per AM.N).

If sections cross-reference each other tightly, declare the relationship via `related:` in each split doc's frontmatter — coupling is not a reason to keep a monolith.

## AM.C Self-contained sections

*Each H2 reads in isolation; dependencies are stated explicitly so a section-only Read still works.*

AM.R loads single sections by `offset`/`limit`. A section that says "as discussed above" leaves a section-reader stranded.

DO:

```markdown
## §3.2 Token rotation

*Tokens rotate every 12 hours via the scheduled rotator.*

Rotation logs error paths per R3.E. Tokens older than 24h fail validation.
```

(Self-contained: the dependency on R3.E is named with a bare rule ID — greppable in the same file per AM.K. A reader who loaded only §3.2 still gets the picture.)

NOT DO:

```markdown
## §3.2 Token rotation

As discussed above, rotation needs error logging. Tokens older than 24h fail validation.
```

(A section-only Read finds no anchor for "discussed above" — must guess or re-Read more of the file.)

## AM.R Read discipline

*Agent workflow for loading docs economically — section-targeted Reads first, no redundant re-Reads.*

### Workflow

For any doc in the 200–1000 line range:

1. **Triage** — Read the frontmatter (`Read <path> limit=10` or `grep "^summary:" <path>`). Decide relevance from `summary`, `tags`, `scope`.
2. **Map** — list section headers (`grep "^## " <path>`).
3. **Skim** — read each section's italic TLDR (`grep -A 2 "^## " <path>`). Pick which sections matter.
4. **Load** — `Read <path> offset=<section-start> limit=<section-len>` for those sections only.

Depends on AM.F (frontmatter), AM.P (predictable shape), AM.L (section TLDRs).

### Re-Read discipline

Once a file's content is in conversation context, don't Read it again. Work from what's already loaded.

**Exceptions** that justify re-Reading:

- File was modified externally (user edit, another tool).
- Context compaction has summarized the earlier Read result; precise content is no longer available.

When re-Reading is justified, use the smallest `offset`/`limit` that covers the needed content.

DO: target the section, Read once, work from context.
NOT DO: load whole docs by default; re-Read "to be sure"; load a wide range when a 30-line section would do.

**Section size**: keep sections ≤ 200 lines so a single targeted Read covers one concept (extends AM.L's 1000-line doc cap).

## AM.N Navigation indexes

*Collections of related docs get an `_INDEX.md` listing members with one-line summaries.*

When a folder contains a group of related docs (a cluster, a detail-doc set, a plan series), add an `_INDEX.md`:

- No frontmatter (it's navigation, not content).
- First line is a `# heading` with the collection's display name.
- Brief intro paragraph naming what binds the members.
- List of members: each as `` - `<member-name>` — <summary lifted from member's frontmatter> ``.
- Optional sub-section for cross-references to docs in other collections.

Maintenance: when a member is added or removed, update the `_INDEX.md`. Drift produces stale navigation.

## AM.W WHEN / DO / SKIP triggers

*Prescriptive rules state activation, action, and exceptions explicitly.*

DO:

```markdown
- **WHEN**: a function makes an external HTTP call.
- **DO**: log before with `method`, `url`, `correlation_id`; log after with `status`, `latency_ms`.
- **SKIP**: health-check pings to known-internal endpoints.
```

NOT DO:

```markdown
- Always log HTTP calls.
```

(What counts? what's logged? are there exceptions?)

## AM.D Defined-terms block

*Definitions of any vocabulary a reader could reasonably interpret two ways.*

The block lives at the bottom of the doc (or top, for short docs).

DO:

```markdown
## Defined Terms

- **handler** — a function bound to an HTTP route or message-queue topic.
- **idempotent** — safe to retry without duplicate observable side effects.
```

NOT DO: scattering definitions in prose, or assuming "you know what we mean."

## AM.K Cross-references

*Cross-doc references use markdown links; intra-doc rule and §-IDs may be bare.*

DO (cross-doc — always linked):

```markdown
See [the auth detail-doc §2.1](docs/auth-conventions.md) for the exemption table.
```

DO (intra-doc — bare IDs are greppable):

```markdown
The error-logging requirement (R3.E) applies to rotation. The defined term *correlation ID* lives in §5.
```

NOT DO:

```markdown
See `docs/auth-conventions.md` for details.    (bare path — not a link)
As covered above, tokens rotate every 12h.    (no anchor anywhere)
For more, see "the other doc".                (no path, no anchor)
```

## AM.X Examples per rule

*Every prescriptive rule pairs with at least one DO and one NOT-DO example.*

Synthetic-but-realistic; do not pin to specific real files (which churn).

DO: this very document.
NOT DO: a rules document with no examples and only abstract prose.

## Code comments and docstrings

*agentmd applies inside code, too — specifically to comments that explain non-obvious behavior, constraints, or workarounds.*

DO (inline comment):

```python
# WHEN tenant_id is None: skip enrichment (handled later at the API boundary).
# Reason: enrichment requires tenant config, loaded only after auth completes.
```

NOT DO:

```python
# skip if no tenant
```

DO (docstring):

```python
def charge_invoice(invoice_id: str, retry: int = 0) -> ChargeResult:
    """Charge an invoice via the payment provider.

    Triggers: billing scheduler; manual retry endpoint.
    Idempotent: retrying with the same invoice_id is a no-op (provider-handled).
    Failure modes: provider 5xx → retry up to 3 times; 4xx → fail and emit alert.
    """
```

NOT DO:

```python
def charge_invoice(invoice_id, retry=0):
    """Charges an invoice."""
```

## Edge cases

*Specific artifact types with conventions that diverge from the standard frontmatter shape.*

- **Commit messages** — frontmatter N/A. Use WHEN/DO/SKIP framing in the body when the change is prescriptive ("When deploying: run migration X first").
- **PR descriptions** — sections: `Summary`, `Test plan`, `Risk` (what could break, what's mitigated).
- **README** — frontmatter required (AM.F applies). Top-of-file declares purpose, primary entry point, and where each rule-section's detail-doc lives.
- **Skill files** (`.claude/skills/*/SKILL.md`) — **fully exempt from agentmd** (see exemptions in AM.S). Governed by the Claude Code skill convention: platform-required `name` (slug) and `description` (1-2 sentences for skill discovery). Section shape per skill convention. Do not add agentmd frontmatter fields or H2 TLDRs to skill files — the platform tooling is the spec, not agentmd.
- **Supplementary files** (e.g., `examples.md` paired with `description.md`) — no frontmatter; the primary doc carries it.
- **`_INDEX.md`** — no frontmatter (AM.N).
- **`sources/<file>`** — verbatim external copies; never modify.

## Defined Terms

*Canonical definitions for vocabulary used in this file.*

- **standalone document** — a file whose primary purpose is documentation (markdown anywhere in the repo that isn't a supplementary file, navigation index, or verbatim copy).
- **domain spec** — a project-internal spec that governs a specific artifact type (e.g., `ideas/CONVENTIONS.md` governs the ideas corpus). May extend or exempt parts of agentmd within its scope.
- **detail-doc** — a standalone document that elaborates a CLAUDE.md section.
- **supplementary file** — a markdown file paired with a primary doc, intended to be loaded transitively (e.g., `examples.md` next to `description.md`).
- **navigation index** — `_INDEX.md` in a folder of related docs; lists members with one-line summaries.
- **prose-bearing** — contains natural-language text intended to communicate meaning to a human or agent (vs. pure data/configuration values).