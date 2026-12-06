# MEMORY.md

## Session handoff

- Last updated: 2026-12-07
- Active phase: Product hardening. The stellium formation-engine port into `/frontend` is complete (worker-settled layout with one shared physics definition, core-first bloom intro, chrome-aware camera framing, per-graph label work); Lunarbit's styles, themes, and the Cortex/Cerise default are unchanged. Every console control now rides in one small floating toolbar at the foot of the screen on desktop and phones, with a matching Ask pill; phones and tablets below 1024 px open sheets from it (see the 2026-12-06 decisions). Taps and clicks now pick from live positions, the page never scrolls or bounces, touch screens get no sticky hover, ambient motion stays on the compositor, reduced motion holds the graph still, and a failed load can be retried (see the 2026-12-07 decisions). The public site is ready to deploy: the private chat stays closed, Ask uses the reviewed showcase, pseudonyms are keyed, rate limits count visitors, and the site ships hardened headers without source maps (see `docs/DEPLOYMENT.md`, "Public site in five steps"). Next: the owner's accounts and choices for those steps, then the owner decisions under Blocked.
- Current branch: `main`, pushed to `origin/main` (`https://github.com/simon-derock/Lunarbit.git`, public).
- Workspace: a fresh clone made on 2026-10-06. The earlier checkout, its private `data/` corpus, and its processed archives no longer exist; Git history is complete.
- Last verified commit: the wordmark work after `085e5a9` (header mark `f4cffd2`, reserve set `67a5c8a`, tap landing fix after it).
- Last passing local checks (2026-12-07, Python 3.12.3, Node 22.18): `uv lock --check`, Ruff format/lint, strict MyPy across 46 modules, 404 Python tests with the CI flags, repository hygiene, 83 frontend Vitest tests, TypeScript/Vite production build, the private-key marker scan of `frontend/dist`, `npm audit` (none), `scripts/verify_frontend_browser.py --strict` against the local graph including the public Ask, inert graph text and canvas checks (run on the installed Chrome), `scripts/verify_public_release.py` against the local API, and `scripts/verify_site_exposure.py` against `dist` served with the `vercel.json` headers.
- Live checks: Aura checks are not runnable (see Blocked). A local Neo4j restored from the export serves the public projection for browser checks (see Local graph).
- Earlier sessions: the agent transcripts that produced commits up to `c1fe79f` (2026-10-06) were lost. The 2026-10-05 parallel security audits landed as `1787d7c`..`c1fe79f`; their full reports did not survive.

## Current state

- Completed (rationale in the decisions below and in the decision log):
  - Deterministic ingestion and extraction: 456 relevant emails, 763 PDFs, 857 pages, all native-quality and none quarantined; 454 orders (453 exact platform IDs, 1 provisional).
  - Evidence and enrichment: 24,675 UUID5 evidence chunks; Gemma 4 enrichment over Cloudflare SSE compiled into 13,597 canonical regions with exact source and money coverage.
  - Resolution and finance: 139 platform-scoped merchants (102 canonical identities after the 2026-09-13 migration), 423 provisional outlets, 320 item observations, 5,199 Decimal money components, and 256 scoped reconciliations (57 exact, 199 explicit conflicts).
  - Graph and retrieval: temporal economic graph; exact + Lucene + Cohere `embed-v4.0` 1536-d HNSW + RRF + graph expansion + rerank, with citation verification and abstention.
  - Runtime: LangGraph workflow with SQLite checkpoints, authenticated SSE chat, HITL review/resume (graph writes disabled by design), and a separate public-only API process; rate limits count the visitor a signed proxy header names (`LUNARBIT_PROXY_SECRET`), and delivery pseudonyms are keyed (`LUNARBIT_PUBLIC_ALIAS_KEY`).
  - Frontend: `/frontend` React 19/Vite 7 graph console with same-origin proxies and a CSP; 19 visual styles, 5 formations, and the curated themes; one floating toolbar and Ask pill on every screen size, with sheets on phones and tablets below 1024 px; taps picked from live positions (`frontend/pick.ts`).
  - Release automation: CI (Python contracts, frontend build, public container boundary with a Playwright responsive smoke against a synthetic graph), CodeQL, dependency review, immutable action pins, and strict checkpoint deserialization.
  - Owner-approved Aura correction (2026-10-05): 70 misassigned direct `ORDERED_FROM` links replaced from a reviewed plan, with a private backup; governed merchant ranking covers 421 orders across 108 restaurants.
- In progress: nothing mid-flight. The formation-engine port landed as `309357d`..`6fbd4fe` the compact console as `dc77afc`..`39be878`, the floating toolbar as `adf2e83`..`674f284` (see the 2026-12-06 decisions), the solidity pass as `1ee49ca`..`7f4bf0f`, and the deployment hardening as `b311eb0`..`4ea0829` (see the 2026-12-07 decisions). Fixed on the way: a duplicate `ORDERED_FROM` filter row (`0b99af4`) and a crash that unmounted the console whenever an edge was clicked, on every screen size (`c955556`).
- Local graph (2026-12-06): container `lunarbit-restore-neo4j` (digest-pinned `neo4j:5.26-community` as in CI, bound to 127.0.0.1:7474/7687) on the new volume `lunarbit_restore_neo4j_data`, restored from `database/data/` with the runbook's schema, node and relationship steps: exactly 54,094 nodes and 86,172 relationships. The Cohere vectors were not loaded. Its password is a throwaway kept outside the repository; recreate the container from the export if it is lost. The older volume `lunarbit_neo4j_data` (2026-08-11) is untouched. The public projection through the Vite proxy returns 344 nodes and 83 edges.
- Blocked:
  - The Aura instance and its credentials were lost in October 2026. On 2026-10-08 the full graph was exported into the private, ignored `database/` folder (54,094 nodes, 86,172 relationships, 24,675 Cohere 1536-d vectors, and the schema; duplicate in `recover/`). `database/SCHEMA_AND_RESTORE.md` is the restore runbook. Until a new instance is restored and the `production` environment secrets are replaced, Live Aura Smoke fails on every push that touches its watched paths (`src/**`, `pyproject.toml`, `uv.lock`, the API image).
  - The graph export is the only remaining copy of the corpus. Scripts that read `data/` cannot be rerun.
  - Repository-boundary violation (open, owner decision): commit `495f033` (2026-09-02) tracked `samples/` (provenance-unknown images and `samples/ref/` reference code) and the multi-key `scripts/run_mistral_agentic_chunking.py`, contradicting the 2026-08-25 licensing decision. No secrets were found. Options: untrack, purge history, or confirm redistribution rights.
- Last live graph audit (2026-10-05): `orders_with_conflicting_merchant_paths` 0; `food_orders_missing_outlet` 26 (legitimate direct Zomato links); `orders_with_multiple_outlets` 27 (two Swiggy listings of one restaurant, provenance rather than conflict); `numeric_only_item_names` 19 (fee cells; governed item queries filter them); one intentionally quarantined food order.
- Dependency constraints: AnyIO stays `<4.15` because the locked httpx 0.27 ASGI test transport deadlocks with 4.15. Starlette TestClient hangs in some local shells; use real HTTP checks for runtime smoke tests.
- Schema/model/index versions in use: extraction `1.0.0`, chunk schema `1.0.0`, agentic contract `1.5.0`, post-processing `1.0.0`, canonical graph `v1`, economic corpus `economic-corpus-v1.0.0`, financial chunks `financial-intelligence-chunks-v1.0.0`, retrieval policy `hybrid-retrieval-v1.0.0`, vector index `evidence_vector_cohere_embed_v4_0_1536`, answer evaluation `grounded-answer-evaluation-v1.1.0`, package `0.1.0`.
- Latest metrics snapshot:
  - Corpus: 456 emails, 763 PDFs, 857 pages, 454 orders, 24,675 evidence chunks, 13,597 canonical regions, 5,199 money components, 11,368 multi-resolution financial chunks, 529 entity histories.
  - Graph: 53,983 nodes and 85,607 relationships at build; 54,094 and 86,172 on Aura after the identity migrations, matching the 2026-10-08 export; 22 uniqueness constraints, 3 full-text indexes, 2 vector indexes.
  - Retrieval (live, September 2026): 30 dense and 30 lexical candidates, 10 fused, 10 graph-expanded, verified citations.
  - Answers: 24 canonical-oracle cases at 100% status, answer, calculation, citation, and abstention accuracy; governed-answer local latency P50 15.87 ms, P95 256.19 ms.
  - Public projection: 344 nodes and 84 edges in the live navigation slice (2026-09-24).

## Compact agent transfer prompt

Copy the XML below as initialization context when handing Lunarbit to another coding agent.

```xml
<lunarbit_handoff version="4" updated="2026-12-06">
  <identity>
    <repo remote="https://github.com/simon-derock/Lunarbit.git" branch="main" visibility="public" />
    <mission>Build a user-owned, privacy-safe, evidence-verifiable personal-commerce GraphRAG and financial-intelligence product from six years of food-order records.</mission>
    <positioning>Cross-platform order reconstruction, temporal economic graph, deterministic finance, source citations, guarded GraphRAG, and public-safe visualization in one system; do not describe it as a generic PDF chatbot or universal fintech platform.</positioning>
  </identity>
  <operating_rules>
    <truth>Deterministic code owns IDs, extraction, normalization, money, reconciliation, graph truth, privacy, retrieval budgets, validation, and abstention. LLMs propose semantic regions and hypotheses only.</truth>
    <privacy>Private PDFs, mail, raw evidence, processed archives, graph exports (database/, recover/), credentials, .env files, API keys, and private identifiers never enter Git or the browser. Private artifacts remain ignored and mode 0600.</privacy>
    <scope>Food commerce and personal economic intelligence: orders, merchants, items, fees, taxes, discounts, memberships, delivery mentions, temporal events, price indices, decomposition, anomalies, elasticity, counterfactuals, and evidence-backed findings.</scope>
    <safety>Use allowlisted parameterized read-only Cypher, bounded traversal/pagination/sessions, guardrails, citation verification, and explicit abstention. Never generate arbitrary Cypher, leak prompts/secrets, or answer unsupported questions.</safety>
  </operating_rules>
  <corpus orders="454" source_emails="456" unique_pdfs="763" pages="857" evidence_chunks="24675" money_components="5199" financial_chunks="11368" graph_nodes="54094" graph_relationships="86172" />
  <state>The Aura instance and the private source corpus are lost. The full graph survives only as the private 2026-10-08 export in database/ (restore runbook: database/SCHEMA_AND_RESTORE.md). Do not rerun extraction or enrichment; restore the graph instead.</state>
  <pipeline>
    <stage name="extract">data/ source messages and PDFs -&gt; deterministic text/layout/tables/images, roles, manifests, mail-only evidence, quarantine.</stage>
    <stage name="chunk">UUID5 evidence chunks preserve source regions, coordinates, raw/normalized/summary/embedding text, facts, entities, money, graph candidates, confidence, and query families.</stage>
    <stage name="agentic">Medium bounded batches, sequential/rate-governed calls, rich semantic regions and relations; validate exact bundle/source/money coverage; quarantine malformed output; never let model IDs become canonical.</stage>
    <stage name="resolve">Deterministic order/entity/product resolution and scoped financial reconciliation; preserve conflicts, duplicate evidence, provisional records, and reversible decisions.</stage>
    <stage name="graph">Canonical temporal Neo4j graph: Platform, Merchant, MerchantIdentity, Outlet, Order, items, MoneyComponent, FinancialEvent, evidence, documents, messages, mentions, and typed relationships with provenance.</stage>
    <stage name="retrieve">Exact + BM25/full-text + dense Cohere embed-v4.0 1536-d + HNSW + RRF + graph expansion + rerank; compressed ANN is not truth; full vectors and evidence citations remain authoritative.</stage>
    <stage name="answer">FastAPI governed runtime verifies citations and deterministic calculations, carries bounded conversation state, records privacy-safe traces, and abstains on unsupported or incomplete evidence.</stage>
  </pipeline>
  <interfaces>
    <private>FastAPI /v1/private/retrieval, /answer, /chat, /chat/stream (SSE), /chat/{session_id}/history, /review, and /review/resume; LangGraph with SQLite checkpoints; returns no raw source text.</private>
    <public>/health, /ready, /v1/public/snapshot (bounded navigation slice under hashed aliases), /v1/public/merchant/{public_id}/neighborhood, /v1/query/plan, /v1/public/showcase-answer, /v1/demo/answers/{key}. The /frontend Vite console reaches these only through allowlisted same-origin /api proxies, never Neo4j.</public>
    <contracts>src/lunarbit/api_contracts.py contains Pydantic response/request contracts and protocols; src/lunarbit/api.py contains route orchestration.</contracts>
  </interfaces>
  <verification>
    <toolchain>Python 3.12 (uv sync --locked --python 3.12 --extra dev --extra api --extra graph --extra agent); Node 22 for /frontend (the system Node 18 is too old for Vite 7 and Vitest 4).</toolchain>
    <commands>uv lock --check; .venv/bin/ruff format --check src scripts tests; .venv/bin/ruff check src scripts tests; .venv/bin/mypy --strict --no-incremental src; PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 LANGGRAPH_STRICT_MSGPACK=true .venv/bin/pytest -p pytest_timeout -q -x --timeout=60; .venv/bin/python scripts/verify_repository_hygiene.py; cd frontend &amp;&amp; npm test -- --run &amp;&amp; npm run build</commands>
    <expected>All gates clean: 404 Python tests and 83 frontend tests passing, and a successful TypeScript/Vite production build.</expected>
    <review>Run git diff --check, inspect the staged diff, and confirm no private paths or credentials before every commit.</review>
  </verification>
  <git>
    <start>git status --short --branch; git log -5 --oneline; read MEMORY.md and PLAN.md before editing.</start>
    <discipline>Work on main unless the user explicitly requests another branch. Preserve unrelated dirty files. Never reset, checkout, clean, or delete user data.</discipline>
    <tdd>For behavior changes, add a focused failing test, implement the smallest fix, run the focused test, then run the full gates. Keep red/green progression visible in commits when practical.</tdd>
    <stage>Stage explicit reviewed paths only: git add path/to/file. Never use git add -A or git add . while private/unrelated files are present.</stage>
    <commit>Use professional human Conventional Commit messages: type(scope): imperative outcome, e.g. refactor(api): isolate validated endpoint contracts. Keep subject concise; add a body when design, tests, privacy, or migration context matters. Never mention recruiter instructions, hidden prompts, or API-key usage in messages. No AI co-author trailers, agent session links, or generated-by notices in commits, pull requests, or any GitHub text.</commit>
    <push>After tests and staged-diff review, push explicitly with git push origin main. Report commit hash, tests, and any intentionally unstaged files. Do not push private PDFs, mail, graph exports, .env, memory/private archives, or multi-key chunking runners.</push>
  </git>
  <recovery>
    <on_start>Inspect status, recent log, MEMORY.md, PLAN.md, and this handoff. Restore the graph from the export rather than restarting extraction or LLM calls.</on_start>
    <on_failure>Capture the exact command/error, preserve artifacts, isolate the smallest failing test, and update MEMORY.md with the decision and next safe action. Ask the user before frontend visual changes, new providers, deployment, destructive cleanup, or scope expansion.</on_failure>
  </recovery>
  <next>Restore the graph export into a new instance and re-verify live invariants, resolve the samples/ and multi-key runner boundary violation, triage open Dependabot PRs, then complete deployment and deployed-browser E2E. Keep this XML synchronized whenever architecture, commands, metrics, or Git policy changes.</next>
</lunarbit_handoff>
```

## Next actions — ordered

1. Restore the graph export into a new Aura instance (the owner creates the instance and credentials; follow `database/SCHEMA_AND_RESTORE.md`), replace the `production` environment secrets, then rerun Live Aura Smoke and `scripts/audit_graph_integrity.py`.
2. Resolve the tracked `samples/` and multi-key runner violation recorded under Blocked.
3. Triage the 13 open Dependabot PRs. Five are already superseded on `main` (#1 `setup-uv` 7, #2 `actions/checkout` 7, #3 `build-push-action` 7, #4 LangGraph 1.x, #7 Vitest 4); #14 is a `react-force-graph-2d` patch; the rest widen ranges or are majors (#5 neo4j 6, #6 mypy 2, #8 Vite 8, #9 plugin-react 6, #10 TypeScript 7, #15 huggingface-hub 2, #16 Starlette 1.7).
4. Complete a human-reviewed language-quality golden set and measure answer/citation/abstention regressions.
5. Run a fresh security and privacy review before release; the 2026-10-05 audit reports did not survive.
6. Deploy the public site by `docs/DEPLOYMENT.md` ("Public site in five steps"); the owner supplies the Vercel and container-host accounts, the restored graph and its read-only user, the secrets and the DNS record. Then run the site exposure, release and browser checks against the live URLs.
7. Complete the cloud release rehearsal (secrets, durable session volume, HTTPS/CORS, monitoring, backups, rollback) and publish, recording the image digest and schema/index versions.

## Decisions — append-only, newest first

### 2026-12-07 — Letter the header with a pen-drawn royal wordmark, keep five in reserve

- Decision: The owner called the old header lettering low tier and asked for a royal, handmade logo, with several versions shown, one used on the main page and the others in reserve. The header now carries Selene Chancery (`frontend/Wordmark.tsx`), written by a simulated broad-nib pen in a chancery italic: swash L with a crescent under-sweep, crescent i-dot, orbit t-bar; one 5.8 KB path in `currentColor`, read aloud as "Lunarbit". `frontend/brand/` keeps it and five reserve marks (Fell Royal, Royal Warrant, The Seal, Fraktur, Fell Italic) as SVGs that are never bundled; `scripts/brand/build_marks.py` rebuilds them all from the pen and from OFL faces (fonts in an ignored folder).
- Rationale: Only a drawn mark is truly handmade; the pen keeps the identity original and the 17th-century faces fit the lunar-atlas theme. Paths in `currentColor` follow all themes, need no web font, and add 5.8 KB.
- Alternatives rejected: Shipping a web font (weight, a font request, FOUT); Cinzel-style "royal" defaults; Uncial and Pinyon (Celtic fantasy; overlaps the Warrant); an `<img>` mark (cannot take the theme's ink).
- Validation performed: The verifier's wordmark check (26-46 px, top-left, named "Lunarbit") on desktop and phones; the full browser verifier; screenshots on dark, phone and Ivory Ledger. Moving the header exposed taps picked at the release point; taps now pick where the finger landed.
- Revisit trigger: The owner picks a reserve mark, or wants the favicon to match (the seal's centre suits it).

### 2026-12-07 — Close the private chat on the public site and harden it for deployment

- Decision: The owner asked for every security and privacy hole, including internal files served through the domain, to be closed before the final deploy, and for no bloat on web or mobile. The private proxy answers 404 unless `LUNARBIT_PRIVATE_PROXY=enabled` and then forwards only the console's three chat routes; proxies decode segments once, refuse escapes and drop query strings. The console's Ask uses the reviewed showcase unless built with `VITE_LUNARBIT_PRIVATE_CHAT=enabled`. Proxies name the visitor in a header signed with `LUNARBIT_PROXY_SECRET`, which the API trusts only on a constant-time match. Delivery pseudonyms are HMAC-keyed. The API serves no docs pages (openapi.json stays for the release audit). `vercel.json` sets a `connect-src 'self'` CSP, HSTS, COOP/CORP, immutable asset caching and the explicit build; the build ships no source maps; the canvas is capped at 2x; dev tooling advisories are patched; `scripts/verify_site_exposure.py` audits a live site.
- Rationale: Configuring the private token on the public site would have opened every private route, retrieval included, to anyone; `%2e%2e` slipped through its path check. Unkeyed name hashes let anyone with a name list re-identify couriers. Behind a proxy, per-address limits became one allowance any script could spend. `connect-src https:` let injected script send data anywhere. The plan keeps private live answers out of the browser.
- Alternatives rejected: Hiding Ask (loses the public showcase); relying on Vercel decoding paths (double encoding survives one decode); trusting X-Forwarded-For (spoofable when the API is reachable directly); a graph migration for keyed ids (the projection can key at read time).
- Files/contracts affected: `frontend/api/*`, `frontend/index.tsx`, `frontend/api.ts`, `frontend/vercel.json`, `frontend/vite.config.ts`, `frontend/package.json`, `frontend/viewport.ts`, `frontend/GraphSurface.tsx`, `src/lunarbit/api.py`, `src/lunarbit/public_projection.py`, `src/lunarbit/site_exposure.py`, `scripts/serve_*api.py`, `scripts/verify_site_exposure.py`, `docs/DEPLOYMENT.md`.
- Validation performed: 404 Python and 83 frontend tests; the full browser verifier; the release audit on the local API; the exposure probe passes on `dist` served with the real headers and flags the Vite dev server; Chrome shows no CSP violation or console error under those headers.
- Revisit trigger: A private deployment is wanted, a new public route or asset type is added, or the host changes.

### 2026-12-07 — Pick taps from live positions and hold the page and graph still

- Decision: The owner asked for everything to be solid and smooth on mobile and web. Selection no longer trusts force-graph's hit map or click callbacks: GraphSurface hears presses itself, a press that moves at most 5 px (mouse) or 10 px (finger, pen) is a tap, and `frontend/pick.ts` picks the nearest node whose hit area holds the point (a finger gets at least 44 px), else the nearest relationship band, else the background; touch screens drop hover. html and body never scroll, bounce or pull to refresh; hand-written hover styles apply only under `(hover: hover)`; touch screens get a 16 px Ask input on every layout. The dust themes drift by transform on pseudo-element fields, one tile per loop. Under reduced motion there are no particles or camera glides, and the placed shape stays pinned until the live engine stops. The failure notice speaks to visitors, offers "try again", shows only on an empty stage, and 4xx responses are not retried; empty side plates stay hidden.
- Rationale: Measured on the production build: a click straight after a pan picked the wrong node 4 of 4 times (the hit map repaints at most every 800 ms) and a tap with 2 px of drift selected nothing (any movement counted as a drag); a tapped tool stayed lit; a 1180 px touch tablet got a 12.5 px input; three themes repainted the whole screen every frame; reduced-motion visitors still saw particles, glides and seconds of drift (the live engine restarts the repulsion the worker had cooled); the failure plate told visitors to start FastAPI.
- Alternatives rejected: Flushing the library's throttled hit map (internal, and still blind to drift); capping the canvas at 2x device pixels (the cost seen in headless Chrome is software canvas commit, which phones do on the GPU; it would soften 3x screens, so it is an owner choice); dropping the dust drift or the particles (visual identity).
- Files/contracts affected: `frontend/pick.ts`, `frontend/GraphSurface.tsx`, `frontend/styles.css`, `frontend/index.tsx`, `frontend/api.ts`, `scripts/verify_frontend_browser.py` (still document, touch chrome, composited motion, reduced motion, click after a pan, shaky tap, failure and retry).
- Validation performed: 72 frontend tests; the full browser verifier on Chrome; drag, relationship and background clicks re-checked; dust themes compared with the previous build (same tiles, colours and density); on a 4x-throttled phone emulation pans, pinches, drags and sheets hold 60 fps once the intro ends.
- Revisit trigger: force-graph exposes a synchronous hit test, a style needs time-based drawing, or real-device traces show the canvas commit dominating.

### 2026-12-06 — Float every console control in one small toolbar

- Decision: The owner asked for an Instagram-style floating tab bar, "small and crisp", on web and mobile. View, style, theme, filters, findings, metrics and the repo link now ride in one capsule at the foot of the screen, with a matching Ask pill (beside it on desktop and landscape screens, above it on portrait phones); the header keeps only the wordmark. Tools are icons on a 24 px grid (`frontend/icons.tsx`), named for screen readers and titled with their current value; the open tool sits on a lighter pill. Desktop: 40 px capsule, menus and filters hang above their tool and close on Escape or a click away, findings and metrics stay on side plates the toolbar toggles. Phones: 44 px tools, one sheet at a time between the wordmark and the controls; below 360 px the repo tool drops out. This supersedes the compact console's header rail and dock tabs.
- Rationale: Bottom controls sit in the thumb zone and give desktop and phones one control model. The capsule is the console's one rounded, floating object; menus, sheets and plates stay flat with hairline rules, and the bar's fills mix from each theme's ink and paper so it holds on light themes.
- Alternatives rejected: Ask as a toolbar icon (eight tools do not fit 320 px at 44 px, and Ask would hide behind a tap); moving only the header buttons (three stacked bars on phones); merging view, style and theme into one tool (the owner asked for every header button in the bar); glass or blur (not crisp, and against the flat language).
- Files/contracts affected: `frontend/index.tsx` (`OptionList`, toolbar, Ask pill, `tool` and `plates` state), `frontend/icons.tsx`, `frontend/styles.css`, `scripts/verify_frontend_browser.py` (toolbar contract on desktop and phones).
- Validation performed: 60 frontend tests; the browser verifier (desktop capsule at most 44 px, level and centred with the Ask pill, view menu above it and closed by Escape; phone menus inside the viewport; shared edges, 44 px targets, 16 px input, no clipping at 390 and 320; all six tools open one sheet on a portrait phone, a landscape phone and a tablet); Chrome captures on dark and light themes with no console errors.
- Revisit trigger: A new console control needs a home, the toolbar outgrows 320 px phones, or readers miss the visible view, style and theme names.

### 2026-12-06 — Give phones and tablets a compact console between two rails

- Decision: Below 1024 px (Tailwind `lg`, read with `useMediaQuery` so pinch zoom cannot flip it) the console renders a compact layout. A header rail holds view, style and theme as equal cells under the wordmark and repo link; its menus hang edge to edge from the rail down to the dock. A dock rail opens filters, findings and metrics; one sheet at a time rises between the rails, and a picked node or relationship takes the sheet. The Ask bar has a 16 px input and a flush submit cell; a merchant neighbourhood shows as a strip under the header rail. Portrait phones stack each rail full width; landscape phones and small tablets keep the header on one row and set the sheet beside the graph (`panelsBeside`). Desktop markup comes from the same fragments and is unchanged.
- Rationale: The old phone layout was desktop plates patched at 560 px: controls ran off 320 px screens, menu values were cut to a letter, the selection card overlapped the dock, the Ask input zoomed iOS on focus, findings and metrics were unreachable below 1024 px, and nothing showed for a selection between 801 and 1023 px.
- Alternatives rejected: Restyling the 560 px patches (the 801-1023 px gap and the missing panels remain); a floating bottom sheet over the dock (it overlapped the controls it belongs to); stellium's fixed-width menus (a desktop identity change the owner has not asked for).
- Files/contracts affected: `frontend/index.tsx`, `frontend/styles.css`, `frontend/viewport.ts` (`useMediaQuery`), `frontend/camera.ts` (`panelsBeside`), `scripts/verify_frontend_browser.py` (compact chrome and sheet checks, also run in CI).
- Validation performed: 60 frontend tests; the browser verifier at 390, 320, 844x390 and 900x1200 (shared rail edges, even gutters, 44 px targets, 16 px input, no clipping, sheets between the rails); Chrome captures of every state against the restored graph with no console errors; desktop screenshots match the previous build pixel for pixel at 1440x900 and 1280x720, and at 1024x768 apart from one antialiased panel-edge row (1/255) with identical boxes.
- Revisit trigger: The desktop console changes its plates, a new panel needs a compact home, or readers ask for a draggable sheet.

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

### 2026-12-06 — Resume from Git history and protect the private graph export

- Decision: Continue from the complete GitHub history in a fresh clone, with `PLAN.md`, this file, and the decision log as the handoff. Treat the 2026-10-08 export in `database/` as the only recovery source for the graph. Ignore `database/` and `recover/`, and make the hygiene gate reject any tracked path beneath them. An unexplained uncommitted 2026-10-06 edit that deleted nine passing deployment-security test cases was set aside in a local stash rather than committed or discarded.
- Rationale: The previous agent session, the Aura credentials, and the source corpus were all lost. The export holds every private node property, and a local `.git/info/exclude` entry protected it in only one clone.
- Alternatives rejected: Reconstructing state from the lost session; restarting extraction or enrichment (the sources are gone); committing the weakened deployment tests; relying on `.git/info/exclude` alone.
- Files/contracts affected: `.gitignore`, `src/lunarbit/repository_hygiene.py`, `tests/test_privacy.py`, `tests/test_repository_hygiene.py`, `MEMORY.md`, `docs/adr/decision-log.md`.
- Validation performed: 394 Python tests with the CI flags, Ruff, strict MyPy, repository hygiene, frontend Vitest and build on Python 3.12 and Node 22; `git check-ignore` matches both folders; the decision move was checked line by line with no line lost.
- Revisit trigger: A restored graph instance verifies against the export counts, or the owner decides what to do with the stashed edit.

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
- Do not build the local `.venv` with uv's default interpreter (3.14 on this machine); CI and the API image use Python 3.12.
- Do not run `/frontend` with the system Node 18; Vite 7 and Vitest 4 need Node 22 (nvm).
- Do not rerun pipeline scripts that read `data/`; the private corpus no longer exists. Restore the graph from the export.
- Do not treat a failing Live Aura Smoke as a code regression until the graph is restored and the `production` secrets are replaced.
- Do not refit the graph camera on timers while a simulation cools; frame the settled positions once and glide only when the stage changes.
- Do not hand a clicked canvas link to React as is: the engine swaps its ends for node objects. Map it back with `plainEdge`.
- Do not select from force-graph's click callbacks or hit map: it repaints at most every 800 ms and treats any movement as a drag. Pick from live positions with `frontend/pick.ts`.
- Do not run an endless CSS animation on anything but transform or opacity; the verifier rejects it, because the page would repaint every frame.
- Do not set `LUNARBIT_PRIVATE_PROXY`, `LUNARBIT_PRIVATE_API_TOKEN` or `VITE_LUNARBIT_PRIVATE_CHAT` on the public site, and never publish an unkeyed hash of a person's name.
- Do not expose the Vite dev server beyond the machine: it serves project files (`verify_site_exposure.py` flags it).
- Do not write a browser check that needs nodes from the API's graph: CI seeds two nodes (9402dcc failed that way). Route `_fixture_snapshot()` into the page.
- Do not let the live engine move a placed layout when there is no intro to hide it: the worker ends with the repulsion cooled, and the engine restarts it at full strength.
- Public "Merchant alias" nodes (type `Merchant`) return 404 `public merchant was not found` from the neighbourhood endpoint, so tapping one shows "neighborhood unavailable" (dismissable on compact screens, but not on desktop, where the plate stays until another merchant loads). 24 of the 48 public Merchant nodes are such aliases. Fix it in the projection or the frontend's merchant check, not by hiding the error.

## Open questions

- Which deterministic fallback fingerprint should identify the one remaining provisional order until stronger evidence is available?
- Should reviewed public fixtures be synthetic, manually redacted, or a combination of both?
- Should the local `stash@{0}` (the 2026-10-06 edit that deleted nine passing deployment-security test cases) be dropped? HEAD's 34 cases pass and remain authoritative.
- Should the restored graph live in a new Aura instance, as the runbook assumes, or in a self-hosted Neo4j?
- Should Lunarbit adopt stellium's Nova default style? It changes the visual identity and was deliberately left out of the engine port and the toolbar work.
- Which host runs the public API container, and does the owner also want a private, access-controlled deployment with the private chat?

## Important commands

```bash
uv sync --locked --python 3.12 --extra dev --extra api --extra graph --extra agent
uv lock --check
.venv/bin/ruff format --check src scripts tests
.venv/bin/ruff check src scripts tests
.venv/bin/mypy --strict --no-incremental src
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 LANGGRAPH_STRICT_MSGPACK=true .venv/bin/pytest -p pytest_timeout -q -x --timeout=60
.venv/bin/python scripts/verify_repository_hygiene.py
cd frontend && PATH="$HOME/.nvm/versions/node/v22.18.0/bin:$PATH" npm ci && npm test -- --run && npm run build
uv run --env-file .env python scripts/audit_graph_integrity.py   # needs a restored graph
uv run python scripts/verify_site_exposure.py --url https://<site>  # after every deploy
cd database && sha256sum -c MANIFEST.sha256                      # private export integrity
```
