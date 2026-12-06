"""Shape text with HarfBuzz and outline it with fontTools: a wordmark ships as paths, not a font."""

from __future__ import annotations

import math
import re
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

_NUM = re.compile(r"-?\d+\.\d+")


def _tidy(d: str) -> str:
    return _NUM.sub(lambda m: f"{float(m.group()):.1f}".rstrip("0").rstrip("."), d)


# The OFL fonts are not kept in Git; build_marks.py points this at the folder they were saved to.
FONTS = Path(__file__).resolve().parent / "fonts"


class Face:
    def __init__(self, filename: str):
        self.file = globals()["FONTS"] / filename
        blob = hb.Blob.from_file_path(str(self.file))
        self.hb_face = hb.Face(blob)
        self.hb_font = hb.Font(self.hb_face)
        self.tt = TTFont(str(self.file))
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.upem = self.tt["head"].unitsPerEm

    def shape(self, text: str, features: dict[str, bool] | None = None, tracking: float = 0.0):
        """Glyph names with pen positions, in font units, tracking in em."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb_font, buf, features or {})
        x = 0.0
        out = []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions, strict=True):
            out.append((self.order[info.codepoint], x + pos.x_offset, pos.y_offset))
            x += pos.x_advance + tracking * self.upem
        return out, x - tracking * self.upem

    def path(self, placed, size: float, ox: float, baseline: float, rotate_about=None) -> str:
        """SVG path data for placed glyphs at `size` px per em; y down, baseline at `baseline`."""
        scale = size / self.upem
        pen = SVGPathPen(self.glyphs)
        for name, gx, gy in placed:
            # font units (y up) -> svg (y down)
            t = (scale, 0, 0, -scale, ox + gx * scale, baseline - gy * scale)
            self.glyphs[name].draw(TransformPen(pen, t))
        return _tidy(pen.getCommands())

    def glyph_path(self, name: str, transform) -> str:
        pen = SVGPathPen(self.glyphs)
        self.glyphs[name].draw(TransformPen(pen, transform))
        return _tidy(pen.getCommands())

    def bounds(self, placed, size: float):
        from fontTools.pens.boundsPen import BoundsPen

        scale = size / self.upem
        xs, ys = [], []
        for name, gx, gy in placed:
            bp = BoundsPen(self.glyphs)
            self.glyphs[name].draw(bp)
            if bp.bounds is None:
                continue
            x0, y0, x1, y1 = bp.bounds
            xs += [(gx + x0) * scale, (gx + x1) * scale]
            ys += [-(gy + y1) * scale, -(gy + y0) * scale]
        return min(xs), min(ys), max(xs), max(ys)


def text_on_circle(
    face: Face,
    text: str,
    size: float,
    cx: float,
    cy: float,
    r: float,
    start_deg: float,
    tracking: float = 0.0,
) -> str:
    """Set text along a circle, clockwise from start_deg (0 = top), baselines toward the centre."""
    placed, _total = face.shape(text, tracking=tracking)
    scale = size / face.upem
    out = []
    for name, gx, _gy in placed:
        adv = face.tt["hmtx"][name][0] * scale
        mid = gx * scale + adv / 2
        ang = math.radians(start_deg) + mid / r
        px, py = cx + r * math.sin(ang), cy - r * math.cos(ang)
        c, s = math.cos(ang), math.sin(ang)
        # glyph local: origin at its baseline centre, y up; rotate by ang
        t = (scale * c, scale * s, scale * s, -scale * c, 0, 0)
        ox = px - (adv / 2) * c
        oy = py - (adv / 2) * s
        t = (scale * c, scale * s, scale * s, -scale * c, ox, oy)
        out.append(face.glyph_path(name, t))
    return "".join(out)


def text_on_circle_bottom(
    face: Face, text: str, size: float, cx: float, cy: float, r: float, tracking: float = 0.0
) -> str:
    """Set text along the bottom of a circle, reading left to right, tops toward the centre."""
    placed, total = face.shape(text, tracking=tracking)
    scale = size / face.upem
    span = total * scale / r
    start = math.pi + span / 2
    out = []
    for name, gx, _gy in placed:
        adv = face.tt["hmtx"][name][0] * scale
        phi = start - (gx * scale + adv / 2) / r
        px, py = cx + r * math.sin(phi), cy - r * math.cos(phi)
        ux, uy = -math.cos(phi), -math.sin(phi)
        vx, vy = -math.sin(phi), math.cos(phi)
        ox, oy = px - ux * adv / 2, py - uy * adv / 2
        t = (scale * ux, scale * uy, scale * vx, scale * vy, ox, oy)
        out.append(face.glyph_path(name, t))
    return "".join(out)
