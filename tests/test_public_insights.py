from __future__ import annotations

from collections.abc import Mapping

import pytest

from lunarbit.public import assert_public_payload
from lunarbit.public_insights import (
    InsightsUnavailable,
    PublicInsights,
    build_public_insights,
    describe_formula,
)
from lunarbit.public_projection import _public_alias


class Reader:
    """Rows shaped like the Neo4j reader's, with private ids the builder must not pass on."""

    def __init__(self, **overrides: object) -> None:
        self.rows: dict[str, object] = {
            "pipeline": {
                "messages": 456,
                "documents": 763,
                "pages": 857,
                "chunks": 24675,
                "money_components": 5199,
                "nodes": 54094,
                "relationships": 86172,
            },
            "orders": (
                {"platform": "zomato", "order_type": "food", "orders": 207},
                {"platform": "swiggy", "order_type": "food", "orders": 215},
                {"platform": "swiggy", "order_type": "instamart", "orders": 32},
            ),
            "merchants": {"restaurants": 108, "outlets": 423, "ranked_orders": 421},
            "reconciliation": (
                {"status": "exact", "runs": 57, "algorithm_version": "financial-truth-v1.0.0"},
                {
                    "status": "conflicting",
                    "runs": 199,
                    "algorithm_version": "financial-truth-v1.0.0",
                },
            ),
            "ranking": (
                {"canonical_id": "identity:c3", "name": "C3 Cafe", "orders": 33, "sources": 61},
                {"canonical_id": "identity:mohal", "name": "Mohal Biriyani", "orders": 27},
            ),
            "bill": {
                "canonical_id": "identity:velan",
                "name": "Velan's Kitchen",
                "platform": "zomato",
                "checks": [
                    {
                        "formula": "ITEM_GROSS + ITEM_GROSS + ITEM_GROSS = INVOICE_TOTAL",
                        "expected_amount": "245",
                        "calculated_amount": "500",
                        "residual": "-255",
                        "status": "conflicting",
                    },
                    {
                        "formula": "PLATFORM_FEE = INVOICE_TOTAL",
                        "expected_amount": "5.00",
                        "calculated_amount": "5.00",
                        "residual": "0.00",
                        "status": "exact",
                    },
                ],
            },
        }
        self.rows.update(overrides)
        self.ranking_limit: int | None = None

    def pipeline_counts(self) -> Mapping[str, object]:
        return self.rows["pipeline"]  # type: ignore[return-value]

    def platform_orders(self) -> tuple[Mapping[str, object], ...]:
        return self.rows["orders"]  # type: ignore[return-value]

    def merchant_resolution(self) -> Mapping[str, object]:
        return self.rows["merchants"]  # type: ignore[return-value]

    def reconciliation_counts(self) -> tuple[Mapping[str, object], ...]:
        return self.rows["reconciliation"]  # type: ignore[return-value]

    def merchant_ranking(self, *, limit: int) -> tuple[Mapping[str, object], ...]:
        self.ranking_limit = limit
        return self.rows["ranking"]  # type: ignore[return-value]

    def example_bill(self) -> Mapping[str, object] | None:
        return self.rows["bill"]  # type: ignore[return-value]


def test_insights_carry_the_graph_figures() -> None:
    insights = build_public_insights(Reader())

    assert [(stage.label, stage.count) for stage in insights.pipeline] == [
        ("emails", 456),
        ("PDF documents", 763),
        ("pages", 857),
        ("evidence chunks", 24675),
        ("money components", 5199),
        ("graph nodes", 54094),
        ("graph relationships", 86172),
    ]
    assert [(row.platform, row.order_type, row.orders) for row in insights.orders] == [
        ("zomato", "food", 207),
        ("swiggy", "food", 215),
        ("swiggy", "instamart", 32),
    ]
    assert insights.total_orders == 454
    assert (insights.restaurants, insights.outlets, insights.ranked_orders) == (108, 423, 421)
    assert (insights.checks, insights.exact_checks, insights.conflicting_checks) == (256, 57, 199)
    assert insights.algorithm_version == "financial-truth-v1.0.0"


def test_the_ranking_uses_public_aliases_and_stops_at_five() -> None:
    reader = Reader()
    insights = build_public_insights(reader)

    assert reader.ranking_limit == 5
    assert [(row.name, row.orders, row.sources) for row in insights.ranking] == [
        ("C3 Cafe", 33, 61),
        ("Mohal Biriyani", 27, 0),
    ]
    assert insights.ranking[0].public_id == _public_alias("identity:c3")


def test_the_example_bill_keeps_its_conflict_and_lists_exact_checks_first() -> None:
    bill = build_public_insights(Reader()).bill

    assert bill is not None
    assert (bill.merchant, bill.platform) == ("Velan's Kitchen", "zomato")
    assert bill.public_id == _public_alias("identity:velan")
    assert [
        (check.formula, check.calculated, check.stated, check.gap, check.status)
        for check in bill.checks
    ] == [
        ("platform fee = invoice total", "5.00", "5.00", "0.00", "exact"),
        ("item line \u00d73 = invoice total", "500.00", "245.00", "-255.00", "conflicting"),
    ]


def test_a_graph_without_a_mixed_bill_publishes_none() -> None:
    assert build_public_insights(Reader(bill=None)).bill is None


def test_the_payload_passes_the_publish_check_and_names_no_private_id() -> None:
    payload = build_public_insights(Reader()).model_dump(mode="json")

    assert_public_payload(payload)
    text = str(payload)
    assert "identity:" not in text
    assert "canonical_id" not in text


def test_counts_that_do_not_add_up_are_refused() -> None:
    reader = Reader(merchants={"restaurants": 108, "outlets": 423, "ranked_orders": 999})

    with pytest.raises(InsightsUnavailable, match="ranked orders"):
        build_public_insights(reader)


def test_an_unknown_amount_is_refused() -> None:
    bill = {
        "canonical_id": "identity:velan",
        "name": "Velan's Kitchen",
        "platform": "zomato",
        "checks": [
            {
                "formula": "PLATFORM_FEE = INVOICE_TOTAL",
                "expected_amount": "5.00",
                "calculated_amount": "five",
                "residual": "0.00",
                "status": "exact",
            }
        ],
    }

    with pytest.raises(InsightsUnavailable, match="amount"):
        build_public_insights(Reader(bill=bill))


@pytest.mark.parametrize(
    ("formula", "described"),
    [
        ("PLATFORM_FEE = INVOICE_TOTAL", "platform fee = invoice total"),
        ("TAX + TAX + TAX + TAX = INVOICE_TOTAL", "tax \u00d74 = invoice total"),
        ("PACKING_CHARGE + TAX = INVOICE_TOTAL", "packing charge + tax = invoice total"),
        (
            "HANDLING_FEE - COUPON_DISCOUNT = CUSTOMER_TOTAL",
            "handling fee \u2212 coupon = amount paid",
        ),
        ("ITEM_NET + PLATFORM_FEE = INVOICE_TOTAL", "item net + platform fee = invoice total"),
        ("MYSTERY_LEVY = INVOICE_TOTAL", "mystery levy = invoice total"),
    ],
)
def test_formulas_read_as_words(formula: str, described: str) -> None:
    assert describe_formula(formula) == described


def test_the_contract_round_trips() -> None:
    insights = build_public_insights(Reader())

    assert PublicInsights.model_validate_json(insights.model_dump_json()) == insights


def test_a_row_the_contract_refuses_is_reported_as_unavailable() -> None:
    reader = Reader(
        ranking=({"canonical_id": "identity:long", "name": "x" * 500, "orders": 3},),
    )

    with pytest.raises(InsightsUnavailable, match="contract"):
        build_public_insights(reader)
