# Decision log

Settled decisions moved out of `MEMORY.md` under `PLAN.md` §25.7. Entries are
kept verbatim, newest first. `MEMORY.md` keeps recent decisions and links here.

### 2026-12-06 — Frame formations clear of the console chrome

- Decision: `index.tsx` measures the header, the dock, the metrics ledger, the findings or inspector plate, and cards that drop in under the header, and passes the clearance to the graph. On wide screens (Tailwind `lg`), dock items taller than a control row (the open filter list, an answer card) count as side panels on their own side; on narrow screens the whole dock is a band below the graph. Opening or closing a panel glides the camera to the new stage unless the reader has taken it.
- Rationale: The settled shapes ran under the findings plate on desktop. Stellium's band rule squashed the graph into a thin strip whenever the corner filter list opened on desktop, because Lunarbit's dock panels sit in corners rather than across the width.
- Alternatives rejected: A fixed set of clearances per breakpoint (breaks when panels change size); a full-width band for every dock panel; a wider gap beside side plates, which the 0.94 fill already covers for node centres (long rim labels may still reach a plate edge).
- Files/contracts affected: `frontend/camera.ts` (`chromeClearance`, `splitDock`), `frontend/index.tsx`, `frontend/camera.test.ts`.
- Validation performed: 55 frontend tests; Chrome against the restored graph with the findings plate shown and hidden, the filter list open, and phone sizes; no console errors.
- Revisit trigger: The console layout gains a full-width panel on wide screens, or readers report the glide when panels change as distracting.

### 2026-12-06 — Settle formations off the main thread with one physics definition

- Decision: Port the stellium formation engine. `forces.ts` defines the charge, link, centring, gravity and formation springs once; `layout.ts` settles each graph over 300 deterministic ticks in `layout.worker.ts` with those forces; the live engine receives the same forces, starts with nodes pinned at their settled places, blooms them out from the core over 1.5 s, and then releases them. `camera.ts` frames the finished shape once and glides only when the stage changes. Styles, themes, labels, marks and the Cortex/Cerise default are unchanged.
- Rationale: The old console ran the live simulation from scratch and refitted the camera on timers up to 7.6 s, so formations jumped and stalled while they cooled. A settled layout makes the first frame the finished shape and leaves nothing to drift.
- Alternatives rejected: Tuning the refit timers; settling on the main thread (a few hundred nodes take tenths of a second); a second physics definition for the worker, which would drift from the live engine; adopting stellium's fixed-width menus and Nova default, which change the visual identity without an owner decision.
- Files/contracts affected: `frontend/forces.ts`, `frontend/layout.ts`, `frontend/layout.worker.ts`, `frontend/d3-force-3d.d.ts`, `frontend/camera.ts`, `frontend/GraphSurface.tsx`, `frontend/package.json` (`d3-force-3d` direct at the locked 3.0.6), and their Vitest suites.
- Validation performed: 41 frontend tests (formed styles settle within 0.03 px of their silhouette; the settle is deterministic and finite for all 19 styles), TypeScript/Vite build with a 27 KB worker chunk, and headless Chrome against the restored graph on desktop and phone: no console errors, a pixel-identical canvas from 2.6 s to 8.1 s, reduced motion shows the final shape at once, and style switches swap finished shapes.
- Revisit trigger: Live projections grow past roughly 2,000 nodes and the 300-tick settle becomes noticeably slow, or the owner chooses a different intro or default style.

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

### 2026-09-03 — Static-host browser security policy

- Added `frontend/vercel.json` with CSP, frame, MIME, referrer, and permissions
  headers. The policy intentionally adds no SPA rewrites, so `/api` functions
  remain distinct from static assets.
- Added a Vitest contract for the header set; frontend tests now cover nine
  cases and the production build remains green.

### 2026-09-03 — Vercel private-chat boundary

- Added `frontend/api/private/[...path].ts`, a server-side Vercel proxy for
  private chat and session-history routes. It injects the bearer token only in
  the server runtime, allows only GET/POST, forwards bounded request bodies,
  and streams upstream SSE chunks without exposing credentials to the browser.
- Validation: frontend TypeScript/Vite production build and all five Vitest
  API/SSE tests pass. Vercel requires `LUNARBIT_API_URL` and
  `LUNARBIT_PRIVATE_API_TOKEN` as server environment variables.

- The proxy validates every wildcard path segment and accepts only HTTP(S)
  upstream schemes, preventing traversal or arbitrary-target forwarding.
- Added direct Vitest coverage for token injection, SSE passthrough, and
  traversal rejection at the serverless handler boundary.
- The proxy also rejects request bodies larger than 64 KiB before forwarding;
  the boundary now has three direct security-contract tests.
- Removed the optional `@vercel/node` package after dependency audit review;
  the handler now uses local structural request/response types, eliminating
  its vulnerable transitive runtime toolchain. Production dependencies have no
  known vulnerabilities; the remaining audit finding is a low-severity
  development-only esbuild advisory.

### 2026-09-03 — CI hang diagnostics

- Added `pytest-timeout` to the development contract and a 60-second timeout
  to the hosted Python suite. This converts deadlocked test infrastructure into
  an actionable CI failure instead of an indefinitely running job.
- Because CI disables third-party plugin autoload, the workflow explicitly
  loads `pytest_timeout`; deployment configuration tests cover this invariant.

### 2026-09-03 — Non-root container persistence path

- The API image now creates `/var/lib/lunarbit` and grants ownership to the
  non-root service user, allowing the documented SQLite conversation and
  LangGraph checkpoint paths to initialize during production startup.
- Validation: deployment contract tests pass and the API image rebuilds with
  the hardened filesystem layout.

- The API image also declares `/var/lib/lunarbit` as a volume so a deployment
  platform can attach durable storage rather than silently losing session and
  checkpoint state on container replacement.

### 2026-09-03 — Durable LangGraph checkpoints

- The API runtime now uses the compatible `langgraph-checkpoint-sqlite` 2.x
  saver when `LUNARBIT_SESSION_DB` is configured. Workflow checkpoints are kept
  in a separate `*.langgraph.sqlite3` file beside the conversation database,
  initialized at startup, and closed during graceful shutdown.
- The persistence contract is covered by reconstructing a workflow against a
  reopened SQLite database and verifying its checkpoint state. The checkpointer
  remains optional for in-memory tests and local experiments.

### 2026-09-03 — Production contract hardening

- Query planning now has explicit `supported`, `clarification_required`, and
  `unsupported` dispositions. Unbound or out-of-scope questions abstain before
  any Neo4j access; the disposition is visible in the safe public plan DTO.
- Both API images declare local `/health` container probes. API and browser
  contract coverage includes clean abstention SSE termination, bounded
  session-history continuity, split SSE frame reassembly, and typed stream
  errors.
- Validation: Ruff, strict mypy, frontend Vitest, and the production Vite build
  pass. A live local smoke verified `/health`, an Aura-backed public projection
  (322 nodes / 105 edges), and a natural merchant order-count plan. The local
  Starlette TestClient hangs even for a minimal FastAPI app in this environment;
  real HTTP boundary checks are used for runtime verification.

### 2026-08-27 — Aura canonical graph ingestion

- Decision: `scripts/ingest_graph.py` now resolves authenticated Neo4j targets
  from `NEO4J_URI`, `NEO4J_DATABASE`, `NEO4J_USERNAME`, and `NEO4J_PASSWORD`,
  while retaining explicit CLI overrides for local or CI runs.
- Result: the `canonical_v1_20260823d` archive was loaded idempotently into
  Neo4j Aura and verified at 48,518 nodes and 69,527 relationships.
- Validation: ingestion configuration tests pass; Ruff and strict mypy pass.
  Private source documents, API keys, `samples/`, and multi-key chunking
  artifacts remain outside commits.

### 2026-08-25 — Live graph navigation and frontend interaction hardening

- Live public projection smoke now returns `neo4j_navigation_projection` with
  322 real nodes and 105 real relationships from the Neo4j food-commerce graph.
  Representative paths include order → item observation, order → money
  component, order → reconciliation, order → merchant, order → platform,
  order → anonymized delivery mention, and money component → evidence chunk.
- Frontend relationship filters now include the live Neo4j vocabulary
  (`PLACED_ON`, `ORDERED_FROM`, `HAS_COMPONENT`, `RECONCILED_BY`,
  `EVIDENCED_BY`, and related types), so valid edges are not hidden by the old
  synthetic profile vocabulary. Duplicate relationship keys were removed.
- `/frontend` retains the reference visual engine and now defaults to the
  formed `Cortex` layout with its curated `Cerise` palette. `Monochrome Grain`
  is available as a graphite/silver theme and preserves the title-case
  `Lunarbit` brand lockup with `by Philip Simon Derock`.
- Canvas interaction: node hit areas are enlarged for organic marks; drag
  pins a node while held and releases it naturally; style changes fit the full
  graph with padded framing; repeated per-tick `zoomToFit` calls were removed.
- Golgi/arbor rendering uses dense level-of-detail (fewer branches and lower
  recursion when zoomed out or above 220 nodes), preventing the browser from
  hanging on the live projection while preserving detailed rendering at focus.
- Style/theme menus remain open after selecting an option and close only on an
  outside click. Neo4j Browser is available at `http://127.0.0.1:7474/browser/`
  with Bolt at `bolt://127.0.0.1:7687`.
- Validation: frontend Vitest and production Vite build pass; backend public
  projection tests, Ruff, and strict mypy pass. Production API smoke returned
  the 322/105 live graph. Private corpus, `samples/`, API keys, and unrelated
  chunking work remain uncommitted.

### 2026-08-25 — Replace class-only public graph with dense navigation slice

- Decision: Add `NavigationSnapshotSource`, which selects bounded real nodes
  from allowlisted commerce/evidence/finance labels, emits stable hashed public
  aliases, preserves safe merchant/item/amount display fields, anonymizes
  delivery mentions, and returns only relationships whose endpoints are in the
  visible slice.
- Product effect: The frontend receives enough real topology for its brain,
  orbit, culture, and constellation formations while retaining the same
  `PublicSnapshot` DTO and privacy boundary.
- Safety: Canonical IDs are used only transiently inside the projection query;
  private source text, hashes, raw delivery names, payment data, and other
  forbidden fields never enter the public payload. A live projection failure
  now returns `503` instead of synthetic fallback data.
- Validation: Public projection tests (11), Ruff, and strict mypy pass. A live
  smoke query is pending because the local Neo4j container is currently being
  killed after startup.

### 2026-08-25 — Remove misleading frontend synthetic fallback

- Decision: The browser no longer renders `buildSnapshot()` data when the
  public API is unavailable. It renders an empty graph with an explicit
  service-unavailable state instead.
- Rationale: Lunarbit's product surface must communicate verified food-commerce
  data, not resemble a generic demo skeleton. Synthetic fixtures remain
  useful for tests/public reviewed showcase routes, but are not silently shown
  as live graph state.
- Validation: Frontend Vitest and production TypeScript/Vite build pass.

### 2026-08-25 — Make `/frontend` runnable and connect public contracts

- Decision: Turn `/frontend` into the sole Vite/React/Tailwind application.
  Added a typed public API client and adapter for `/v1/public/snapshot` and
  `/v1/query/plan`; the graph console now prefers the live aggregate
  projection and falls back to its deterministic local frame when unavailable.
- Safety: Browser code never receives the private bearer token or private
  source records. Private chat remains a server-authenticated FastAPI route.
- Validation: TypeScript production build passed; one Vitest snapshot-adapter
  test passed; the generated `dist/` and `node_modules/` remain ignored.

### 2026-08-25 — Retire legacy frontend trees

- Decision: Keep `/frontend` as the only target frontend source. The previous
  `web/` and `visualization/Nexus Insight/` applications were removed from the
  repository worktree and retained temporarily under
  `/tmp/lunarbit-retired-frontends-20260825` for recovery.
- Privacy/licensing: `samples/` remains untracked. The images have no clear
  repository provenance or license metadata, so they must not be committed
  until ownership or redistribution rights are confirmed.

### 2026-08-25 — Wire LangGraph into authenticated FastAPI chat

- Decision: Add `PrivateWorkflowBackend` to the API contract and route private
  chat/answer execution through `GraphRAGWorkflow` when configured. The
  conversation session ID is reused as the LangGraph checkpoint thread ID;
  existing slot inference and bounded follow-up context remain in force.
- Safety: FastAPI maps typed workflow failures to safe 400/422/404/500/503
  responses. The old deterministic answer backend remains only as a migration
  fallback and is not selected by the production launcher.
- Validation: Ruff, strict mypy, and focused workflow/runtime/service tests
  pass. Starlette TestClient requests currently hang in this environment with
  the installed FastAPI/Starlette dependency set; this is recorded as an
  environment verification issue, not treated as a passing API smoke test.

### 2026-08-25 — Harden LangGraph exception boundaries

- Decision: Translate guardrail, malformed-input, checkpoint, incomplete-state,
  and node-execution failures into typed `LangGraph*Error` classes at the
  workflow boundary. Preserve exception chaining for internal diagnostics but
  expose only safe messages to callers.
- Validation: Four workflow tests pass, including prompt rejection, invalid
  input, missing checkpoint, and database-failure sanitization; Ruff and strict
  mypy pass.
- Rationale: FastAPI can now map failure classes to stable HTTP responses
  without leaking private database errors, credentials, or source content.

### 2026-08-25 — Add checkpointed LangGraph query orchestration

- Decision: Add `src/lunarbit/langgraph_workflow.py` as the online orchestration
  boundary. The graph has explicit guardrail, governed-plan,
  retrieve/verify, and finalize nodes with typed `WorkflowState` and a
  `MemorySaver` checkpoint per `thread_id`.
- Rationale: LangGraph adds durable, inspectable workflow state and a current
  industry-standard orchestration layer without weakening Lunarbit's core
  rule: deterministic planner, Neo4j read-only templates, financial arithmetic,
  evidence verification, and abstention decide truth.
- Validation: focused workflow, planner, runtime, and guardrail tests pass;
  Ruff passes. The LangGraph dependency is isolated in the `agent` extra.
- Privacy/operations: The workflow stores bounded state and metadata only;
  private source text, secrets, and retry archives remain outside git.
- Next gate: wire the workflow into the authenticated FastAPI chat endpoint,
  add streamed trace events and LangGraph-specific evaluation fixtures, then
  integrate the reviewed frontend against the stable API contract.

### 2026-08-23 — Final bounded semantic retry and graph refresh

- Decision: Retry only quality-flagged chunks with ten independently rate-limited Mistral keys; preserve deterministic fallbacks where semantic evidence does not improve.
- Validation: 24,675 valid chunks, 0 quarantined, 4,820 money candidates, unsupported-candidate rate 0; final semantic archive flags 557 chunks (551 deterministic fallbacks, 6 uncited-conflict associations).
- Graph state: Neo4j refreshed from the final archive with 48,518 nodes and 69,527 relationships; suspicious quantity/rate invoice totals = 0.
- Privacy/operations: Retry outputs and API keys remain private and uncommitted; public API serves only the aggregate projection.

### 2026-08-20 — Isolate the public GraphRAG boundary

- Decision: The public API is a separate process from authenticated private GraphRAG. It may return a synthetic mirror or aggregate Neo4j topology, but it never mounts private retrieval or answer routes.
- Rationale: A browser deployment must not acquire private-model credentials, source records, canonical graph properties, or an authenticated path merely to render the public demonstration.
- Alternatives rejected: Running the shared private launcher for public traffic; redacting individual canonical nodes in the browser; wildcard CORS; returning a plausible answer for arbitrary public questions.
- Files/contracts affected: `src/lunarbit/api.py`, `src/lunarbit/public_projection.py`, `scripts/serve_public_api.py`, and the Nexus Insight FastAPI adapter.
- Validation performed: Public payload validation, route-absence tests, deterministic verified/abstained showcase tests, projection-query inspection, bounded-cache expiry tests, 180 committed Python tests, and a local public-service smoke check.
- Revisit trigger: A manually privacy-reviewed public fixture or a new aggregate class needs exposure; extend the allowlisted public contract first and add a leakage regression before serving it.

### 2026-08-12 — Make canonical archives the oracle for financial answers

- Decision: Compile one temporal financial event and one evidence cell per canonical money component, extend the graph without mutating source truth, and evaluate Neo4j answers against expected values independently derived from immutable private archives. LLMs may propose research questions and prose, but deterministic code owns money, graph truth, validity time, evidence coverage, and privacy.
- Rationale: Evaluating a database query with values produced by the same query can hide schema, pagination, and calculation defects. An independent archive oracle proves storage/runtime agreement and makes partial lifetime totals impossible to present as verified answers.
- Alternatives rejected: LLM arithmetic; unbounded formula strings; grading Neo4j against its own rows; treating a row-limited page as a complete aggregate; publishing private goldens; silently inventing observation timestamps.
- Validation performed: The archive rebuild is byte-stable and mode `0600`; all 5,199 components have exact event/evidence coverage; two Neo4j loads end at 53,983 nodes and 85,607 relationships; 170 tests, Ruff, and strict mypy pass; all 24 canonical-oracle cases pass with 100% measured correctness and P50/P95 latency of 15.87/256.19 ms.
- Revisit trigger: A human-reviewed golden disagrees with the canonical oracle, a source correction requires temporal supersession, or the action budget cannot prove complete coverage for a supported aggregate.

### 2026-08-11 — Gate hybrid graph retrieval with evidence and hard execution budgets

- Decision: Retrieve independent dense and Lucene candidates, combine them through reciprocal-rank fusion, selectively expand the canonical graph, and accept answers only when every claim has source-addressable evidence. Constrain all online graph work through allowlisted parameterized Cypher, fact-specific source authority, read-only execution, and explicit action, depth, relationship, row, and candidate-path budgets.
- Rationale: Vector similarity is useful for discovery but cannot establish financial truth. Independent channels improve candidate recall, graph paths reconstruct economic context, and the verification boundary preserves the distinction between retrieval relevance and evidence-backed fact.
- Alternatives rejected: One retrieval channel; arbitrary generated Cypher; whole-subgraph serialization; database floating-point financial aggregation; treating one document role as universally authoritative; returning unsupported answers when evidence is incomplete or conflicting.
- Validation performed: All 24,675 evidence nodes carry 1,024-dimensional vectors. Neo4j reports the quantized HNSW index online. Live smoke tests returned 30 dense and 30 lexical candidates, fused and expanded 10 evidence paths, reached semantic regions and money components, and produced a verified citation pack. All 79 public tests, Ruff, and strict mypy pass.
- Portability note: Local Neo4j 5.26 uses its supported scalar-quantized HNSW implementation, not a native RaBitQ index. The retrieval adapter retains full vectors and can select native RaBitQ where a benchmarked backend exposes it.
- Revisit trigger: Retrieval ablations show a material Hit@k, MRR, latency, memory, or evidence-coverage improvement from different dimensions, HNSW parameters, quantization, fusion, reranking, or traversal budgets.

### 2026-08-11 — Resolve commerce truth conservatively before graph writes

- Decision: Resolve exact platform orders deterministically, retain one provisional order, scope merchants by platform and normalized trade name, keep outlets provisional without location identifiers, preserve every delivery name as an independent mention, restrict item identity to merchant scope, and reconcile money only within document and commercial scope.
- Rationale: Canonical graph richness is valuable only when merges and arithmetic remain reversible. Name similarity cannot prove outlet or person identity, identical dish names cannot prove cross-merchant comparability, and invoice/payment claims cannot prove bank settlement.
- Alternatives rejected: Dropping duplicate history evidence; globally merging merchants or delivery names; collapsing same-named dishes across restaurants; forcing all commercial legs into a synthetic zero-sum; hiding residual conflicts.
- Validation performed: Two deterministic executions produced stable private archives. The corpus resolves to 454 orders, 139 merchants, 423 provisional outlets, 4 legal entities, 4 mention-only delivery records, 320 item observations, 245 merchant items, 5,199 exactly covered money components, and 256 scoped reconciliations. All 73 tests, Ruff, and strict mypy pass.
- Revisit trigger: New exact address, GSTIN/FSSAI, platform merchant ID, user confirmation, reviewed item matching, or payment/bank evidence supports a stronger resolution status.

### 2026-08-11 — Select semantic retries by complete-bundle evidence risk

- Decision: Compare repaired baseline and second-pass retry candidates at complete bundle scope, weight under-cited amount conflicts above sparse structure and deterministic fallback prose, and replace a bundle only when its aggregate evidence-risk score improves.
- Rationale: A blanket retry replacement reduced total warning counts but could regress a previously safe financial explanation. Bundle-level selection preserves interdependent order evidence while making provenance correctness the primary optimization target.
- Alternatives rejected: Blindly replacing every retried region; selecting individual regions and splitting bundle context; minimizing raw warning count without distinguishing financial provenance risk; hiding residual flags through cosmetic rewriting.
- Validation performed: All 248 second-pass batches were accepted with zero quarantines. The final archive contains 13,597 unique deterministic regions, covers all 24,675 source chunks and all 5,199 money components exactly once, and retains 335 explicit non-blocking flags across 334 regions. Blocking alias, candidate-support, coverage, identity, and money invariants are zero. Archive SHA-256 is `9279ed9ad95cf1b4186f23d7abd270ec4524df1366c31e0cc90ff5d5c595939e`.
- Revisit trigger: A reviewed benchmark shows that a different evidence-risk weighting improves grounded retrieval without increasing unresolved financial provenance risk.

### 2026-08-10 — Repair model enrichment through a deterministic provenance boundary

- Decision: Preserve the original accepted model archive, write repaired results to a separate private archive, restore only candidates already supplied by deterministic extraction, remove candidates outside that contract, eliminate call-local retrieval aliases, and queue semantic-only warnings for selective retry.
- Rationale: Structural acceptance proved complete source and money coverage but did not guarantee exhaustive fact/entity transfer or retrieval-text hygiene. Deterministic evidence already contains enough information to repair those defects without spending tokens or weakening provenance.
- Alternatives rejected: Mutating the original model archive; rerunning all 1,308 calls; accepting temporary `cNNNN` aliases into embeddings; allowing grounded but contract-external model candidates into canonical graph state; hiding fallbacks by rewriting their labels.
- Validation performed: The repaired archive contains 1,308 valid results and 13,889 regions. A selective 255-batch retry reduced 1,254 semantic-warning regions to 418 explicitly flagged replacements. The compiled archive contains 14,023 deterministic region records; all 24,675 source chunks and all 5,199 money components occur exactly once, and bundle, alias, fact, entity, money, and relation invariant error counts are zero.
- Revisit trigger: A reviewed semantic retry introduces incomplete coverage, unsupported candidates, cross-bundle regions, or worse retrieval quality than the deterministic repair.

### 2026-08-07 — Make adaptive quantized retrieval a core Lunarbit capability

- Decision: Build the dense retrieval layer around Cohere Embed v4 Matryoshka
  dimensions, HNSW navigation, and RaBitQ quantization, followed by
  full-precision reranking and evidence verification.
- Rationale: Lunarbit's retrieval design should demonstrate production-grade
  systems thinking: one embedding model supports multiple operating points,
  HNSW supplies scalable graph navigation, and RaBitQ reduces vector memory and
  distance-computation cost while retaining a correctness reference.
- Scope: Benchmark 256/512/1024/1536 dimensions; HNSW `M`, construction,
  search-expansion settings; provider-native and RaBitQ quantization; exact and
  evidence-grounded retrieval quality; latency, build time, memory, and storage.
- Architectural invariant: compressed vectors are an ANN representation only.
  Canonical evidence, source provenance, deterministic values, and
  full-precision reranking remain authoritative.
- Revisit trigger: A backend lacks a production RaBitQ/HNSW implementation;
  the retrieval contract then falls back to provider-native quantization or
  full-vector HNSW without changing graph semantics.

#### MRL — adaptive representation resolution

- Cohere Embed v4 provides one embedding model with 256, 512, 1024, and 1536
  dimensional operating points.
- Lunarbit uses smaller representations for broad candidate search and larger
  representations for precision reranking, selected by query-family benchmarks.
- Arbitrary truncation of embeddings that were not trained for Matryoshka use is
  not part of the design.

#### HNSW — navigable dense retrieval graph

- HNSW is the dense candidate-navigation layer for evidence, item, entity, and
  finding indexes.
- Graph degree, construction effort, and search expansion are explicit tuning
  controls, recorded with each index build.
- HNSW results are fused with exact, lexical, metadata, and graph retrieval;
  evidence coverage remains the final answer gate.

#### RaBitQ — compact quantized ANN search

- RaBitQ is the vector-index compression and distance-estimation layer.
- It reduces vector memory and distance-computation cost while preserving a
  full-precision reranking path for correctness and auditability.
- Backend adapters may use native RaBitQ/HNSW support or the nearest supported
  quantized implementation without changing canonical graph semantics.

### 2026-08-05 — Require deterministic money-component coverage

- Decision: Require exact ordered source and money-component manifests; constrain batch, bundle, chunk, entity, and money reference values to deterministic batch evidence; cap regions at the input chunk count; and bound narrative and candidate-array sizes.
- Rationale: A structurally accepted four-chunk financial proposal covered every chunk but omitted all four money interpretations. The contract now makes that omission a quarantine, while provider-facing money fields use simple enums and the validator proves the exact component-to-chunk pairing.
- Alternatives rejected: Treating structural acceptance as quality acceptance; raising completion limits indefinitely; accepting partial tool arguments; weakening exact-source validation; making one call per chunk; launching the 423-call plan before a bounded financial pilot passes.
- Files/contracts affected: `src/lunarbit/agentic.py`, `tests/test_agentic.py`, `PLAN.md`, and `MEMORY.md`.
- Validation performed: Forty-seven tests, Ruff, and strict mypy pass. A non-private money-schema probe completed with HTTP 200 and a typed tool call. The full dry run covers 24,675 chunks in 423 calls with zero input quarantine and a 79,351-token maximum. The prior financial omission is now rejected deterministically; the latest private contract run did not persist a result and remains unverified.
- Revisit trigger: The bounded financial pilot still truncates, violates a deterministic candidate constraint, omits a money interpretation, or produces graph regions that do not outperform the deterministic baseline.

### 2026-08-04 — Bound rich output and constrain model evidence choices

- Decision: Require an exact ordered coverage manifest; constrain batch, bundle, chunk, and entity-candidate values to deterministic batch evidence; cap regions at the input chunk count; and bound narrative and candidate-array sizes.
- Rationale: Repeated eight-chunk money pilots showed that a 15k-token input could still exhaust a 24k completion budget. A compact coverage manifest removed the pathological repeated `allOf` schema, while a later completed response proved that prompt-only exact-entity guidance was insufficient. Machine constraints preserve graph richness while preventing repetition and normalized citations from crossing the validator boundary.
- Alternatives rejected: Raising completion limits indefinitely; accepting partial tool arguments; weakening exact-source validation; making one call per chunk; launching the 419-call plan before a bounded financial pilot passes.
- Files/contracts affected: `src/lunarbit/agentic.py`, `tests/test_agentic.py`, `PLAN.md`, and `MEMORY.md`.
- Validation performed: Forty-six tests, Ruff, and strict mypy pass. A non-private compact-schema probe completed with HTTP 200 and a typed tool call. The full dry run covers 24,675 chunks in 419 calls with zero input quarantine and a 77,881-token maximum. Private truncations and unsupported candidates were quarantined atomically; the bounded contract awaits its next live financial pilot.
- Revisit trigger: The bounded financial pilot still truncates, violates a deterministic candidate constraint, or produces graph regions that do not outperform the deterministic baseline.

### 2026-08-04 — Use Gemma 4 over Cloudflare SSE with bounded execution

- Decision: Use `@cf/google/gemma-4-26b-a4b-it` through Cloudflare's REST SSE interface with `stream: true`, `reasoning_effort: low`, `chat_template_kwargs.enable_thinking: false`, a 600-second socket/wall-clock deadline, and one required schema-constrained `submit_agentic_regions` function call.
- Rationale: GLM synchronous calls timed out or exhausted completion tokens in reasoning. Gemma exposes a 256,000-token context and streamed answer/reasoning deltas. Disabling thinking prevents reasoning from consuming the output budget, while SSE avoids waiting for a fully buffered response.
- Alternatives rejected: Treating the endpoint as WebSocket; combining JSON Mode with streaming when Cloudflare documents that JSON Mode does not support streaming; relying on unstable free-form JSON; accepting partial streams; retaining the GLM tokenizer after changing models; launching the full corpus before a pilot passes validation.
- Files/contracts affected: `src/lunarbit/agentic.py`, `scripts/run_agentic_chunking.py`, `tests/test_agentic.py`, `PLAN.md`, and `MEMORY.md`.
- Validation performed: Live SSE and tool-call delta shapes verified with `[DONE]`, finish reason, usage, and incremental function arguments. The official Gemma tokenizer dry run covers all 24,675 chunks in 330 calls with zero input quarantine after counting the tool schema. A two-chunk tool-call stream produced two regions and passed atomic validation. Forty-four tests, Ruff, and strict mypy pass.
- Revisit trigger: A representative pilot still fails typed output validation after privacy-safe diagnostics and prompt/schema refinement, or Cloudflare changes Gemma's streaming contract.

### 2026-08-03 — Expand enrichment to an 80k tokenizer-verified input budget

- Decision: Target 64,000 and cap 80,000 GLM input tokens using the pinned official tokenizer. Reserve 24,000 completion tokens and pack up to six template-compatible order bundles per sequential call with deterministic bundle isolation.
- Rationale: The earlier 32-chunk/32k-character profile underused a 131,072-token reasoning model and required 1,107 calls. Larger compatible cohorts give the model full order, invoice, table, fact, money, and provenance context while retaining 29,296 tokens of headroom at the largest current request.
- Alternatives rejected: Keeping the 1,107-call character profile; estimating tokens only from characters; filling the entire context window; mixing incompatible document-role cohorts; dropping metadata to reduce input size; permitting model output to merge orders.
- Files/contracts affected: `src/lunarbit/agentic.py`, `scripts/run_agentic_chunking.py`, agent dependencies, and agentic contract tests.
- Validation performed: The pinned tokenizer plans 307 calls covering all 24,675 chunks with zero quarantine. Exact rendered prompts peak at 77,776 input tokens; 37 tests plus Ruff and strict mypy pass. No live inference was made because the environment variables remain unavailable.
- Revisit trigger: The live pilot shows truncation, cross-bundle confusion, weak graph regions, high validation failure, or actual Cloudflare usage materially differs from pinned-tokenizer estimates.

### 2026-08-03 — Use bounded order-relevant GLM enrichment batches

- Decision: Use Cloudflare Workers AI `@cf/zai-org/glm-4.7-flash` for Phase 2B. Send medium order-relevant batches sequentially: target 18,000 and cap 32,000 user-prompt characters, at most 32 chunks and six mail-only bundles, and never fewer than two chunks.
- Rationale: One request per primitive loses order-level relationships, while a whole-corpus prompt dilutes evidence and weakens graph-oriented chunking. Message-plus-attachment bundles preserve order context; same-cohort packing handles otherwise singleton mail orders without cross-order merging.
- Alternatives rejected: One API call per chunk; one full-corpus request; concurrent unbounded calls; arbitrary cross-order packing; trusting model JSON without deterministic validation.
- Files/contracts affected: `src/lunarbit/agentic.py`, `scripts/run_agentic_chunking.py`, `.env.example`, and agentic contract tests.
- Validation performed: Full-corpus dry run covers all 24,675 chunks in 1,107 batches with no singleton calls or quarantined inputs; 34 tests plus Ruff and strict mypy pass. No live call was made because credentials are absent.
- Revisit trigger: Reviewed pilot results show poorer region quality, unacceptable validation failure rates, excessive output truncation, or a better model wins the same private benchmark.

### 2026-08-03 — Keep rich chunks candidate-only until deterministic resolution

- Decision: Chunking may propose facts, entity mentions, money components, graph candidates, and retrieval text, but none becomes canonical identity, financial truth, or graph state until later deterministic resolution and reconciliation stages approve it.
- Rationale: Rich semantic extraction is useful for retrieval and downstream reasoning, but candidate confidence does not prove identity, settlement, funding, or arithmetic correctness.
- Alternatives rejected: Writing chunker output directly to the canonical graph; allowing partial acceptance of invalid model output; inventing persistent IDs in prompts.
- Files/contracts affected: `src/lunarbit/chunk.py`, rich chunk Pydantic contracts, `scripts/build_chunks.py`, and `scripts/run_evals.py`.
- Validation performed: Evaluated 1,219 sources and 24,675 chunks with zero invalid or unsupported candidates; malformed synthetic proposals quarantine atomically.
- Revisit trigger: Phase 3 introduces reviewed resolution decisions or Phase 4 introduces reconciled financial components.

### 2026-08-03 — Accept historical Swiggy IDs only from labelled evidence

- Decision: Label-aware Swiggy extraction accepts 11–15 digit order IDs, including historical `Order no: #…` forms; unlabelled digit sequences and 16-digit invoice/attachment tokens remain ineligible as strong order IDs.
- Rationale: The private corpus contains valid historical 11- and 12-digit Swiggy IDs as well as current 15-digit IDs. Restricting all Swiggy orders to 15 digits incorrectly left evidence-backed orders provisional.
- Alternatives rejected: Keeping the 15-digit-only rule; accepting arbitrary nearby numbers; trusting the manifest's 16-digit field.
- Files/contracts affected: ingestion order-ID patterns, message chunks, order evidence, and current metrics.
- Validation performed: 453 ordinary evidence records now map to 453 unique platform IDs with no duplicates or ambiguous mail candidates; one message remains genuinely provisional and the total stays 454.
- Revisit trigger: New labelled evidence demonstrates another historical format or contradicts an extracted ID.

### 2026-08-03 — Keep PDF processing deterministic and quarantine-first

- Decision: Canonical page and document artifacts are produced entirely by deterministic scripts. Native extraction is accepted only when text, table, and image inspection complete without structural issues; failed pages are marked OCR-required and the document is quarantined rather than silently accepted.
- Rationale: Page coordinates, source precision, table alignment, and evidence provenance must be reproducible before any agentic interpretation begins.
- Alternatives rejected: Direct LLM parsing of opaque PDFs; unconditional OCR; accepting partial extraction without a quality signal.
- Files/contracts affected: `src/lunarbit/pdf.py`, Phase 1 Pydantic contracts, `scripts/build_json.py`, and private processed artifacts.
- Validation performed: Processed all 763 PDFs and 857 pages twice with identical archive hashes; all 763 documents passed native quality checks, with 620 tables and 1,668 images recorded.
- Revisit trigger: A future source page is quarantined, requiring a region/page-scoped OCR adapter and new golden regression.

### 2026-08-03 — Count mail-only evidence as provisional orders

- Decision: Each relevant email without a PDF represents one provisional order unless later evidence proves duplication. PDFs attached to one ordinary order email are bundled as evidence for one order, not counted individually. Multi-order history reports are expanded by row-level order ID and deduplicated against ordinary order evidence.
- Rationale: Email bodies contain order evidence even when invoices are absent, while multiple PDFs commonly describe different financial scopes of the same order.
- Alternatives rejected: Dropping attachmentless emails; counting every PDF as an order; counting aggregate history reports as one order.
- Files/contracts affected: Future source-message, document, order-candidate, and bundle contracts.
- Validation performed: Reconciled 456 relevant emails, 763 PDFs, ordinary PDF bundles, two history reports, and mail-only messages. Current total is 454 orders: 427 ID-resolved and 27 provisional.
- Revisit trigger: Phase 1 resolves a provisional record or proves that two source messages describe the same order.

### 2026-08-03 — Repository, privacy, and commit-history standards

- Decision: Use `https://github.com/simon-derock/Lunarbit.git` as the repository. `PLAN.md` and `MEMORY.md` may be committed. Never commit private PDFs, EML/mbox files, archive ZIPs, private processed JSON, unredacted page renders, secrets, or raw personal data.
- Rationale: The repository is intended to be public while the source archive contains direct personal and third-party identifiers.
- Alternatives rejected: Relying on developer memory or manual staging discipline alone.
- Files/contracts affected: `.gitignore`, future privacy checks, commit workflow, and public projection.
- Validation performed: Added a deny-by-default data ignore policy and explicit source-file exclusions.
- Revisit trigger: A reviewed public-data allowlist and automated privacy test permit a specific sanitized asset.

### 2026-08-03 — Professional, test-driven commit history

- Decision: Commit messages must read like concise senior-engineer work: imperative, specific, and focused on intent and constraints. Use conventional scopes where natural, for example `test(ingestion): define source inventory invariants` followed by `feat(ingestion): normalize Gmail source bundles`. Do not use AI-style narration, generated-by notices, or AI co-author trailers.
- Rationale: The public history must demonstrate engineering judgment and test-driven development.
- Alternatives rejected: Vague messages such as `updates`, oversized mixed commits, or AI-attributed commit text.
- Files/contracts affected: All future commits and pull requests.
- Validation performed: Policy recorded before repository initialization.
- Revisit trigger: Project maintainers adopt a different documented commit convention.

### 2026-08-03 — Treat acquisition manifests as hints, not commerce truth

- Decision: Preserve existing manifest values immutably, but independently extract labelled order IDs from PDF or email evidence and record conflicts.
- Rationale: In 100 of 152 ordinary Swiggy invoice bundles, the manifest stores a 16-digit attachment/invoice token while the PDF labels a different 15-digit platform order ID.
- Alternatives rejected: Trusting manifest `orderId` values or silently replacing them.
- Files/contracts affected: Future source normalization and order-candidate schemas.
- Validation performed: Compared every existing Swiggy invoice bundle against labelled PDF fields.
- Revisit trigger: A new acquisition-manifest version provides a validated field with explicit semantics.
