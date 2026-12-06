"""Run browser-level smoke checks against a running Lunarbit frontend.

The verifier is intentionally opt-in: CI can run it in an environment with
Playwright and a live API, while ordinary Python contract jobs do not need a
browser binary.  It checks the user-visible graph shell, the floating
toolbar on desktop and phones, menu containment, the compact (phone and
tablet) chrome and its sheets, and (optionally) the streamed Ask path.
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


# The floating toolbar's tools, by accessible name. The look tools open option menus.
_LOOK_TOOLS = ("view", "style", "theme")
_TOOLS = (*_LOOK_TOOLS, "filters", "findings", "metrics")

# Boxes of the chrome around the graph: the header, the floating toolbar, the Ask pill, an open
# menu or sheet, and the sheet's close control.
_BAR_GEOMETRY = """() => {
  const edges = (selector) => {
    const el = document.querySelector(selector);
    if (!el) return null;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) return null;
    return { left: r.left, right: r.right, top: r.top, bottom: r.bottom, height: r.height };
  };
  return {
    width: document.documentElement.clientWidth,
    height: document.documentElement.clientHeight,
    header: edges('header'),
    toolbar: edges('[data-toolbar]'),
    ask: edges('[data-dock="ask"]'),
    menu: edges('[data-menu]'),
    sheet: edges('[data-sheet]'),
    close: edges('[data-sheet] .sheet-close'),
  };
}"""

# Everything a thumb can reach on a phone, and anything that runs off the screen. `body` hides
# overflow on phones, so a clipped control never shows up in scrollWidth; boxes are compared.
_COMPACT_CHROME = """() => {
  const width = document.documentElement.clientWidth;
  const shown = (el) => {
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== 'hidden';
  };
  const label = (el) => (el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 32);
  const clipped = [...document.querySelectorAll('header *, footer *')]
    .filter(shown)
    .filter((el) => {
      const r = el.getBoundingClientRect();
      return r.left < -0.5 || r.right > width + 0.5;
    })
    .map((el) => el.tagName.toLowerCase() + ' ' + label(el));
  const targets = [...document.querySelectorAll('header a, header button, footer a, footer button')]
    .filter(shown)
    .map((el) => {
      const r = el.getBoundingClientRect();
      return { name: label(el), width: Math.round(r.width), height: Math.round(r.height) };
    });
  const input = document.querySelector('[data-dock="ask"] input');
  return {
    clipped,
    targets,
    inputFont: input ? parseFloat(getComputedStyle(input).fontSize) : 0,
    hint: [...document.querySelectorAll('.menu-wheel-hint')].some(shown),
  };
}"""


def _wait_for_graph(page: Any) -> None:
    page.locator("main.app-shell").wait_for(state="visible", timeout=15_000)
    # The graph renderer is lazy-loaded and the Aura projection is network
    # backed. Wait for either explicit state instead of sampling immediately;
    # otherwise a healthy page can fail this check during the first render.
    page.wait_for_function(
        """() => Boolean(document.querySelector('canvas')) ||
        document.body.innerText.toLowerCase().includes('live graph unavailable')""",
        timeout=15_000,
    )


def _open_at(page: Any, width: int, height: int) -> None:
    page.set_viewport_size({"width": width, "height": height})
    page.reload(wait_until="domcontentloaded")
    _wait_for_graph(page)


def _tool(page: Any, name: str) -> Any:
    return page.locator("[data-toolbar]").get_by_role("button", name=name, exact=True)


def _check_shell(page: Any, config: BrowserConfig) -> None:
    page.goto(config.url, wait_until="domcontentloaded")
    _wait_for_graph(page)
    # A failed API must be rendered as an explicit state, never as synthetic
    # graph content. A live projection instead exposes the canvas.
    graph_ready = page.locator("canvas").count() > 0
    unavailable = page.get_by_text("live graph unavailable", exact=False).count() > 0
    _assert(graph_ready or unavailable, "graph shell did not reach a verifiable state")

    _assert(page.locator("[data-toolbar]").is_visible(), "the floating toolbar is not visible")
    missing = [name for name in _TOOLS if _tool(page, name).count() != 1]
    _assert(not missing, f"toolbar tools are missing: {missing}")


def _check_desktop_bar(page: Any) -> None:
    """A small toolbar and Ask pill float together, centred at the foot of a desktop screen."""
    _open_at(page, 1440, 900)
    found = page.evaluate(_BAR_GEOMETRY)
    bar, ask = found["toolbar"], found["ask"]
    _assert(bar is not None and ask is not None, f"toolbar or Ask pill missing: {bar}, {ask}")
    _assert(bar["height"] <= 44, f"the desktop toolbar is not compact: {bar['height']} px")
    _assert(
        abs(bar["top"] - ask["top"]) <= 1 and abs(bar["bottom"] - ask["bottom"]) <= 1,
        f"toolbar and Ask pill are not level: {bar}, {ask}",
    )
    centre = (min(bar["left"], ask["left"]) + max(bar["right"], ask["right"])) / 2
    _assert(abs(centre - found["width"] / 2) <= 2, f"the bottom bar is off centre: {centre}")
    _assert(found["height"] - bar["bottom"] >= 12, "the bottom bar touches the screen edge")

    _tool(page, "view").click()
    page.locator("[data-menu]").wait_for(state="visible", timeout=2_000)
    menu = page.evaluate(_BAR_GEOMETRY)["menu"]
    _assert(menu is not None, "the view menu has no layout box")
    _assert(menu["bottom"] <= bar["top"], f"the view menu covers the toolbar: {menu}")
    _assert(
        menu["top"] >= 0 and menu["left"] >= 0 and menu["right"] <= found["width"],
        f"the view menu leaves the screen: {menu}",
    )
    page.keyboard.press("Escape")
    page.locator("[data-menu]").wait_for(state="hidden", timeout=2_000)


def _check_mobile_layout(page: Any, config: BrowserConfig) -> None:
    _open_at(page, 390, 844)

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
    for name in _LOOK_TOOLS:
        _check_menu_containment(page, name, minimum_options=2)


def _check_menu_containment(page: Any, label: str, minimum_options: int) -> None:
    """Open one look menu from the toolbar and prove it stays inside the viewport."""
    trigger = _tool(page, label)
    trigger.click()
    menu = page.locator("[data-menu]")
    menu.wait_for(state="visible", timeout=2_000)
    option_count = menu.get_by_role("menuitemradio").count()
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
    # the same tool closes its menu again
    trigger.click()
    menu.wait_for(state="hidden", timeout=2_000)


def _check_compact_chrome(page: Any, name: str, width: int, height: int) -> None:
    """The toolbar and Ask pill share one pair of gutters, with thumb-sized controls."""
    _open_at(page, width, height)
    found = page.evaluate(_COMPACT_CHROME)
    _assert(not found["clipped"], f"{name}: chrome runs off the screen: {found['clipped'][:5]}")
    geometry = page.evaluate(_BAR_GEOMETRY)
    bar, ask = geometry["toolbar"], geometry["ask"]
    _assert(bar is not None and ask is not None, f"{name}: toolbar or Ask pill missing")
    _assert(
        abs(bar["left"] - ask["left"]) <= 1 and abs(bar["right"] - ask["right"]) <= 1,
        f"{name}: toolbar and Ask pill do not share edges: {bar}, {ask}",
    )
    gutters = (bar["left"], geometry["width"] - bar["right"])
    _assert(
        min(gutters) >= 12 and abs(gutters[0] - gutters[1]) <= 1,
        f"{name}: uneven or tight side gutters: {gutters}",
    )
    _assert(bar["height"] <= 56, f"{name}: the toolbar is not compact: {bar['height']} px")
    small = [t for t in found["targets"] if t["width"] < 44 or t["height"] < 44]
    _assert(not small, f"{name}: touch targets under 44 px: {small[:4]}")
    _assert(
        found["inputFont"] >= 16,
        f"{name}: Ask input at {found['inputFont']} px makes iOS zoom on focus",
    )
    _assert(not found["hint"], f"{name}: the mouse-wheel hint shows on a phone")


def _check_compact_sheets(page: Any, name: str, width: int, height: int) -> None:
    """Every toolbar tool opens one sheet between the header and the bottom controls."""
    _open_at(page, width, height)
    for tool in _TOOLS:
        trigger = _tool(page, tool)
        trigger.click()
        page.locator("[data-sheet]").wait_for(state="visible", timeout=2_000)
        found = page.evaluate(_BAR_GEOMETRY)
        sheet, header, bar, ask = found["sheet"], found["header"], found["toolbar"], found["ask"]
        _assert(
            sheet is not None and header is not None and bar is not None and ask is not None,
            f"{name} {tool}: sheet geometry missing",
        )
        _assert(
            sheet["top"] >= header["bottom"] - 0.5, f"{name} {tool}: sheet runs under the header"
        )
        floor = min(bar["top"], ask["top"])
        _assert(sheet["bottom"] <= floor + 0.5, f"{name} {tool}: sheet covers the bottom controls")
        _assert(
            sheet["left"] >= 0 and sheet["right"] <= found["width"],
            f"{name} {tool}: sheet leaves the screen: {sheet}",
        )
        close = found["close"]
        _assert(
            close is not None and close["top"] >= 0 and close["bottom"] <= found["height"],
            f"{name} {tool}: the sheet's close control is off screen",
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
                _check_desktop_bar(page)
                _check_mobile_layout(page, config)
                _check_compact_chrome(page, "iphone", 390, 844)
                _check_compact_chrome(page, "iphone-se", 320, 568)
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
    print("PASS: graph shell, floating toolbar, menu containment, compact chrome and sheets")
    if config.chat_question:
        print("PASS: streamed Ask answer contract")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(_parse_args()))
