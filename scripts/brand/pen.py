"""A broad-nib pen: sweep a flat nib along drawn centre lines and keep the ink it leaves.

Units: x-height 100, baseline 0, y up. Letters are drawn upright and slanted afterwards, while the
pen keeps its angle to the baseline, as a scribe's does.
"""

from __future__ import annotations

import math
import random

from shapely import affinity
from shapely.geometry import MultiPoint, Point, Polygon
from shapely.ops import unary_union

Pt = tuple[float, float]


def _bezier(p0: Pt, p1: Pt, p2: Pt, p3: Pt, steps: int) -> list[Pt]:
    out = []
    for i in range(steps + 1):
        t = i / steps
        m = 1 - t
        out.append(
            (
                m**3 * p0[0] + 3 * m * m * t * p1[0] + 3 * m * t * t * p2[0] + t**3 * p3[0],
                m**3 * p0[1] + 3 * m * m * t * p1[1] + 3 * m * t * t * p2[1] + t**3 * p3[1],
            )
        )
    return out


def _ease(t: float) -> float:
    return t * t * (3 - 2 * t)


class Pen:
    def __init__(
        self,
        width: float = 19.0,
        angle: float = 38.0,
        slant: float = 9.0,
        seed: int = 7,
        wobble: float = 0.0,
    ):
        self.width = width
        self.angle = math.radians(angle)
        self.shear = math.tan(math.radians(slant))
        self.rand = random.Random(seed)
        self.wobble = wobble
        self.ink: list = []

    def _slant(self, p: Pt) -> Pt:
        return (p[0] + p[1] * self.shear, p[1])

    def stroke(self, path: list[Pt], widths: list[float], ox: float = 0.0, oy: float = 0.0) -> None:
        """Sweep the nib along a poly-Bezier P0 C1 C2 P1 C1 C2 P2 ...

        widths holds one value per anchor, as a share of the pen width.
        """
        anchors = (len(path) - 1) // 3
        assert len(widths) == anchors + 1, (len(widths), anchors)
        samples: list[tuple[float, float, float]] = []
        for seg in range(anchors):
            p0, c1, c2, p1 = path[3 * seg : 3 * seg + 4]
            length = math.dist(p0, c1) + math.dist(c1, c2) + math.dist(c2, p1)
            steps = max(6, int(length / 1.2))
            pts = _bezier(p0, c1, c2, p1, steps)
            for i, (x, y) in enumerate(pts):
                if seg and i == 0:
                    continue
                t = i / steps
                w = widths[seg] + (widths[seg + 1] - widths[seg]) * _ease(t)
                samples.append((x + ox, y + oy, w))
        prev = None
        quads = []
        for x, y, w in samples:
            jx = self.rand.uniform(-self.wobble, self.wobble)
            jy = self.rand.uniform(-self.wobble, self.wobble)
            sx, sy = self._slant((x + jx, y + jy))
            half = self.width * w / 2
            dx, dy = math.cos(self.angle) * half, math.sin(self.angle) * half
            cur = ((sx - dx, sy - dy), (sx + dx, sy + dy))
            if prev is not None:
                quads.append(MultiPoint([*prev, *cur]).convex_hull)
            prev = cur
        self.ink.append(unary_union(quads))

    def blot(self, shape) -> None:
        """Add a filled shape (already in upright letter space); it is slanted like the writing."""
        self.ink.append(affinity.affine_transform(shape, [1, self.shear, 0, 1, 0, 0]))

    def crescent(
        self, cx: float, cy: float, r: float, phase: float = 0.42, tilt: float = -28.0
    ) -> None:
        moon = Point(cx, cy).buffer(r, 64)
        bite = Point(cx + r * phase * 1.25, cy + r * phase * 0.35).buffer(r * 0.92, 64)
        self.blot(affinity.rotate(moon.difference(bite), tilt, origin=(cx, cy)))

    def drawing(self, soften: float = 0.55):
        shape = unary_union(self.ink)
        # a nib's corners leave slightly rounded ink
        return shape.buffer(soften, 16).buffer(-soften, 16)


def to_svg_path(shape, flip_y: float, precision: int = 1) -> str:
    """Shapely polygon(s) -> SVG path data, y flipped so the baseline sits at flip_y."""
    polys = [shape] if isinstance(shape, Polygon) else list(shape.geoms)
    parts = []
    fmt = f"{{:.{precision}f}}"
    for poly in polys:
        for ring in [poly.exterior, *poly.interiors]:
            coords = list(ring.coords)[:-1]
            if len(coords) < 3:
                continue
            simplified = coords
            first = simplified[0]
            seg = [f"M{fmt.format(first[0])} {fmt.format(flip_y - first[1])}"]
            for x, y in simplified[1:]:
                seg.append(f"L{fmt.format(x)} {fmt.format(flip_y - y)}")
            parts.append("".join(seg) + "Z")
    return "".join(parts)
