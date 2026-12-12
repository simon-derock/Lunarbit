from __future__ import annotations

from typing import Any

import lunarbit.neo4j_driver as neo4j_driver
import pytest

from lunarbit.hybrid import Neo4jHybridGraph
from lunarbit.public_projection import Neo4jAggregateReader
from lunarbit.runtime import Neo4jGraphReader


class _Driver:
    def __init__(self) -> None:
        self.verified = False

    def verify_connectivity(self) -> None:
        self.verified = True


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []

    def driver(uri: str, **options: Any) -> _Driver:
        calls.append({"uri": uri, **options})
        return _Driver()

    monkeypatch.setattr(neo4j_driver.GraphDatabase, "driver", driver)
    return calls


def test_service_drivers_recycle_connections_and_test_idle_ones(
    opened: list[dict[str, Any]],
) -> None:
    """Aura and the network drop idle connections; the first query after a quiet spell failed."""
    driver = neo4j_driver.open_service_driver("neo4j+s://graph.test", ("reader", "secret"))

    assert driver.verified
    (call,) = opened
    assert call["auth"] == ("reader", "secret")
    assert call["liveness_check_timeout"] <= 60
    assert call["max_connection_lifetime"] <= 600


@pytest.mark.parametrize("reader", [Neo4jAggregateReader, Neo4jHybridGraph, Neo4jGraphReader])
def test_every_long_lived_reader_opens_a_service_driver(
    opened: list[dict[str, Any]], reader: Any
) -> None:
    reader.connect("neo4j+s://graph.test", database="db", username="reader", password="secret")

    (call,) = opened
    assert call["auth"] == ("reader", "secret")
    assert "liveness_check_timeout" in call
