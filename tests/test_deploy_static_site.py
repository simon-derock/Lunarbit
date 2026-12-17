from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/deploy_static_site.sh"


def _step(text: str, marker: str) -> int:
    assert text.count(marker) == 1, marker
    return text.index(marker)


def test_it_exports_builds_deploys_and_then_checks_the_live_site_in_that_order() -> None:
    text = SCRIPT.read_text(encoding="utf-8")

    assert "set -euo pipefail" in text
    steps = [
        _step(text, "git diff --quiet HEAD"),
        # the export imports the API package and the Neo4j driver, which a fresh machine lacks
        _step(
            text,
            "uv run --extra api --extra graph --env-file .env python "
            "scripts/export_public_site.py --out frontend/public/data",
        ),
        _step(text, "VITE_LUNARBIT_STATIC_DATA=enabled npm run build"),
        _step(text, "netlify-cli@"),
        _step(text, "scripts/verify_site_exposure.py"),
        _step(text, "scripts/verify_frontend_browser.py"),
    ]
    assert steps == sorted(steps)
    deploy = text[steps[3] : text.index("\n\n", steps[3])]
    assert re.search(r"netlify-cli@\d+\.\d+\.\d+ deploy", deploy)
    assert all(flag in deploy for flag in ("--prod", "--no-build", "--dir frontend/dist"))
    assert "--require-live-graph" in text[steps[5] :]
    assert "--require-insights" in text[steps[5] :]


def test_it_refuses_a_site_url_that_is_not_https_before_doing_anything() -> None:
    result = subprocess.run(
        ("bash", str(SCRIPT), "lunarbit-site", "http://site.test"),
        capture_output=True,
        text=True,
        cwd=ROOT,
        timeout=30,
    )

    assert result.returncode == 2
    assert "https" in result.stderr
    assert not result.stdout
