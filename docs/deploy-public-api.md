# Deploying the public Lunarbit API

This service is deliberately narrower than the authenticated private runtime.
It serves the public graph projection, reviewed synthetic answer traces, and
governed query plans. It never mounts `/v1/private/*` routes.

## Build and run

The build context is denylisted by [`.dockerignore`](../.dockerignore): only
the public serving code, lockfile, and package metadata enter the image.

```sh
docker build --file Dockerfile.public --tag lunarbit-public-api .
docker run --rm --publish 8000:8000 \
  --env LUNARBIT_PUBLIC_ALLOWED_ORIGINS=https://demo.example \
  lunarbit-public-api
```

The live public launcher requires Neo4j so that the browser never silently
falls back to a synthetic graph. Provide only a read-only Neo4j account:

```sh
docker run --rm --publish 8000:8000 \
  --env NEO4J_URI=neo4j+s://your-aura-host \
  --env NEO4J_DATABASE=neo4j \
  --env NEO4J_USERNAME=lunarbit_public_reader \
  --env NEO4J_PASSWORD=... \
  --env LUNARBIT_PUBLIC_ALLOWED_ORIGINS=https://demo.example \
  lunarbit-public-api
```

`PORT` is honoured when a service platform assigns it. The API process runs as
an unprivileged container user.

## Required safeguards

- Set `LUNARBIT_PUBLIC_ALLOWED_ORIGINS` to explicit HTTPS origins. Wildcards are
  rejected at startup.
- Set `LUNARBIT_PROXY_SECRET` to the value the site's proxies use. Requests that carry it are
  rate-limited by the visitor address the proxy names; others by their connecting address. Without
  it every proxied visitor shares the proxy's single allowance.
- Set `LUNARBIT_PUBLIC_ALIAS_KEY` (32 or more random characters) and keep it. It keys the
  delivery-participant pseudonyms; without it each process draws its own key, so pseudonyms change
  on every restart and differ between replicas.
- Do not set `COHERE_API_KEY` or `LUNARBIT_PRIVATE_API_TOKEN` on this service.
  The public launcher neither needs nor mounts the private runtime.
- Grant the Aura account read access only where the tier supports user
  management; otherwise the API's own read-access sessions are the boundary.
  The navigation and merchant neighborhood readers use Neo4j read sessions and return a bounded slice of
  allowlisted labels under hashed public aliases; source text, canonical IDs,
  and raw personal names never leave the server.
- Configure the frontend build with
  `VITE_LUNARBIT_API_URL=https://your-public-api.example`.
- The API applies process-local limits of 60 public requests/minute and 30
  private requests/minute per client address (the proxy-named visitor when signed). A rejected request returns `429`
  with `Retry-After`; use a shared edge limiter when running multiple replicas.
- API responses are not cacheable and include `nosniff`, `no-referrer`, and a
  restrictive `Permissions-Policy` header.

## Release checks

Before directing public traffic, verify all of the following against the
deployed origin:

```sh
curl --fail https://your-public-api.example/health
curl --fail https://your-public-api.example/ready
curl --fail https://your-public-api.example/v1/public/snapshot
curl --fail --request POST https://your-public-api.example/v1/public/showcase-answer \
  --header 'content-type: application/json' \
  --data '{"question":"Did discounts offset platform and delivery fees?"}'
curl --output /dev/null --write-out '%{http_code}\n' \
  --request POST https://your-public-api.example/v1/private/retrieval
```

The last command must return `404`. Review the snapshot and answer response
with the public-payload leakage tests before each new public fixture or schema
class is released.

Use the repeatable audit in the release pipeline or immediately after deployment:

```sh
uv run python scripts/verify_public_release.py \
  --api-url https://your-public-api.example \
  --origin https://your-frontend.example
```

It checks the documented route surface, health and readiness, exact CORS origin,
required browser-security headers and request tracing, public-payload validator,
reviewed showcase trace, and absence of private retrieval routes. It does not
print API response bodies.

The same audit, public container build, repository-hygiene check, Python suite,
and frontend build run in [the GitHub Actions workflow](../.github/workflows/ci.yml)
for every pull request and push to `main`.
