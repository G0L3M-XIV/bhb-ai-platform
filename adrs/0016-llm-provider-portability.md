---
name: ADR 0016 — LLM provider portability via capability-typed protocol
summary: The LLM is treated as a swappable provider behind a capability-typed Protocol; agent code uses model profile names, never model ids; A (Bedrock Claude) + C (deterministic mock) ship in ai-base v0.2; B (Ollama) is stubbed but unimplemented behind the same Protocol and contract-test pack so a future cost-driven fallback is a configuration flip, not a refactor.
scope: ai-base's LlmProvider Protocol and how product code consumes LLM capabilities across local / staging / production.
tags: [adr, llm, provider, portability, bedrock, ollama, capabilities, profile-registry, contract-tests, cost-monitoring]
---

# ADR 0016 — LLM provider portability via capability-typed protocol

## Status

*Accepted, 2026-05-29.*

Accepted.

## Context

*The product plan per ADR-0014 is single-vendor Bedrock Claude in eu-central-1. The team accepts higher token cost for behavioral fidelity. Bedrock costs may yet prove prohibitive — particularly during heavy iteration on the bhb-agent-assist M6b re-tune or on full local development. A future fallback to a self-hosted LLM (Ollama / vLLM) must not require a refactor; the swap should be a configuration flip.*

The conflict to resolve: Bedrock Claude has features (system-role separation, tool use, vision, accurate token counting) that some self-hosted LLM backends do not implement faithfully. If product code reaches for those features unconditionally, the cost of swapping rises with every prompt written.

## Decision

*An LlmProvider Protocol with explicit capability flags; a ModelProfileRegistry that turns profile names into adapter+model-id resolutions; three adapter slots — BedrockClaudeLlm (A) and MockLlm (C) shipped in v0.2, OllamaLlm (B) stubbed with NotImplementedError; a contract-test pack every adapter must pass; prompt portability rules that keep vendor-specific framing inside adapters.*

Components:

1. **`LlmProvider` Protocol** with a typed `LlmCapabilities` (`supports_system_role`, `supports_tools`, `supports_vision`, `max_input_tokens`, `max_output_tokens`, `supports_streaming`, `supports_temperature_zero`). Capabilities are discoverable at runtime.
2. **`ModelProfileRegistry`** maps profile name → `(adapter, model_id, default_params)`. Agent code says `profile="agent_assist_composer"`; it never says `model="anthropic.claude-3-5-sonnet-20240620-v1:0"`.
3. **Adapter slots**:
   - `BedrockClaudeLlm` — production adapter for Claude on Bedrock (the A path).
   - `MockLlm` — deterministic; returns canned outputs keyed by input hash. Used in unit / integration tests (the C path).
   - `OllamaLlm` — stub with the right Protocol shape; constructor raises `NotImplementedError("LLM_PROVIDER=ollama deferred per ADR-0016")`. The seam exists so that picking `ollama` in env fails at startup with a single clear error, never deep in agent code.
4. **Capability honesty**: agents that need a capability (tools, vision) query `capabilities` before issuing the call and either degrade gracefully or raise a typed `CapabilityNotSupported` error. No silent feature drift.
5. **`LlmResponse` shape is normalized**. Token usage, finish reason, tool calls — all normalized fields. Vendor-specific extras live in `LlmResponse.raw: dict | None` for debugging only; production code never reads `.raw`.
6. **Contract test pack** (`tests/providers/llm/test_contract.py` in ai-base) runs the same suite against every non-mock adapter:
   - All registered profiles resolve to a model.
   - Capability claims match actual behavior (calling a tool when `supports_tools=False` raises `CapabilityNotSupported`).
   - Token counts are integers that monotonically increase across a turn.
   - System-role separation is honored when claimed.
   - With `temperature=0`, same input produces same output within an adapter (not necessarily across adapters).
7. **Prompt portability discipline**: agent code writes neutral structure (system message + user message + optional tool spec). Vendor-specific framing — Claude `<thinking>` blocks, Bedrock function-calling JSON shapes — lives inside the adapter, never in agent code. If an agent needs a vendor-specific capability, that becomes a capability flag, not a prompt-level decision.
8. **Cost monitoring** (per-profile `$/turn`, `tokens/turn`) wired in v0.2 alongside the audit emitter. CloudWatch alarm at an agreed monthly spend threshold (set per env via tfvars; recommend €500/mo for staging as the first trigger) — when crossed, that is the signal to invest in implementing `OllamaLlm`.

## Consequences

*Swap from A to B is a configuration flip plus implementing one adapter; product code is not affected; prompt-portability is a discipline cost paid continuously.*

- **Provider swap surface = one env var.** `BHB_AI_LLM_PROVIDER=bedrock|ollama|mock`. Picking `ollama` today fails immediately at startup, not three layers deep.
- **Prompts cost more to author** because vendor-specific tricks are off-limits to the agent code. The cost is paid against the discipline of capability flags + contract tests.
- **The contract test pack is non-trivial work** — about a day of effort per adapter — but it is the only mechanism that keeps "B is a config flip" honest. Without it, drift accumulates silently.
- **Embeddings get the same treatment** (`EmbeddingsProvider`, `EmbeddingsCapabilities`) — see [01-providers](https://bitbucket.org/buchhaltungsbutler/bhb-ai-base/src/v0.1.0/docs/specs/2026-05-27-ai-base-design/01-providers.md). Same swap discipline applies.
- **Profile-name registry is product-shared.** New profiles require a PR to ai-base.
- **`OllamaLlm` is a stub, not a vacuum.** The Protocol shape, the capability flags, and the contract tests are committed. The day a cost alarm fires, implementing the adapter is bounded work behind an already-honest contract.

## References

*Related specs, conventions, and prior decisions.*

- ADR-0005 — Bedrock for models, Knowledge Base, Guardrails
- ADR-0014 — Single-vendor Bedrock for agent-assist
- ADR-0015 — Three-environment Docker topology
- ai-base [`01-providers.md`](https://bitbucket.org/buchhaltungsbutler/bhb-ai-base/src/v0.1.0/docs/specs/2026-05-27-ai-base-design/01-providers.md)
- ai-base [`07-local-stack-and-providers.md`](https://bitbucket.org/buchhaltungsbutler/bhb-ai-base/src/v0.1.0/docs/specs/2026-05-27-ai-base-design/07-local-stack-and-providers.md)