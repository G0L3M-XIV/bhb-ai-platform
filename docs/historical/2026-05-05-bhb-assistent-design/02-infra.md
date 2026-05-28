# 02 — Infrastructure adapters

> Part of the **bhb-assistent** v1 design spec, drafted 2026-05-05. See [`00-overview.md`](00-overview.md) for project context and [`01-architecture.md`](01-architecture.md) for layering.

## 1. Purpose

`infra/` is the only layer permitted to import provider SDKs (`boto3`, `langchain_aws`, etc.). It exposes typed, domain-shaped ports to the rest of the system. Agent code consumes these ports; agent code never imports provider modules.

This document defines all the ports.

## 2. Provider bundle (`AgentDeps`)

A single object passed into the agent core at startup carries all provider handles:

```python
# src/bhb_assistent/agents/deps.py
@dataclass(frozen=True)
class AgentDeps:
    chat_models: ChatModelFactory
    gateway: BhbGateway
    retrieval: RetrievalProvider
    guardrails: GuardrailProvider
    memory: MemoryProvider
    audit: AuditSink
```

`AgentDeps` is constructed at app startup (in `api/app.py`) by reading config and instantiating the configured provider implementations. Tests inject fakes by passing a fabricated `AgentDeps`. Agent nodes receive deps via LangGraph's `RunnableConfig` (`config["configurable"]["deps"]`) so node functions stay pickle-safe and graph-serializable.

## 3. ChatModelFactory and profiles

### Why profiles, not model IDs

Agent code references **profiles** — semantic role names — never concrete model identifiers. A profile resolves to `(provider, model_id, parameters)` at runtime through a config-driven map. Migration from Bedrock to a self-hosted endpoint is a config edit; no agent code changes.

### Interface

```python
# src/bhb_assistent/infra/models.py
class ChatModelFactory:
    def get(self, profile: str, **overrides) -> BaseChatModel:
        """Returns a configured chat model for the named profile.
        Caches per (profile, frozen overrides) within process lifetime.
        Raises UnknownProfileError if profile not in config."""
```

### Profile catalog (initial set; profiles are added freely as new nodes appear)

| Profile | Used by | Default v1 model (Bedrock, eu-central-1) | Latency/quality emphasis |
|---|---|---|---|
| `intent_classifier` | `agents/routing/intent.py` | `anthropic.claude-haiku-4-5-20251001-v1:0` | fast, cheap |
| `action_router` | `agents/routing/action_router.py` | same as `intent_classifier` | fast, cheap |
| `front_door` | `agents/front_door.py` | `anthropic.claude-sonnet-4-6-...` | balanced |
| `rag_synth` | `agents/rag/nodes.py` | `anthropic.claude-sonnet-4-6-...` | balanced; supports citations |
| `booking_extractor` | `agents/actions/booking/nodes.py` | `anthropic.claude-sonnet-4-6-...` | careful structured output |
| `summarizer` | misc. | `anthropic.claude-haiku-4-5-...` | fast, cheap |

Concrete IDs are chosen at config time, not in code. The above is an initial recommendation; the team adjusts as cost/quality data comes in.

### Configuration shape

```yaml
# config/models.yaml
defaults:
  provider: bedrock
  region: eu-central-1
  retry: { max_attempts: 3 }

profiles:
  intent_classifier:
    provider: bedrock
    model_id: anthropic.claude-haiku-4-5-20251001-v1:0
    params: { temperature: 0.0, max_tokens: 64 }

  front_door:
    provider: bedrock
    model_id: anthropic.claude-sonnet-4-6-v1:0
    params: { temperature: 0.2, max_tokens: 4096 }

  # ...etc...
```

### Self-hosted future configuration (illustrative)

```yaml
profiles:
  front_door:
    provider: openai_compat
    base_url: ${SELFHOST_VLLM_URL}
    model_id: meta-llama/Llama-3.1-70b-instruct
    params: { temperature: 0.2, max_tokens: 4096 }
```

`ChatModelFactory` selects the right `langchain` integration internally based on the provider key. The agent never sees this.

## 4. `BhbGateway` — domain port over BHB APIs

### Why a dedicated port

The agent works in **domain terms** (`Posting`, `Receipt`, `Postingaccount`, `add_posting_for_receipt`). It does not work in **transport terms** (HTTP routes, JSON shapes). The port enforces this separation. Today the implementation calls BHB's REST APIs; later BHB will expose the same operations as MCP tools, and the port's implementation switches without touching agent code.

### Interface (sketch — full surface refined as tools are added)

The gateway uses **BHB's API vocabulary** (`Receipt`, `Posting`, `Transaction`, `Invoice`, `Debtor`, `Creditor`, `Postingaccount`, `CostLocation`) rather than German equivalents — this matches the OpenAPI contract and the codegen-emitted DTOs. User-facing assistant output (German) is separate and lives in agent prompts.

```python
# src/bhb_assistent/infra/bhb/gateway.py
class BhbGateway(Protocol):
    # Receipts (Belege)
    async def list_receipts(
        self, ctx: UserContext, *, filter: ReceiptFilter, page: Page
    ) -> Paginated[Receipt]: ...
    async def get_receipt(self, ctx: UserContext, receipt_id: str) -> Receipt: ...
    async def upload_receipt(self, ctx: UserContext, *, file: bytes, ...) -> Receipt: ...

    # Transactions (bank movements; Kontoauszugspositionen)
    async def list_transactions(
        self, ctx: UserContext, *, filter: TransactionFilter, page: Page
    ) -> Paginated[Transaction]: ...
    async def get_transaction(self, ctx: UserContext, tx_id: str) -> Transaction: ...
    async def assign_receipt_to_transaction(
        self, ctx: UserContext, *, receipt_id: str, transaction_id: str
    ) -> None: ...

    # Postings (Buchungen) — three flavors per BHB API
    async def list_postings(
        self, ctx: UserContext, *, filter: PostingFilter, page: Page
    ) -> Paginated[Posting]: ...
    async def add_posting_for_receipt(
        self, ctx: UserContext, draft: PostingDraftFromReceipt
    ) -> Posting: ...
    async def add_posting_for_transaction(
        self, ctx: UserContext, draft: PostingDraftFromTransaction
    ) -> Posting: ...
    async def add_posting_free(
        self, ctx: UserContext, draft: PostingDraftFree
    ) -> Posting: ...
    async def unconfirm_posting(self, ctx: UserContext, posting_id: str) -> None: ...

    # Settings (chart of accounts, parties)
    async def list_postingaccounts(self, ctx: UserContext) -> list[Postingaccount]: ...
    async def list_debtors(self, ctx: UserContext) -> list[Debtor]: ...
    async def list_creditors(self, ctx: UserContext) -> list[Creditor]: ...

    # Future: invoices/, cost-locations/, comments/, accounts/ — added as tools land.
```

**Notes on the real domain (from `openapi.json` v1.9.1)**:

- All operations are `POST` (RPC-style). The gateway hides this — every method is a typed call regardless of HTTP shape.
- **Postings have three sources**: from a receipt, from a transaction, or "free" (manual booking with no source document). Each has its own draft type. The booking action subgraph in v1 implements the receipt-flavor; transaction- and free-postings are added as separate (or shared, parametrized) subgraphs in later releases.
- There is no "propose Posting" endpoint. The agent itself proposes a Posting (model + retrieved Postingaccount suggestions); after HITL confirmation the gateway is called with the *finalized* draft. `propose_posting` is therefore an **agent-internal node**, not a `BhbGateway` method.
- BHB returns `id_by_customer` as a stable per-customer identifier. Several endpoints accept either an internal id or `id_by_customer`. Gateway methods use the internal id by default; convenience overloads accept `id_by_customer`.

### Implementations

- `infra/bhb/rest.py` — uses `httpx.AsyncClient`. For each call:
  - Sets `Authorization: Basic <b64(ctx.bhb_username:ctx.bhb_password.get_secret_value())>` on the outbound request.
  - Includes `api_key=ctx.bhb_api_key` as a body parameter (BHB convention; see `contracts/bhb/openapi.json`). The `api_key` is not a secret — it is the customer identifier — and is logged in plain.
  - Maps HTTP errors into typed domain errors (`BhbAuthError`, `BhbValidationError`, `BhbNotFoundError`, `BhbServerError`).
  - Retries idempotent reads with exponential backoff; never retries writes.
  - The Basic header is masked at the logger; the password is the only sensitive identity field.
- `infra/bhb/mcp.py` — *future*. Implements the same `Protocol` over an MCP client; methods become `mcp.call_tool("add_posting_for_receipt", args)` etc. Argument validation uses the same domain DTOs. Authentication shape will adapt to whatever the MCP server requires.

### OpenAPI contract source and versioning

The BHB API specification lives at the repo root in `contracts/bhb/openapi.json`. It is **Swagger 2.0** (BHB's current format), 48 endpoints, 745 schema definitions. This is the contract `infra/bhb/rest.py` implements against and the source for codegen of `infra/bhb/dtos_generated.py`.

**Versioning** uses **SemVer**, stored *inside the spec* in the `info.version` field. There is no version-suffixed filename and no symlink — the file at `contracts/bhb/openapi.json` is always the current version. Historical versions live in git history. Current adopted version: **`1.9.1`** (see `contracts/bhb/CHANGELOG.md`).

**Code references the version explicitly**:

```python
# src/bhb_assistent/infra/bhb/version.py
EXPECTED_BHB_API_VERSION = "1.9.1"   # bump deliberately when adopting a new spec

def assert_spec_version(spec_path: Path) -> None:
    spec = json.loads(spec_path.read_text())
    actual = spec["info"]["version"]
    if actual != EXPECTED_BHB_API_VERSION:
        raise RuntimeError(
            f"BHB OpenAPI version drift: expected {EXPECTED_BHB_API_VERSION}, "
            f"got {actual}. Update EXPECTED_BHB_API_VERSION and review BhbGateway."
        )
```

`assert_spec_version()` runs at app startup. Updating `openapi.json` without bumping `EXPECTED_BHB_API_VERSION` and reviewing the gateway impl fails fast — startup error in dev, CI failure in PRs. This makes "what version is the code on?" a one-line answer (the constant) and prevents accidental drift.

A `contracts/bhb/CHANGELOG.md` keeps a human-readable record alongside the git history.

### DTO codegen

DTOs are generated from the spec using [`datamodel-code-generator`](https://koxudaxi.github.io/datamodel-code-generator/). Because the BHB spec is Swagger 2.0 with schemas under `definitions`, the generator is invoked with `--input-file-type jsonschema`.

```bash
# From the project root
uv tool run --from 'datamodel-code-generator' datamodel-codegen \
  --input contracts/bhb/openapi.json \
  --input-file-type jsonschema \
  --output src/bhb_assistent/infra/bhb/dtos_generated.py \
  --output-model-type 'pydantic_v2.BaseModel' \
  --target-python-version 3.12 \
  --use-double-quotes \
  --use-schema-description \
  --field-constraints \
  --use-standard-collections \
  --use-union-operator \
  --snake-case-field
```

**Output volume**: ~12,000 lines / ~2,400 classes. Most are response wrappers and per-error-code definitions (`Request_ErrorCodeN`, `ReceiptsGet_ErrorCodeN`, …) that we never reference. The relevant **domain** types are a smaller subset: `Receipt`, `Posting`, `Transaction`, `Invoice`, `Debtor`, `Creditor`, `Postingaccount`, `CostLocation`, plus their associated value types and enums.

**Curated re-export**: `dtos.py` is hand-written and committed; `dtos_generated.py` is **gitignored** and regenerated. `dtos.py` re-exports only the types we actually use, with stable names that survive spec evolution:

```python
# src/bhb_assistent/infra/bhb/dtos.py — committed
from .dtos_generated import (
    Receipt,
    Posting,
    Transaction,
    Invoice,
    Debtor,
    Creditor,
    Postingaccount,
    CostLocation,
    Currency,
    # ...add as the gateway surface grows
)

# Hand-written domain types not in the spec live below.
class BookingHints(BaseModel): ...
class UserContext(BaseModel): ...
```

**Workflow**: a `Makefile` target (or `uv run` script) regenerates DTOs on demand. CI runs the same generator and asserts that committed code still imports cleanly from a freshly regenerated `dtos_generated.py` (a no-op test that fails when codegen output drifts away from `dtos.py`'s import list).

**`Makefile`** (excerpt):

```make
.PHONY: codegen-dtos
codegen-dtos:
	uv tool run --from 'datamodel-code-generator' datamodel-codegen \
	  --input contracts/bhb/openapi.json \
	  --input-file-type jsonschema \
	  --output src/bhb_assistent/infra/bhb/dtos_generated.py \
	  --output-model-type pydantic_v2.BaseModel \
	  --target-python-version 3.12 \
	  --use-double-quotes \
	  --use-schema-description \
	  --field-constraints \
	  --use-standard-collections \
	  --use-union-operator \
	  --snake-case-field
```

### DTOs

Domain types live in `infra/bhb/dtos.py` and are **codegen-generated** from `contracts/bhb/openapi.json` (see *DTO codegen* above). The generated module `dtos_generated.py` is gitignored; `dtos.py` re-exports a curated subset.

Representative shapes (illustrative — actual fields come from the spec):

```python
# Generated by datamodel-code-generator from contracts/bhb/openapi.json
class Receipt(BaseModel):
    type: str                    # 'invoice inbound' | 'invoice outbound' | ...
    counterparty: str
    invoice_number: str
    date: str                    # 'YYYY-MM-DD'
    amount: float
    currency: Currency
    vat_rate: float | None
    account: int | None
    # ...

class Posting(BaseModel):
    posting_account: int
    amount: float
    booking_date: str
    description: str
    cost_location: str | None
    # ...
```

Hand-written agent-internal types (not in the spec) live alongside:

```python
# Agent-internal — not from BHB; lives in agents/actions/booking/types.py
class PostingProposal(BaseModel):
    receipt_id: str
    suggested_postingaccount: int
    amount: float
    booking_date: date
    description: str
    confidence: float
    rationale: str
    alternatives: list["PostingProposal"] = []
```

When the BHB REST shape evolves, regenerating DTOs and updating `dtos.py`'s re-exports captures the change; mapping/parsing stays inside `infra/bhb/rest.py`.

## 5. `RetrievalProvider`

Used only by the RAG subgraph for **domain knowledge** (DATEV, SKR, German tax rules, BHB product help). Not used for Mandant/customer data.

```python
class RetrievalProvider(Protocol):
    async def query(
        self, *, text: str, top_k: int = 8, filters: RetrievalFilter | None = None
    ) -> list[RetrievalChunk]: ...
```

`RetrievalChunk` carries `text`, `source_id`, `source_url`, `score`, `metadata`.

- v1 impl: `BedrockKnowledgeBaseRetrieval` over a Bedrock Knowledge Base populated from S3 (uploaded DATEV/SKR/tax/BHB-help documents).
- Self-hosted future: `PgVectorRetrieval` over a `pgvector` table populated by the same ingestion pipeline.

Ingestion is out of scope for the v1 framework; assume an out-of-band content pipeline. The framework only needs the query side.

## 5b. `PiiFilter`

A dedicated, swappable text-scrubber that strips PII from free-form text while preserving everything else. Consumed at every text-emission boundary so the assistant can log raw text safely.

```python
# src/bhb_assistent/infra/providers/pii/__init__.py
class PiiFilter(Protocol):
    def scrub(self, text: str) -> str: ...
    """Returns the input text with PII patterns replaced by placeholders
    (e.g., 'IBAN', 'EMAIL', 'PHONE'). Idempotent and stateless."""
```

**Where it's used** (cross-cutting):
- `infra/providers/audit/redaction.py` — every free-form audit field is filtered before write.
- `obs/logging_.py` — structlog processor that scrubs every string value before emission.
- `obs/tracing.py` — OpenTelemetry span attribute scrubber.

**v1 implementation** (`infra/providers/pii/regex.py`): regex-based for structured PII — emails, IBANs, BICs, German tax IDs (`StNr`, `USt-IdNr`), phone numbers (German + international), postal codes, credit-card-shaped numerics. Tests use a golden-file PII corpus plus property-style fuzzing (generate random PII, assert no patterns survive scrubbing).

**Future implementations** (same interface, drop in via config):
- `infra/providers/pii/ner.py` — `spaCy` German NER for names and free-form addresses.
- `infra/providers/pii/llm.py` — small/cheap LLM-based filter for adversarial cases; higher cost, higher recall.
- `composite.py` — chain regex + NER; regex catches the structured patterns cheaply, NER catches the rest.

**Discipline:** All raw user/tool text passes through `PiiFilter.scrub()` before being written anywhere durable. Errors lean toward over-redaction (false positives are acceptable; PII leakage is not). This is what makes "log raw text everywhere" a safe default.

## 6. `GuardrailProvider`

Wraps Bedrock Guardrails today; abstracts so a self-hosted equivalent (regex + small classifier) can replace it.

```python
class GuardrailProvider(Protocol):
    async def apply_input(self, text: str) -> GuardedText: ...
    async def apply_output(self, text: str) -> GuardedText: ...

@dataclass(frozen=True)
class GuardedText:
    text: str            # possibly redacted
    blocked: bool        # True → caller should refuse the turn
    reasons: list[str]   # human-readable reasons
```

Wired by configuration (Bedrock Guardrail ID env var) but agent code is impl-agnostic. Front-door agent calls `apply_input` on the user message and `apply_output` on the model's final reply. Subgraphs may call it on intermediate generations as appropriate.

## 7. `MemoryProvider`

Long-term memory across conversations (per user / per customer). Distinct from the LangGraph **conversation checkpointer** (which persists graph state for one conversation/run).

```python
class MemoryProvider(Protocol):
    async def get(self, *, scope: MemoryScope, key: str) -> MemoryEntry | None: ...
    async def put(self, entry: MemoryEntry) -> None: ...
    async def list(self, *, scope: MemoryScope, prefix: str = "") -> list[MemoryEntry]: ...

@dataclass(frozen=True)
class MemoryScope:
    user_id: str        # always paired with customer_id (per identity convention)
    customer_id: str
```

v1 impl: Postgres-backed key-value (`memory_entries` table). Use cases v1 (minimal): user preferences (e.g., preferred SKR variant), recently-used Konten suggestions. We resist scope creep here — long-term memory is easy to over-engineer. Add semantic memory only when a concrete agent feature needs it.

## 8. `AuditSink` (briefly)

Defined here because it's a provider; full design in [`06-audit-observability.md`](06-audit-observability.md).

```python
class AuditSink(Protocol):
    async def record(self, event: AuditEvent) -> None: ...
    async def record_batch(self, events: list[AuditEvent]) -> None: ...
    async def flush(self) -> None: ...
    async def aclose(self) -> None: ...
```

Storage-agnostic. v1 default impl writes to Postgres. Pluggable to S3/ClickHouse/Kafka without changing anything outside `infra/providers/audit/`.

## 9. The `@bhb_tool` decorator

Agent tools are plain async Python functions wrapping `BhbGateway` calls. The decorator turns them into LangGraph-compatible tools, registers them in the global tool registry, attaches the args schema, declares HITL behavior, and routes through audit.

### Signature

```python
# src/bhb_assistent/agents/tools/decorator.py
def bhb_tool(
    *,
    name: str,
    description: str | None = None,    # falls back to the function docstring
    args_schema: type[BaseModel],
    auto_execute: bool = False,        # default is always False
    audit: bool = True,                # whether to emit tool.* audit events
    idempotent: bool = False,          # informational; affects retry policy
):
    """Decorator that registers a function as a BHB agent tool."""
```

### Example: a read tool

Tools never take `customer_id` or `user_id` as arguments — those are already in `state.user_ctx`. The model only supplies domain inputs.

```python
class ListPostingsArgs(BaseModel):
    period_start: date | None = None
    period_end: date | None = None
    postingaccount: int | None = None
    page: int = 1
    page_size: int = Field(default=25, le=100)

@bhb_tool(
    name="list_postings",
    args_schema=ListPostingsArgs,
    auto_execute=False,           # default; flipped to True via config in dev
    audit=True,
    idempotent=True,
)
async def list_postings(state: AgentState, *, args: ListPostingsArgs) -> ToolResult:
    """List Postings (Buchungen) for the active customer, with optional period and posting-account filters."""
    deps = state.deps
    page = await deps.gateway.list_postings(
        ctx=state.user_ctx,
        filter=PostingFilter(
            period=(args.period_start, args.period_end),
            postingaccount=args.postingaccount,
        ),
        page=Page(number=args.page, size=args.page_size),
    )
    return ToolResult.ok(payload=page.model_dump())
```

### Example: a write tool (used inside the booking subgraph)

```python
class AddPostingForReceiptArgs(BaseModel):
    draft: PostingDraftFromReceipt

@bhb_tool(
    name="add_posting_for_receipt",
    args_schema=AddPostingForReceiptArgs,
    auto_execute=False,           # always False; subgraph also has structural HITL
    audit=True,
    idempotent=False,
)
async def add_posting_for_receipt(
    state: AgentState, *, args: AddPostingForReceiptArgs
) -> ToolResult:
    """Add a Posting (Buchung) tied to a Receipt. Always behind HITL."""
    posting = await state.deps.gateway.add_posting_for_receipt(state.user_ctx, args.draft)
    return ToolResult.ok(payload=posting.model_dump())
```

### Per-tool override config

```yaml
# config/tools.yaml
defaults:
  auto_execute: false      # global default — never overridden in code

env_overrides:
  development:
    list_postings:        { auto_execute: true }
    list_receipts:        { auto_execute: true }
    list_postingaccounts: { auto_execute: true }
    get_receipt:          { auto_execute: true }
  staging:
    list_postings:        { auto_execute: true }
  production: {}            # nothing overridden — everything confirms
```

The decorator's runtime resolution: `effective_auto_execute = config.tools_overrides.get(tool_name, decorator_default)`.

The HITL gate logic itself lives in `agents/hitl/tool_gate.py`; see [`04-hitl.md`](04-hitl.md).

## 10. Discipline and CI checks for this layer

- `import-linter` forbids `agents/`, `api/`, `ui/` from importing provider modules (see [`01-architecture.md`](01-architecture.md) §5.1).
- Every `@bhb_tool`-decorated function must:
  - declare `args_schema` (Pydantic),
  - take `state: AgentState` as first arg,
  - have a non-empty docstring (model-facing description fallback).
- Every `BhbGateway` method must take `ctx: UserContext` as first arg. CI checks via AST.
- Every `infra/providers/*` module exports exactly one Protocol and ≥1 implementation; CI asserts the Protocol is `runtime_checkable` and that all impls satisfy it (`isinstance`-style check or `mypy --strict`).

## 11. Open items

- **OAuth migration path.** v1 uses manual credential entry; a later version replaces this with an OAuth-style flow BHB issues. The auth middleware and `UserContext` construction are the only components that change; downstream code already operates on opaque `user_id`/`customer_id` strings.
- **Credentials probe endpoint.** On conversation creation we validate the triplet by calling a cheap BHB endpoint (e.g., `/postings/get` with `rows=0`). Confirm with BHB which endpoint is most appropriate as a probe.
- **`id_by_customer` vs internal id ergonomics.** Several BHB endpoints accept both. Decision (v1): gateway methods take internal ids by default; overloads accept `id_by_customer` for convenience. Revisit if usage patterns argue otherwise.
- **Pricing-table maintenance.** v1 ships with a checked-in YAML; updates are manual. Future automation (e.g., scrape AWS pricing API on a schedule) is post-v1.
- **Bedrock Guardrails configuration** — concrete guardrail IDs and rule sets are owned by BHB compliance and configured per environment.
