"""Audit a deployed Lunarbit site for internals it must not serve.

The audit asks the site for repository and environment files, Git metadata, source maps and the
private chat routes; tries encoded traversal through the same-origin proxies; and reads the browser
hardening headers. It reports findings and never echoes a response body.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit, urlunsplit


@dataclass(frozen=True)
class Reply:
    status: int
    headers: Mapping[str, str]
    body: bytes
    location: str | None = None


# (method, absolute URL) -> reply, without following redirects
Fetch = Callable[[str, str], Reply]

# Files of the repository or the deployment that the site must never serve.
SENSITIVE_PATHS = (
    "/.env",
    "/.env.local",
    "/.env.production",
    "/.git/HEAD",
    "/.git/config",
    "/.vercel/project.json",
    "/package.json",
    "/package-lock.json",
    "/vercel.json",
    "/vite.config.ts",
    "/tsconfig.json",
    "/index.tsx",
    "/api.ts",
    "/api/_public-proxy.ts",
    "/api/private/[...path].ts",
    "/MEMORY.md",
    "/PLAN.md",
    "/README.md",
    "/pyproject.toml",
    "/uv.lock",
    "/Dockerfile.api",
    "/database/SCHEMA_AND_RESTORE.md",
    "/recover/",
    "/samples/",
    "/src/lunarbit/api.py",
)

# Private chat routes; the public site keeps its private proxy closed.
PRIVATE_ROUTES = (
    ("POST", "/api/private/chat/stream"),
    ("POST", "/api/private/retrieval"),
    ("GET", "/api/private/chat/session:00000000-0000-4000-8000-000000000000/history"),
)

# Encoded ways out of the public proxies' allowlists.
TRAVERSALS = (
    "/api/public/%2e%2e/%2e%2e/v1/private/retrieval",
    "/api/public/..%2f..%2fv1%2fprivate%2fretrieval",
    "/api/public/snapshot%2f..%2f..%2fprivate%2fretrieval",
    "/api/query/%252e%252e/%252e%252e/v1/private/retrieval",
    "/api/public/docs",
    "/api/public/openapi.json",
)

# Names of server-side secrets; none may appear in a script sent to browsers.
SECRET_NAMES = (
    "LUNARBIT_PRIVATE_API_TOKEN",
    "LUNARBIT_PROXY_SECRET",
    "LUNARBIT_PUBLIC_ALIAS_KEY",
    "COHERE_API_KEY",
    "GEMINI_API_KEY",
    "MISTRAL_API_KEY",
    "NEO4J_PASSWORD",
)

_ASSET = re.compile(rb"""(?:src|href)="(/assets/[^"?#]+\.(?:js|css))\"""")
_MIN_HSTS_SECONDS = 15_552_000  # 180 days


def _served(reply: Reply, index: bytes) -> bool:
    """A 200 that is not the page itself (a host may answer unknown paths with the page)."""
    return reply.status == 200 and reply.body.strip() != index.strip()


def _header_findings(headers: Mapping[str, str]) -> list[str]:
    findings: list[str] = []
    hsts = re.search(r"max-age=(\d+)", headers.get("strict-transport-security", ""))
    if hsts is None or int(hsts.group(1)) < _MIN_HSTS_SECONDS:
        findings.append("Strict-Transport-Security is missing or shorter than 180 days")
    csp = headers.get("content-security-policy", "")
    rules = {
        part.strip().split(" ", 1)[0]: part.strip().partition(" ")[2]
        for part in csp.split(";")
        if part.strip()
    }
    if rules.get("frame-ancestors") != "'none'":
        findings.append("Content-Security-Policy lets other sites frame the page")
    if rules.get("connect-src") != "'self'":
        findings.append("Content-Security-Policy lets scripts connect beyond the site")
    script = rules.get("script-src", rules.get("default-src", ""))
    if not script or "'unsafe-inline'" in script or "*" in script.split():
        findings.append("Content-Security-Policy allows inline or unlisted script")
    if headers.get("x-content-type-options", "").lower() != "nosniff":
        findings.append("X-Content-Type-Options nosniff is missing")
    if not headers.get("referrer-policy"):
        findings.append("Referrer-Policy is missing")
    if headers.get("cross-origin-opener-policy") != "same-origin":
        findings.append("Cross-Origin-Opener-Policy same-origin is missing")
    return findings


def audit_site(base_url: str, fetch: Fetch, *, private_proxy: bool = False) -> list[str]:
    """Return every exposure found on the site at ``base_url``; an empty list means none."""
    base = base_url.rstrip("/") + "/"
    home = fetch("GET", base)
    if home.status != 200:
        return [f"the site did not answer: HTTP {home.status}"]
    findings = _header_findings(home.headers)
    index = home.body

    for path in SENSITIVE_PATHS:
        if _served(fetch("GET", urljoin(base, path.lstrip("/"))), index):
            findings.append(f"{path} is served")

    for asset in sorted({match.decode() for match in _ASSET.findall(index)}):
        reply = fetch("GET", urljoin(base, asset.lstrip("/")))
        if reply.status != 200:
            findings.append(f"{asset} referenced by the page is not served")
            continue
        if b"sourceMappingURL=" in reply.body:
            findings.append(f"{asset} points to a source map")
        for name in SECRET_NAMES:
            if name.encode() in reply.body:
                findings.append(f"{asset} names the server secret {name}")
        if _served(fetch("GET", urljoin(base, asset.lstrip("/") + ".map")), index):
            findings.append(f"{asset}.map is served")

    if not private_proxy:
        for method, path in PRIVATE_ROUTES:
            reply = fetch(method, urljoin(base, path.lstrip("/")))
            if reply.status != 404:
                findings.append(f"{method} {path} answered {reply.status}, not 404")

    for path in TRAVERSALS:
        if fetch("GET", urljoin(base, path.lstrip("/"))).status == 200:
            findings.append(f"{path} answered 200")

    parts = urlsplit(base)
    if parts.scheme == "https":
        plain = fetch("GET", urlunsplit(("http", parts.netloc, parts.path, "", "")))
        if plain.status not in (301, 302, 307, 308) or not (plain.location or "").startswith(
            "https://"
        ):
            findings.append("plain HTTP is not redirected to HTTPS")
    return findings
