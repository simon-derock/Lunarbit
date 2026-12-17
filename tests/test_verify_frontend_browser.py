from __future__ import annotations

import sys

import pytest

from scripts.verify_frontend_browser import _parse_args


def test_the_browser_check_can_use_an_installed_chrome(monkeypatch: pytest.MonkeyPatch) -> None:
    """Machines without Playwright's own Chromium (and deploy hosts) run the check on Chrome."""
    monkeypatch.setattr(
        sys, "argv", ["verify", "--url", "https://site.test/", "--channel", "chrome"]
    )
    assert _parse_args().channel == "chrome"

    monkeypatch.setattr(sys, "argv", ["verify"])
    assert _parse_args().channel is None


def test_a_deployed_site_can_be_required_to_show_the_money_insights(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        sys, "argv", ["verify", "--url", "https://site.test/", "--require-insights"]
    )
    assert _parse_args().require_insights is True

    monkeypatch.setattr(sys, "argv", ["verify"])
    assert _parse_args().require_insights is False
