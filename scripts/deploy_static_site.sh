#!/usr/bin/env bash
# Deploy the public site to Netlify as a static export of the graph, then check it live.
#
#   scripts/deploy_static_site.sh <netlify-site-name-or-id> https://<site>
#
# Needs .env with the Neo4j values, Node 22 on PATH, Chrome, and a Netlify login
# (npx netlify-cli login). The site runs no API and holds no secrets: the graph data is
# exported fresh for every deploy into frontend/public/data, which is never committed.
# Set LUNARBIT_BROWSER_CHANNEL to change the browser used for the final check.
set -euo pipefail

site="${1:-}"
url="${2:-}"
url="${url%/}"
if [[ -z "$site" || "$url" != https://* ]]; then
  echo "usage: $0 <netlify-site-name-or-id> https://<site>  (the site URL must be https)" >&2
  exit 2
fi
cd "$(dirname "$0")/.."

# deploy only committed code, so the live site can be traced to a commit
if ! git diff --quiet HEAD; then
  echo "commit or stash local changes before deploying" >&2
  exit 1
fi
revision="$(git rev-parse --short HEAD)"

uv run --extra api --extra graph --env-file .env python scripts/export_public_site.py --out frontend/public/data
(cd frontend && npm ci --no-audit --no-fund && VITE_LUNARBIT_STATIC_DATA=enabled npm run build)

# the build must carry the graph data and the header policy, and no source maps
test -f frontend/dist/data/snapshot.json
test -f frontend/dist/_headers
if find frontend/dist -name '*.map' | grep -q .; then
  echo "the build contains source maps" >&2
  exit 1
fi

npx -y netlify-cli@27.29.0 deploy --prod --no-build --dir frontend/dist --site "$site" \
  --message "static export of $revision"

uv run python scripts/verify_site_exposure.py --url "$url"
uv run --with playwright==1.63.0 python scripts/verify_frontend_browser.py --strict \
  --require-live-graph --require-insights --channel "${LUNARBIT_BROWSER_CHANNEL:-chrome}" --url "$url/"
echo "deployed $revision to $url"
