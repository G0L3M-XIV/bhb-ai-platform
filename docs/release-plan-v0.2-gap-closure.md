---
name: BHB AI release plan v0.2 — gap-closure checklist
summary: Actionable checklist of information gaps found in release-plan-v0.2.md after cross-repo verification against all 7 repos' ROADMAPs, ADRs, and specs. Each item has a stable ID, fix action, target location, and severity. Drives the next revision of the release plan.
scope: The v0.2 release plan and the docs it coordinates; companion to release-plan-v0.2.md. Not a decision-of-record — a working punch-list.
tags: [release-plan, v0.2, gap-analysis, checklist, cross-repo, definition-of-done]
related:
  - release-plan-v0.2.md
---

# v0.2 release plan — gap-closure checklist

Companion punch-list to [release-plan-v0.2.md](release-plan-v0.2.md). Each gap was verified by reading the source ROADMAPs, ADRs, and specs across all 7 repos — not inferred from the plan alone. Items are grouped by severity. IDs (`G1`…`G16`) are stable for cross-referencing in PRs.

Severity legend: **BLOCKING** = close before the relevant v0.2 work can correctly start or before staging deploy; **IN-CYCLE** = close during v0.2, not a hard prerequisite; **RECONCILE** = a cross-doc inconsistency to fix regardless of v0.2 scope.

## How to use this checklist

*Each item states the gap, the concrete fix, where the fix lands, and severity — work top-down within each severity band.*

- Check an item only when the fix has landed in the named target doc(s), not when merely agreed.
- Items touching an ADR are flagged: ADRs are append-only (R6.A), so the fix is a *new superseding ADR*, never an edit.
- "Lands in" names the canonical home; the release plan then links it rather than duplicating.

## Blocking gaps — close before v0.2 dev or staging deploy

*The five-plus items without which v0.2 either can't be planned, can't deploy, or can't be declared done.*

- [ ] **G1 — Timeline & capacity.** No repo carries dates, durations, effort sizing, or team-size assumptions; the only effort figure anywhere is "~½ day SRE" for the v0.3 account migration. **Fix:** add a target window for `v0.2.0`, rough per-track sizing, and the team-capacity assumption that makes the parallel tracks real. **Lands in:** release plan, new "Timeline & capacity" H2. **Severity:** BLOCKING (planning).
- [ ] **G2 — Named owners.** No `CODEOWNERS`, no per-milestone owners — only team-scoped roles. Cost alarm, secrets population, and the env-var lint are all unowned. **Fix:** assign an owner per critical-path step + per parallel track; add `CODEOWNERS` to each repo. **Lands in:** release plan owners table + per-repo `CODEOWNERS`. **Severity:** BLOCKING (planning).
- [ ] **G3 — Cross-repo E2E acceptance gate / Definition of Done.** Goal is "Docker-deployable end to end," but nothing validates the full path (`assistant → ai-base → Bedrock → audit/KB`) as a release gate. Building blocks exist and can be composed: infra's post-migration verification checklist (`bhb-ai-infra .../06-single-to-two-account-migration.md:119-130`), kb-pipeline's 24h going-live checklist (`bhb-ai-kb-pipeline .../06-onboarding-a-new-source.md:177-192`), assistant's "can serve a turn" readiness probe. **Fix:** write a cross-repo v0.2 Definition of Done + a staging E2E smoke checklist; cite it as the release exit gate. **Lands in:** release plan, new "Definition of done & E2E acceptance" H2. **Severity:** BLOCKING (release exit).
- [ ] **G4 — AWS account existence.** Single-account is assumed to exist; no pre-work step creates/confirms it (two-account split is explicitly v0.3). **Fix:** add "Confirm/provision the AWS account (single-account, eu-central-1)" as pre-work item zero. **Lands in:** release plan pre-work checklist. **Severity:** BLOCKING (before any infra apply).
- [ ] **G5 — Secrets population workflow.** Infra creates Secrets Manager **slots only**; values are "populated out-of-band" with no runbook (`bhb-ai-infra .../00-overview.md:28`). Affects BHB gateway transport creds, the agent-assist JWT public key, the Slack webhook. **Fix:** write a "who/when/how populates each secret" runbook with a per-secret table. **Lands in:** `bhb-ai-infra` ops runbook; release plan links it + adds a pre-work item. **Severity:** BLOCKING (before staging deploy).
- [ ] **G6 — RestBhbGateway endpoint URL + upstream proxy/mediator.** The no-credentials boundary is well-specified (app holds no BHB creds, supplies only `scope.api_key`; transport auth injected upstream — `bhb-ai-base .../01-providers.md:156-182`), but (a) the endpoint URL env var is absent from the Settings schema / env-var contract, and (b) the "upstream proxy/mediator" that injects transport auth is referenced but never specified, owned, or scheduled. **Fix:** add the gateway endpoint env var to the runtime-environment-contract; write a short spec (or ADR) for the proxy/mediator component with an owner and v0.2-vs-later scope decision. **Lands in:** [runtime-environment-contract](standards/runtime-environment-contract.md) + new spec/ADR. **Severity:** BLOCKING (production path). *(May need a new ADR — R6.A.)*

## In-cycle gaps — documented design, incomplete edge

*Items where the design exists but a real hole remains; safe to close during v0.2 rather than before it.*

- [ ] **G7 — Release-tag gate mechanics.** Coverage is enforced (`fail_under = 100` per repo; testing-conventions R4.M.1), but `python-quality.sh` is a stub deferred to v0.2 and no rule ties passing CI/coverage to tag eligibility (tag pipelines run only AM.* lint today). **Fix:** wire `python-quality.sh` into each consumer pipeline and document "tag is allowed only on green CI + 100% diff coverage." **Lands in:** `bhb-ai-platform/ci/` + each repo's `bitbucket-pipelines.yml`; note the rule in [testing-conventions](docs/testing-conventions.md). **Severity:** IN-CYCLE.
- [ ] **G8 — KB initial backfill.** First ingestion is the nightly full replay with `since=datetime.min`; per-connector 24h staging exists. Missing: a one-time backfill/bulk-load + load-test stage, and an answer to "is there existing Confluence content to migrate." **Fix:** add a first-crawl/backfill step + a load-test note to the connector going-live flow. **Lands in:** `bhb-ai-kb-pipeline .../05-reindex-strategies.md` or `06-onboarding-a-new-source.md`. **Severity:** IN-CYCLE.
- [ ] **G9 — Cost alarm ownership.** Thresholds defined and wired (`modules/observability` → SNS → email+Slack; action = "consider Ollama fallback B"). Missing: owner, Slack channel (TBD), escalation runbook, and the trigger criteria + timeline for implementing fallback B (today a `NotImplementedError` stub). **Fix:** name the owner, pin the Slack channel, write the alarm-response runbook, state the fallback-B decision rule. **Lands in:** `bhb-ai-infra .../03-bedrock-and-kb.md` + ops runbook. **Severity:** IN-CYCLE.
- [ ] **G10 — Infra-apply rollback runbook.** Deployment rollback (re-apply previous SHA) and account-migration rollback are documented; a bad *infra* apply (VPC/ECS) has none, and the formal rollback runbook is itself deferred to v0.2. **Fix:** write the infra-apply rollback runbook (permissions table + audit trail). **Lands in:** `bhb-ai-infra .../02-ecs-and-deployment.md` or a dedicated runbook. **Severity:** IN-CYCLE.
- [ ] **G11 — M6b calibration targets.** The re-tune protocol and done-criterion are fully specified (`bhb-agent-assist ROADMAP:38-47`), but no calibration-set size or MRR/nDCG target is committed for v0.2. **Fix:** commit a minimum calibration-set size and the metric thresholds the candidate config must beat. **Lands in:** `bhb-agent-assist ROADMAP.md` / `03-retrieval-and-m6b.md`. **Severity:** IN-CYCLE.
- [ ] **G12 — Platform's own v0.2 deliverables.** The three-place env-var lint is mentioned (release-plan:97) with a `tooling/` placeholder, but it's not in "What v0.2 delivers," not sequenced on the critical path, and unowned; platform has no `ROADMAP.md`. **Fix:** add a `bhb-ai-platform v0.2` bullet to the deliverables section (env-var lint + `python-quality.sh`), sequence the lint, assign an owner; consider a platform `ROADMAP.md`. **Lands in:** release plan deliverables + critical path. **Severity:** IN-CYCLE.

## Cross-doc inconsistencies — reconcile regardless of scope

*Contradictions between the plan and source-of-record docs; fixing these is correctness, not new scope.*

- [ ] **G13 — Model version conflict.** Release plan says "Claude 3.5 Sonnet" (lines 41, 86); ADR-0005 says "Claude Sonnet 4.6 (or later)." **Fix:** decide the actual target model; if the decision differs from ADR-0005, write a new superseding ADR (do not edit it — R6.A); then align the release plan. **Lands in:** new ADR + release plan. **Severity:** RECONCILE.
- [ ] **G14 — Bedrock region availability unverified.** eu-central-1 is chosen with an assume-then-verify step (`aws bedrock list-foundation-models`), but nothing confirms both models are offered there. **Fix:** add a risk-table row + make the verify command an explicit pre-work checklist item. **Lands in:** release plan risk table + pre-work. **Severity:** RECONCILE.
- [ ] **G15 — Currency mismatch.** Release plan says €500/mo; infra spec says $500 staging / $5000 prod. **Fix:** pick one currency and make all three references consistent. **Lands in:** release plan + `bhb-ai-infra .../03-bedrock-and-kb.md`. **Severity:** RECONCILE.
- [ ] **G16 — Stale historical BHB gateway design.** A historical platform doc still describes `bhb_username`/`bhb_password` Basic auth in `UserContext`, contradicting the current "app holds no BHB credentials" design. **Fix:** add a "Superseded" footer/marker pointing to the current ai-base provider spec. **Lands in:** `bhb-ai-platform/docs/historical/.../02-infra.md`. **Severity:** RECONCILE.

## Verification provenance

*Where each finding came from, so a later session can re-check without re-reading everything.*

- Verified against all 7 repos under `/Users/almi/BHB/bhb-ai/` — each repo's `ROADMAP.md`, `CLAUDE.md`, `docs/specs/**`, plus `bhb-ai-platform/adrs/**` and `standards/**`.
- Key sources cited inline per item (file + line range).
- Original plan under review: [release-plan-v0.2.md](release-plan-v0.2.md).
- Of 11 originally-suspected gaps: 5 confirmed missing (G1–G5), 4 partial (G6–G9), 2 were merely unlinked (rollback → G10 residual; M6b → G11 residual). 4 inconsistencies (G13–G16) and 1 new operational gap (G5 secrets) surfaced during verification.