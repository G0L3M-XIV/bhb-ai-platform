---
name: ADR 0007 — PII filter strategy: redact and keep, not hash-and-lose
summary: Free-form text everywhere (audit, logs, traces) passes through a dedicated PiiFilter port that strips PII patterns while preserving the rest of the text. Hashing is reserved for fields with explicit join/dedup use cases — not as the default.
scope: All text emission to durable destinations (audit, logs, traces) across BHB AI products.
tags: [adr, pii, redaction, filter, audit, logging, observability]
---

# ADR 0007 — PII filter strategy: redact and keep, not hash-and-lose

## Status

*Accepted, 2026-05-28.*

Accepted.

## Context

*Customer-written content flows through both products; logging it raw is unsafe (PII exposure); hashing it loses the analytical signal the team explicitly wants for service-improvement learning.*

Initial discussions considered hashing free-form fields (`comment_hash`, `rationale_hash`, etc.) to avoid PII in audit. But the team's hunger for behavioral analytics — *why* did this proposal get rejected? *what* did the user actually edit? — makes hashed content nearly useless.

## Decision

*A dedicated `PiiFilter` provider port applied at every text-emission boundary; free-form text stored as `<field>_redacted` after filtering; hashing reserved for explicit join/dedup use.*

- **PiiFilter** lives in ai-base as a Protocol; default impl is regex-based (covers IBANs, BICs, emails, German phones, StNr/USt-IdNr, postal codes); future impls can substitute (NER, LLM-based).
- **Every audit event field**, **every structlog string**, **every OTel span attribute** passes through `PiiFilter.scrub(text)` before write.
- **Naming**: stripped text fields end in `_redacted`. Hashed fields (rare; for join semantics like `prompt_hash` / `traceback_hash`) end in `_hash`.

## Consequences

*High analytical value from audit data; one filter to improve across the platform; over-redaction acceptable.*

- The audit dataset becomes the team's primary learning instrument — rejection patterns, edit diffs, model rationales all queryable in plain prose.
- One filter implementation governs all PII handling; bug fixes / improvements propagate everywhere.
- Over-redaction (false positives) is preferred to leakage (false negatives) — the filter errs aggressive.

## References

*Related specs, conventions, and prior decisions.*

- ai-base [04-observability](../docs/specs/2026-05-27-ai-base-design/04-observability.md) §Redaction
- ai-base [01-providers](../docs/specs/2026-05-27-ai-base-design/01-providers.md) §PiiFilter
- ADR-0009 (audit pipeline)