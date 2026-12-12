"""Build the Lunarbit wordmarks: the header mark and the reserve set in frontend/brand/.

    uv run --with shapely --with uharfbuzz --with fonttools \\
        python scripts/brand/build_marks.py --fonts <folder with the OFL fonts>

The header mark (Selene Chancery) is drawn by a simulated broad-nib pen and needs no font; the
reserve marks outline open-licence faces listed in frontend/brand/README.md. Every mark is written
as paths in currentColor, and Wordmark.tsx is regenerated from Selene Chancery.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import compose
import fontmark
import selene

ROOT = Path(__file__).resolve().parents[2]
BRAND = ROOT / "frontend" / "brand"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fonts", type=Path, default=Path(__file__).resolve().parent / "fonts")
    args = parser.parse_args()
    fontmark.FONTS = args.fonts.resolve()
    BRAND.mkdir(parents=True, exist_ok=True)

    view_box, d = selene.mark()
    (BRAND / "selene-chancery.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view_box}" role="img" '
        f'aria-label="Lunarbit"><path fill="currentColor" d="{d}"/></svg>\n'
    )
    component = (ROOT / "frontend" / "Wordmark.tsx").read_text()
    head, _, rest = component.partition('const PEN = "')
    _, _, tail = rest.partition('";')
    tail = tail.replace(
        tail[tail.index('viewBox="') : tail.index('" role')], f'viewBox="{view_box}'
    )
    (ROOT / "frontend" / "Wordmark.tsx").write_text(f'{head}const PEN = "{d}";{tail}')

    for name, build in (
        ("fell-royal", compose.fell_royal),
        ("royal-warrant", compose.royal_warrant),
        ("seal", compose.seal),
        ("fraktur", compose.fraktur),
        ("fell-italic", compose.fell_italic),
    ):
        (BRAND / f"{name}.svg").write_text(build() + "\n")
    (ROOT / "frontend" / "public" / "favicon.svg").write_text(compose.favicon() + "\n")
    for path in sorted(BRAND.glob("*.svg")):
        print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
