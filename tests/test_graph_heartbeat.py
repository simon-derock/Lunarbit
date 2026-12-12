from __future__ import annotations

from pathlib import Path

from scripts.graph_heartbeat import assess

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/graph-heartbeat.yml"


def test_a_graph_at_its_restored_size_is_healthy() -> None:
    assert assess(54_094, 86_172, min_nodes=54_094, min_relationships=86_172) == []
    assert assess(60_000, 90_000, min_nodes=54_094, min_relationships=86_172) == []


def test_a_shrunken_or_empty_graph_fails_loudly() -> None:
    assert assess(0, 0, min_nodes=54_094, min_relationships=86_172) == [
        "the graph holds 0 nodes, fewer than 54094",
        "the graph holds 0 relationships, fewer than 86172",
    ]
    assert assess(54_094, 1, min_nodes=54_094, min_relationships=86_172) == [
        "the graph holds 1 relationships, fewer than 86172",
    ]


def test_the_heartbeat_runs_daily_against_production_with_scoped_secrets() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    job_header, steps = text.split("    steps:", maxsplit=1)

    assert "schedule:" in text and "cron:" in text and "workflow_dispatch:" in text
    assert "environment: production" in job_header
    assert "secrets." not in job_header
    install = [step for step in steps.split("      - ") if step.startswith("run: uv sync")]
    assert len(install) == 1 and "secrets." not in install[0]
    assert "scripts/graph_heartbeat.py --min-nodes 54094 --min-relationships 86172" in text
