from __future__ import annotations

import json
from pathlib import Path

import pytest

from lunarbit.api import public_showcase_file
from lunarbit.public import (
    PublicEdge,
    PublicNode,
    PublicNodeLabel,
    PublicSnapshot,
    build_demo_snapshot,
)
from lunarbit.public_insights import PipelineStage, PlatformOrders, PublicInsights
from scripts.export_public_site import PublicSiteExportError, export_public_site

SAMPLE_QUESTIONS = build_demo_snapshot(metrics=()).sample_questions


def _snapshot(
    *merchants: tuple[str, str], mode: str = "neo4j_navigation_projection"
) -> PublicSnapshot:
    order = PublicNode(
        id="pub:node:aaaaaaaaaaaa",
        label=PublicNodeLabel.ORDER,
        title="Order AAAAAA",
        subtitle="Swiggy",
        properties={},
    )
    nodes = [order] + [
        PublicNode(
            id=node_id,
            label=PublicNodeLabel.MERCHANT,
            title=title,
            subtitle="Restaurant",
            properties={},
        )
        for node_id, title in merchants
    ]
    edges = [
        PublicEdge(
            id=f"pub:edge:{index}", source=order.id, target=node.id, relationship="ORDERED_FROM"
        )
        for index, node in enumerate(nodes[1:])
    ] or [PublicEdge(id="pub:edge:self", source=order.id, target=order.id, relationship="SELF")]
    return PublicSnapshot(
        mode=mode,
        disclosure="Test projection.",
        metrics=(),
        sample_questions=SAMPLE_QUESTIONS,
        nodes=tuple(nodes),
        edges=tuple(edges),
    )


class Overview:
    def __init__(self, snapshot: PublicSnapshot) -> None:
        self._snapshot = snapshot

    def snapshot(self) -> PublicSnapshot:
        return self._snapshot


class Neighborhoods:
    def __init__(self, titles: dict[str, str] | None = None) -> None:
        self.titles = titles or {}

    def snapshot(self, public_id: str) -> PublicSnapshot:
        title = self.titles.get(public_id, "Ember Kitchen")
        return _snapshot((public_id, title), mode="neo4j_merchant_neighborhood")


OVERVIEW = _snapshot(
    ("pub:node:bbbbbbbbbbbb", "Ember Kitchen"), ("pub:node:cccccccccccc", "C3 Cafe")
)


INSIGHTS = PublicInsights(
    disclosure="Test insights.",
    pipeline=(PipelineStage(label="emails", count=3),),
    orders=(PlatformOrders(platform="swiggy", order_type="food", orders=2),),
    total_orders=2,
    restaurants=1,
    outlets=2,
    ranked_orders=2,
    checks=1,
    exact_checks=1,
    conflicting_checks=0,
    algorithm_version="financial-truth-v1.0.0",
    ranking=(),
)


class Insights:
    def __init__(self, insights: PublicInsights = INSIGHTS) -> None:
        self._insights = insights

    def insights(self) -> PublicInsights:
        return self._insights


def _files(root: Path) -> list[str]:
    return sorted(str(path.relative_to(root)) for path in root.rglob("*") if path.is_file())


def test_it_writes_the_overview_every_merchant_and_the_reviewed_answers(tmp_path: Path) -> None:
    out = tmp_path / "data"
    export_public_site(out, Overview(OVERVIEW), Neighborhoods(), Insights())

    assert _files(out) == [
        "insights.json",
        "merchant/bbbbbbbbbbbb.json",
        "merchant/cccccccccccc.json",
        "showcase/abstained.json",
        "showcase/fee-offset.json",
        "showcase/price-history.json",
        "snapshot.json",
    ]
    assert json.loads((out / "snapshot.json").read_text()) == OVERVIEW.model_dump(mode="json")
    assert json.loads((out / "insights.json").read_text()) == INSIGHTS.model_dump(mode="json")
    merchant = json.loads((out / "merchant/cccccccccccc.json").read_text())
    assert merchant["mode"] == "neo4j_merchant_neighborhood"
    for key in ("fee-offset", "price-history"):
        served = json.loads((out / f"showcase/{key}.json").read_text())
        assert served == public_showcase_file(key).model_dump(mode="json")
        assert served["status"] == "verified" and "plan" not in served
    abstained = json.loads((out / "showcase/abstained.json").read_text())
    assert abstained == public_showcase_file(None).model_dump(mode="json")
    assert abstained["status"] == "abstained" and abstained["answer"] is None


def test_it_replaces_a_previous_export_without_leaving_stale_merchants(tmp_path: Path) -> None:
    out = tmp_path / "data"
    export_public_site(out, Overview(OVERVIEW), Neighborhoods(), Insights())
    export_public_site(
        out,
        Overview(_snapshot(("pub:node:dddddddddddd", "Hotel New Thevar"))),
        Neighborhoods(),
        Insights(),
    )

    assert [name for name in _files(out) if name.startswith("merchant/")] == [
        "merchant/dddddddddddd.json"
    ]
    assert [path.name for path in tmp_path.iterdir()] == ["data"]


def test_it_refuses_to_replace_a_folder_it_did_not_write(tmp_path: Path) -> None:
    out = tmp_path / "data"
    out.mkdir()
    (out / "notes.txt").write_text("mine")

    with pytest.raises(PublicSiteExportError, match="not a previous export"):
        export_public_site(out, Overview(OVERVIEW), Neighborhoods(), Insights())
    assert (out / "notes.txt").read_text() == "mine"


def test_a_payload_that_fails_the_publish_check_keeps_the_previous_export(tmp_path: Path) -> None:
    out = tmp_path / "data"
    export_public_site(out, Overview(OVERVIEW), Neighborhoods(), Insights())
    before = {name: (out / name).read_bytes() for name in _files(out)}
    leaky = Neighborhoods({"pub:node:cccccccccccc": "owner@example.com"})

    with pytest.raises(ValueError):
        export_public_site(out, Overview(OVERVIEW), leaky, Insights())
    assert {name: (out / name).read_bytes() for name in _files(out)} == before
    assert [path.name for path in tmp_path.iterdir()] == ["data"]


def test_it_refuses_a_merchant_alias_that_is_not_a_public_node_id(tmp_path: Path) -> None:
    out = tmp_path / "data"
    overview = _snapshot(("pub:node:bbbbbbbbbbbb", "Ember Kitchen"), ("pub:merchant-x", "Other"))

    with pytest.raises(PublicSiteExportError, match="alias"):
        export_public_site(out, Overview(overview), Neighborhoods(), Insights())
    assert not out.exists()
