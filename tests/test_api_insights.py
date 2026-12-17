from __future__ import annotations

from fastapi.testclient import TestClient
from neo4j.exceptions import ServiceUnavailable

from lunarbit.api import create_app
from lunarbit.public import assert_public_payload
from lunarbit.public_insights import (
    InsightsUnavailable,
    PipelineStage,
    PlatformOrders,
    PublicInsights,
)

INSIGHTS = PublicInsights(
    disclosure="Test insights.",
    pipeline=(PipelineStage(label="emails", count=456),),
    orders=(PlatformOrders(platform="zomato", order_type="food", orders=207),),
    total_orders=207,
    restaurants=108,
    outlets=423,
    ranked_orders=200,
    checks=256,
    exact_checks=57,
    conflicting_checks=199,
    algorithm_version="financial-truth-v1.0.0",
    ranking=(),
)


class Source:
    def __init__(self, error: Exception | None = None) -> None:
        self.calls = 0
        self.error = error

    def insights(self) -> PublicInsights:
        self.calls += 1
        if self.error is not None:
            raise self.error
        return INSIGHTS


def test_the_public_api_serves_the_graph_insights_and_reuses_them() -> None:
    source = Source()
    client = TestClient(create_app(public_insights_source=source))

    first = client.get("/v1/public/insights")
    second = client.get("/v1/public/insights")

    assert first.status_code == 200
    assert first.json() == INSIGHTS.model_dump(mode="json")
    assert_public_payload(first.json())
    assert second.json() == first.json()
    assert source.calls == 1


def test_insights_answer_503_when_not_configured() -> None:
    response = TestClient(create_app()).get("/v1/public/insights")

    assert response.status_code == 503
    assert response.json() == {"detail": "insights are not configured"}


def test_insights_answer_503_when_the_figures_do_not_add_up() -> None:
    source = Source(InsightsUnavailable("ranked orders exceed all orders"))
    response = TestClient(create_app(public_insights_source=source)).get("/v1/public/insights")

    assert response.status_code == 503
    assert response.json() == {"detail": "insights are unavailable"}


def test_insights_answer_503_when_the_graph_is_down_and_try_again_later() -> None:
    source = Source(ServiceUnavailable("down"))
    client = TestClient(create_app(public_insights_source=source))

    assert client.get("/v1/public/insights").status_code == 503
    source.error = None
    assert client.get("/v1/public/insights").status_code == 200


def test_the_insights_route_is_in_the_public_only_app() -> None:
    app = create_app(include_private_routes=False, public_insights_source=Source())

    assert "/v1/public/insights" in app.openapi()["paths"]
