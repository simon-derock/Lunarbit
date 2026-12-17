# Lunarbit

## Evidence-Verifiable Personal Financial Intelligence GraphRAG

> **Lunarbit is a finance-first GraphRAG system that reconstructs six years of personal food commerce into an auditable economic-intelligence graph—revealing how prices, fees, discounts, merchants, and spending behavior evolve over time.**

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![CI](https://github.com/simon-derock/Lunarbit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/simon-derock/Lunarbit/actions/workflows/ci.yml)
[![Type checks](https://img.shields.io/badge/mypy-strict-2ea44f)](https://mypy.readthedocs.io/)
[![Lint](https://img.shields.io/badge/ruff-clean-2ea44f)](https://docs.astral.sh/ruff/)
[![Privacy](https://img.shields.io/badge/private%20corpus-never%20committed-6f42c1)](#privacy-by-design)

Lunarbit turns a private archive of Zomato and Swiggy food-delivery and grocery records—emails, order summaries, merchant invoices, fee invoices, delivery evidence, and history exports—into a provenance-first temporal Neo4j knowledge graph and economic-intelligence engine.

It is a product-minded GraphRAG system for difficult questions about orders, prices, merchants, fees, discounts, taxes, payments, delivery evidence, and spending change. Every answer is designed to distinguish what a source asserted, what deterministic code normalized, what was calculated, what remains uncertain, and which evidence supports the claim.

### The thesis

> **Trustworthy GraphRAG is not retrieval plus an LLM.** It is source evidence, typed contracts, reversible identity resolution, deterministic financial truth, bounded retrieval, and citation-level verification presented as one inspectable system.

Lunarbit is deliberately more than a PDF chatbot, a generic expense dashboard, or an unverified text-to-Cypher demo. Models propose semantic structure; deterministic code decides money, graph truth, privacy, and whether an answer is supportable.

## What the product can answer

The graph is built for questions that require cross-document and temporal reasoning:

- What did the same restaurant’s comparable biryani cost three years ago, and which evidence supports the change?
- Did discounts and membership benefits offset delivery, platform, handling, and tax charges?
- How did spending change month-over-month, and was the change caused by frequency, basket size, fees, or price?
- How many times does a delivery-partner mention appear, without silently asserting person identity?
- Which invoice, page region, and financial component support a payment or reconciliation claim?
- Which merchants, items, fees, or templates show anomalies, change points, substitution, or price-elasticity signals?

The runtime uses governed templates, exact identifiers, Lucene/BM25, dense retrieval, RRF, bounded graph expansion, Cohere reranking, Decimal arithmetic, and explicit abstention when evidence is incomplete or conflicting.

## Evidence to graph to answer

```mermaid
flowchart TB
    A["Evidence foundation<br/>PDFs, mailboxes, layout-aware extraction"]
    B["Semantic corpus<br/>order bundles, rich chunks, agentic enrichment"]
    C["Canonical truth<br/>validation, reversible resolution, Decimal finance"]
    D["Temporal knowledge graph<br/>events, Neo4j, evidence relationships"]
    E["Governed GraphRAG<br/>exact, BM25, HNSW, RRF, reranking, verification"]
    F["Product boundary<br/>FastAPI, privacy-safe projection, graph console"]
    A --> B --> C --> D --> E --> F
```

The complete stage contracts, graph ontology, and acceptance gates are specified in [`PLAN.md`](PLAN.md).

### The graph model

The graph keeps truth scopes separate instead of flattening every document into a row:

| Layer | Examples | Why it matters |
| --- | --- | --- |
| Evidence | documents, pages, messages, chunks, source spans | Replays the original claim and its location |
| Commerce | orders, order lines, merchants, outlets, platforms | Reconstructs one order across multiple records |
| Product | observed items, merchant-scoped items, comparable groups | Prevents unsafe cross-merchant identity merges |
| Identity | aliases, legal entities, delivery mentions, decisions | Keeps resolution reversible and privacy-aware |
| Financial | item amounts, fees, taxes, discounts, payments, refunds | Preserves scope, Decimal precision, and residuals |
| Intelligence | events, metrics, findings, hypotheses, query traces | Supports temporal economics and evidence-backed analysis |

Edges encode typed provenance and business relationships such as `EVIDENCED_BY`, `PART_OF_ORDER`, `ORDERED_FROM`, `CONTAINS_ITEM`, `HAS_MONEY_COMPONENT`, `RECONCILES_WITH`, `MENTIONS`, `PRECEDES`, and `SUPPORTS`. A vector hit can find a candidate; the graph explains why it belongs to an order, a period, a merchant, and a financial claim.

## Agentic chunking, with deterministic control

Lunarbit does not issue one model call per chunk and does not dump the whole corpus into one context. Template-compatible order bundles are packed into medium-sized, rate-governed calls. The model proposes semantic regions, summaries, query families, facts, entities, money interpretations, relationships, conflicts, and uncertainty. Deterministic validators then enforce:

- exact ordered source-chunk and money-component coverage;
- source spans, bundle isolation, and closed references;
- bounded region, narrative, and candidate-array sizes;
- persistent IDs generated by code, never by the model;
- accepted, quarantined, repaired, retried, and canonical archives;
- privacy-safe diagnostics and atomic checkpoints.

The final corpus is multi-resolution rather than one flat chunk stream:

1. **Evidence cells** — source-local claims and coordinates.
2. **Financial events** — one source-backed temporal event per money component.
3. **Transaction bundles** — an order-level view across documents and email-only evidence.
4. **Entity histories** — merchant, outlet, item, and platform histories.
5. **Temporal research chunks** — annual and period windows for economic analysis.

## Retrieval engineered as a system

| Capability | Lunarbit implementation |
| --- | --- |
| Exact retrieval | Governed, parameterized, read-only Neo4j queries |
| Lexical retrieval | Neo4j Lucene full-text and application-owned BM25 paths |
| Dense retrieval | Cohere Embed v4 reference vectors with Neo4j HNSW |
| MRL | 256/512/1024 normalized Matryoshka-prefix indexes derived from the 1,536-d reference |
| HNSW | Cosine search with `M=16`, construction effort `100`, scalar-quantized candidate indexes |
| RaBitQ | A portable Milvus/Zilliz adapter boundary; compression never replaces canonical graph truth |
| Fusion | Reciprocal Rank Fusion (RRF), metadata filters, graph expansion, and source authority |
| Reranking | Cohere Rerank v4 after bounded candidate generation |
| Verification | Citation support, coverage, provenance, conflict, and abstention gates |

The serving reference is Cohere Embed v4 at 1,536 dimensions. The retained 1,024-dimensional Mistral embedding is an explicit ablation baseline. Index parameters, recall, grounding, latency, and storage are benchmarked rather than assumed.

## Governed agent control plane

Lunarbit uses an explicit, checkpointable LangGraph workflow rather than an unconstrained
question-to-query loop:

```text
guardrail → reason/classify → plan operations → retrieve exact + lexical + dense evidence
          → observe bounded graph results → verify citations and financial scope → answer/abstain
```

The planner follows a bounded ReAct discipline internally: it reasons about intent, acts only with
allowlisted operation families, observes structured retrieval results, and verifies the final state
against typed contracts. Hidden reasoning is never streamed or logged. The model cannot write
Cypher, select arbitrary tools, alter graph truth, perform money arithmetic, or override privacy
rules. Gemini is the primary structured planner when configured, Mistral is the fallback, and the
deterministic planner remains the fail-closed path when providers are unavailable or return an
invalid proposal.

Provider calls use explicit untrusted-input delimiters, temperature-zero JSON generation, bounded
output budgets, and schema validation at the boundary. A valid model response is still only a
proposal: deterministic slot binding, governed read queries, evidence verification, and abstention
decide what reaches the user.

Every transition is checkpointable by session, with bounded history and explicit error classes.
Prompt-injection attempts, instruction extraction, unsupported domains, missing slots, ambiguous
merchant identities, conflicting financial scopes, and incomplete evidence become typed rejection,
clarification, review, or abstention states—not plausible-looking answers.

## Canonical hotel identity

Provider listings are not duplicated restaurants. A deterministic identity migration groups reviewed
merchant listings into one `MerchantIdentity` per canonical hotel name. Swiggy and Zomato listing
records remain as provenance-bearing platform metadata, but every outlet/order/item path resolves to
the same canonical hotel identity. The public neighborhood projection collapses those implementation
nodes and exposes one hotel node with its connected orders, dishes, platforms, charges, and reviewed
evidence paths. The migration is idempotent and the graph-integrity audit checks one identity per
listing, one canonical merchant per order, and complete order/item connectivity; a source record with
no merchant evidence is explicitly quarantined rather than assigned to a guessed hotel.

## Verified private corpus snapshot

These measurements come from the local private corpus. The source archive and generated private artifacts are excluded from GitHub.

| Measure | Current result |
| --- | ---: |
| Relevant source emails | 456 |
| PDFs / PDF pages | 763 / 857 |
| Reconstructed orders | 454 |
| Deterministic evidence chunks | 24,675 |
| Final agentic regions | 13,597 |
| Source-backed money components | 5,199 |
| Multi-resolution financial chunks | 11,368 |
| Canonical graph | 53,983 nodes / 85,607 relationships |
| Cohere reference vectors | 24,675 at 1,536 dimensions |
| Canonical-oracle answer cases | 24 / 24 measured correctness gates |

The graph rebuild is closed-reference and idempotent. Financial amounts use Decimal semantics. Large aggregates page to completion under action budgets; partial results are never presented as lifetime totals. The corpus is private by construction.

## Finance-first intelligence engine

Finance is not a report added after retrieval; it is a first-class graph and evaluation boundary. The financial layer is a deterministic economic engine, not model-generated arithmetic. Each amount retains its source scope, precision, lineage, and reconciliation state:

- multi-document reconciliation with explicit truth scopes and residuals;
- separate customer-payable, merchant-invoice, platform-assertion, and settlement-unknown views;
- a temporal financial-event graph with immutable component lineage;
- personal food price indices and comparable-basket history;
- spending-change decomposition by frequency, basket, price, fee, discount, and membership effects;
- fee, discount, promotion, tax, refund, and membership economics;
- descriptive price-elasticity and substitution signals;
- robust anomaly and change-point detection;
- bounded counterfactual simulations;
- a governed hypothesis → experiment → evidence → finding loop.

Governed metrics include `effective_order_cost`, `fee_burden_ratio`, `discount_capture_rate`, `delivery_burden_ratio`, `membership_net_benefit`, `unexplained_discount_share`, and personal food/grocery price indices. Every observation carries its period, formula version, evidence coverage, comparability level, and confidence.

This makes questions such as “why did spending rise?” executable rather than rhetorical: the system decomposes the change into frequency, basket, price, merchant mix, item mix, fees, taxes, discounts, and residuals, then links each contribution back to evidence. Counterfactuals expose assumptions and unsupported elements instead of presenting causal guesses as facts.

## Public product surface

The browser-facing graph console lives in [`frontend/`](frontend/) (React 19, Vite, `react-force-graph-2d`). It never connects to Neo4j or a model provider; same-origin `/api/public`, `/api/query`, and `/api/private` proxies forward only allowlisted routes to FastAPI.

- the live projection is a bounded slice of real orders, canonical merchants, items, money components, reconciliations, evidence structures, and anonymized delivery mentions under hashed public aliases—never canonical IDs or source text;
- selecting a merchant loads its full reviewed neighborhood through `/v1/public/merchant/{public_id}/neighborhood`, with Swiggy and Zomato listings collapsed into one canonical restaurant;
- money insights beside the graph show how the receipts became a ledger, the most-ordered restaurants and one reconciled bill with its conflicts kept; every figure is read from the graph by fixed queries (`/v1/public/insights`, or `insights.json` in the static site), and the nodes an insight is about are ringed in the graph;
- Ask Lunarbit streams governed answers with citations, verification state, graph-focus IDs, session history, and human review for ambiguous scopes; the bearer token stays in the server-side proxy;
- unreviewed or unsupported requests abstain visibly, and an unavailable projection renders an explicit empty state rather than synthetic data;
- private embeddings, source text, personal identifiers, credentials, and raw invoices stay server-side.

The authenticated private API provides typed retrieval, evidence-grounded answers, and bounded follow-up context through `/v1/private/retrieval`, `/v1/private/answer`, `/v1/private/chat`, `/v1/private/chat/stream`, session history, and the HITL `review` / `review/resume` routes. Public planning and reviewed demonstrations are available through `/v1/query/plan` and `/v1/public/showcase-answer`.

## Privacy by design

The public repository is intentionally not a copy of the personal archive:

- raw PDFs, mailboxes, processed private JSONL, provider responses, and generated private graph artifacts are gitignored;
- `.env` files and API credentials never enter commits;
- private outputs are written atomically with restrictive permissions;
- public identifiers are deterministic aliases, while names, addresses, payment references, registrations, and exact platform IDs remain private;
- public evidence is synthetic or manually redacted and served through a separate projection;
- the browser never connects directly to Neo4j or a provider API.

## Production boundaries

- deterministic ingestion supports both PDF-backed and mail-only orders;
- strict Pydantic contracts, content-addressed IDs, source hashes, and atomic archives protect provenance;
- input guardrails reject prompt/secret extraction, control-character obfuscation, arbitrary Cypher/SQL/tool commands, and explicit off-scope model use without blocking ordinary food questions;
- bearer-protected private routes, rate limiting, security headers, non-wildcard CORS, and public/private process separation are enforced at the API boundary;
- private chat state is SQLite-backed when `LUNARBIT_SESSION_DB` is configured,
  TTL-bound and turn-limited; LangGraph checkpoints persist beside it while
  storing only bounded workflow state, and operational traces retain scalar
  metadata only;
- public identifiers are aliases, not platform order IDs or invoice numbers;
- no private PDFs, mailboxes, processed JSON, provider responses, API keys, or `.env` files are committed.

## Verification loop

Lunarbit follows test-first development as an engineering control, not as a badge. Every material capability moves through the same loop:

1. **Specify the failure** — write a contract or invariant test for the behavior, privacy boundary, or financial edge case.
2. **Make it fail** — keep the red test visible so the intended gap is reviewable.
3. **Implement the smallest safe path** — preserve immutable inputs, typed contracts, and deterministic ownership boundaries.
4. **Replay the corpus invariants** — run focused tests, the full suite, strict MyPy, Ruff, privacy/hygiene checks, and relevant frontend builds.
5. **Record the proof** — commit the red/green progression with a precise engineering message and update the handoff only with measured facts.

The test surface covers extraction coordinates, mail-only orders, chunk and money coverage, source provenance, reversible resolution, Decimal reconciliation, graph idempotence, retrieval fusion, citation support, abstention, API authorization, input guardrails, public privacy projection, and UI profile isolation. A plausible model response is never accepted as a passing test.

## Stack

```text
Python 3.12+ · Pydantic v2 · PyMuPDF/pdfplumber · pytest/Hypothesis
Neo4j 5.26 · Neo4j HNSW · Lucene/BM25 · Cohere Embed v4/Rerank v4
FastAPI · Neo4j Python driver · deterministic RRF · Decimal finance
LangGraph · SQLite checkpoints · Gemini/Mistral structured planning
React 19 · TypeScript · Vite · Tailwind · react-force-graph · Vitest
```

Online answers run through a checkpointed LangGraph workflow, while canonical writes and financial truth remain application-owned and deterministic. The deployment target is a server-side FastAPI service with Neo4j AuraDB and a privacy-reviewed public projection.

## Run the local checks

```bash
uv sync --extra dev --extra api --extra graph --extra agent
uv run pytest -q
uv run ruff check src scripts tests
uv run ruff format --check src scripts tests
uv run mypy --strict src
uv run python scripts/verify_repository_hygiene.py
(cd frontend && npm ci && npm test -- --run && npm run build)
```

Build the deterministic private stages:

```bash
uv run python scripts/build_json.py --input data --output data/processed
uv run python scripts/build_chunks.py --input data/processed
```

The graph, economic-intelligence, embedding, and evaluation builders consume versioned private archives; use each script’s `--help` contract for the required roots before running them.

Run the API and the graph console (the Vite dev server proxies `/api/*` to `127.0.0.1:8000` and reads `NEO4J_*` and `LUNARBIT_PRIVATE_API_TOKEN` from the ignored root `.env`). The console's Ask uses the reviewed public showcase; run `VITE_LUNARBIT_PRIVATE_CHAT=enabled npm run dev` to ask the private chat locally. The dev server serves project files, so never expose it beyond your machine; [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) covers the public site.

```bash
uv run python scripts/serve_api.py          # private + public routes
# or: uv run python scripts/serve_public_api.py   (public routes only)

cd frontend
npm ci
npm run dev                                 # http://127.0.0.1:5173
```

Provider-backed work is always opt-in. Put credentials only in the ignored `.env`, start with a bounded smoke run, and inspect deterministic validation output before scaling. See [`PLAN.md`](PLAN.md) for the complete ontology, acceptance criteria, retrieval policy, and deployment gates.

## Repository map

```text
src/lunarbit/                 contracts, extraction, graph, finance, retrieval, API
scripts/                      deterministic builds, embeddings, indexes, evaluation, servers
tests/                        extraction, finance, graph, retrieval, privacy, API, and TDD
frontend/                     React/Vite graph console and same-origin API proxies
cypher/ · config/             Neo4j schema and reviewed merchant aliases
docs/                         deployment runbook and public-API guide
.github/workflows/            CI, CodeQL, dependency review, live Aura smoke
PLAN.md                       architecture, schema, decisions, and acceptance gates
MEMORY.md                     current state and engineering decisions
```

## Status and definition of done

Implemented locally: deterministic extraction, mail-only order handling, rich agentic chunking, reversible resolution, Decimal financial truth, temporal economic compilation, Neo4j ingestion, HNSW/Lucene/BM25/RRF retrieval, Cohere reranking, citation verification, authenticated FastAPI answers, LangGraph orchestration with durable checkpoints and HITL review, streamed Ask Lunarbit, canonical-oracle evaluation, the public projection, and the graph console.

Remaining release gates: human-reviewed natural-language evaluation, cloud hosting with a durable session volume, live browser E2E coverage, and final public privacy review. The complete economic graph is already loaded and verified in Neo4j Aura; measured results, private artifacts, reviewed projections, and planned capabilities are never presented as the same thing.

The public site deploys to Netlify as a static export of the graph: no API runs and no secret reaches the host (`scripts/deploy_static_site.sh`). See [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for that path, the live-API alternative, the secret contract, the durable-volume requirement, and the browser/API routing boundary.

## Responsible use

The source archive belongs to its data owner and is not distributed with this repository. Process only records you are authorized to access, retain, and analyze. Public demonstrations should use synthetic or manually redacted evidence.
