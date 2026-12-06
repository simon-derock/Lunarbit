# MEMORY.md

## Session handoff

- Last updated: 2026-10-05
- Active phase: Product hardening and cloud-deployment preparation. The Aura-backed GraphRAG runtime, secure SSE Ask flow, browser proxy, durable SQLite session/checkpoint store, authenticated HITL review transitions and approved-answer resumption, frontend review control, Cortex favicon, citation identifiers, canonical merchant identity resolution, evidence-backed spend totals, and complete economic graph ingestion are implemented and pushed; remaining gates are human-reviewed language quality, durable production hosting, deployed-target E2E coverage, and final security/privacy review.
- Current branch: `main`, pushed to `origin/main`
- Repository: `https://github.com/simon-derock/Lunarbit.git`
- Last verified implementation commit: `1ef6c2f` (`docs(readme): describe the shipped frontend and runtime`), pushed to `main`.
- Recent commits: `1ef6c2f` README matches the shipped `/frontend` and runtime, `67f5913` single deployment runbook under `docs/`, `15e93f7` removed the dead synthetic `buildSnapshot` generator, `32ae8e3` regression test rejecting floating workflow action refs, `87d361d` immutable workflow action pins.
- Last passing local checks (2026-10-05): 365 Python tests, Ruff format/lint, strict MyPy across 45 modules, repository hygiene, frontend Vitest (20 tests), and TypeScript/Vite production build. Live checks were not rerun because Aura is unreachable (see Blocked).
- Previously passing checks (2026-09-24): 354 Python tests, 4 launcher tests, Ruff format/lint, strict MyPy across 45 modules, repository hygiene, frontend Vitest (20 tests), frontend TypeScript/Vite production build, live Aura snapshot and authenticated browser-proxy SSE plus HITL resume verification, all-route public release audit, browser-origin SSE proxy smoke test, production API image build/non-root inspection, green CI/CodeQL/live-Aura browser and release workflows using supported Node 24 runtimes and immutable action SHAs, and real Playwright desktop/mobile local smoke covering all three responsive menus (live 344-node/84-edge projection).
- Evaluation tooling: deterministic `compare_answer_variants` now scores baseline/candidate backends on identical goldens and fails non-regressing quality gates when citation, status, abstention, or HITL review quality drops. The report schema is `grounded-answer-evaluation-v1.1.0`.
- Deployment verification: the complete economic archive was loaded idempotently into Aura and verified at exactly 53,983 nodes and 85,607 relationships (298 write batches; replay unchanged). The production launcher returned `/health` 200, `/ready` 200 with `graph=configured`, a live 346-node/99-edge bounded navigation projection, authenticated hybrid retrieval (`verified`, 30 dense + 30 lexical candidates, 10 evidence citations), and ordered SSE chat events. The local smoke server used a temporary writable session volume and was stopped after verification.
- Aura operational repair (2026-09-13): applied the deterministic merchant-identity migration that had been present in the repository but absent from the live database. Aura now contains 102 canonical merchant identities, 139 provider-preserving `CANONICAL_OF` edges, and 395 orders linked through a canonical identity. Live merchant-count and global restaurant-ranking Ask queries now return `verified` answers with citations and graph-focus events through the Vite proxy.
- Aura (2026-10-05): the instance was paused and has been resumed. Live graph: 54,094 nodes / 86,172 relationships (the 2026-09-24 baseline plus 109 `MerchantIdentity` and 2 pseudonymous `PersonIdentity` nodes from later migrations); 454 orders = 421 resolved food + 32 Instamart + 1 quarantined food order.
- Repository-boundary violation (open): commit `495f033` (2026-09-02) tracked `samples/` (provenance-unknown images and `samples/ref/` reference code) and the multi-key `scripts/run_mistral_agentic_chunking.py`, contradicting the 2026-08-25 licensing decision and the execution rules below. No secrets were found in either. Awaiting an owner decision: untrack, purge history, or confirm redistribution rights.
- Graph-integrity audit (2026-10-05, live Aura): `orders_with_conflicting_merchant_paths` = 0 after the approved correction (was 70; see the 2026-10-05 decision), `food_orders_missing_outlet` = 26 (Zomato orders linked directly to their canonical restaurant by the repair; expected), `orders_with_multiple_outlets` = 27 (two Swiggy listings of the same restaurant; provenance, not conflict), `numeric_only_item_names` = 19 (platform-fee cells extracted as items; live nodes predate `quality_status`, so governed item queries also filter by name), zero orders with multiple canonical merchants, one intentionally quarantined food order. Run with `uv run --env-file .env python scripts/audit_graph_integrity.py`; the script does not load `.env` itself.
- Merchant correction applied to Aura (2026-10-05, owner-approved): 70 misassigned direct `ORDERED_FROM` links replaced in one transaction (141 changes incl. one idempotent quarantine). The pre-apply plan was byte-identical to the reviewed plan; the removed edges and their properties are backed up privately under `data/private_ops/`. Verified: replanning yields no edge actions, governed merchant ranking totals 421 orders across 108 restaurants, Grand Chettinadu Restaurant 12 orders (was 82), graph totals unchanged at 54,094 / 86,172.

## Goal-loop scope (2026-09-01)

The finish line is a deployable, privacy-safe financial-intelligence product, not a planner-only demo. Work in dependency order and push each coherent red/green slice.

1. **Answer contract:** expose safe citation metadata, claim coverage, calculation provenance, and graph-focus IDs without raw evidence leakage.
2. **Graph-aware streaming:** emit delimiter-protected `thinking`, `retrieval`, `calculation`, `citation`, `graph_focus`, `answer`, `done`, and safe `error` events; highlight only returned IDs.
3. **Conversation durability:** use the authenticated SQLite-backed session/checkpoint store when `LUNARBIT_SESSION_DB` is configured; history listing, TTL, capacity limits, review-state persistence, and restart recovery are covered. Keep the process-local store only for tests/development.
4. **HITL:** pause for sensitive scope expansion, identity ambiguity, or any mutation proposal; authenticated operators can transition pending turns exactly once through `/v1/private/chat/{session_id}/review` and resume the original bounded read-only answer through `/v1/private/chat/{session_id}/review/resume`; graph writes remain disabled.
5. **Frontend product loop:** answer card, citation cards, graph path inspection, history/session restore, reconnect/timeout states, and mobile accessibility.
6. **Senior data-science layer:** reusable feature tables, temporal spend trends, personal food-price index, fee/discount decomposition, robust anomalies/change points, interpretable cohorts, uncertainty bounds, and reproducible metric definitions.
7. **Evaluation:** human-reviewed golden questions, entity-resolution metrics, retrieval recall/MRR, citation coverage, abstention quality, latency/cost, and A/B comparison of answer/visual variants.
8. **Production security:** HTTPS/reverse proxy, strict CORS, secret manager and rotation, least-privilege Aura credentials, rate/request limits, audit-safe logs, dependency/image scanning, backups, readiness probes, monitoring, alerts, and rollback drills.
9. **Release automation:** CI gates for Python/frontend lint, type checks, TDD, integration, live Aura SSE plus HITL resume smoke tests, privacy-leakage checks, build artifacts, migration checks, and deployment smoke tests. Browser-level Playwright coverage remains a deployment-target gate.
10. **Release documentation:** update `PLAN.md`, this memory, README, architecture/runbook, data dictionary, model/provider cards, and public disclosure; review the final deployment with no private artifacts in Git or browser.

### Execution rules for this loop

- Read `PLAN.md` and this file before every slice; use SDD contracts and acceptance tests before implementation.
- Keep deterministic code authoritative for IDs, money, graph truth, privacy, query budgets, verification, and abstention. LLMs may propose structured intent/prose only.
- Use Gemini as primary planner, Mistral as fallback, Cohere Embed/Rerank for retrieval; never expose provider keys in frontend code.
- Run focused red/green tests, live Aura/API/browser checks, and relevant A/B measurements before each push.
- Commit professional Conventional Commit messages on `main`; stage explicit safe paths only. Never commit `samples/`, private PDFs/mail/JSONL, `.env`, provider responses, or the multi-key chunking runner.

## Current state

- Completed:
  - Read `PLAN.md` and audited every source container, manifest, email, and PDF in `data/`.
  - Verified 456 relevant source emails, 763 unique PDFs, and 857 PDF pages.
  - Verified native text and coordinate extraction for all PDFs; current files do not require OCR by default.
  - Classified eight document roles and identified Swiggy manifest order-ID conflicts.
  - Established the current evidence-based total of 454 orders under the counting policy below.
  - Added a deny-by-default `.gitignore` for private commerce data and secrets.
  - Added strict Pydantic source-message, source-document, candidate, evidence, and inventory contracts.
  - Implemented deterministic ingestion for acquisition manifests and Takeout mboxes, including mail-only order evidence.
  - Added content-addressed IDs, manifest integrity checks, content-aware document roles, labelled order-ID extraction, and history-row deduplication.
  - Added atomic, byte-stable private JSONL output with `0600` permissions under ignored `data/processed/_inventory/`.
  - Added strict page, bounding-box, text-block, key-value, table, image, quality, document, and manifest contracts.
  - Implemented native text/layout extraction, table header links and merged-cell spans, image inspection, and deterministic reading order.
  - Added private per-document manifest/document JSON, page JSONL, Markdown previews, and lossless WebP page renders.
  - Added explicit OCR-required/quarantine routing for failed pages; every current page passed native extraction.
  - Preserved private email body text with HTML block boundaries so attachmentless messages can produce semantic evidence.
  - Added deterministic routing for order summaries, invoices, fee/tax documents, history tables, and email orders.
  - Added UUID5 evidence chunks with source regions, table coordinates, raw/normalized/summary/embedding representations, and query-family routing.
  - Added evidence-supported candidate facts, entity mentions, money components, and graph candidates without promoting them to canonical truth.
  - Added an atomic validator boundary that quarantines malformed agentic proposals without partial acceptance.
  - Added reproducible chunk archive and benchmark scripts covering every document and message source.
  - Corrected historical labelled Swiggy order-ID extraction, resolving 26 previously provisional orders.
  - Benchmarked Cloudflare Workers AI GLM-4.7-Flash, then selected `@cf/google/gemma-4-26b-a4b-it` after live comparison.
  - Added deterministic order-relevant batching with table preservation, mail-only cohort packing, hard prompt limits, and no one-chunk calls.
  - Added typed model-response validation for complete coverage, exact-source entities and relations, and cross-order isolation.
  - Added a sequential, opt-in runner that requires an explicit call cap and writes validated results privately with mode `0600`.
  - Expanded agent inputs to include deterministic text representations, coordinates, tables, facts, entities, money, graph candidates, confidence, completeness, validation, and privacy metadata.
  - Expanded proposals with bundle-scoped semantic regions, retrieval text, query families, exact facts/entities, money interpretations, governed relations, conflicts, and uncertainty.
  - Pinned Google's official Gemma 4 tokenizer and retained the verified 64k target and 80k input-token ceiling inside its 256k context.
  - Packed up to six template-compatible PDF or mail order bundles per call while deterministically rejecting all cross-bundle regions.
  - Added local `.env` loading and ignored the observed `.emv` typo without opening or tracking that credential-bearing file.
  - Added Cloudflare's documented SSE transport, low-reasoning/no-thinking controls, complete-stream and truncation guards, and a 600-second socket/wall-clock deadline.
  - Added privacy-safe JSON/schema diagnostics that retain only validation error types and field locations.
  - Replaced unstable free-form JSON with one required `submit_agentic_regions` function call generated from the Pydantic response schema.
  - Added exact ordered source and money-component coverage manifests, evidence-constrained batch/bundle/chunk identifiers, and deterministic entity-candidate tuples.
  - Added explicit region, narrative, and candidate-array bounds after money-dense pilots demonstrated that unconstrained rich output could exhaust 24,000 completion tokens.
  - Added privacy-safe transport categories and numeric-only Cloudflare error codes without retaining provider messages or private partial responses.
  - Verified the SSE event shape with a non-private request and ran isolated private pilots; all private artifacts remain ignored and mode `0600`.
  - Recorded TDD progression as separate red-test and green-implementation commits.
  - Completed 1,308 accepted agentic batch results containing 13,889 semantic regions with exact coverage of all 24,675 deterministic chunks and 5,199 money components.
  - Added deterministic post-processing that removes call-local aliases, restores supplied facts and entities, rejects candidates outside the deterministic contract, specializes duplicate embedding text, and enriches safe sparse regions without mutating the original model archive.
  - Produced a private repaired archive with exact bundle, source, money, fact, entity, and relation invariants and a content-addressed quality manifest.
  - Retried the 1,254 semantic-warning regions as 255 rate-governed batches, then deterministically repaired and accepted 1,388 replacement regions.
  - Compiled one canonical private region archive with deterministic region IDs, exact source and money coverage, batch/model provenance, and explicit residual quality flags.
  - Completed a second 248-batch semantic pass over complete conflict bundles and deterministically selected retries only when they reduced bundle-level evidence risk.
  - Compiled the final Phase 2 archive with all 24,675 source chunks and 5,199 money components represented exactly once, 13,597 unique deterministic region IDs, and zero blocking quality defects.
  - Resolved 559 immutable order-evidence records into 453 exact platform orders and 1 provisional order while retaining 105 duplicate evidence links and reversible decisions.
  - Resolved 1,231 entity mentions into 139 platform-scoped merchants, 423 provisional per-order outlets, 4 legal entities, and 4 mention-only delivery records without inferring any person identity.
  - Produced 320 source-backed item observations and 245 merchant-scoped items; cross-merchant canonical items and comparable groups remain intentionally unasserted.
  - Normalized all 5,199 source amounts into Decimal-backed financial truth records and ran 256 document/scope reconciliations without inventing a global zero-sum.
  - Compiled 48,784 typed nodes and 70,010 relationships into a closed-reference, storage-neutral canonical graph with content-addressed archives.
  - Loaded the complete graph into local Neo4j through indexed, parameterized, idempotent batches and verified that a replay leaves counts unchanged.
  - Embedded all 24,675 evidence chunks in 193 resumable batches with 1,024-dimensional `mistral-embed-2312` vectors.
  - Created an online Neo4j HNSW vector index with cosine similarity, scalar quantization, `M=16`, and construction effort `100`, while retaining full vectors on evidence nodes.
  - Added exact, full-text, dense, reciprocal-rank-fused, graph-expanded retrieval with fact-specific source authority and citation-level abstention gates.
  - Added Graph-O1-inspired action, depth, candidate-path, relationship, row, and read-only query limits before database execution.
  - Compiled all 5,199 canonical money components into exactly 5,199 temporal financial events and 5,199 evidence cells using source-message occurrence time, immutable component lineage, and deterministic event semantics.
  - Compiled 11,368 multi-resolution financial chunks spanning evidence cells, financial events, transaction bundles, 529 merchant/outlet histories, and seven annual research windows.
  - Extended the private graph to 53,983 nodes and 85,607 relationships, loaded it into local Neo4j twice, and verified identical counts after replay while preserving vector properties.
  - Added reviewed-basket personal food price indexing, exact spending-change decomposition, fee/discount/membership economics, descriptive elasticity/substitution signals, robust anomaly/change-point detection, immutable counterfactuals, and a governed hypothesis-to-finding loop.
  - Added an authenticated `/v1/private/answer` runtime using only allowlisted read queries, bounded pagination, Decimal arithmetic, citation verification, and explicit abstention; raw evidence text never enters the response contract.
  - Built private answer goldens from immutable JSONL archives rather than Neo4j and passed 24 of 24 canonical-oracle cases across financial aggregation, price history, merchant counts, delivery mentions, and abstention.
  - Implemented a Next.js 16 public workspace with overview, graph explorer, economic terrain, transactions, evidence lab, and benchmark routes.
  - Added four fully isolated synthetic commerce profiles and five independent visualization profiles, persisted in local state and shareable query parameters.
  - Translated the reviewed Dark Chromatic references into code-native constellation, terrain, signal, receipt, proof, and benchmark visual systems without committing the private sample directory.
  - Verified all six routes through interaction tests, strict TypeScript, ESLint, production build, and headless desktop/mobile visual review.
  - Added a keyboard-accessible governed query console with 16 question-matched synthetic answers, explicit calculations, profile-closed graph traces, and pre-traversal abstention for unreviewed requests.
  - Added Nexus Insight as the active public topology console, connected only to the public FastAPI contract and never directly to Neo4j.
  - Added a live Neo4j aggregate projection that exposes only graph classes, relationship types, and counts; canonical IDs, properties, source text, and private records remain unavailable to the browser.
  - Added a bounded public showcase-answer endpoint: reviewed synthetic scenarios return a deterministic calculation, graph path, and public evidence card; all other prompts explicitly abstain.
  - Added a public-only FastAPI launcher that omits private GraphRAG routes, requires an explicit non-wildcard CORS allowlist, works with a synthetic fallback, and can attach to the aggregate Neo4j projection with read-only queries.
  - Added a thread-safe 15-second cache around the already-safe aggregate projection to prevent concurrent public requests from multiplying Neo4j count queries.
  - Added repository hygiene contracts and GitHub Actions CI covering Python tests, strict typing, Nexus Insight build, public-container audit, and private-artifact exclusion on pull requests and pushes to `main`.
  - Corrected Nexus Insight status disclosure so synthetic fallback and live aggregate Neo4j projection are visibly distinct.
  - Added deterministic question and slot guardrails that normalize Unicode, reject control/format obfuscation, prompt/secret extraction, arbitrary Cypher/SQL/tool commands, and explicit off-scope model-use tasks while regression-testing ordinary food-commerce phrasing.
  - Added a private `/v1/private/chat` contract with TTL-bound process-local sessions, bounded follow-up context, explicit slot carry-forward, high-confidence platform/fee inference, safe missing-scope abstention, and generic expired-session handling.
  - Added generated request correlation IDs and a bounded privacy-safe trace sink for routing, retrieval, verification, abstention, latency, and chat-turn metadata; trace attributes cannot contain raw questions, answers, evidence, secrets, or Cypher.
- In progress: Public privacy review and cloud deployment preparation. The current public UI consumes only the reviewed FastAPI contract. HITL exposes explicit clarification, identity-ambiguity, and financial-conflict review metadata; authenticated approval and read-only answer resumption are implemented, while graph writes remain disabled.
- The dependency lock constrains AnyIO to `<4.15` because the local locked httpx 0.27 ASGI test transport deadlocks with AnyIO 4.15; `uv lock --check` passes. A local shell-specific sync-worker hang remains separately reproducible even with the corrected lock and is not treated as an application result.
- Pending external input: public deployment target, durable host volume, and final privacy-reviewed API exposure. Aura credentials are configured locally and provider credentials load from the ignored `.env`; do not expose or commit them.
- Retrieval architecture now includes adaptive Matryoshka embeddings, HNSW
  graph navigation, and RaBitQ quantization as first-class planned production
  capabilities. The design retains full-precision vectors for reranking and
  evidence audits while compressed indexes provide scale-efficient candidate
  search across future Neo4j, Zilliz/Milvus, LanceDB, and CockroachDB
  projections.
- Schema/model/index versions in use: extraction `1.0.0`, chunk schema `1.0.0`, agentic contract `1.5.0`, post-processing `1.0.0`, canonical graph `v1`, economic corpus `economic-corpus-v1.0.0`, financial chunks `financial-intelligence-chunks-v1.0.0`, retrieval policy `hybrid-retrieval-v1.0.0`, answer evaluation `grounded-answer-evaluation-v1.1.0`, package `0.1.0`.
- Latest metrics snapshot:
  - Relevant source emails: 456
  - Excluded unrelated emails: 1
  - Unique PDFs: 763
  - PDF pages: 857
  - PDF-backed ordinary order messages: 403
  - Mail-only order messages: 51
  - History report documents: 2
  - History rows deduplicated against ordinary evidence: 73
  - Native-quality complete documents: 763 of 763
  - Extracted text characters: 1,236,136
  - Detected tables: 620
  - Detected images: 1,668
  - OCR-required or quarantined documents: 0
  - Private artifact files: 3,913, all mode `0600`
  - Deterministic processed-archive SHA-256: `ff327694b2c831fbe530785904b59bae6515dc931d65292eac2371a7c196429c`
  - Chunk evidence sources: 1,219 accepted, 0 quarantined
  - Rich evidence chunks: 24,675 valid, 0 invalid
  - Candidate assertions: 4,096
  - Candidate entity mentions: 1,231
  - Candidate money components: 5,199
  - Phase 1 tables preserved as table chunks: 620 of 620
  - Mail-only evidence: 51 messages; 50 with order ID, 24 with explicit merchant, 31 with explicit money
  - Unsupported candidate rate: 0
  - Deterministic chunk-archive SHA-256: `71f9c919d6d71e677dc49dd30920a4dd0a356131ac97fa5560af3bbb98b60d4e`
  - Agentic order-evidence bundles: 456
  - Agentic input chunks covered: 24,675 of 24,675
  - Planned rich model calls: 423
  - Chunks per call: minimum 2, average 58.33, maximum 95
  - Exact rendered input tokens including dynamic tool schema: minimum 8,017, average 53,674.85, maximum 79,351
  - Reserved completion tokens per call: 24,000
  - Remaining context headroom at largest call: 152,649 tokens
  - Gemma tokenizer revision: `google/gemma-4-26B-A4B-it@4d7ae4984b7db7de8f8457170b3f1a419ee76d52`
  - Agentic batching concurrency: 1
  - Agentic input quarantines: 0
  - Deterministic agentic plan SHA-256: `fe99da2d4996eb634f9f2abb81c940deb0300303f01666af3f4f7f36b3f6125e`
  - Accepted agentic result files: 1,308
  - Agentic semantic regions: 13,889
  - Deterministically repaired regions: 5,420
  - Temporary call-local references removed: 7,946
  - Restored supplied fact candidates: 418
  - Restored supplied entity candidates: 59
  - Removed candidates outside the deterministic contract: 26 facts and 190 entity occurrences
  - Initial semantic retry targets: 1,254 regions across 759 result batches
  - Repaired agentic archive SHA-256: `3460f2c39106dc5ec5d2b3adc3ceadc433fc5b887354020eea5504fafb6a6124`
  - Targeted semantic retry batches: 255 accepted of 255
  - Second semantic retry batches: 248 accepted of 248, zero quarantines
  - Final canonical agentic regions: 13,597
  - Final canonical baseline regions retained: 10,736
  - Final canonical semantic-retry regions selected: 2,861
  - Residual explicitly flagged regions: 334
  - Residual quality flags: 296 deterministic fallbacks, 9 sparse regions, 30 under-cited amount conflicts
  - Final canonical agentic-region archive SHA-256: `9279ed9ad95cf1b4186f23d7abd270ec4524df1366c31e0cc90ff5d5c595939e`
  - Orders with recoverable unique IDs: 453
  - Provisional one-message/one-order records: 1
  - Current combined order total: 454
  - Order-resolution archive SHA-256: `0b32ab2a462cf3a64f2bc544515458b6ce544ef3818a0b3c8288a81e4f149a23`
  - Entity-resolution archive SHA-256: `99963af87ecf6d1fb63fc6fbff6f20f140dc9d37874c0cb70366363ec0c2ca6f`
  - Product-resolution archive SHA-256: `654230dd537ad4ed526521eddaf45b53b34ba69c27389b16df479cf23353cb1e`
  - Financial archive SHA-256: `3ef5de0ec2199199727f54f4539669c3fb1a3153981f25919ed0b9b279e4f078`
  - Reconciliations: 256 total; 57 exact, 199 explicitly conflicting
  - Canonical graph nodes: 48,784
  - Canonical graph relationships: 70,010
  - Temporal economic graph nodes: 53,983
  - Temporal economic graph relationships: 85,607
  - Financial events and evidence cells: 5,199 each
  - Multi-resolution financial chunks: 11,368
  - Entity histories: 529
  - Annual research windows: 7
  - Graph node archive SHA-256: `af4517cc4be79f6bb5a4878bc5b57976c71df1fb3db53e6f431c93ae046b07dd`
  - Graph relationship archive SHA-256: `3cb2c3607034d948942a17dda9734ef0344d95bd4479782df20d54ac7abd3093`
  - Embedded evidence nodes: 24,675 of 24,675 across 193 batches
  - Dense vector dimensions: 1,024
  - Live hybrid candidates: 30 dense, 30 lexical, 10 fused, 10 graph-expanded
  - Live evidence verification: verified
  - Canonical-oracle answer cases: 24
  - Answer status, exact answer, exact calculation, fact-count, citation-support, and abstention accuracy: 100%
  - Governed-answer local latency: P50 15.87 ms, P95 256.19 ms
  - Passing automated tests: see the Session handoff above.

## Compact agent transfer prompt

Copy the XML below as initialization context when handing Lunarbit to another coding agent.

```xml
<lunarbit_handoff version="3" updated="2026-10-05">
  <identity>
    <repo path="/home/simon/Lunarbit" remote="https://github.com/simon-derock/Lunarbit.git" branch="main" />
    <mission>Build a user-owned, privacy-safe, evidence-verifiable personal-commerce GraphRAG and financial-intelligence product from six years of food-order records.</mission>
    <positioning>Cross-platform order reconstruction, temporal economic graph, deterministic finance, source citations, guarded GraphRAG, and public-safe visualization in one system; do not describe it as a generic PDF chatbot or universal fintech platform.</positioning>
  </identity>
  <operating_rules>
    <truth>Deterministic code owns IDs, extraction, normalization, money, reconciliation, graph truth, privacy, retrieval budgets, validation, and abstention. LLMs propose semantic regions and hypotheses only.</truth>
    <privacy>Private PDFs, mail, raw evidence, processed archives, credentials, .env files, API keys, and private identifiers never enter Git or the browser. Private artifacts remain ignored and mode 0600.</privacy>
    <scope>Food commerce and personal economic intelligence: orders, merchants, items, fees, taxes, discounts, memberships, delivery mentions, temporal events, price indices, decomposition, anomalies, elasticity, counterfactuals, and evidence-backed findings.</scope>
    <safety>Use allowlisted parameterized read-only Cypher, bounded traversal/pagination/sessions, guardrails, citation verification, and explicit abstention. Never generate arbitrary Cypher, leak prompts/secrets, or answer unsupported questions.</safety>
  </operating_rules>
  <corpus orders="454" source_emails="456" unique_pdfs="763" pages="857" evidence_chunks="24675" money_components="5199" financial_chunks="11368" graph_nodes="53983" graph_relationships="85607" />
  <pipeline>
    <stage name="extract">data/ source messages and PDFs -&gt; deterministic text/layout/tables/images, roles, manifests, mail-only evidence, quarantine.</stage>
    <stage name="chunk">UUID5 evidence chunks preserve source regions, coordinates, raw/normalized/summary/embedding text, facts, entities, money, graph candidates, confidence, and query families.</stage>
    <stage name="agentic">Medium bounded batches, sequential/rate-governed calls, rich semantic regions and relations; validate exact bundle/source/money coverage; quarantine malformed output; never let model IDs become canonical.</stage>
    <stage name="resolve">Deterministic order/entity/product resolution and scoped financial reconciliation; preserve conflicts, duplicate evidence, provisional records, and reversible decisions.</stage>
    <stage name="graph">Canonical temporal Neo4j graph: Profile, Platform, Merchant, Outlet, Order, Item, Money, FinancialEvent, EvidenceCell, Document, Message, EntityMention, Finding, ResearchWindow and typed relationships with provenance.</stage>
    <stage name="retrieve">Exact + BM25/full-text + dense Cohere/MRL + HNSW + RRF + graph expansion; compressed ANN is not truth; full vectors and evidence citations remain authoritative. RaBitQ is an adapter capability, not a semantic change.</stage>
    <stage name="answer">FastAPI governed runtime verifies citations and deterministic calculations, carries bounded conversation state, records privacy-safe traces, and abstains on unsupported or incomplete evidence.</stage>
  </pipeline>
  <interfaces>
    <private>FastAPI /v1/private/retrieval, /answer, /chat, /chat/stream (SSE), /chat/{session_id}/history, /review, and /review/resume; LangGraph with SQLite checkpoints; returns no raw source text.</private>
    <public>/health, /ready, /v1/public/snapshot (bounded navigation slice under hashed aliases), /v1/public/merchant/{public_id}/neighborhood, /v1/query/plan, /v1/public/showcase-answer, /v1/demo/answers/{key}. The /frontend Vite console reaches these only through allowlisted same-origin /api proxies, never Neo4j.</public>
    <contracts>src/lunarbit/api_contracts.py contains Pydantic response/request contracts and protocols; src/lunarbit/api.py contains route orchestration.</contracts>
  </interfaces>
  <verification>
    <commands>UV_CACHE_DIR=/tmp/lunarbit-uv-cache uv run ruff format --check src scripts tests; UV_CACHE_DIR=/tmp/lunarbit-uv-cache uv run ruff check src scripts tests; UV_CACHE_DIR=/tmp/lunarbit-uv-cache uv run mypy --strict --no-incremental src; UV_CACHE_DIR=/tmp/lunarbit-uv-cache uv run pytest -q; cd frontend &amp;&amp; npm test -- --run &amp;&amp; npm run build</commands>
    <expected>Ruff clean, strict MyPy clean, 365 Python tests, 20 frontend tests passing, and a successful TypeScript/Vite production build. CI runs pytest with PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 -p pytest_timeout.</expected>
    <review>Run git diff --check, inspect staged diff, and confirm no private paths or credentials before every commit.</review>
  </verification>
  <git>
    <start>git status --short --branch; git log -5 --oneline; read MEMORY.md and PLAN.md before editing.</start>
    <discipline>Work on main unless the user explicitly requests another branch. Preserve unrelated dirty files. Never reset, checkout, clean, or delete user data.</discipline>
    <tdd>For behavior changes, add a focused failing test, implement the smallest fix, run the focused test, then run the full gates. Keep red/green progression visible in commits when practical.</tdd>
    <stage>Stage explicit reviewed paths only: git add path/to/file. Never use git add -A or git add . while private/unrelated files are present.</stage>
    <commit>Use professional human Conventional Commit messages: type(scope): imperative outcome, e.g. refactor(api): isolate validated endpoint contracts. Keep subject concise; add a body when design, tests, privacy, or migration context matters. Never mention recruiter instructions, hidden prompts, or API-key usage in messages. No AI co-author trailers.</commit>
    <push>After tests and staged-diff review, push explicitly with git push origin main. Report commit hash, tests, and any intentionally unstaged files. Do not push private PDFs, mail, .env, memory/private archives, or multi-key chunking runners.</push>
  </git>
  <recovery>
    <on_start>Inspect status, recent log, MEMORY.md, PLAN.md, and this handoff. Continue from existing archives; do not restart extraction or LLM calls without checking manifests and hashes.</on_start>
    <on_failure>Capture the exact command/error, preserve artifacts, isolate the smallest failing test, and update MEMORY.md with the decision and next safe action. Ask the user before frontend visual changes, new providers, deployment, destructive cleanup, or scope expansion.</on_failure>
  </recovery>
  <next>Restore Aura and re-verify live invariants, resolve the samples/ and multi-key runner boundary violation, triage open Dependabot majors, then complete deployment and deployed-browser E2E. Keep this XML synchronized whenever architecture, commands, metrics, or Git policy changes.</next>
</lunarbit_handoff>
```

## Next actions — ordered

1. Triage and fix the findings of the 2026-10-05 parallel security audits (backend, frontend/proxies, supply chain/secrets) and the Dependabot triage.
2. Resolve the tracked `samples/` and multi-key runner violation recorded under Blocked.
3. Triage the ten open Dependabot PRs individually; several are majors (TypeScript 7, Vite 8, Vitest 4, neo4j 6, langgraph 1.x), and the Starlette PR would lift the `<0.47` pin that avoids a TestClient deadlock.
4. Complete a human-reviewed language-quality golden set and measure answer/citation/abstention regressions.
5. Run the browser verifier against the chosen deployment target, including SSE chat, citations, graph focus, reconnect, and mobile layout; CI now covers the public graph shell and responsive menus against a synthetic container.
6. Complete cloud release rehearsal: Aura secrets, durable session volume, HTTPS/CORS, monitoring, backups, rollback, and privacy review.
7. Publish the reviewed public deployment and record its image digest, schema/index versions, and release evidence.

## Decisions — append-only, newest first

### 2026-10-05 — Order-local evidence and outlet precedence for merchant identity

- Decision: The merchant repair reads evidence only from sources that document exactly one order, treats a unique outlet-path identity as authoritative, reports contradicting order-local evidence as a conflict instead of choosing, and replaces direct links that disagree through reversible `remove_direct`/`add_direct` actions. Governed answer templates reach orders through a scoped `CALL (identity) { direct UNION outlet path }`, so each order counts once per restaurant, and item templates exclude numeric fee artifacts. The audit adds `orders_with_conflicting_merchant_paths`.
- Rationale: The 2026-09-14 repair read every chunk of two shared Swiggy order-history reports (73 and 32 orders) as each order's evidence; the longest restaurant name in the report won, linking 70 orders from about 30 restaurants directly to Grand Chettinadu Restaurant. Private answers did not see the error only because they ignored direct links, which also hid 26 legitimate direct-only Zomato orders. The public merchant neighborhood did follow the bad links.
- Alternatives rejected: Trusting text matches over resolved outlets; deleting all direct links (loses the 26 legitimate ones); switching templates to direct links only (fresh builds emit outlet paths only); applying the data correction without a reviewed plan.
- Files/contracts affected: `scripts/repair_order_merchant_paths.py`, `scripts/audit_graph_integrity.py`, `src/lunarbit/retrieval.py`, and their tests. The delivery-mention template also now filters by name through `WITH ... WHERE`; previously any name returned all four mentions.
- Validation performed: 381 Python tests, Ruff, strict MyPy; the explicit evidence pattern reaches the same 34,763 order-chunk pairs as before and no order relies only on shared sources; the corrected plan on Aura proposes exactly 70 paired remove/add actions, 0 conflicts, and no identity churn; all 17 governed templates EXPLAIN cleanly on Aura 5.27.
- Revisit trigger: A source documents several orders but carries row-level order attribution that could safely scope its chunks.

### 2026-10-05 — Enforce immutable workflow pins with a contract test

- Decision: Every workflow `uses:` reference must be a full 40-character commit SHA followed by a `# vX[.Y[.Z]]` comment, or a sha256-pinned `docker://` image; local `./` actions are exempt. `tests/test_deployment_config.py` audits each workflow and carries negative fixtures so the audit cannot silently stop matching.
- Rationale: Pinning in `87d361d` was a one-time edit; Dependabot and manual edits can reintroduce mutable tags, which are a supply-chain risk.
- Alternatives rejected: Relying on review discipline; a third-party pin-check action, which would itself need pinning.
- Validation performed: 365 Python tests pass; temporarily changing one workflow to `actions/checkout@v7` fails the audit.
- Revisit trigger: GitHub offers enforced immutable action references at the repository level.

### 2026-09-24 — Reconcile HITL and release-gate state

- Decision: Treat authenticated HITL review/resume as implemented and move it out of the pending list; retain graph writes as disabled by design. Keep deployment, deployed-browser E2E, language review, and privacy review as the actual release gates.
- Rationale: The API review and resume routes, frontend approval control, proxy forwarding test, and live Aura workflow now exercise the complete read-only approval path. The old state entry contradicted executable contracts and made the handoff unreliable.
- Alternatives rejected: Marking the entire product “production complete” before a real host, durable volume, browser target, and human privacy sign-off exist.
- Files/contracts affected: `MEMORY.md`, `/v1/private/chat/{session_id}/review`, `/review/resume`, live Aura workflow, frontend review control.
- Validation performed: 353 Python tests, strict MyPy, frontend Vitest/build, live Aura SSE plus HITL resume smoke, and browser-proxy forwarding tests are recorded above.
- Revisit trigger: A deployed browser run or security review finds a defect in the approval, persistence, or privacy boundary.

Settled decisions moved verbatim to [`docs/adr/decision-log.md`](docs/adr/decision-log.md), newest first:

- [2026-09-03 — Static-host browser security policy](docs/adr/decision-log.md#2026-09-03--static-host-browser-security-policy)
- [2026-09-03 — Vercel private-chat boundary](docs/adr/decision-log.md#2026-09-03--vercel-private-chat-boundary)
- [2026-09-03 — CI hang diagnostics](docs/adr/decision-log.md#2026-09-03--ci-hang-diagnostics)
- [2026-09-03 — Non-root container persistence path](docs/adr/decision-log.md#2026-09-03--non-root-container-persistence-path)
- [2026-09-03 — Durable LangGraph checkpoints](docs/adr/decision-log.md#2026-09-03--durable-langgraph-checkpoints)
- [2026-09-03 — Production contract hardening](docs/adr/decision-log.md#2026-09-03--production-contract-hardening)
- [2026-08-27 — Aura canonical graph ingestion](docs/adr/decision-log.md#2026-08-27--aura-canonical-graph-ingestion)
- [2026-08-25 — Live graph navigation and frontend interaction hardening](docs/adr/decision-log.md#2026-08-25--live-graph-navigation-and-frontend-interaction-hardening)
- [2026-08-25 — Replace class-only public graph with dense navigation slice](docs/adr/decision-log.md#2026-08-25--replace-class-only-public-graph-with-dense-navigation-slice)
- [2026-08-25 — Remove misleading frontend synthetic fallback](docs/adr/decision-log.md#2026-08-25--remove-misleading-frontend-synthetic-fallback)
- [2026-08-25 — Make `/frontend` runnable and connect public contracts](docs/adr/decision-log.md#2026-08-25--make-frontend-runnable-and-connect-public-contracts)
- [2026-08-25 — Retire legacy frontend trees](docs/adr/decision-log.md#2026-08-25--retire-legacy-frontend-trees)
- [2026-08-25 — Wire LangGraph into authenticated FastAPI chat](docs/adr/decision-log.md#2026-08-25--wire-langgraph-into-authenticated-fastapi-chat)
- [2026-08-25 — Harden LangGraph exception boundaries](docs/adr/decision-log.md#2026-08-25--harden-langgraph-exception-boundaries)
- [2026-08-25 — Add checkpointed LangGraph query orchestration](docs/adr/decision-log.md#2026-08-25--add-checkpointed-langgraph-query-orchestration)
- [2026-08-23 — Final bounded semantic retry and graph refresh](docs/adr/decision-log.md#2026-08-23--final-bounded-semantic-retry-and-graph-refresh)
- [2026-08-20 — Isolate the public GraphRAG boundary](docs/adr/decision-log.md#2026-08-20--isolate-the-public-graphrag-boundary)
- [2026-08-12 — Make canonical archives the oracle for financial answers](docs/adr/decision-log.md#2026-08-12--make-canonical-archives-the-oracle-for-financial-answers)
- [2026-08-11 — Gate hybrid graph retrieval with evidence and hard execution budgets](docs/adr/decision-log.md#2026-08-11--gate-hybrid-graph-retrieval-with-evidence-and-hard-execution-budgets)
- [2026-08-11 — Resolve commerce truth conservatively before graph writes](docs/adr/decision-log.md#2026-08-11--resolve-commerce-truth-conservatively-before-graph-writes)
- [2026-08-11 — Select semantic retries by complete-bundle evidence risk](docs/adr/decision-log.md#2026-08-11--select-semantic-retries-by-complete-bundle-evidence-risk)
- [2026-08-10 — Repair model enrichment through a deterministic provenance boundary](docs/adr/decision-log.md#2026-08-10--repair-model-enrichment-through-a-deterministic-provenance-boundary)
- [2026-08-07 — Make adaptive quantized retrieval a core Lunarbit capability](docs/adr/decision-log.md#2026-08-07--make-adaptive-quantized-retrieval-a-core-lunarbit-capability)
- [2026-08-05 — Require deterministic money-component coverage](docs/adr/decision-log.md#2026-08-05--require-deterministic-money-component-coverage)
- [2026-08-04 — Bound rich output and constrain model evidence choices](docs/adr/decision-log.md#2026-08-04--bound-rich-output-and-constrain-model-evidence-choices)
- [2026-08-04 — Use Gemma 4 over Cloudflare SSE with bounded execution](docs/adr/decision-log.md#2026-08-04--use-gemma-4-over-cloudflare-sse-with-bounded-execution)
- [2026-08-03 — Expand enrichment to an 80k tokenizer-verified input budget](docs/adr/decision-log.md#2026-08-03--expand-enrichment-to-an-80k-tokenizer-verified-input-budget)
- [2026-08-03 — Use bounded order-relevant GLM enrichment batches](docs/adr/decision-log.md#2026-08-03--use-bounded-order-relevant-glm-enrichment-batches)
- [2026-08-03 — Keep rich chunks candidate-only until deterministic resolution](docs/adr/decision-log.md#2026-08-03--keep-rich-chunks-candidate-only-until-deterministic-resolution)
- [2026-08-03 — Accept historical Swiggy IDs only from labelled evidence](docs/adr/decision-log.md#2026-08-03--accept-historical-swiggy-ids-only-from-labelled-evidence)
- [2026-08-03 — Keep PDF processing deterministic and quarantine-first](docs/adr/decision-log.md#2026-08-03--keep-pdf-processing-deterministic-and-quarantine-first)
- [2026-08-03 — Count mail-only evidence as provisional orders](docs/adr/decision-log.md#2026-08-03--count-mail-only-evidence-as-provisional-orders)
- [2026-08-03 — Repository, privacy, and commit-history standards](docs/adr/decision-log.md#2026-08-03--repository-privacy-and-commit-history-standards)
- [2026-08-03 — Professional, test-driven commit history](docs/adr/decision-log.md#2026-08-03--professional-test-driven-commit-history)
- [2026-08-03 — Treat acquisition manifests as hints, not commerce truth](docs/adr/decision-log.md#2026-08-03--treat-acquisition-manifests-as-hints-not-commerce-truth)

## Known failures / do not repeat

- Do not count PDFs as orders; several PDFs can document one order.
- Do not ingest both a Takeout ZIP and its byte-identical extracted mbox.
- Do not trust the existing Swiggy manifest `orderId` without evidence-level validation.
- Do not discard attachmentless emails; they are provisional order evidence.
- Do not add the 73 history-report rows again when matching ordinary order evidence exists.
- Do not repeat the incorrect ₹59.16 discount residual; the supplied Zomato bundle yields ₹37.16.
- Do not infer stable delivery identity from a repeated name alone.
- Do not expose proprietor, customer, or delivery-person names publicly.
- Do not classify a sender from its display name; parse and validate the actual sender domain.
- Do not treat a MIME body part with no filename as `attachment.pdf`; require PDF MIME type, a real `.pdf` filename, or a PDF byte signature.
- Do not infer merged-cell spans from consecutive missing grid slots; derive spans from detected cell geometry.
- Do not accept a failed native page silently; mark it OCR-required and quarantine its document.
- Do not assume every Swiggy order ID has 15 digits; accept historical lengths only behind an explicit order label.
- Do not promote chunk candidates directly into canonical identity, finance, or graph records.
- Do not partially accept malformed model output; quarantine the complete proposal set for that source.
- Do not send one deterministic chunk per model call or dump the full corpus into one context.
- Do not allow shared mail-only calls to merge separately marked orders into one semantic region.
- Do not run uncapped or concurrent private model calls; require `--max-calls` and concurrency `1`.
- Do not flatten HTML block boundaries before mail-field extraction.
- Use `python3` in this environment; the unversioned `python` command is unavailable.
- Do not use LLM or floating-point arithmetic for canonical money.
- Do not vectorize IDs, dates, or standalone amounts.
- Do not implement custom BM25 using Neo4j dense vectors.
- Do not label invoice settlement assertions as bank-confirmed.
- Do not treat chunks from a source shared by several orders (provider history reports) as evidence of one order's merchant, and never let a text match override a unique resolved outlet.
- Do not attach a row-filtering predicate to `OPTIONAL MATCH ... WHERE`; it only nulls the optional variables. Filter through `WITH ... WHERE`.
- Do not mount private GraphRAG routes in a browser-facing service; use `scripts/serve_public_api.py` and an explicit non-wildcard CORS allowlist.

## Open questions

- Which deterministic fallback fingerprint should identify the one remaining provisional order until stronger evidence is available?
- Should reviewed public fixtures be synthetic, manually redacted, or a combination of both?

## Important commands

```bash
UV_CACHE_DIR=/tmp/lunarbit-uv-cache uv sync --extra dev
UV_CACHE_DIR=/tmp/lunarbit-uv-cache uv sync --extra dev --extra agent
.venv/bin/ruff check src scripts tests
.venv/bin/ruff format --check src scripts tests
.venv/bin/mypy src scripts
.venv/bin/pytest -q
.venv/bin/python scripts/build_json.py --input data --output data/processed
.venv/bin/python scripts/build_json.py --input data --output data/processed --inventory-only
.venv/bin/python scripts/build_chunks.py --input data/processed
.venv/bin/python scripts/run_agentic_chunking.py --input data/processed
.venv/bin/python scripts/run_agentic_chunking.py --input data/processed --execute --max-calls 3
.venv/bin/python scripts/run_evals.py --suite chunking --input data/processed
```
