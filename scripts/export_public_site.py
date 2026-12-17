"""Export the public site's graph data as static files, for a host that runs no API.

Reads the graph once, through the same read-only projection the public API serves, and writes:

    snapshot.json              the overview
    insights.json              the money insights computed from the graph
    merchant/<alias>.json      each overview merchant's neighbourhood
    showcase/<key>.json        each reviewed Ask answer, and showcase/abstained.json

Every payload passes the API's publish-boundary check before anything is written. The export is
built beside the target and swapped in at the end, so a failure leaves the previous export as it
was; a folder that does not look like a previous export is never replaced.

    uv run --env-file .env python scripts/export_public_site.py --out frontend/public/data
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from pydantic import BaseModel

from lunarbit.api import _DEMO_ANSWERS, public_showcase_file
from lunarbit.public import PublicNodeLabel, PublicSnapshot, assert_public_payload
from lunarbit.public_insights import Neo4jInsightReader, PublicInsights, build_public_insights
from lunarbit.public_projection import (
    MerchantNeighborhoodSource,
    NavigationSnapshotSource,
    Neo4jAggregateReader,
)

_ALIAS = re.compile(r"^pub:node:(?P<suffix>[a-j]{12})$")
# everything a previous export may hold at its top level
_EXPORT_ENTRIES = frozenset({"snapshot.json", "insights.json", "merchant", "showcase"})


class PublicSiteExportError(RuntimeError):
    """The export would be incomplete, or would overwrite something it did not write."""


class OverviewSource(Protocol):
    def snapshot(self) -> PublicSnapshot: ...


class NeighborhoodSource(Protocol):
    def snapshot(self, public_id: str) -> PublicSnapshot: ...


class InsightsSource(Protocol):
    def insights(self) -> PublicInsights: ...


@dataclass(frozen=True)
class GraphInsights:
    reader: Neo4jInsightReader

    def insights(self) -> PublicInsights:
        return build_public_insights(self.reader)


@dataclass(frozen=True)
class ExportSummary:
    nodes: int
    edges: int
    merchants: int
    showcase_files: int


def _write(path: Path, payload: BaseModel) -> None:
    value = payload.model_dump(mode="json")
    assert_public_payload(value)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def _check_replaceable(out: Path) -> None:
    if not out.exists():
        return
    if not out.is_dir():
        raise PublicSiteExportError(f"{out} is not a previous export: it is a file")
    foreign = sorted(entry.name for entry in out.iterdir() if entry.name not in _EXPORT_ENTRIES)
    if foreign:
        raise PublicSiteExportError(f"{out} is not a previous export: it holds {foreign}")


def export_public_site(
    out: Path,
    overview: OverviewSource,
    neighborhoods: NeighborhoodSource,
    insights: InsightsSource,
) -> ExportSummary:
    """Write the public site's data under ``out``, replacing only a previous export."""
    _check_replaceable(out)
    snapshot = overview.snapshot()
    figures = insights.insights()
    merchants: list[tuple[str, str]] = []
    for node in snapshot.nodes:
        if node.label is not PublicNodeLabel.MERCHANT:
            continue
        alias = _ALIAS.fullmatch(node.id)
        if alias is None:
            raise PublicSiteExportError(f"merchant alias {node.id!r} is not a public node ID")
        merchants.append((node.id, alias["suffix"]))

    out.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{out.name}-", dir=out.parent))
    try:
        _write(staging / "snapshot.json", snapshot)
        _write(staging / "insights.json", figures)
        for public_id, suffix in merchants:
            _write(staging / "merchant" / f"{suffix}.json", neighborhoods.snapshot(public_id))
        keys: list[str | None] = [*sorted(_DEMO_ANSWERS), None]
        for key in keys:
            _write(staging / "showcase" / f"{key or 'abstained'}.json", public_showcase_file(key))
        os.chmod(staging, 0o755)
        if out.exists():
            shutil.rmtree(out)
        staging.rename(out)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return ExportSummary(
        nodes=len(snapshot.nodes),
        edges=len(snapshot.edges),
        merchants=len(merchants),
        showcase_files=len(keys),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--out", type=Path, required=True, help="folder to write, e.g. frontend/public/data"
    )
    args = parser.parse_args()
    database = os.environ.get("NEO4J_DATABASE", "neo4j")
    reader = Neo4jAggregateReader.connect(
        os.environ["NEO4J_URI"],
        database=database,
        username=os.environ.get("NEO4J_USERNAME") or None,
        password=os.environ.get("NEO4J_PASSWORD") or None,
    )
    try:
        summary = export_public_site(
            args.out,
            NavigationSnapshotSource(reader),
            MerchantNeighborhoodSource(reader),
            # the same driver, through the insights' own fixed queries
            GraphInsights(Neo4jInsightReader(reader.driver, database=database)),
        )
    finally:
        reader.close()
    print(
        f"exported {summary.nodes} nodes, {summary.edges} edges, the insights, "
        f"{summary.merchants} merchant neighbourhoods and {summary.showcase_files} showcase files"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
