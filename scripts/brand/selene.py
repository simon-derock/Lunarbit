"""Selene Chancery: "Lunarbit" written with a broad-nib pen in a chancery italic.

A swash L whose foot sweeps under the word like the lower limb of a crescent, branching arches,
hairline entries and exits, and a crescent moon in place of the i's dot.
Built by build_marks.py.
"""

from __future__ import annotations

from pen import Pen, to_svg_path

H = 0.32  # hairline, as a share of the pen
E = 0.55  # entry and exit strokes


def entry_stem(p: Pen, x: float, top: float = 100, foot: float = 8, flick: float = 13) -> None:
    """A minim: a hairline lead-in, the stem, and an exit flick."""
    p.stroke(
        [
            (x - 15, top - 15),
            (x - 10, top - 8),
            (x - 4, top),
            (x, top),
            (x, top - 30),
            (x, foot + 30),
            (x, foot),
            (x, foot - 7),
            (x + flick * 0.5, foot - 9),
            (x + flick, foot),
        ],
        [H, 1.0, 1.0, E],
    )


def arch(
    p: Pen, x: float, to: float, branch: float = 64, foot: float = 8, flick: float = 13
) -> None:
    """The italic arch: it springs from the stem high and steep, then falls to the next stem."""
    p.stroke(
        [
            (x, branch),
            (x + 3, branch + 22),
            (x + 18, 103),
            (x + (to - x) * 0.62, 101),
            (to - 4, 99),
            (to, 88),
            (to, 64),
            (to, 40),
            (to, foot + 18),
            (to, foot),
            (to, foot - 7),
            (to + flick * 0.5, foot - 9),
            (to + flick, foot),
        ],
        [0.45, 1.0, 1.0, 1.0, E],
    )


def write():
    p = Pen(width=22, angle=36, slant=9, seed=11, wobble=0.08)
    x = 0.0

    swash_L(p, x)
    x += 70
    return finish(p, x)


def swash_L(p: Pen, x: float, sweep: float = 432) -> None:
    """The swash capital: a looped head, a tall stem, a looped foot and a long under-sweep."""
    p.stroke(
        [
            (x + 2, 160),
            (x - 2, 180),
            (x + 12, 196),
            (x + 30, 194),
            (x + 40, 192),
            (x + 41, 182),
            (x + 33, 177),
            (x + 28, 172),
            (x + 26, 156),
            (x + 26, 130),
            (x + 26, 80),
            (x + 24, 36),
            (x + 20, 12),
            (x + 16, -8),
            (x - 8, -22),
            (x - 16, -8),
            (x - 20, 2),
            (x - 4, 9),
            (x + 18, 2),
        ],
        [H, 0.5, 1.0, 1.0, 0.9, 0.7, 0.6],
    )
    # the sweep: from the foot, under the word, rising at its end like a crescent's lower limb
    p.stroke(
        [
            (x + 18, 2),
            (x + sweep * 0.185, -22),
            (x + sweep * 0.39, -40),
            (x + sweep * 0.606, -38),
            (x + sweep * 0.764, -36),
            (x + sweep * 0.907, -22),
            (x + sweep, -4),
        ],
        [0.62, 0.5, 0.1],
    )


def finish(p: Pen, x: float):
    # u
    entry_stem(p, x, foot=26, flick=0)
    p.stroke(
        [(x, 30), (x + 2, 4), (x + 22, -3), (x + 38, 6), (x + 52, 14), (x + 56, 40), (x + 57, 66)],
        [1.0, 0.6, 0.45],
    )
    entry_stem(p, x + 57)
    x += 86

    # n
    entry_stem(p, x, flick=0)
    arch(p, x, x + 56)
    x += 84

    # a: a slanted bowl that closes on its stem
    p.stroke(
        [
            (x + 55, 92),
            (x + 44, 105),
            (x + 14, 103),
            (x + 5, 74),
            (x - 3, 50),
            (x + 1, 12),
            (x + 20, 2),
            (x + 36, -5),
            (x + 50, 16),
            (x + 55, 44),
        ],
        [0.5, 1.0, 1.0, 0.55],
    )
    entry_stem(p, x + 55)
    x += 84

    # r
    entry_stem(p, x, flick=6)
    p.stroke(
        [
            (x, 62),
            (x + 3, 85),
            (x + 18, 104),
            (x + 36, 101),
            (x + 46, 99),
            (x + 50, 92),
            (x + 50, 83),
        ],
        [0.45, 1.0, 0.7],
    )
    x += 64

    # b: a clubbed ascender, the stem, and a bowl that returns to the stem
    p.stroke(
        [
            (x - 11, 186),
            (x - 4, 197),
            (x + 5, 201),
            (x + 9, 198),
            (x + 9, 160),
            (x + 9, 60),
            (x + 9, 20),
            (x + 9, 1),
            (x + 30, -7),
            (x + 48, 8),
            (x + 66, 26),
            (x + 66, 80),
            (x + 43, 98),
            (x + 28, 108),
            (x + 12, 88),
            (x + 9, 70),
        ],
        [H, 1.0, 1.0, 1.0, 1.0, 0.45],
    )
    x += 92

    # i, with a crescent moon for its dot
    entry_stem(p, x)
    p.crescent(x + 7, 146, 16, phase=0.5, tilt=-26)
    x += 44

    # t: a short ascender, the stem, and a cross-stroke that runs out as an orbit
    p.stroke(
        [
            (x + 2, 150),
            (x + 2, 110),
            (x + 2, 60),
            (x + 2, 16),
            (x + 2, 1),
            (x + 13, -5),
            (x + 26, 6),
        ],
        [0.55, 1.0, E],
    )
    p.stroke(
        [
            (x - 22, 96),
            (x + 10, 101),
            (x + 44, 104),
            (x + 78, 101),
            (x + 104, 98),
            (x + 122, 92),
            (x + 131, 83),
        ],
        [0.5, 0.72, 0.12],
    )
    return p.drawing(soften=1.1)


def mark() -> tuple[str, str]:
    """The finished mark as (viewBox, path data)."""
    from shapely import affinity

    shape = write()
    minx, miny, maxx, maxy = shape.bounds
    pad = 6
    width, height = maxx - minx + 2 * pad, maxy - miny + 2 * pad
    shifted = affinity.translate(shape, xoff=-minx + pad).simplify(0.32, preserve_topology=True)
    return f"0 0 {width:.0f} {height:.0f}", to_svg_path(shifted, flip_y=maxy + pad)
