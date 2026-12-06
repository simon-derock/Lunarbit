"""Run browser-level smoke checks against a running Lunarbit frontend.

The verifier is intentionally opt-in: CI can run it in an environment with
Playwright and a live API, while ordinary Python contract jobs do not need a
browser binary.  It checks the user-visible graph shell, responsive layout,
menu containment, the compact (phone and tablet) chrome and its sheets, and
(optionally) the streamed Ask path.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class BrowserConfig:
    url: str
    chat_question: str | None
    headed: bool
    strict: bool


def _parse_args() -> BrowserConfig:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--url",
        default="http://127.0.0.1:5173/",
        help="running Vite URL (default: %(default)s)",
    )
    parser.add_argument(
        "--chat-question",
        help="submit a real Ask question after the shell checks",
    )
    parser.add_argument("--headed", action="store_true", help="show Chromium while checking")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="return failure when the Python Playwright package is unavailable",
    )
    args = parser.parse_args()
    return BrowserConfig(
        url=args.url,
        chat_question=args.chat_question,
        headed=args.headed,
        strict=args.strict,
    )


def _require_playwright() -> Any:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as error:
        raise RuntimeError(
            "Playwright is not installed; install it with `uv pip install playwright` "
            "and run `playwright install chromium`."
        ) from error
    return sync_playwright


def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _check_shell(page: Any, config: BrowserConfig) -> None:
    page.goto(config.url, wait_until="domcontentloaded")
    page.locator("main.app-shell").wait_for(state="visible", timeout=15_000)

    # The graph renderer is lazy-loaded and the Aura projection is network
    # backed. Wait for either explicit state instead of sampling immediately;
    # otherwise a healthy page can fail this check during the first render.
    page.wait_for_function(
        """() => Boolean(document.querySelector('canvas')) ||
        document.body.innerText.toLowerCase().includes('live graph unavailable')""",
        timeout=15_000,
    )
    # A failed API must be rendered as an explicit state, never as synthetic
    # graph content. A live projection instead exposes the canvas.
    graph_ready = page.locator("canvas").count() > 0
    unavailable = page.get_by_text("live graph unavailable", exact=False).count() > 0
    _assert(graph_ready or unavailable, "graph shell did not reach a verifiable state")

    controls = page.locator("header .header-controls")
    _assert(controls.is_visible(), "graph controls are not visible")
    _assert(controls.locator("button").count() >= 3, "view/style/theme controls are incomplete")


def _check_mobile_layout(page: Any, config: BrowserConfig) -> None:
    page.set_viewport_size({"width": 390, "height": 844})
    page.reload(wait_until="domcontentloaded")
    page.locator("main.app-shell").wait_for(state="visible", timeout=15_000)

    dimensions = page.evaluate(
        """() => ({
          width: document.documentElement.clientWidth,
          scrollWidth: document.documentElement.scrollWidth,
          height: document.documentElement.clientHeight,
        })"""
    )
    _assert(
        dimensions["scrollWidth"] <= dimensions["width"] + 1,
        f"mobile page overflows horizontally: {dimensions}",
    )
    ask = page.get_by_label("Ask Lunarbit")
    _assert(ask.is_visible(), "Ask control is not visible at iPhone viewport")

    controls = page.locator("header .header-controls")
    buttons = controls.locator("button")
    _assert(buttons.count() >= 3, "mobile graph controls are incomplete")
    _check_menu_containment(page, buttons.nth(0), "view", minimum_options=2)
    _check_menu_containment(page, buttons.nth(1), "style", minimum_options=2)
    _check_menu_containment(page, buttons.nth(2), "theme", minimum_options=2)


def _check_menu_containment(page: Any, trigger: Any, label: str, minimum_options: int) -> None:
    """Open one responsive menu and prove it stays inside the viewport."""
    # Menu state is intentionally closed by an outside pointer event.  Close
    # any menu left by the previous assertion before opening the next one;
    # relying on Escape would test a keyboard behavior the UI does not claim.
    page.locator("main.app-shell").click(position={"x": 1, "y": 1})
    trigger.click()
    menu = page.locator(".menu-popover:visible").last
    menu.wait_for(state="visible", timeout=2_000)
    option_count = menu.locator(":scope > button").count()
    _assert(
        option_count >= minimum_options, f"{label} menu exposes too few options: {option_count}"
    )
    menu_box = menu.bounding_box()
    _assert(menu_box is not None, f"{label} menu has no layout box")
    viewport_width = page.evaluate("() => document.documentElement.clientWidth")
    _assert(menu_box["x"] >= 0, f"{label} menu leaves the left mobile viewport: {menu_box}")
    _assert(
        menu_box["x"] + menu_box["width"] <= viewport_width,
        f"{label} menu leaves the right mobile viewport: {menu_box}",
    )
    page.keyboard.press("Escape")


# Geometry of the compact chrome: the header control bar, the dock tabs and the Ask bar, every
# control a thumb can reach, and anything that runs off the screen. `body` hides overflow on
# phones, so a clipped control never shows up in scrollWidth; boxes are compared instead.
_COMPACT_CHROME = """() => {
  const width = document.documentElement.clientWidth;
  const shown = (el) => {
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== 'hidden';
  };
  const edges = (el) => {
    if (!el || !shown(el)) return null;
    const r = el.getBoundingClientRect();
    return { left: r.left, right: r.right, top: r.top, bottom: r.bottom };
  };
  const label = (el) => (el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 32);
  const clipped = [...document.querySelectorAll('header *, footer *')]
    .filter(shown)
    .filter((el) => {
      const r = el.getBoundingClientRect();
      return r.left < -0.5 || r.right > width + 0.5;
    })
    .map((el) => el.tagName.toLowerCase() + ' ' + label(el));
  const targets = [...document.querySelectorAll('header button, header a, footer button')]
    .filter(shown)
    .map((el) => {
      const r = el.getBoundingClientRect();
      return { name: label(el), width: Math.round(r.width), height: Math.round(r.height) };
    });
  const input = document.querySelector('[data-dock="ask"] input');
  return {
    width,
    bar: edges(document.querySelector('header .header-controls')),
    tabs: edges(document.querySelector('[data-dock="tabs"]')),
    ask: edges(document.querySelector('[data-dock="ask"]')),
    clipped,
    targets,
    inputFont: input ? parseFloat(getComputedStyle(input).fontSize) : 0,
    truncated: [...document.querySelectorAll('header [data-menu-value]')]
      .filter((el) => el.scrollWidth > el.clientWidth + 1)
      .map((el) => el.textContent),
    hint: [...document.querySelectorAll('.menu-wheel-hint')].some(shown),
  };
}"""

_SHEET_GEOMETRY = """() => {
  const edges = (selector) => {
    const el = document.querySelector(selector);
    if (!el) return null;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) return null;
    return { left: r.left, right: r.right, top: r.top, bottom: r.bottom };
  };
  return {
    width: document.documentElement.clientWidth,
    height: document.documentElement.clientHeight,
    header: edges('header'),
    sheet: edges('[data-sheet]'),
    tabs: edges('[data-dock="tabs"]'),
    close: edges('[data-sheet] .sheet-close'),
  };
}"""


def _open_at(page: Any, width: int, height: int) -> None:
    page.set_viewport_size({"width": width, "height": height})
    page.reload(wait_until="domcontentloaded")
    page.locator("main.app-shell").wait_for(state="visible", timeout=15_000)
    page.wait_for_function(
        """() => Boolean(document.querySelector('canvas')) ||
        document.body.innerText.toLowerCase().includes('live graph unavailable')""",
        timeout=15_000,
    )


def _check_compact_chrome(page: Any, name: str, width: int, height: int, *, names: bool) -> None:
    """One aligned column of chrome on a phone: shared edges, thumb-sized controls, no clipping."""
    _open_at(page, width, height)
    found = page.evaluate(_COMPACT_CHROME)
    _assert(not found["clipped"], f"{name}: chrome runs off the screen: {found['clipped'][:5]}")
    bar, tabs, ask = found["bar"], found["tabs"], found["ask"]
    _assert(
        bar is not None and tabs is not None and ask is not None,
        f"{name}: header bar, dock tabs or Ask bar missing: {bar}, {tabs}, {ask}",
    )
    lefts = [bar["left"], tabs["left"], ask["left"]]
    rights = [bar["right"], tabs["right"], ask["right"]]
    _assert(
        max(lefts) - min(lefts) <= 1 and max(rights) - min(rights) <= 1,
        f"{name}: header bar, dock tabs and Ask bar do not share edges: {lefts} {rights}",
    )
    gutters = (bar["left"], found["width"] - bar["right"])
    _assert(
        min(gutters) >= 12 and abs(gutters[0] - gutters[1]) <= 1,
        f"{name}: uneven or tight side gutters: {gutters}",
    )
    small = [t for t in found["targets"] if t["width"] < 44 or t["height"] < 44]
    _assert(not small, f"{name}: touch targets under 44 px: {small[:4]}")
    _assert(
        found["inputFont"] >= 16,
        f"{name}: Ask input at {found['inputFont']} px makes iOS zoom on focus",
    )
    _assert(not found["hint"], f"{name}: the mouse-wheel hint shows on a phone")
    if names:
        _assert(not found["truncated"], f"{name}: menu values cut off: {found['truncated']}")


def _check_compact_sheets(page: Any, name: str, width: int, height: int) -> None:
    """Filters, findings and metrics each open one sheet between the header and the dock."""
    _open_at(page, width, height)
    tabs = page.locator('[data-dock="tabs"]')
    _assert(tabs.count() == 1, f"{name}: dock tabs missing")
    for tab in ("filters", "findings", "metrics"):
        trigger = tabs.get_by_role("button", name=tab)
        trigger.click()
        page.locator("[data-sheet]").wait_for(state="visible", timeout=2_000)
        found = page.evaluate(_SHEET_GEOMETRY)
        sheet, header, dock, close = found["sheet"], found["header"], found["tabs"], found["close"]
        _assert(
            sheet is not None and header is not None and dock is not None,
            f"{name} {tab}: sheet geometry missing",
        )
        _assert(
            sheet["top"] >= header["bottom"] - 0.5, f"{name} {tab}: sheet runs under the header"
        )
        _assert(sheet["bottom"] <= dock["top"] + 0.5, f"{name} {tab}: sheet covers the dock tabs")
        _assert(
            sheet["left"] >= 0 and sheet["right"] <= found["width"],
            f"{name} {tab}: sheet leaves the screen: {sheet}",
        )
        _assert(
            close is not None and close["top"] >= 0 and close["bottom"] <= found["height"],
            f"{name} {tab}: the sheet's close control is off screen",
        )
        trigger.click()
        page.locator("[data-sheet]").wait_for(state="hidden", timeout=2_000)


def _check_viewport_matrix(page: Any, config: BrowserConfig) -> None:
    """Check representative logical viewports without depending on model names."""
    matrix = {
        "iphone-se": (320, 568),
        "iphone-plus": (430, 932),
        "pixel": (412, 915),
        "ipad-mini": (744, 1133),
        "macbook": (1440, 900),
        "laptop": (1280, 720),
    }
    for name, (width, height) in matrix.items():
        page.set_viewport_size({"width": width, "height": height})
        page.reload(wait_until="domcontentloaded")
        page.locator("main.app-shell").wait_for(state="visible", timeout=15_000)
        page.wait_for_function(
            """() => Boolean(document.querySelector('canvas')) ||
            document.body.innerText.toLowerCase().includes('live graph unavailable')""",
            timeout=15_000,
        )
        dimensions = page.evaluate(
            """() => ({
              width: document.documentElement.clientWidth,
              scrollWidth: document.documentElement.scrollWidth,
              canvas: document.querySelectorAll('canvas').length,
            })"""
        )
        _assert(
            dimensions["scrollWidth"] <= dimensions["width"] + 1,
            f"{name} viewport overflows horizontally: {dimensions}",
        )
        _assert(dimensions["canvas"] > 0, f"{name} viewport did not mount the graph canvas")


def _check_streamed_chat(page: Any, question: str) -> None:
    ask = page.get_by_label("Ask Lunarbit")
    ask.fill(question)
    ask.press("Enter")
    answer = page.locator(".ask-answer")
    answer.wait_for(state="visible", timeout=45_000)
    _assert(
        answer.get_by_text("verified response", exact=False).count() == 1,
        "answer metadata missing",
    )
    _assert(answer.locator(".ask-meta").count() == 1, "answer provenance metadata missing")


def run(config: BrowserConfig) -> int:
    try:
        sync_playwright = _require_playwright()
    except RuntimeError as error:
        if config.strict:
            print(f"ERROR: {error}", file=sys.stderr)
            return 2
        print(f"SKIP: {error}")
        return 0

    errors: list[str] = []
    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch(headless=not config.headed)
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            try:
                _check_shell(page, config)
                _check_mobile_layout(page, config)
                _check_compact_chrome(page, "iphone", 390, 844, names=True)
                _check_compact_chrome(page, "iphone-se", 320, 568, names=False)
                _check_compact_sheets(page, "iphone", 390, 844)
                _check_compact_sheets(page, "phone-landscape", 844, 390)
                _check_compact_sheets(page, "tablet", 900, 1200)
                _check_viewport_matrix(page, config)
                if config.chat_question:
                    _check_streamed_chat(page, config.chat_question)
            finally:
                browser.close()
        except Exception as error:
            errors.append(str(error))

    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print("PASS: desktop graph shell, mobile layout, menu containment, compact chrome and sheets")
    if config.chat_question:
        print("PASS: streamed Ask answer contract")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(_parse_args()))
