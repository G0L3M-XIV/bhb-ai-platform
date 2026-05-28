# 01 — Architecture & Module Layout

> Part of the **bhb-assistent** v1 design spec, drafted 2026-05-05. See [`00-overview.md`](00-overview.md) for project context, scope, framework choice (LangGraph, Python), and glossary.

## 1. Purpose of this document

Define the layered architecture, the project's directory layout, and the discipline that keeps the layers honest. The single most important property the architecture preserves is: **the agent core has no provider-specific dependencies**. Every layer choice serves that property.

## 2. Three-layer architecture

### Layer 1 — Infrastructure adapters (`infra/`)

**Responsibility:** everything provider-, environment-, or platform-specific. This is the *only* layer that imports `boto3`, `langchain_aws`, or any vendor SDK.

What lives here:
- `ChatModelFactory` (profiles → `langchain` chat models, backed by `init_chat_model`).
- `BhbGateway` (domain-shaped port over BHB's APIs; REST impl now, MCP impl later).
- `RetrievalProvider`, `GuardrailProvider`, `MemoryProvider` (all provider ports).
- `AuditSink` (storage-agnostic write-only port for audit events).
- Persistence — SQLAlchemy models, Alembic migrations, repositories.
- Configuration — Pydantic Settings, secrets loading, env mapping.
- Pricing table for cost-estimate computation.

Detailed in [`02-infra.md`](02-infra.md).

### Layer 2 — Agent core (`agents/`)

**Responsibility:** pure LangGraph composition. Knows nothing about HTTP, Bedrock, FastAPI, SSE, the test UI, or the storage backend. Operates on typed state and provider interfaces from `infra/`.

What lives here:
- The front-door agent (`agents/front_door.py`).
- Intent classification (`agents/routing/intent.py`) and action routing (`agents/routing/action_router.py`).
- The RAG subgraph (`agents/rag/`).
- The `ActionSubgraph` contract, the `ActionRegistry`, and individual action subgraphs (`agents/actions/`); `agents/actions/booking/` is the only one shipped in v1.
- Tools as plain Python functions decorated with `@bhb_tool` (`agents/tools/`).
- Typed state (`agents/state.py`) — the per-conversation `AgentState`.
- HITL primitives (`agents/hitl/`).

Detailed in [`03-agent-core.md`](03-agent-core.md) and [`04-hitl.md`](04-hitl.md).

### Layer 3 — Delivery (`api/`, `ui/`)

**Responsibility:** thin layer over the agent core. Translates HTTP into agent invocations and back.

What lives here:
- FastAPI app, routes, dependency injection (`api/`).
- Identity middleware that builds `UserContext` from the incoming token.
- SSE stream builders (the `SseEventSink`).
- The minimal in-repo test UI (`ui/`) — vanilla HTML/JS served as static assets, talking to the API.

Detailed in [`05-identity-api-persistence.md`](05-identity-api-persistence.md).

### Cross-cutting

- **Observability** — OpenTelemetry instrumentation, structured logging.
- **Audit** — although the *port* lives in `infra/`, audit is a first-class subsystem with its own document ([`06-audit-observability.md`](06-audit-observability.md)).
- **Health checks**, configuration, secrets — wired up across layers.

## 3. Project directory tree (target layout)

```
bhb-assistent/
├── pyproject.toml                   # uv-managed; pinned in uv.lock
├── uv.lock
├── alembic.ini
├── docker-compose.yml               # dev: app + postgres (+ optional fake-llm)
├── Dockerfile
├── .env.example
├── .gitignore
├── CLAUDE.md
├── README.md
│
├── docs/
│   └── superpowers/specs/2026-05-05-bhb-assistent-design/   # this spec
│
├── config/
│   ├── tools.yaml                   # per-tool auto_execute overrides per env
│   ├── models.yaml                  # profile → (provider, model_id, params) map
│   ├── pricing.yaml                 # (provider, model_id) → token prices
│   └── retention.yaml               # default retention + per-customer overrides
│
├── contracts/                       # external contracts (not source code, not docs)
│   └── bhb/
│       ├── openapi.json             # current BHB OpenAPI spec; version in info.version (SemVer)
│       ├── README.md                # versioning convention + refresh procedure
│       └── CHANGELOG.md             # human-readable contract history
│
├── src/
│   └── bhb_assistent/
│       │
│       ├── infra/                   # Layer 1 — provider-specific adapters
│       │   ├── config.py            # Pydantic Settings, env loading
│       │   ├── models.py            # ChatModelFactory + profiles
│       │   ├── bhb/
│       │   │   ├── __init__.py     # exports BhbGateway port
│       │   │   ├── gateway.py      # BhbGateway Protocol
│       │   │   ├── dtos.py         # Buchung, Beleg, Konto, Customer DTOs
│       │   │   ├── rest.py         # REST impl (v1)
│       │   │   └── mcp.py          # MCP impl (later — same Protocol)
│       │   ├── providers/
│       │   │   ├── retrieval.py    # RetrievalProvider port + Bedrock KB impl
│       │   │   ├── guardrails.py   # GuardrailProvider port + Bedrock impl
│       │   │   ├── memory.py       # MemoryProvider port + Postgres impl
│       │   │   ├── pii/
│       │   │   │   ├── __init__.py # PiiFilter port (used by audit + logging + tracing)
│       │   │   │   ├── regex.py    # v1 — regex-based filter
│       │   │   │   ├── ner.py      # later — NER (German) for names/addresses
│       │   │   │   └── llm.py      # later — LLM-based for adversarial cases
│       │   │   └── audit/
│       │   │       ├── __init__.py # AuditSink port
│       │   │       ├── events.py   # AuditEvent schemas (canonical, versioned)
│       │   │       ├── redaction.py
│       │   │       ├── pricing.py  # cost_estimate computation
│       │   │       └── sinks/
│       │   │           ├── postgres.py     # v1 default
│       │   │           ├── jsonl_file.py   # fallback
│       │   │           ├── s3_jsonl.py     # later
│       │   │           ├── clickhouse.py   # later
│       │   │           ├── kafka.py        # later
│       │   │           └── composite.py    # write-to-many (incl. ReliableSink)
│       │   └── persistence/
│       │       ├── db.py           # SQLAlchemy engine, session factory
│       │       ├── models.py       # ORM models (conversations, action_runs, …)
│       │       ├── repos.py        # CustomerScopedRepository, etc.
│       │       └── alembic/        # migrations
│       │
│       ├── agents/                 # Layer 2 — pure agent composition
│       │   ├── state.py            # AgentState (TypedDict + helpers)
│       │   ├── deps.py             # AgentDeps (provider bundle injected at startup)
│       │   ├── front_door.py
│       │   ├── routing/
│       │   │   ├── intent.py
│       │   │   └── action_router.py
│       │   ├── rag/
│       │   │   ├── graph.py
│       │   │   └── nodes.py
│       │   ├── actions/
│       │   │   ├── base.py         # ActionSubgraph Protocol
│       │   │   ├── registry.py     # ActionRegistry (dynamic discovery)
│       │   │   └── booking/
│       │   │       ├── graph.py
│       │   │       └── nodes.py
│       │   ├── tools/
│       │   │   ├── decorator.py    # @bhb_tool
│       │   │   ├── reads.py        # read tools (list_postings, get_receipt, …)
│       │   │   └── handoff.py      # start_booking handoff tool
│       │   └── hitl/
│       │       ├── gate.py         # HitlGate, accept/edit/reject decisions
│       │       └── tool_gate.py    # per-tool gate logic
│       │
│       ├── api/                    # Layer 3 — HTTP delivery
│       │   ├── app.py              # FastAPI app factory
│       │   ├── deps.py             # FastAPI dependency providers
│       │   ├── auth.py             # token middleware → UserContext
│       │   ├── routes/
│       │   │   ├── conversations.py
│       │   │   ├── messages.py     # POST .../messages (SSE)
│       │   │   ├── confirm.py      # POST .../confirm
│       │   │   ├── action_runs.py
│       │   │   └── health.py
│       │   ├── events/
│       │   │   ├── sink.py         # EventSink Protocol
│       │   │   ├── sse.py          # SseEventSink
│       │   │   └── ws.py           # later — WsEventSink
│       │   └── schemas.py          # Pydantic request/response models
│       │
│       ├── ui/                     # Layer 3 — minimal test UI
│       │   ├── static/
│       │   │   ├── index.html
│       │   │   ├── app.js
│       │   │   └── styles.css
│       │   └── routes.py           # serves static assets
│       │
│       ├── obs/                    # Cross-cutting observability
│       │   ├── tracing.py          # OpenTelemetry setup
│       │   ├── metrics.py          # OTel meters
│       │   └── logging_.py         # structlog config (JSON, PII-aware)
│       │
│       └── __main__.py             # `python -m bhb_assistent` entry point
│
└── tests/
    ├── conftest.py                 # shared fixtures
    ├── factories/                  # Pydantic factories for DTOs/events
    ├── unit/
    │   ├── infra/
    │   ├── agents/
    │   └── api/
    ├── integration/                # testcontainers Postgres, real LangGraph wiring
    └── e2e/                        # cassette-recorded LLM calls; stub BHB API
```

## 4. Why these boundaries

- **Reusability for the future automation backbone.** The same `agents/` package will be invoked by a non-HTTP runner later (use case "B" from project framing — background workflows). Putting `agents/` and `api/` in one package would couple them and force the backbone to drag along FastAPI dependencies.
- **Migration latitude.** Switching Bedrock → self-hosted, or REST → MCP for `BhbGateway`, or Postgres → S3/ClickHouse for audit, all happen inside `infra/`. Agent code does not see those changes.
- **Testability.** Each layer is testable in isolation. Agent unit tests use a `FakeLLM`, a `FakeBhbGateway`, and an in-memory `AuditSink` — no network, no Bedrock, no database.
- **Smaller, focused files.** Each module has one reason to change. Agents' nodes are small enough to reason about at a glance.

## 5. Isolation discipline (enforced)

Three mechanisms keep the layering from rotting:

### 5.1 `import-linter` contract

`importlinter` is configured with a "layered" contract:

```toml
# pyproject.toml (excerpt)
[tool.importlinter]
root_package = "bhb_assistent"

[[tool.importlinter.contracts]]
name = "Layered architecture"
type = "layers"
layers = [
  "bhb_assistent.api | bhb_assistent.ui",
  "bhb_assistent.agents",
  "bhb_assistent.infra",
]

[[tool.importlinter.contracts]]
name = "Forbid provider modules in agents and delivery"
type = "forbidden"
source_modules = ["bhb_assistent.agents", "bhb_assistent.api", "bhb_assistent.ui"]
forbidden_modules = ["boto3", "botocore", "langchain_aws", "langchain_openai", "anthropic", "ollama"]
```

CI fails if either contract is violated.

### 5.2 Tool decorator audit

A pre-commit hook + CI check walks `agents/tools/` and asserts every decorated function:
- declares both `auto_execute: bool` and `audit: bool`,
- has a Pydantic args schema,
- takes `state: AgentState` as its first argument,
- has a non-empty docstring (used as the model-facing description).

Missing any of these fails CI.

### 5.3 Layered logging hooks

Decorators (`@logged_node`, `@logged_gateway_method`) make per-step logging the default. Modules that bypass them (raw `logging.getLogger`) are caught by a custom `ruff` rule (or, if not feasible, by a pytest test that asserts every node module imports the decorator).

## 6. What changes vs. what doesn't (when migration day comes)

| Migration | Changes | Doesn't change |
|---|---|---|
| Bedrock → self-hosted vLLM | `config/models.yaml` profile entries; new env values; possibly `init_chat_model` provider string | All code in `agents/`, `api/`, `ui/`. |
| REST `BhbGateway` → MCP `BhbGateway` | `infra/bhb/__init__.py` selects `mcp.py` instead of `rest.py`; gateway DTOs unchanged | Tools, agent nodes, action subgraphs. |
| Postgres `AuditSink` → S3 `AuditSink` | Sink wiring in `infra/providers/audit/__init__.py`; retention config in lifecycle policy | `AuditEvent` schema; every emission site. |
| Bedrock Guardrails → self-hosted redactor | `GuardrailProvider` impl swap | Every call site (`guardrails.apply_input/apply_output`). |
| Bedrock KB → pgvector | `RetrievalProvider` impl swap; corpus ingestion | RAG subgraph, prompts. |

## 7. Open items / assumptions for this section

- **Project name.** `bhb-assistent` is the working repo name; if it later becomes a Python package distributed inside BHB's monorepo, the layout above adapts (the `src/` package can be renamed, the spec uses `bhb_assistent`).
- **Single repo vs. monorepo.** Assumed single-repo for v1. If the team later wants to split (e.g., `bhb-assistent-core` and `bhb-assistent-api`), the layer boundaries already mirror that split.
- **Test UI.** Lives in `ui/`. Bundling-free vanilla HTML/JS is the v1 default; if the team prefers Streamlit or a tiny SPA, swap inside `ui/` without touching anything else.
