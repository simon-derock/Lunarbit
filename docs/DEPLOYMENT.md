# Lunarbit deployment runbook

This runbook deploys the browser projection and the authenticated GraphRAG API
without placing private documents, provider credentials, or Neo4j credentials in
the repository.

## Public site on Netlify (static, recommended)

The public site is a static export of the graph on Netlify: no API runs, and no database
credential or other secret reaches the host. The overview, every overview merchant's
neighbourhood, the money insights and the reviewed Ask answers are exported from the graph for
each deploy;
the browser matches a visitor's question to a reviewed answer itself, so the question never
leaves the browser, and anything else abstains. The private chat is not part of it.

1. **Graph.** Restore the export into a Neo4j instance (`database/SCHEMA_AND_RESTORE.md`), then
   run `scripts/audit_graph_integrity.py`. New Aura instances name their database after the
   instance ID rather than `neo4j`, so copy `NEO4J_DATABASE` from the instance's credentials.
   Where the tier allows user management, give the public API a read-only user; where it does
   not (Aura Free and Professional refuse `SHOW USERS`), the public API still opens only
   read-access sessions with fixed, parameterized queries, so the database refuses writes from
   it. The Graph Heartbeat workflow reads the graph daily, which keeps AuraDB Free from pausing
   an idle instance and emails the owner if the graph is unreachable or shrinks.
2. **Netlify.** Log in once with `npx netlify-cli login`, and create a site (for example
   `npx netlify-cli sites:create --name <name> --disable-linking`). Do not link it to the Git
   repository either: the graph data is not in the repository, so a Git-triggered build would
   publish a site without it.
3. **Deploy.** From a clean, committed tree:

   ```bash
   scripts/deploy_static_site.sh <netlify-site-name> https://<site>
   ```

   It exports the graph into the ignored `frontend/public/data`, builds with
   `VITE_LUNARBIT_STATIC_DATA=enabled`, checks that the build carries the data and the
   `_headers` policy (kept identical to `vercel.json` by `frontend/netlify.test.ts`) and no
   source maps, deploys it to production, then runs the site exposure audit and the browser
   check with `--require-live-graph --require-insights` against the live URL. Rerun it whenever
   the graph changes.

   The money insights (`src/lunarbit/public_insights.py`) are counts and amounts read from the
   graph with fixed read-only queries: the pipeline from emails to graph nodes, orders per
   platform, restaurants and the outlets resolved into them, the reconciliation checks, the five
   most-ordered restaurants and one reconciled bill. They publish restaurant names and that
   bill's amounts, as PLAN §20.3 allows; no order number, date, person or address. The bill is
   picked by a fixed rule (the most checks among bills holding both an exact and a conflicting
   check, then the busiest restaurant), and its conflicting checks are shown as recorded.
4. **Domain.** In the site's domain settings, add the custom domain. When the parent domain's
   DNS is on Netlify DNS, Netlify creates the record and issues the HTTPS certificate itself;
   otherwise create the CNAME it shows at the DNS host. Turn on **Force HTTPS** (or
   `netlify-cli api updateSite` with `{"force_ssl": true}`): until then plain HTTP is served
   instead of redirected, which the exposure audit rejects. Then rerun the two checks the script
   ends with against the custom domain.
5. **CI secrets.** Point the GitHub `production` environment at the graph, so Live Aura Smoke
   and the Graph Heartbeat run against it. From the repository root, without printing them:

   ```bash
   for name in NEO4J_URI NEO4J_USERNAME NEO4J_PASSWORD NEO4J_DATABASE; do
     uv run python -c "import sys; from dotenv import dotenv_values; sys.stdout.write(dotenv_values('.env')[sys.argv[1]])" "$name" \
       | gh secret set "$name" --env production
   done
   gh workflow run live-aura.yml && gh workflow run graph-heartbeat.yml
   ```

## Public site with a live API (Vercel and a container host)

The alternative keeps a live graph behind the site: the console on Vercel plus the public-only
API container. Use it when the public graph must change without a redeploy. It never carries
the private chat either: visitors' questions go to the reviewed showcase.

1. **Graph.** As in the static path above.
2. **API.** Run `Dockerfile.public` on a container host (see
   [`deploy-public-api.md`](deploy-public-api.md)) with:

   ```text
   NEO4J_URI=neo4j+s://<host>            NEO4J_DATABASE=neo4j
   NEO4J_USERNAME=<read-only user>       NEO4J_PASSWORD=<password>
   LUNARBIT_PUBLIC_ALLOWED_ORIGINS=https://<site>
   LUNARBIT_PROXY_SECRET=<32+ random characters, the same value as on Vercel>
   LUNARBIT_PUBLIC_ALIAS_KEY=<32+ random characters, kept for the life of the site>
   ```

3. **Site.** Import the repository into Vercel with the root directory `frontend`;
   `frontend/vercel.json` sets the framework, `npm ci`, the build and `dist`, and `package.json`
   pins Node 22. Set two server environment variables, and nothing else:

   ```text
   LUNARBIT_API_URL=https://<api-host>
   LUNARBIT_PROXY_SECRET=<the same value as on the API>
   ```

   Do not set `LUNARBIT_PRIVATE_API_TOKEN`, `LUNARBIT_PRIVATE_PROXY` or
   `VITE_LUNARBIT_PRIVATE_CHAT` on the public site.
4. **Domain.** Add the site's domain to the Vercel project. At whoever serves the parent domain's
   DNS, create the CNAME record Vercel shows for that name; Vercel then issues the certificate.
5. **Checks.** Against the live site and API:

   ```bash
   uv run python scripts/verify_site_exposure.py --url https://<site>
   uv run python scripts/verify_public_release.py --api-url https://<api-host> --origin https://<site>
   uv run --with playwright==1.63.0 python scripts/verify_frontend_browser.py --strict --require-live-graph --url https://<site>/
   ```

   Then point the GitHub `production` secrets at the graph as in the static path, step 5.

Generate each secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

## Services

- **Neo4j AuraDB** is the canonical graph store. Use an encrypted `neo4j+s://`
  URI and the `neo4j` database (or the database selected during ingestion).
- **API service** runs `Dockerfile.api` as the unprivileged `lunarbit` user.
  Mount durable storage at `/var/lib/lunarbit`; the service writes the bounded
  conversation database and its `*.langgraph.sqlite3` checkpoint database there.
  Use encrypted persistent storage. SQLite supports a single API replica; move
  sessions to an authenticated shared store before scaling out.
- **Frontend** is the Vite application under `/frontend`. Build it with
  `npm ci && npm run build` and publish `frontend/dist` as a static site.

## API environment

Set these in the hosting provider's secret manager, never in Git:

```text
NEO4J_URI=neo4j+s://<aura-host>
NEO4J_USERNAME=<aura-user>
NEO4J_PASSWORD=<aura-password>
NEO4J_DATABASE=neo4j
COHERE_API_KEY=<server-only-key>
GEMINI_API_KEY=<server-only-key>
MISTRAL_API_KEY=<server-only-key>
LUNARBIT_PRIVATE_API_TOKEN=<random-32-plus-character-token>
LUNARBIT_PUBLIC_ALLOWED_ORIGINS=https://<frontend-host>
LUNARBIT_SESSION_DB=/var/lib/lunarbit/conversations.sqlite3
```

Start the API in production mode:

```bash
python scripts/serve_api.py --host 0.0.0.0 --port 8000 --production
```

The release probe is `GET /health`; `GET /ready` additionally verifies the
configured graph projection. The public API must return only the reviewed
projection at `GET /v1/public/snapshot`. Private chat requires the bearer token
and must not be exposed through a browser bundle.

## Frontend routing

The repository includes Vercel serverless proxies for `/api/public/*`, `/api/query/*` and
`/api/private/*`. All of them read `LUNARBIT_API_URL`, forward only allowlisted routes, decode each
path segment once and refuse escapes, and drop query strings. With `LUNARBIT_PROXY_SECRET` set they
name the visitor to the API (from the address the edge reports) and sign the claim, so the API's
rate limits count visitors rather than the proxy; the API must share the same secret.

The private proxy answers 404 unless `LUNARBIT_PRIVATE_PROXY=enabled`. Only a private,
access-controlled deployment (for example behind Vercel Deployment Protection) sets it, together
with `LUNARBIT_PRIVATE_API_TOKEN` and a build with `VITE_LUNARBIT_PRIVATE_CHAT=enabled`; it then
forwards only `chat/stream`, `chat/<session>/history` and `chat/<session>/review/resume`, with the
bearer token kept server-side. Without that build flag the console's Ask uses the public
showcase route and never calls a private route.

A different host must provide equivalent same-origin routes. Never put
`LUNARBIT_PRIVATE_API_TOKEN`, `LUNARBIT_PROXY_SECRET` or provider keys in a `VITE_*` variable:
Vite embeds those values into JavaScript sent to every visitor. `frontend/vercel.json` applies the
CSP (`connect-src 'self'`), HSTS, COOP/CORP and the other browser headers, and caches fingerprinted
assets for a year; keep them in any equivalent static-host configuration. Setting
`VITE_LUNARBIT_API_URL` points the browser at a separate API origin, which must then be added to
`connect-src`. The build publishes no source maps.

## Release checks

1. Run the repository CI workflow and container smoke jobs.
1. Run `scripts/verify_site_exposure.py --url <site>` against the live site: no repository,
   environment or Git files, no source maps, closed private routes, no traversal, headers present.
2. Run `scripts/verify_deployment_config.py` against the production secret set.
3. Run `scripts/verify_public_release.py --api-url <api-origin> --origin <frontend-origin>`.
4. Confirm `/health`, `/ready`, `/v1/public/snapshot`, and a browser-origin CORS
   request before enabling traffic.
5. Verify the mounted volume survives replacement and that private routes reject
   missing or invalid bearer tokens.
6. Inspect the API image as non-root and confirm it contains no private corpus
   or credential marker.
7. Record the image digest, schema/index versions, migration status, and the
   rollback image digest before promotion.

## Security controls

- HTTPS-only ingress with HSTS; explicit CORS origins, never `*`.
- Rotate API tokens and provider credentials; revoke the previous value after
  a successful rollout.
- Use a Neo4j read-only account for query traffic and separate ingestion
  credentials; enforce encrypted Aura connections.
- Keep request, traversal, row, action, session, and rate limits enabled.
- Redact questions, answers, evidence, tokens, Cypher, and provider payloads
  from logs and traces.
- Enable dependency/image scanning, alerting on readiness failures, and
  encrypted backups with a tested restore procedure.
- Roll back by image digest, not by rebuilding from an unpinned dependency
  range.

The narrower public-only service is documented in
[`deploy-public-api.md`](deploy-public-api.md).

## GitHub security prerequisites

Keep the repository **Dependency graph** enabled under *Settings → Security &
analysis*. The pull-request dependency-review workflow depends on that GitHub
feature; if it is disabled, the workflow reports a configuration failure even
when the dependency diff is safe. Dependabot security updates and the review
check should remain enabled for the default branch.

Do not publish `data/`, PDFs, mailboxes, processed private JSONL, `.env` files,
or generated private graph archives.
