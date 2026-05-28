# 07 — Testing strategy & deployment

> Part of the **bhb-assistent** v1 design spec, drafted 2026-05-05. See [`00-overview.md`](00-overview.md) for context. Test discipline is mandated by `CLAUDE.md` (100% coverage of new/changed code).

## 1. Tooling

- **Package manager:** `uv` (BHB-standard).
- **Test runner:** `pytest` + `pytest-asyncio` + `pytest-cov`.
- **Linter / formatter:** `ruff` (style + bug-catching, with selected rules).
- **Type checker:** `mypy --strict`.
- **Pre-commit:** `pre-commit` running `ruff`, `mypy`, `import-linter`, the tool-decorator audit, `pytest --collect-only` (sanity).
- **Architecture lint:** `import-linter` enforcing the layer contracts from [`01-architecture.md`](01-architecture.md).
- **Migrations:** `alembic`.
- **Test containers:** `testcontainers-python` (Postgres).
- **Recorded LLM calls:** `vcrpy` cassettes for E2E tests.

`pyproject.toml` (excerpt — illustrative):

```toml
[project]
name = "bhb-assistent"
requires-python = ">=3.12"

[tool.uv]
dev-dependencies = [
  "pytest", "pytest-asyncio", "pytest-cov",
  "ruff", "mypy",
  "import-linter",
  "pre-commit",
  "testcontainers[postgres]",
  "vcrpy",
  "freezegun",
  "polyfactory",     # Pydantic factories
]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
addopts = "-q --strict-markers"

[tool.coverage.run]
branch = true
source = ["src/bhb_assistent"]

[tool.coverage.report]
fail_under = 100
show_missing = true
skip_covered = true

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "PL", "RUF"]

[tool.mypy]
python_version = "3.12"
strict = true
plugins = ["pydantic.mypy"]
```

## 2. Test layout

```
tests/
├── conftest.py
├── factories/
│   ├── dtos.py            # Pydantic factories for Buchung, Beleg, Konto, ...
│   └── events.py          # AuditEvent factories
│
├── unit/                  # fast, no I/O, no LangGraph compilation past trivial cases
│   ├── infra/
│   │   ├── bhb/
│   │   ├── providers/
│   │   ├── audit/
│   │   ├── persistence/   # repository unit tests with in-memory fakes
│   │   └── ...
│   ├── agents/
│   │   ├── routing/
│   │   ├── tools/
│   │   ├── rag/
│   │   ├── actions/booking/
│   │   ├── hitl/
│   │   └── front_door/
│   └── api/
│       ├── routes/
│       ├── auth/
│       └── events/
│
├── integration/           # real Postgres (testcontainers); fake LLM, fake gateway
│   ├── checkpointing/     # LangGraph checkpoint persist+resume across processes
│   ├── hitl/              # interrupt → /confirm → resume end-to-end
│   ├── action_runs/       # action run lifecycle + resume across conversations
│   ├── audit/             # AuditSink Postgres impl + ReliableSink fallback
│   └── identity/          # multi-tenant isolation (cross-customer queries denied)
│
└── e2e/                   # tiny set; cassettes for LLM; stub BHB API server
    ├── chat/              # full SSE round-trip for INFORM and ACT intents
    └── booking/           # full booking flow including HITL resume
```

## 3. Three test layers

### 3.1 Unit

- Fast, deterministic, zero network.
- Tools tested by mocking `BhbGateway`.
- Graphs tested by running with a `FakeLLM` (a chat model that returns scripted responses keyed by request shape). LangGraph supports passing a model into the graph via `RunnableConfig`; the test injects the fake.
- Audit verified with `InMemoryAuditSink` capturing emitted events for assertions.
- Repositories tested with in-memory fakes to keep unit tests off the database; full DB tests live in integration.
- Time control via `freezegun`; UUIDs deterministic via fixture.

### 3.2 Integration

- Postgres via `testcontainers`; a fresh DB per session (or per module if needed).
- Real LangGraph compilation; real `PostgresSaver` checkpointer.
- Real `PostgresAuditSink`.
- Fake LLM and fake `BhbGateway`.
- Verifies wiring across processes: pause/resume, action run resumability across conversations, multi-tenant isolation, audit insertions, repository queries.

### 3.3 End-to-end (E2E)

- Small set; runs in CI on a separate stage (slower).
- Real LLM via Bedrock, but recorded with `vcrpy` cassettes; tests are deterministic on replay.
- Stub BHB API server (FastAPI app under test) returning canned domain DTOs.
- Validates the full SSE round-trip including HITL pause/resume.

## 4. Fixtures (shared)

```python
# tests/conftest.py (sketch)

@pytest.fixture
def fake_llm() -> FakeLLM:
    """Returns a configurable chat model with .script(...) for setting responses."""

@pytest.fixture
def fake_gateway() -> FakeBhbGateway:
    """In-memory implementation of BhbGateway."""

@pytest.fixture
def in_memory_audit() -> InMemoryAuditSink: ...

@pytest.fixture
def deps(fake_llm, fake_gateway, in_memory_audit) -> AgentDeps: ...

@pytest.fixture(scope="session")
def pg_container() -> PostgresContainer: ...

@pytest.fixture
def app_client(deps, pg_container) -> AsyncClient:
    """FastAPI TestClient with deps overridden."""

@pytest.fixture(autouse=True)
def freeze_time(): ...

@pytest.fixture(autouse=True)
def deterministic_uuids(monkeypatch): ...
```

## 5. Coverage

- **Threshold: 100%** of changed lines in PRs.
  - Project config: `--cov-fail-under=100` for new/changed code (achieved via `coverage diff` style tooling, e.g., `diff-cover` against the merge base).
  - Existing whole-project coverage gradually approaches 100% as code lands; v1 starts at 100% (greenfield).
- **No coverage exclusions** without a comment justifying *why*; reviewed at PR time.
- **Mutation testing** is *not* required in v1; consider for security-critical paths (redaction, multi-tenant isolation) once the module surface stabilizes.

## 6. Lint contracts

### `import-linter`

```toml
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
name = "Forbid provider modules outside infra"
type = "forbidden"
source_modules = ["bhb_assistent.agents", "bhb_assistent.api", "bhb_assistent.ui"]
forbidden_modules = ["boto3", "botocore", "langchain_aws", "langchain_openai", "anthropic", "ollama"]
```

### Tool decorator audit (custom CI check)

```python
# scripts/check_tool_decorators.py — runs in CI + pre-commit
# Walks agents/tools/ and asserts each decorated function:
#  - declares args_schema (Pydantic, non-None)
#  - takes state: AgentState as first arg
#  - has a non-empty docstring
#  - declares auto_execute and audit (decorator parameters present)
```

### Logging discipline

A pytest meta-test asserts each function in `agents/` and each method on `BhbGateway` impls is decorated with `@logged_node` / `@logged_gateway_method`, except for items on a checked-in allowlist. Forces a deliberate decision to bypass.

## 7. CI (illustrative)

```
1. uv sync --frozen
2. uv run pre-commit run --all-files     # ruff, mypy, import-linter, decorator audit
3. uv run pytest tests/unit              # fast
4. uv run pytest tests/integration       # testcontainers (slower; cached layer)
5. uv run pytest tests/e2e               # cassettes; cheap if no recordings change
6. uv run coverage report --fail-under=100
```

PRs blocked unless every step passes.

## 8. Deployment

### Container image

- Single image, Python 3.12 base, multi-stage:
  - Stage 1: install `uv`, sync deps from `uv.lock`.
  - Stage 2: copy app code, set entrypoint.
- Non-root user; minimal runtime packages.
- Healthcheck: `curl http://localhost:8080/v1/health/live`.

### Compose (dev)

```yaml
services:
  postgres:
    image: postgres:16
    ...
  migrate:
    image: bhb-assistent
    command: ["bhb-assistent", "migrate"]
    depends_on: [postgres]
  app:
    image: bhb-assistent
    command: ["bhb-assistent", "serve"]
    depends_on: [migrate]
    ports: ["8080:8080"]
    environment:
      MODEL_PROVIDER: bedrock
      MODELS_CONFIG: /app/config/models.yaml
      TOOLS_CONFIG: /app/config/tools.yaml
      OTEL_EXPORTER_OTLP_ENDPOINT: http://otel-collector:4318
      AUDIT_PRIMARY_SINK: postgres
      AUDIT_FALLBACK_PATH: /var/log/bhb/audit/
      DATABASE_URL: ...
  # Optional: a fake-LLM service for offline dev
  fake-llm:
    image: bhb-fake-llm:latest
    profiles: ["offline"]
```

### Production deployment — AWS ECS Fargate

**Decision.** Direct execution on ECS Fargate. Bedrock is consumed as **APIs only**:
- Model APIs (`InvokeModel` / `Converse`) via `ChatModelFactory`.
- Knowledge Base (`Retrieve`) via `RetrievalProvider`.
- Guardrails (`ApplyGuardrail`) via `GuardrailProvider`.

**Bedrock AgentCore is not used as a runtime.** This preserves provider portability — the agent module is plain Python and stays so; migration off AWS is a config change plus a redeploy, not a rewrite.

**Region.** `eu-central-1` (Frankfurt). Required by EU data residency.

**Service decomposition.**
- `bhb-assistent-app` — ECS Fargate service running the FastAPI + agent container; rolling deploys; auto-scaled by request rate.
- `bhb-assistent-migrate` — one-shot Fargate task running `alembic upgrade head`; invoked by deploy pipeline before each app rollout.
- **RDS Postgres** (multi-AZ in prod) — application state, LangGraph checkpointer, audit primary sink. Single database for v1 (separation by schema or table prefix; can split later).

**Networking.**
- VPC with public + private subnets across two AZs.
- **ALB** in public subnets; SSL termination; routes to the app service.
- App tasks live in private subnets.
- **VPC endpoints** for `bedrock-runtime`, `bedrock-agent-runtime` (Knowledge Base), `s3` (KB content store), `secretsmanager` — keeps traffic on AWS backbone, no NAT data charges for model calls.
- NAT gateway only for outbound BHB API calls (BHB's REST endpoints are public).

**IAM.**
- *Task execution role*: pulls images from ECR, writes CloudWatch Logs, reads from Secrets Manager.
- *Task role* (used by app at runtime):
  - `bedrock:InvokeModel`, `bedrock:InvokeModelWithResponseStream`
  - `bedrock-agent-runtime:Retrieve` (Knowledge Base)
  - `bedrock:ApplyGuardrail` (Guardrails)
  - `secretsmanager:GetSecretValue` (limited to our secret ARNs)
  - RDS access via IAM auth where supported, else password from Secrets Manager.

**Secrets (AWS Secrets Manager).**
- RDS credentials (or use IAM auth).
- OTLP exporter API key (if a vendor like Honeycomb is chosen).
- Bedrock Knowledge Base ID and Guardrail ID (configuration values, not strictly secret, but kept centralized).
- **Not stored:** end-user `(username, password, api_key, user_id)` — those live only in request scope per the auth model.

**Image registry.** ECR. Image tagged by git SHA. Deploys are immutable rollouts — never mutate `:latest`.

**Health checks.**
- ALB target group health: `/v1/health/live`.
- ECS service `healthCheck` command: hits `/v1/health/ready` (DB + Bedrock probe + audit primary sink).
- Failed readiness during a rollout halts the deploy.

**Observability backend.**
- **ADOT collector** (AWS Distro for OpenTelemetry) sidecar in the task; receives OTLP from the app over loopback, forwards to CloudWatch as the baseline. Optional secondary export to a vendor (Honeycomb, Tempo, Datadog) via OTLP — same exporter, different endpoint, configurable via env.
- **CloudWatch Logs** for stdout (FireLens optional if multi-destination shipping is needed later).
- Metrics: CloudWatch by default; OTLP-compatible vendors as a parallel export.

**Long-running actions.** Fargate tasks run continuously — no per-invocation timeout. Jahresabschluss-class subgraphs span many turns; LangGraph state lives in the Postgres checkpointer; the same task picks up resumes seamlessly.

**Disaster recovery.**
- RDS automated backups + point-in-time recovery (default 7 days; configurable per environment).
- Audit fallback (`JsonlFileAuditSink`) writes to an EFS volume mounted into the task so a per-task disk failure doesn't lose events.

**Cross-region / cross-cloud migration.** Image is portable: same code runs against a different `MODEL_PROVIDER` (e.g., `openai_compat` pointing at self-hosted vLLM), against any Postgres host, with retrieval/guardrails/audit sinks swapped via config. No agent-code changes.

### Configuration system (`src/bhb_assistent/infra/config.py`)

- `pydantic-settings`-based; one root `Settings` model.
- Environment is the source of truth in production; YAML files under `config/` provide structured per-profile/per-tool/per-customer config.
- Loading order: defaults in code → `config/*.yaml` → environment variables → CLI overrides.
- Settings is **immutable** at runtime (`frozen=True`). No `os.getenv` calls outside `infra/config.py`.

### Health endpoints

| Endpoint | Checks |
|---|---|
| `/v1/health/live` | Process up, event loop responsive. |
| `/v1/health/ready` | DB reachable, primary `BhbGateway` healthcheck endpoint reachable, primary `AuditSink` reachable. |

## 9. Secrets handling

- `bhb_password` is the only secret identity field. It is `SecretStr`, never logged, never persisted server-side. `bhb_username`, `bhb_api_key` (= `customer_id`), and `user_id` are routinely included in log context — they are identifiers, not credentials.
- Bedrock/AWS credentials: standard provider chain (IAM role in prod, env vars in dev). The credentials never appear in code.
- Audit storage credentials (when not Postgres): supplied by env from secret store.

## 10. Operational runbook (skeleton — to be filled out post-v1)

A `RUNBOOK.md` will live alongside this spec covering:
- "Audit primary sink is failing — what now?" → fallback handles it; dashboards confirm; switch primary in config or wait for primary to recover.
- "Bedrock outage — what now?" → degrade gracefully (refusal turns), monitor for end of outage; consider cutover to backup region/provider via config.
- "Pricing table missing a new model" → metric `model.unpriced_calls` increments; update `config/pricing.yaml`, redeploy.
- "User reports stuck conversation" → check `pending_hitl`, conversation status, recent audit events for `error.unhandled`.

The runbook is empty in v1 (no production traffic yet) but the structure exists.

## 11. Open items

- Concrete observability vendor (OTLP secondary backend) — CloudWatch is the baseline; vendor (Honeycomb / Tempo / Datadog / etc.) is a BHB ops decision configured via env, not code.
- Per-customer override of `auto_execute` — possible future feature; not in v1 (env-level only).
- Mutation testing for security-critical paths — defer until module surface stabilizes.
- Load/perf testing — defer; v1 prototype traffic is small.
- Bedrock AgentCore as a managed runtime — explicitly **not** adopted in v1 because it conflicts with provider portability (see §8 *Production deployment*). Revisit only if portability priority changes.
