"""Check a deployed Lunarbit site for internals it must not serve.

Run it against the live site after every deployment:

    uv run python scripts/verify_site_exposure.py --url https://<site>

It asks for repository and environment files, Git metadata, source maps and the private chat
routes, tries encoded traversal through the proxies, reads the hardening headers and checks the
HTTP to HTTPS redirect. It prints findings only, never response bodies.
"""

from __future__ import annotations

import argparse
import sys
import urllib.error
import urllib.request

from lunarbit.site_exposure import Fetch, Reply, audit_site


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: object, **kwargs: object) -> None:
        return None


def _fetcher(timeout: float) -> Fetch:
    opener = urllib.request.build_opener(_NoRedirect)

    def fetch(method: str, url: str) -> Reply:
        data = b"{}" if method == "POST" else None
        request = urllib.request.Request(
            url, data=data, method=method, headers={"content-type": "application/json"}
        )
        try:
            with opener.open(request, timeout=timeout) as response:
                return Reply(
                    response.status,
                    {k.lower(): v for k, v in response.headers.items()},
                    response.read(),
                    response.headers.get("location"),
                )
        except urllib.error.HTTPError as error:
            return Reply(
                error.code,
                {k.lower(): v for k, v in error.headers.items()},
                error.read(),
                error.headers.get("location"),
            )

    return fetch


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", required=True, help="site origin, e.g. https://example.com")
    parser.add_argument(
        "--private-proxy",
        action="store_true",
        help="the deployment is private and forwards the private chat on purpose",
    )
    parser.add_argument("--timeout", type=float, default=15.0)
    args = parser.parse_args()
    findings = audit_site(args.url, _fetcher(args.timeout), private_proxy=args.private_proxy)
    for finding in findings:
        print(f"FAIL: {finding}", file=sys.stderr)
    if findings:
        return 1
    print("PASS: no internal files, source maps, private routes or traversal; headers in place")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
