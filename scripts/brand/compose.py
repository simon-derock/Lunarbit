"""Compose the reserve wordmarks.

Engraved capitals, the royal warrant, the seal, Fraktur and Fell italic.

Built by build_marks.py.
"""

from __future__ import annotations

import math

from fontmark import Face, text_on_circle, text_on_circle_bottom
from pen import Pen, to_svg_path
from selene import swash_L
from shapely import affinity
from shapely.geometry import Point


def svg(width: float, height: float, body: str, label: str = "Lunarbit") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {height:.0f}" '
        f'role="img" aria-label="{label}">{body}</svg>'
    )


def crescent_path(cx: float, cy: float, r: float, phase: float = 0.5, tilt: float = -26) -> str:
    moon = Point(cx, -cy).buffer(r, 72)
    bite = Point(cx + r * phase * 1.25, -cy + r * phase * 0.35).buffer(r * 0.92, 72)
    shape = affinity.rotate(moon.difference(bite), tilt, origin=(cx, -cy))
    return to_svg_path(shape, flip_y=0, precision=2)


def lozenge(cx: float, cy: float, rx: float, ry: float) -> str:
    return (
        f"M{cx - rx:.2f} {cy:.2f}L{cx:.2f} {cy - ry:.2f}"
        f"L{cx + rx:.2f} {cy:.2f}L{cx:.2f} {cy + ry:.2f}Z"
    )


def dotless(face: Face) -> str:
    name = face.tt.getBestCmap().get(0x131)
    assert name, f"{face.file.name} has no dotless i"
    return name


def i_dot(face: Face, size: float) -> tuple[float, float]:
    """Centre of the regular i's dot: (share of the advance, height in px)."""
    from fontTools.pens.boundsPen import BoundsPen

    name = face.tt.getBestCmap()[ord("i")]
    pen = BoundsPen(face.glyphs)
    face.glyphs[name].draw(pen)
    x0, _y0, x1, y1 = pen.bounds
    adv = face.tt["hmtx"][name][0]
    scale = size / face.upem
    return ((x0 + x1) / 2 / adv, (y1 - (x1 - x0) * 0.35) * scale)


def word(face: Face, text: str, size: float, tracking: float, dotless_i: bool = False):
    placed, _ = face.shape(text, tracking=tracking)
    if dotless_i:
        i_name = face.tt.getBestCmap()[ord("i")]
        placed = [(dotless(face) if n == i_name else n, x, y) for n, x, y in placed]
    return placed


# II. Fell Royal: engraved capitals between a crescent and a ruled lozenge, a lunar atlas title.
def fell_royal() -> str:
    f = Face("IMFeENsc28P.ttf")
    placed = word(f, "LUNARBIT", 100, 0.16)
    x0, y0, x1, _y1 = f.bounds(placed, 100)
    pad_x, top = 10, 8
    width = x1 - x0 + 2 * pad_x
    base = top - y0
    text = f.path(placed, 100, ox=-x0 + pad_x, baseline=base)
    cx = width / 2
    rule_y = base + 24
    rules = (
        f'<path d="M{pad_x} {rule_y}H{cx - 30}M{cx + 30} {rule_y}H{width - pad_x}" '
        f'stroke="currentColor" stroke-width="1.3" fill="none"/>'
        f'<path d="M{pad_x + 34} {rule_y + 6}H{cx - 34}'
        f'M{cx + 34} {rule_y + 6}H{width - pad_x - 34}" '
        f'stroke="currentColor" stroke-width="0.6" fill="none" opacity=".7"/>'
    )
    moon = f'<path d="{crescent_path(cx, rule_y + 2, 13, 0.5, -30)}" fill="currentColor"/>'
    stars = "".join(
        f'<path d="{lozenge(cx + dx, rule_y, 3, 3)}" fill="currentColor"/>' for dx in (-21, 21)
    )
    return svg(width, rule_y + 20, f'<path fill="currentColor" d="{text}"/>{rules}{moon}{stars}')


# III. Royal Warrant: a flourished copperplate signature, its i dotted with a crescent.
def royal_warrant() -> str:
    f = Face("MonsieurLaDoulaise-Regular.ttf")
    placed = word(f, "Lunarbit", 120, 0.0, dotless_i=True)
    x0, y0, x1, y1 = f.bounds(placed, 120)
    pad = 10
    base = -y0 + pad
    text = f.path(placed, 120, ox=-x0 + pad, baseline=base)
    share, height = i_dot(f, 120)
    gx = next(x for n, x, _ in placed if n == dotless(f)) * 120 / f.upem - x0 + pad
    adv = f.tt["hmtx"][dotless(f)][0] * 120 / f.upem
    dot = crescent_path(gx + adv * share + 9, base - height - 14, 5.5, 0.5, -20)
    moon = f'<path d="{dot}" fill="currentColor"/>'
    return svg(
        x1 - x0 + 2 * pad, y1 - y0 + 2 * pad, f'<path fill="currentColor" d="{text}"/>{moon}'
    )


# IV. The Seal: the swash L standing in a thin crescent, ringed by LUNARBIT and MMXXVI.
def seal() -> str:
    size = 240
    c = size / 2
    p = Pen(width=22, angle=36, slant=9, seed=3, wobble=0.05)
    swash_L(p, 0, sweep=96)
    letter = p.drawing(soften=1.1)
    minx, miny, maxx, maxy = letter.bounds
    scale = 96 / (maxy - miny)
    letter = affinity.scale(letter, scale, scale, origin=(0, 0))
    minx, miny, maxx, maxy = letter.bounds
    letter = affinity.translate(letter, c - (minx + maxx) / 2 + 4, -(miny + maxy) / 2)
    # a thin crescent whose hollow holds the letter, the moon behind the cipher
    moon = Point(0, 0).buffer(58, 96).difference(Point(11, 5).buffer(55, 96))
    moon = affinity.rotate(moon, -12, origin=(0, 0))
    moon = affinity.translate(moon, c - 6, 0)
    cipher = to_svg_path(letter.union(moon).simplify(0.12), flip_y=c, precision=1)
    f = Face("IMFeENsc28P.ttf")
    top = text_on_circle(f, "LUNARBIT", 19, c, c, 90, -50, tracking=0.2)
    bottom = text_on_circle_bottom(f, "MMXXVI", 17, c, c, 100, tracking=0.24)
    seps = ""
    for deg in (-90, 90):
        a = math.radians(deg)
        x, y = c + 94 * math.sin(a), c - 94 * math.cos(a)
        seps += f'<path d="{lozenge(x, y, 4, 4)}" fill="currentColor"/>'
    rings = (
        f'<circle cx="{c}" cy="{c}" r="116" fill="none" stroke="currentColor" stroke-width="3"/>'
        f'<circle cx="{c}" cy="{c}" r="110" fill="none" stroke="currentColor" stroke-width="0.8"/>'
        f'<circle cx="{c}" cy="{c}" r="80" fill="none" stroke="currentColor" stroke-width="0.8"/>'
    )
    stars = "".join(
        f'<path d="{lozenge(c + dx, c + dy, r, r)}" fill="currentColor"/>'
        for dx, dy, r in ((44, -30, 3), (54, 6, 2.2), (40, 34, 2.6))
    )
    body = (
        f'{rings}<path fill="currentColor" d="{top}{bottom}"/>{seps}'
        f'<path fill="currentColor" d="{cipher}"/>{stars}'
    )
    return svg(size, size, body, "Lunarbit seal")


# V. Fraktur: a chancery blackletter; its diamond i-dot is part of the hand, so it stays.
def fraktur() -> str:
    f = Face("UnifrakturMaguntia-Book.ttf")
    placed = word(f, "Lunarbit", 120, 0.01)
    x0, y0, x1, y1 = f.bounds(placed, 120)
    pad = 10
    text = f.path(placed, 120, ox=-x0 + pad, baseline=-y0 + pad)
    return svg(x1 - x0 + 2 * pad, y1 - y0 + 2 * pad, f'<path fill="currentColor" d="{text}"/>')


# VI. Fell Italic: the quiet one, a 17th-century italic with a crescent i and an orbit hairline.
def fell_italic() -> str:
    f = Face("IMFeGPit28P.ttf")
    placed = word(f, "Lunarbit", 120, 0.0, dotless_i=True)
    x0, y0, x1, y1 = f.bounds(placed, 120)
    pad, top = 10, 6
    base = -y0 + pad + top
    text = f.path(placed, 120, ox=-x0 + pad, baseline=base)
    share, height = i_dot(f, 120)
    gx = next(x for n, x, _ in placed if n == dotless(f)) * 120 / f.upem - x0 + pad
    adv = f.tt["hmtx"][dotless(f)][0] * 120 / f.upem
    dot = crescent_path(gx + adv * share + 4, base - height, 8, 0.5, -24)
    moon = f'<path d="{dot}" fill="currentColor"/>'
    w = x1 - x0 + 2 * pad
    h = y1 - y0 + 2 * pad + top + 12
    orbit = (
        f'<path d="M{pad + 40} {base + 14}C{w * 0.35:.1f} {base + 24} '
        f'{w * 0.7:.1f} {base + 22} {w - pad:.1f} {base + 2}" '
        f'stroke="currentColor" stroke-width="1.1" fill="none" stroke-linecap="round"/>'
    )
    return svg(w, h, f'<path fill="currentColor" d="{text}"/>{moon}{orbit}')


# The tab icon: the seal's cipher alone, the L in ivory inside a gilt crescent, on obsidian.
def favicon() -> str:
    p = Pen(width=26, angle=36, slant=9, seed=3, wobble=0.0)
    swash_L(p, 0, sweep=70)
    letter = p.drawing(soften=1.1)
    minx, miny, maxx, maxy = letter.bounds
    scale = 21 / (maxy - miny)
    letter = affinity.scale(letter, scale, scale, origin=(0, 0))
    minx, miny, maxx, maxy = letter.bounds
    letter = affinity.translate(letter, 17.2 - (minx + maxx) / 2, -(miny + maxy) / 2)
    moon = Point(0, 0).buffer(12.4, 96).difference(Point(2.6, 1.2).buffer(11.4, 96))
    moon = affinity.translate(affinity.rotate(moon, -12, origin=(0, 0)), 14.6, 0)
    ink = to_svg_path(letter.simplify(0.04), flip_y=16, precision=2)
    gilt = to_svg_path(moon.simplify(0.04), flip_y=16, precision=2)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
        '<rect width="32" height="32" rx="6" fill="#08090a"/>'
        f'<path fill="#d1ab5c" d="{gilt}"/><path fill="#ecebe6" d="{ink}"/></svg>'
    )
