from __future__ import annotations

from lunarbit.site_exposure import Reply, audit_site

INDEX = (
    b'<!doctype html><html><head><script type="module" src="/assets/index-abc.js"></script>'
    b'<link rel="stylesheet" href="/assets/index-def.css"></head><body></body></html>'
)
HEADERS = {
    "strict-transport-security": "max-age=63072000; includeSubDomains",
    "content-security-policy": (
        "default-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'"
    ),
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "cross-origin-opener-policy": "same-origin",
}


def _site(
    overrides: dict[tuple[str, str], Reply] | None = None,
    *,
    fallback_to_page: bool = False,
    headers: dict[str, str] | None = None,
):
    served = {
        ("GET", "https://site.test/"): Reply(200, headers or HEADERS, INDEX),
        ("GET", "https://site.test/assets/index-abc.js"): Reply(200, {}, b"console.log(1)"),
        ("GET", "https://site.test/assets/index-def.css"): Reply(200, {}, b"body{}"),
        ("GET", "http://site.test/"): Reply(308, {}, b"", "https://site.test/"),
        **(overrides or {}),
    }
    calls: list[tuple[str, str]] = []

    def fetch(method: str, url: str) -> Reply:
        calls.append((method, url))
        if (method, url) in served:
            return served[(method, url)]
        return Reply(200, {}, INDEX) if fallback_to_page else Reply(404, {}, b"Not found")

    return fetch, calls


def test_a_clean_site_has_no_findings() -> None:
    fetch, calls = _site()
    assert audit_site("https://site.test", fetch) == []
    assert ("GET", "https://site.test/.env") in calls
    assert ("GET", "https://site.test/assets/index-abc.js.map") in calls


def test_a_host_that_answers_unknown_paths_with_the_page_is_not_flagged() -> None:
    fetch, _ = _site(
        {
            ("POST", f"https://site.test/api/private/{p}"): Reply(404, {}, b"")
            for p in ("chat/stream", "retrieval")
        }
        | {
            (
                "GET",
                "https://site.test/api/private/chat/session:00000000-0000-4000-8000-000000000000/history",
            ): Reply(404, {}, b"")
        }
        | {
            ("GET", f"https://site.test/{path}"): Reply(404, {}, b"")
            for path in (
                "api/public/%2e%2e/%2e%2e/v1/private/retrieval",
                "api/public/..%2f..%2fv1%2fprivate%2fretrieval",
                "api/public/snapshot%2f..%2f..%2fprivate%2fretrieval",
                "api/query/%252e%252e/%252e%252e/v1/private/retrieval",
                "api/public/docs",
                "api/public/openapi.json",
            )
        },
        fallback_to_page=True,
    )
    assert audit_site("https://site.test", fetch) == []


def test_served_internals_are_reported_without_their_contents() -> None:
    fetch, _ = _site(
        {
            ("GET", "https://site.test/.env"): Reply(200, {}, b"NEO4J_PASSWORD=hunter2"),
            ("GET", "https://site.test/.git/HEAD"): Reply(200, {}, b"ref: refs/heads/main"),
            ("GET", "https://site.test/assets/index-abc.js.map"): Reply(
                200, {}, b'{"mappings":""}'
            ),
            ("GET", "https://site.test/assets/index-abc.js"): Reply(
                200, {}, b"x//# sourceMappingURL=index-abc.js.map COHERE_API_KEY"
            ),
            ("POST", "https://site.test/api/private/retrieval"): Reply(200, {}, b"{}"),
            ("GET", "https://site.test/api/public/%2e%2e/%2e%2e/v1/private/retrieval"): Reply(
                200, {}, b"{}"
            ),
        }
    )
    findings = audit_site("https://site.test", fetch)
    assert "/.env is served" in findings
    assert "/.git/HEAD is served" in findings
    assert "/assets/index-abc.js.map is served" in findings
    assert "/assets/index-abc.js points to a source map" in findings
    assert "/assets/index-abc.js names the server secret COHERE_API_KEY" in findings
    assert "POST /api/private/retrieval answered 200, not 404" in findings
    assert "/api/public/%2e%2e/%2e%2e/v1/private/retrieval answered 200" in findings
    assert not any("hunter2" in finding for finding in findings)


def test_missing_hardening_and_plain_http_are_reported() -> None:
    fetch, _ = _site(
        {("GET", "http://site.test/"): Reply(200, {}, INDEX)},
        headers={"content-security-policy": "default-src 'self'; connect-src 'self' https:"},
    )
    findings = audit_site("https://site.test", fetch)
    assert "Strict-Transport-Security is missing or shorter than 180 days" in findings
    assert "Content-Security-Policy lets other sites frame the page" in findings
    assert "Content-Security-Policy lets scripts connect beyond the site" in findings
    assert "X-Content-Type-Options nosniff is missing" in findings
    assert "plain HTTP is not redirected to HTTPS" in findings


def test_a_private_deployment_may_forward_the_private_chat() -> None:
    fetch, _ = _site({("POST", "https://site.test/api/private/chat/stream"): Reply(200, {}, b"")})
    assert audit_site("https://site.test", fetch)
    assert audit_site("https://site.test", fetch, private_proxy=True) == []
