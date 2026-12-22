"""Run browser-level smoke checks against a running Lunarbit frontend.

The verifier is intentionally opt-in: CI can run it in an environment with
Playwright and a live API, while ordinary Python contract jobs do not need a
browser binary.  It checks the user-visible graph shell, the floating
toolbar on desktop and phones, menu containment, the compact (phone and
tablet) chrome and its sheets, a still document, touch-safe chrome, ambient
motion that never repaints the screen, a still graph under reduced motion,
taps and clicks that land on the node drawn under them, a failed load that
can be retried, a public Ask that never calls the private chat, graph text
that never becomes HTML, a canvas capped at 2x, and (optionally) the
streamed private Ask path.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class BrowserConfig:
    url: str
    chat_question: str | None
    headed: bool
    strict: bool
    require_live_graph: bool = False
    channel: str | None = None
    require_insights: bool = False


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
    parser.add_argument(
        "--require-live-graph",
        action="store_true",
        help="fail unless the live public projection loads with nodes (for deployed sites)",
    )
    parser.add_argument(
        "--require-insights",
        action="store_true",
        help="fail unless the money insights show beside the graph on desktop and a phone",
    )
    parser.add_argument(
        "--channel",
        help="use an installed browser such as chrome instead of Playwright's own Chromium",
    )
    args = parser.parse_args()
    return BrowserConfig(
        url=args.url,
        chat_question=args.chat_question,
        headed=args.headed,
        strict=args.strict,
        require_live_graph=args.require_live_graph,
        channel=args.channel,
        require_insights=args.require_insights,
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


def _hold_style(page: Any, name: str) -> None:
    """Pick a style from the toolbar, which also stops the styles changing by themselves."""
    _tool(page, "style").click()
    page.locator("[data-menu]").get_by_text(name, exact=True).click()
    _tool(page, "style").click()
    page.locator("[data-menu]").wait_for(state="hidden", timeout=2_000)
    page.wait_for_timeout(2_500)  # the new shape finishes its intro


def _check_shell(page: Any, config: BrowserConfig) -> None:
    with page.expect_response(lambda reply: _is_snapshot(reply.url)) as loaded:
        page.goto(config.url, wait_until="domcontentloaded")
    _wait_for_graph(page)
    if config.require_live_graph:
        # a deployed site must show the live projection, not the honest failure state
        reply = loaded.value
        _assert(reply.ok, f"the live projection answered {reply.status}")
        nodes = len(reply.json().get("nodes", []))
        _assert(nodes > 0, "the live projection has no nodes")
        _assert(
            page.get_by_text("live graph unavailable", exact=False).count() == 0,
            "the site shows the live graph as unavailable",
        )
    # A failed API must be rendered as an explicit state, never as synthetic
    # graph content. A live projection instead exposes the canvas.
    graph_ready = page.locator("canvas").count() > 0
    unavailable = page.get_by_text("live graph unavailable", exact=False).count() > 0
    _assert(graph_ready or unavailable, "graph shell did not reach a verifiable state")

    _assert(page.locator("[data-toolbar]").is_visible(), "the floating toolbar is not visible")
    missing = [name for name in _TOOLS if _tool(page, name).count() != 1]
    _assert(not missing, f"toolbar tools are missing: {missing}")


def _check_wordmark(page: Any) -> None:
    """The header carries the drawn Lunarbit wordmark, read aloud as "Lunarbit", on every screen."""
    for width, height in ((1440, 900), (390, 844), (320, 568)):
        _open_at(page, width, height)
        mark = page.locator("header").get_by_role("img", name="Lunarbit", exact=True)
        _assert(mark.count() == 1, f"{width}x{height}: the header shows no Lunarbit wordmark")
        box = mark.bounding_box()
        _assert(box is not None, f"{width}x{height}: the wordmark has no layout box")
        _assert(
            26 <= box["height"] <= 46,
            f"{width}x{height}: the wordmark is {box['height']:.0f} px tall, outside 26-46 px",
        )
        _assert(
            box["x"] >= 8 and box["y"] >= 4 and box["x"] + box["width"] <= width / 2,
            f"{width}x{height}: the wordmark sits outside the header's top-left corner: {box}",
        )
        _assert(
            page.locator("header a").filter(has=mark).count() == 0,
            f"{width}x{height}: the wordmark is a link",
        )
        # the repository is one small GitHub mark in the top-right corner, and only there
        repo = page.get_by_role("link", name="Lunarbit on GitHub", exact=True)
        _assert(repo.count() == 1, f"{width}x{height}: {repo.count()} GitHub links, not one")
        _assert(
            page.locator("header").get_by_role("link", name="Lunarbit on GitHub").count() == 1,
            f"{width}x{height}: the GitHub link is not in the header",
        )
        spot = repo.bounding_box()
        icon = repo.locator("svg").bounding_box()
        _assert(
            spot is not None and spot["x"] + spot["width"] >= width - 24 and spot["y"] <= 24,
            f"{width}x{height}: the GitHub link is not in the top-right corner: {spot}",
        )
        _assert(
            icon is not None and icon["height"] <= 16,
            f"{width}x{height}: the GitHub mark is not small: {icon}",
        )
        _assert(
            spot["height"] >= (44 if width < 1024 else 32),
            f"{width}x{height}: the GitHub link is too small to hit: {spot}",
        )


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


# The document itself never moves: only the graph pans and zooms. Read on html and body.
_STILL = """() => ['html', 'body'].map((tag) => {
  const style = getComputedStyle(document.querySelector(tag));
  return { tag, overflow: style.overflow, overscroll: style.overscrollBehaviorY };
})"""

# Ambient animations loop forever; any that change more than transform and opacity repaint the
# screen on every frame for as long as the page is open.
_REPAINTING_ANIMATIONS = """() => {
  const composited = new Set([
    'offset', 'computedOffset', 'easing', 'composite',
    'transform', 'opacity', 'translate', 'scale', 'rotate',
  ]);
  return document.getAnimations()
    .filter((animation) => animation.effect.getTiming().iterations === Infinity)
    .flatMap((animation) => animation.effect.getKeyframes().flatMap((frame) => Object.keys(frame)))
    .filter((property) => !composited.has(property));
}"""

# How many samples of the graph canvas change over half a second, read at a small size.
_CANVAS_CHANGES = """async () => {
  const canvas = document.querySelector('canvas');
  const grab = () => {
    const copy = document.createElement('canvas');
    copy.width = 360;
    copy.height = 225;
    const context = copy.getContext('2d');
    context.drawImage(canvas, 0, 0, copy.width, copy.height);
    return context.getImageData(0, 0, copy.width, copy.height).data;
  };
  const before = grab();
  await new Promise((resolve) => setTimeout(resolve, 500));
  const after = grab();
  let changed = 0;
  for (let index = 0; index < before.length; index += 1) {
    if (before[index] !== after[index]) changed += 1;
  }
  return changed;
}"""


# The graph comes from the public API, or in a static build from files the export wrote
# (scripts/export_public_site.py); the checks accept either.
_SNAPSHOT_ROUTES = ("**/snapshot", "**/data/snapshot.json")
_NEIGHBORHOOD_ROUTES = ("**/neighborhood", "**/data/merchant/*.json")


def _is_snapshot(url: str) -> bool:
    return url.endswith(("/snapshot", "/data/snapshot.json"))


def _is_showcase(url: str) -> bool:
    return url.endswith("/showcase-answer") or "/data/showcase/" in url


def _route_all(page: Any, patterns: tuple[str, ...], handler: Any) -> None:
    for pattern in patterns:
        page.route(pattern, handler)


def _fixture_snapshot(title_prefix: str = "", merchant: bool = False) -> dict[str, Any]:
    """A fixed public graph for the checks that tap nodes, whatever graph the API serves.

    A platform, four orders, their items and three fees, with no merchant, since a merchant's
    neighbourhood would swap the graph mid-check. Asked for a merchant, it is a star instead: one
    merchant at the middle of the stage, six orders around it.
    """
    if merchant:
        nodes = [("abcdefghijab", "Merchant", "Verifier Kitchen")]
        nodes += [(f"order-{i}", "Order", f"Order V{i}") for i in range(1, 7)]
        edges = [(f"order-{i}", "abcdefghijab", "ORDERED_FROM") for i in range(1, 7)]
    else:
        nodes = [("platform", "Platform", "Verifier platform")]
        nodes += [(f"order-{i}", "Order", f"Order V{i}") for i in range(1, 5)]
        nodes += [(f"item-{i}", "Item", f"Item {i}") for i in range(1, 5)]
        nodes += [(f"fee-{i}", "MoneyComponent", f"Delivery fee INR {i}0") for i in range(1, 4)]
        edges = [("platform", f"order-{i}", "USES") for i in range(1, 5)]
        edges += [(f"order-{i}", f"item-{i}", "HAS_ITEM") for i in range(1, 5)]
        edges += [(f"order-{i}", f"fee-{i}", "HAS_MONEY_COMPONENT") for i in range(1, 4)]
    return {
        "mode": "verifier_fixture",
        "disclosure": "A fixed graph for the browser verifier.",
        "metrics": [{"label": "Visible nodes", "value": str(len(nodes)), "detail": None}],
        "sample_questions": ["Which orders share a platform?"],
        "nodes": [
            {
                "id": f"pub:node:{key}",
                "label": label,
                "title": title_prefix + title,
                "subtitle": title_prefix or "Verifier fixture",
                "properties": {},
            }
            for key, label, title in nodes
        ],
        "edges": [
            {
                "id": f"pub:edge:{index}",
                "source": f"pub:node:{source}",
                "target": f"pub:node:{target}",
                "relationship": relationship,
                "properties": {},
            }
            for index, (source, target, relationship) in enumerate(edges)
        ],
    }


def _serve_fixture(page: Any, title_prefix: str = "", merchant: bool = False) -> None:
    body = json.dumps(_fixture_snapshot(title_prefix, merchant))
    _route_all(
        page,
        _SNAPSHOT_ROUTES,
        lambda route: route.fulfill(status=200, content_type="application/json", body=body),
    )


# A node's details: the inspector plate on desktop, the node sheet on a phone.
_NODE_TAG = re.compile(r"^node ·", re.IGNORECASE)


def _node_panel(page: Any, compact: bool) -> Any:
    if compact:
        return page.locator('[data-sheet="node"]')
    return page.locator(".plate").filter(has=page.locator("span.tag", has_text=_NODE_TAG))


def _selection(page: Any, compact: bool) -> tuple[str, str] | None:
    """The selected node's type and label, read from the panel that shows it."""
    panel = _node_panel(page, compact)
    if panel.count() != 1:
        return None
    kind = panel.locator("span.tag").first.inner_text().split("·", 1)[-1].strip()
    return kind, panel.locator(".serif").first.inner_text().strip()


def _clear_selection(page: Any, compact: bool) -> None:
    panel = _node_panel(page, compact)
    if panel.count():
        if compact:
            panel.locator(".sheet-close").click()
        else:
            panel.get_by_role("button", name="close").click()
    # the camera glides over the freed space and the library's hit map catches up
    page.wait_for_timeout(1_600)


def _find_node(
    page: Any, press: Callable[[float, float], None], compact: bool, merchant: bool = False
) -> tuple[float, float, str]:
    """Press at rest, spiralling out from the middle of the stage, until a node answers.

    Merchants are passed over unless one is wanted: a merchant swaps the graph for its own
    neighbourhood.
    """
    width, height = page.viewport_size["width"], page.viewport_size["height"]
    centre = (width / 2, height * (0.42 if compact else 0.5))
    for ring in range(14):
        steps = max(1, ring * 6)
        for step in range(steps):
            angle = 2 * math.pi * step / steps
            x = centre[0] + ring * 16 * math.cos(angle)
            y = centre[1] + ring * 16 * math.sin(angle)
            if not (12 <= x <= width - 12 and 90 <= y <= height - 180):
                continue
            press(x, y)
            page.wait_for_timeout(150)
            picked = _selection(page, compact)
            if picked is None:
                continue
            kind, label = picked
            if (kind.lower() == "merchant") == merchant:
                return x, y, label
            overview = page.get_by_role("button", name="overview")
            if overview.count():
                overview.first.click()
                page.wait_for_timeout(3_000)
            _clear_selection(page, compact)
    raise AssertionError("no node answered a press at rest near the middle of the stage")


def _pan(page: Any, dx: float, dy: float) -> None:
    """Drag the camera from an empty spot left of the stage."""
    x0, y0 = 120, 180
    page.mouse.move(x0, y0)
    page.mouse.down()
    for step in range(1, 13):
        page.mouse.move(x0 + dx * step / 12, y0 + dy * step / 12)
        page.wait_for_timeout(16)
    page.mouse.up()


def _check_still_document(page: Any) -> None:
    """Nothing but the graph moves: the page never scrolls, bounces or pulls to refresh."""
    for width, height in ((390, 844), (900, 1200), (1440, 900)):
        _open_at(page, width, height)
        loose = [
            item
            for item in page.evaluate(_STILL)
            if item["overflow"] != "hidden" or item["overscroll"] != "none"
        ]
        _assert(not loose, f"{width}x{height}: the document can scroll or bounce: {loose}")


def _check_ambient_motion(page: Any) -> None:
    """Every theme's ambient motion runs on the compositor; none repaints the screen."""
    _open_at(page, 1440, 900)
    _tool(page, "theme").click()
    options = page.locator("[data-menu]").get_by_role("menuitemradio")
    repainting: dict[str, list[str]] = {}
    for index in range(options.count()):
        option = options.nth(index)
        option.click()
        page.wait_for_timeout(60)
        found = sorted(set(page.evaluate(_REPAINTING_ANIMATIONS)))
        if found:
            repainting[option.locator(".menu-option-name").inner_text()] = found
    page.keyboard.press("Escape")
    _assert(not repainting, f"theme animations repaint the screen every frame: {repainting}")


def _check_reduced_motion(browser: Any, url: str) -> None:
    """Asked for reduced motion, the graph holds still once placed and the camera never glides."""
    context = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    try:
        page = context.new_page()
        _serve_fixture(page)
        page.goto(url, wait_until="domcontentloaded")
        _wait_for_graph(page)
        _tool(page, "style").click()
        options = page.locator("[data-menu]").get_by_role("menuitemradio")
        moving: list[str] = []
        for index in range(options.count()):
            option = options.nth(index)
            option.click()
            page.wait_for_timeout(2_500)  # the new layout lands and the engine cools
            if page.evaluate(_CANVAS_CHANGES):
                moving.append(option.locator(".menu-option-name").inner_text())
        page.keyboard.press("Escape")
        _assert(not moving, f"with reduced motion asked for, these styles keep moving: {moving}")
        # hiding a side plate reframes the graph at once instead of gliding into the space
        _tool(page, "metrics").click()
        page.wait_for_timeout(150)
        _assert(
            not page.evaluate(_CANVAS_CHANGES),
            "with reduced motion asked for, the camera glides when a plate closes",
        )
    finally:
        context.close()


def _check_click_after_pan(page: Any) -> None:
    """A click straight after a pan selects the node drawn under the pointer."""
    _serve_fixture(page)
    try:
        _open_at(page, 1440, 900)
        _hold_style(page, "Cortex")
        x, y, label = _find_node(page, lambda px, py: page.mouse.click(px, py), compact=False)
        _clear_selection(page, compact=False)
        for dx, dy in ((70, 45), (-70, -45)):
            _pan(page, dx, dy)
            x, y = x + dx, y + dy
            page.mouse.click(x, y)
            page.wait_for_timeout(150)
            picked = _selection(page, compact=False)
            _assert(
                picked is not None and picked[1] == label,
                f"a click right after a pan picked {picked} instead of {label!r}",
            )
            _clear_selection(page, compact=False)
    finally:
        for pattern in _SNAPSHOT_ROUTES:
            page.unroute(pattern)


# Samples of the graph drawn at more than a faint strength.
_STRONG = """() => {
  const canvas = document.querySelector('canvas');
  const data = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data;
  let count = 0;
  for (let i = 3; i < data.length; i += 4 * 7) if (data[i] > 60) count += 1;
  return count;
}"""


# A machine without a mouse, such as a CI runner, reports a browser that cannot hover.
_HAS_MOUSE = """(() => {
  const real = window.matchMedia.bind(window);
  window.matchMedia = (query) => real(query === '(hover: hover)' ? 'all' : query);
})()"""


def _settle_strong(page: Any, reached: Callable[[int], bool]) -> int:
    """The strong samples once they are as expected, or after 6 s.

    The graph library reads what lies under the pointer from a map it redraws at most every
    800 ms, and later still on a slow machine.
    """
    count = page.evaluate(_STRONG)
    for _ in range(30):
        if reached(count):
            break
        page.wait_for_timeout(200)
        count = page.evaluate(_STRONG)
    return count


def _check_hover_ends(browser: Any, url: str) -> None:
    """A node lights up under the pointer, and lets go once the pointer is on the toolbar."""
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    try:
        page.add_init_script(_HAS_MOUSE)
        _serve_fixture(page)
        page.goto(url, wait_until="domcontentloaded")
        _wait_for_graph(page)
        _hold_style(page, "Cortex")
        x, y, _ = _find_node(page, lambda px, py: page.mouse.click(px, py), compact=False)
        _clear_selection(page, compact=False)
        _tool(page, "style").hover()
        page.wait_for_timeout(400)
        rest = page.evaluate(_STRONG)
        page.mouse.move(x, y)
        lit = _settle_strong(page, lambda count: count < rest * 0.9)
        _assert(lit < rest * 0.9, f"a hovered node does not stand out: {rest} to {lit}")
        _tool(page, "style").hover()
        left = _settle_strong(page, lambda count: count > rest * 0.95)
        _assert(
            left > rest * 0.95,
            f"the graph stays dimmed after the pointer leaves it: {rest} to {left}",
        )
    finally:
        page.close()


def _check_shaky_tap(browser: Any, url: str) -> None:
    """A finger that drifts a few pixels while it taps still selects the node."""
    context = browser.new_context(
        viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
    )
    try:
        page = context.new_page()
        _serve_fixture(page)
        page.goto(url, wait_until="domcontentloaded")
        _wait_for_graph(page)
        _hold_style(page, "Cortex")
        cdp = context.new_cdp_session(page)

        def tap(x: float, y: float, drift: float = 0.0) -> None:
            touch = "Input.dispatchTouchEvent"
            cdp.send(touch, {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
            for share in (0.5, 1.0) if drift else ():
                point = {"x": x + drift * share, "y": y + drift * share}
                cdp.send(touch, {"type": "touchMove", "touchPoints": [point]})
            cdp.send(touch, {"type": "touchEnd", "touchPoints": []})

        x, y, label = _find_node(page, tap, compact=True)
        _clear_selection(page, compact=True)
        tap(x, y, drift=4)
        page.wait_for_timeout(300)
        picked = _selection(page, compact=True)
        _assert(
            picked is not None and picked[1] == label,
            f"a tap that drifted 4 px picked {picked} instead of {label!r}",
        )
    finally:
        context.close()


def _check_touch_chrome(browser: Any, url: str) -> None:
    """Touch screens get no sticky hover, and an Ask input that iOS does not zoom into."""
    context = browser.new_context(
        viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
    )
    try:
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded")
        _wait_for_graph(page)
        style, view = _tool(page, "style"), _tool(page, "view")
        style.tap()
        page.locator("[data-sheet]").wait_for(state="visible", timeout=2_000)
        style.tap()
        page.locator("[data-sheet]").wait_for(state="hidden", timeout=2_000)
        for _ in range(20):  # the colour fade ends late when the graph's intro is busy
            page.wait_for_timeout(100)
            lit, rest = (
                tool.evaluate("(el) => getComputedStyle(el).color") for tool in (style, view)
            )
            if lit == rest:
                break
        _assert(lit == rest, f"a tapped tool stays lit after its sheet closes: {lit} vs {rest}")
    finally:
        context.close()
    # a tablet held sideways gets the desktop console on a touch screen
    context = browser.new_context(
        viewport={"width": 1180, "height": 820}, is_mobile=True, has_touch=True
    )
    try:
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded")
        _wait_for_graph(page)
        found = page.evaluate(_COMPACT_CHROME)
        _assert(
            found["inputFont"] >= 16,
            f"tablet: Ask input at {found['inputFont']} px makes iOS zoom on focus",
        )
    finally:
        context.close()


def _check_failure_state(browser: Any, url: str) -> None:
    """A failed load says what happened, offers another try, and never hides a cached graph."""
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    state = {"failing": True, "refusals": 0}
    fixture = json.dumps(_fixture_snapshot())

    def answer(route: Any) -> None:
        if state["failing"]:
            state["refusals"] += 1
            route.fulfill(status=503, body="unavailable")
        else:
            route.fulfill(status=200, content_type="application/json", body=fixture)

    try:
        page = context.new_page()
        _route_all(page, _SNAPSHOT_ROUTES, answer)
        page.goto(url, wait_until="domcontentloaded")
        notice = page.get_by_text("live graph unavailable", exact=False)
        notice.wait_for(state="visible", timeout=15_000)
        empty = page.locator(".plate:visible").count()
        _assert(not empty, f"the empty stage shows {empty} empty side plates")
        _assert(
            "fastapi" not in page.inner_text("main").lower(),
            "the failure state tells visitors to start a server",
        )
        retry = page.get_by_role("button", name="Try again")
        _assert(retry.count() == 1, "the failure state offers no way to try again")
        state["failing"] = False
        with page.expect_response(
            lambda response: _is_snapshot(response.url) and response.status == 200,
            timeout=15_000,
        ):
            retry.click()
        notice.wait_for(state="hidden", timeout=5_000)

        # the next load in this tab shows the last verified projection while it asks again
        state.update(failing=True, refusals=0)
        page.reload(wait_until="domcontentloaded")
        deadline = time.monotonic() + 15
        while state["refusals"] < 3 and time.monotonic() < deadline:
            page.wait_for_timeout(100)
        page.wait_for_timeout(400)
        _assert(state["refusals"] >= 3, "the refresh was not retried before giving up")
        _assert(notice.count() == 0, "a failed refresh covers the cached graph")
    finally:
        context.close()


def _check_merchant_error(browser: Any, url: str) -> None:
    """A merchant neighbourhood that fails to load says so plainly and can be dismissed."""
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    try:
        page = context.new_page()
        _serve_fixture(page, merchant=True)
        _route_all(
            page,
            _NEIGHBORHOOD_ROUTES,
            lambda route: route.fulfill(
                status=404, content_type="application/json", body='{"detail":"not found"}'
            ),
        )
        page.goto(url, wait_until="domcontentloaded")
        _wait_for_graph(page)
        # a free force layout puts the six-way merchant hub at the middle of the stage
        _hold_style(page, "Neuron")
        _find_node(page, lambda px, py: page.mouse.click(px, py), compact=False, merchant=True)
        notice = page.locator(".merchant-neighborhood-status")
        page.get_by_text("neighborhood unavailable").wait_for(timeout=5_000)
        text = notice.inner_text().lower()
        _assert("404" not in text and "failed" not in text, f"the notice shows a raw error: {text}")
        dismiss = notice.get_by_role("button", name="dismiss")
        _assert(dismiss.count() == 1, "the merchant notice cannot be dismissed on desktop")
        dismiss.click()
        notice.wait_for(state="hidden", timeout=2_000)
    finally:
        context.close()


def _check_public_ask(page: Any) -> None:
    """The public console answers from the reviewed showcase and never calls the private chat."""
    _open_at(page, 1440, 900)
    private: list[str] = []

    def note(request: Any) -> None:
        if "/api/private/" in request.url:
            private.append(request.url)

    page.on("request", note)
    try:
        ask = page.get_by_label("Ask Lunarbit")
        answer = page.locator(".ask-answer")
        ask.fill("Did discounts offset platform and delivery fees?")
        with page.expect_response(lambda reply: _is_showcase(reply.url)):
            ask.press("Enter")
        answer.wait_for(state="visible", timeout=5_000)
        _assert(
            "offset" in answer.inner_text().lower(), "the reviewed showcase answer is not shown"
        )
        ask.fill("What did I order last Friday?")
        with page.expect_response(lambda reply: _is_showcase(reply.url)):
            ask.press("Enter")
        page.wait_for_timeout(300)
        _assert(
            "abstain" in answer.inner_text().lower(),
            "an unreviewed question did not abstain in view",
        )
        _assert(not private, f"the public console called the private chat: {private[:2]}")
    finally:
        page.remove_listener("request", note)


def _check_graph_text_is_inert(browser: Any, url: str) -> None:
    """Graph data is shown as text: markup inside a label never reaches the page as HTML."""
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    try:
        page = context.new_page()
        _serve_fixture(page, title_prefix='<img src="x" onerror="window.__lunarbitInjected = 1">')
        page.goto(url, wait_until="domcontentloaded")
        _wait_for_graph(page)
        _hold_style(page, "Cortex")
        # hover across the stage, then open a node, so every place a label is shown renders one
        for x in range(520, 921, 40):
            for y in (360, 450, 540):
                page.mouse.move(x, y)
                page.wait_for_timeout(15)
        _find_node(page, lambda px, py: page.mouse.click(px, py), compact=False)
        injected = page.evaluate(
            """() => Boolean(window.__lunarbitInjected) ||
            document.querySelectorAll('img[src="x"]').length > 0"""
        )
        _assert(not injected, "graph text was rendered as HTML")
    finally:
        context.close()


def _check_canvas_resolution(browser: Any, url: str) -> None:
    """A 3x phone gets a graph canvas at most twice its CSS size.

    Past 2x a canvas holds more than twice the pixels of a 2x one, in memory and on every frame,
    for a difference the eye does not see in lines this fine.
    """
    context = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=3,
        is_mobile=True,
        has_touch=True,
    )
    try:
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded")
        _wait_for_graph(page)
        ratio = page.evaluate(
            """() => {
              const canvas = document.querySelector('canvas');
              return canvas.width / canvas.clientWidth;
            }"""
        )
        _assert(ratio <= 2.01, f"the graph canvas renders at {ratio:.2f}x on a 3x phone")
    finally:
        context.close()


def _check_card_tour(page: Any) -> None:
    """The first load turns both side cards by itself, then rests on their first pages."""
    cards = page.locator(".insight-plate")
    cards.first.wait_for(state="visible", timeout=15_000)
    page.mouse.move(720, 450)
    for card, name in ((0, "figures"), (1, "one bill"), (0, "receipts"), (1, "most ordered")):
        cards.nth(card).locator("[role=tab][aria-selected=true]", has_text=name).wait_for(
            state="visible", timeout=8_000
        )
    page.wait_for_timeout(4_000)
    resting = cards.locator("[role=tab][aria-selected=true]").all_inner_texts()
    _assert(
        [text.strip().lower() for text in resting] == ["receipts", "most ordered"],
        f"desktop: the cards keep turning after the intro: {resting}",
    )


# Counts the painted samples on the graph in the last frame under the old theme and in the second
# frame under the new one; the canvas may paint after this probe within the first.
_STYLE_SWAP = """() => {
  const canvas = document.querySelector('canvas');
  const pen = canvas.getContext('2d');
  const main = document.querySelector('main');
  const look = () => main.className;
  const painted = () => {
    const data = pen.getImageData(0, 0, canvas.width, canvas.height).data;
    let count = 0;
    for (let i = 3; i < data.length; i += 4 * 37) if (data[i] > 60) count += 1;
    return count;
  };
  const before = { look: look(), painted: painted() };
  let frames = 0;
  window.__styleSwap = null;
  const step = () => {
    if (look() !== before.look) frames += 1;
    if (frames === 2) window.__styleSwap = { before: before.painted, after: painted() };
    else requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}"""


def _check_style_swap(page: Any) -> None:
    """A new style arrives with its own layout, never painted over the old shape first."""
    _tool(page, "style").click()
    options = page.locator("[data-menu]").get_by_role("menuitemradio")
    for name in ("Golgi Stain", "Nova"):
        page.evaluate(_STYLE_SWAP)
        options.filter(has_text=name).first.click()
        page.wait_for_function("() => window.__styleSwap", timeout=10_000)
        swap = page.evaluate("() => window.__styleSwap")
        _assert(
            swap["after"] < swap["before"] / 2,
            f"{name} is painted over the old shape before its own layout lands: {swap}",
        )
        page.wait_for_timeout(2_500)  # the new shape finishes its intro
    page.keyboard.press("Escape")


_THEME = """() => [...document.querySelector('main').classList]
  .find((name) => name.startsWith('theme-')).slice('theme-'.length)"""


def _check_style_round(browser: Any, url: str) -> None:
    """Left alone, pink Cortex gives way to the black hole after 8 s, which blends back after 5 s.

    A toolbar press ends the round.
    """
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    try:
        page = context.new_page()
        _serve_fixture(page)
        page.goto(url, wait_until="domcontentloaded")
        _wait_for_graph(page)
        _assert(page.evaluate(_THEME) == "rose", "the console does not open on pink Cortex")
        page.wait_for_timeout(6_000)
        _assert(page.evaluate(_THEME) == "rose", "pink Cortex leaves too early")
        page.wait_for_function(f"() => ({_THEME})() === 'event-horizon'", timeout=8_000)
        arrived = time.monotonic()
        fading = page.evaluate(
            "() => Number(getComputedStyle(document.querySelector('canvas.style-fade')).opacity)"
        )
        _assert(fading > 0.3, f"the black hole cuts in instead of blending in: {fading}")
        page.wait_for_function(f"() => ({_THEME})() === 'rose'", timeout=9_000)
        held = time.monotonic() - arrived
        _assert(4.5 <= held <= 8.5, f"the black hole stays {held:.1f} s instead of about 5")
        _tool(page, "filters").click()
        _tool(page, "filters").click()
        page.wait_for_timeout(10_000)
        _assert(
            page.evaluate(_THEME) == "rose",
            "the style keeps changing after the reader used the toolbar",
        )
    finally:
        context.close()
    context = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    try:
        page = context.new_page()
        _serve_fixture(page)
        page.goto(url, wait_until="domcontentloaded")
        _wait_for_graph(page)
        page.wait_for_timeout(10_000)
        _assert(
            page.evaluate(_THEME) == "rose",
            "with reduced motion asked for, the style changes by itself",
        )
    finally:
        context.close()


def _check_insights(browser: Any, url: str) -> None:
    """The money insights sit beside the graph on desktop and in a deck above a phone's toolbar."""
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    try:
        page.goto(url, wait_until="domcontentloaded")
        _wait_for_graph(page)
        _check_card_tour(page)
        for tab, name in (
            ("receipts", "From receipts to a ledger"),
            ("figures", "Figures from the graph"),
            ("most ordered", "Most ordered restaurants"),
            ("one bill", "One bill, reconciled"),
        ):
            page.locator(".insight-plate").get_by_role("tab", name=tab, exact=True).click()
            part = page.get_by_label(name, exact=True)
            part.wait_for(state="visible", timeout=2_000)
            box = part.bounding_box()
            _assert(
                box is not None and box["x"] >= 0 and box["x"] + box["width"] <= 1440,
                f"desktop: {name} leaves the screen",
            )
        _check_style_swap(page)
    finally:
        page.close()
    context = browser.new_context(
        viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
    )
    try:
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded")
        _wait_for_graph(page)
        # the deck is open from the start, above the toolbar, and its tabs switch the figures
        deck = page.locator("section.insight-deck")
        deck.wait_for(state="visible", timeout=15_000)
        _assert(
            deck.get_by_label("From receipts to a ledger", exact=True).count() == 1,
            "phone: the deck does not open on the ledger",
        )
        deck.get_by_role("tab", name="most ordered", exact=True).tap()
        deck.get_by_label("Most ordered restaurants", exact=True).wait_for(
            state="visible", timeout=2_000
        )
        deck.get_by_role("tab", name="one bill", exact=True).tap()
        deck.get_by_label("One bill, reconciled", exact=True).wait_for(
            state="visible", timeout=2_000
        )
        # hidden, it leaves one line under the wordmark that brings it back
        deck.get_by_role("button", name="hide", exact=True).tap()
        deck.wait_for(state="hidden", timeout=2_000)
        page.locator(".insight-strip").tap()
        deck.wait_for(state="visible", timeout=2_000)
    finally:
        context.close()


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
            browser = playwright.chromium.launch(headless=not config.headed, channel=config.channel)
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            try:
                _check_shell(page, config)
                _check_wordmark(page)
                _check_desktop_bar(page)
                _check_mobile_layout(page, config)
                _check_compact_chrome(page, "iphone", 390, 844)
                _check_compact_chrome(page, "iphone-se", 320, 568)
                _check_compact_sheets(page, "iphone", 390, 844)
                _check_compact_sheets(page, "phone-landscape", 844, 390)
                _check_compact_sheets(page, "tablet", 900, 1200)
                _check_viewport_matrix(page, config)
                _check_still_document(page)
                _check_ambient_motion(page)
                _check_click_after_pan(page)
                _check_hover_ends(browser, config.url)
                _check_shaky_tap(browser, config.url)
                _check_reduced_motion(browser, config.url)
                _check_touch_chrome(browser, config.url)
                _check_failure_state(browser, config.url)
                _check_merchant_error(browser, config.url)
                _check_public_ask(page)
                _check_graph_text_is_inert(browser, config.url)
                _check_canvas_resolution(browser, config.url)
                _check_style_round(browser, config.url)
                if config.require_insights:
                    _check_insights(browser, config.url)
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
    print(
        "PASS: graph shell, wordmark, floating toolbar, menu containment, compact chrome, "
        "sheets, still document, touch-safe chrome, composited motion, reduced motion, "
        "hover that ends, taps after pans and shaky taps, retry after a failed load, "
        "merchant errors, public Ask, "
        "inert graph "
        "text, canvas resolution, styles changing by themselves"
    )
    if config.require_insights:
        print("PASS: money insights on desktop and phone")
    if config.chat_question:
        print("PASS: streamed Ask answer contract")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(_parse_args()))
