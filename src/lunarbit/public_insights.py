"""Money insights for the public site, computed by code from the canonical graph.

Every figure here is a count or an amount the graph already holds, read with fixed read-only
queries: no model writes or rounds a number. Restaurant names and the amounts on one example bill
are published, as PLAN §20.3 allows after review; order numbers, dates, people, addresses and
graph ids are not. The example bill keeps its conflicting checks, because the reconciliation
records them instead of forcing a balance.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from typing import Literal, Protocol, Self

from neo4j import READ_ACCESS, Driver
from pydantic import Field, ValidationError, model_validator

from lunarbit.models import ContractModel
from lunarbit.public import assert_public_payload
from lunarbit.public_projection import _public_alias

RANKING_LIMIT = 5
_AMOUNT = r"^-?[0-9]+\.[0-9]{2}$"
_PUBLIC_ID = r"^pub:node:[a-j]{12}$"
_CENT = Decimal("0.01")
_STATUS = re.compile(r"^[a-z_]+$")

_TERMS = {
    "COUPON_DISCOUNT": "coupon",
    "CUSTOMER_TOTAL": "amount paid",
    "ITEM_GROSS": "item line",
}


class InsightsUnavailable(RuntimeError):
    """The graph's figures are missing or inconsistent, so nothing is published."""


class PipelineStage(ContractModel):
    label: str = Field(min_length=1, max_length=40)
    count: int = Field(ge=0)


class PlatformOrders(ContractModel):
    platform: str = Field(pattern=r"^[a-z]+$")
    order_type: str = Field(pattern=r"^[a-z]+$")
    orders: int = Field(ge=0)


class RankedMerchant(ContractModel):
    public_id: str = Field(pattern=_PUBLIC_ID)
    name: str = Field(min_length=1, max_length=120)
    orders: int = Field(ge=1)
    sources: int = Field(ge=0)


class BillCheck(ContractModel):
    formula: str = Field(min_length=1, max_length=120)
    calculated: str = Field(pattern=_AMOUNT)
    stated: str = Field(pattern=_AMOUNT)
    gap: str = Field(pattern=_AMOUNT)
    status: str = Field(pattern=_STATUS.pattern)


class ReconciledBill(ContractModel):
    public_id: str = Field(pattern=_PUBLIC_ID)
    merchant: str = Field(min_length=1, max_length=120)
    platform: str = Field(pattern=r"^[a-z]+$")
    currency: Literal["INR"] = "INR"
    checks: tuple[BillCheck, ...] = Field(min_length=1, max_length=8)


class PublicInsights(ContractModel):
    disclosure: str = Field(min_length=1, max_length=400)
    pipeline: tuple[PipelineStage, ...] = Field(min_length=1)
    orders: tuple[PlatformOrders, ...] = Field(min_length=1)
    total_orders: int = Field(ge=0)
    restaurants: int = Field(ge=0)
    outlets: int = Field(ge=0)
    ranked_orders: int = Field(ge=0)
    checks: int = Field(ge=0)
    exact_checks: int = Field(ge=0)
    conflicting_checks: int = Field(ge=0)
    algorithm_version: str = Field(min_length=1, max_length=60)
    ranking: tuple[RankedMerchant, ...] = Field(max_length=RANKING_LIMIT)
    bill: ReconciledBill | None = None

    @model_validator(mode="after")
    def figures_add_up(self) -> Self:
        if self.total_orders != sum(row.orders for row in self.orders):
            raise ValueError("total orders must be the sum of the platform rows")
        if self.ranked_orders > self.total_orders:
            raise ValueError("ranked orders cannot exceed all orders")
        if self.exact_checks + self.conflicting_checks > self.checks:
            raise ValueError("exact and conflicting checks cannot exceed all checks")
        return self


class InsightReader(Protocol):
    def pipeline_counts(self) -> Mapping[str, object]: ...

    def platform_orders(self) -> tuple[Mapping[str, object], ...]: ...

    def merchant_resolution(self) -> Mapping[str, object]: ...

    def reconciliation_counts(self) -> tuple[Mapping[str, object], ...]: ...

    def merchant_ranking(self, *, limit: int) -> tuple[Mapping[str, object], ...]: ...

    def example_bill(self) -> Mapping[str, object] | None: ...


def describe_formula(formula: str) -> str:
    """Read a reconciliation formula such as ``TAX + TAX = INVOICE_TOTAL`` as words."""
    left, _, right = formula.partition("=")
    words: list[str] = []
    previous: tuple[str, str] | None = None
    repeat = 0
    for operator, token in re.findall(r"([+-]?)\s*([A-Z_]+)", left):
        term = (operator or "+", token)
        if term == previous:
            repeat += 1
            continue
        if previous is not None:
            words.append(_word(previous, repeat, first=not words))
        previous, repeat = term, 1
    if previous is not None:
        words.append(_word(previous, repeat, first=not words))
    return f"{' '.join(words)} = {_term(right.strip())}"


def _word(term: tuple[str, str], repeat: int, *, first: bool) -> str:
    operator, token = term
    text = _term(token) + (f" \u00d7{repeat}" if repeat > 1 else "")
    if first:
        return text
    return f"{'\u2212' if operator == '-' else '+'} {text}"


def _term(token: str) -> str:
    return _TERMS.get(token, token.lower().replace("_", " "))


def _count(row: Mapping[str, object], key: str) -> int:
    value = row.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise InsightsUnavailable(f"the graph returned no count for {key}")
    return value


def _amount(value: object) -> str:
    try:
        amount = Decimal(str(value))
    except InvalidOperation as error:
        raise InsightsUnavailable(f"the graph returned an unreadable amount: {value!r}") from error
    if not amount.is_finite():
        raise InsightsUnavailable(f"the graph returned an unreadable amount: {value!r}")
    return str(amount.quantize(_CENT))


def _text(row: Mapping[str, object], key: str) -> str:
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise InsightsUnavailable(f"the graph returned no {key}")
    return value.strip()


def _bill(row: Mapping[str, object] | None) -> ReconciledBill | None:
    if row is None:
        return None
    raw_checks = row.get("checks")
    if not isinstance(raw_checks, (list, tuple)) or not raw_checks:
        raise InsightsUnavailable("the example bill has no checks")
    checks = [
        BillCheck(
            formula=describe_formula(_text(check, "formula")),
            calculated=_amount(check.get("calculated_amount")),
            stated=_amount(check.get("expected_amount")),
            gap=_amount(check.get("residual")),
            status=_text(check, "status"),
        )
        for check in raw_checks
        if isinstance(check, Mapping)
    ]
    # the balanced check first, then the ones that do not balance
    checks.sort(key=lambda check: (check.status != "exact", check.formula))
    return ReconciledBill(
        public_id=_public_alias(_text(row, "canonical_id")),
        merchant=_text(row, "name"),
        platform=_text(row, "platform"),
        checks=tuple(checks),
    )


def build_public_insights(reader: InsightReader) -> PublicInsights:
    """Read the graph's figures and refuse to publish ones that do not add up."""
    try:
        return _build(reader)
    except ValidationError as error:
        raise InsightsUnavailable("a graph row does not meet the insights contract") from error


def _build(reader: InsightReader) -> PublicInsights:
    pipeline = reader.pipeline_counts()
    stages = (
        ("emails", "messages"),
        ("PDF documents", "documents"),
        ("pages", "pages"),
        ("evidence chunks", "chunks"),
        ("money components", "money_components"),
        ("graph nodes", "nodes"),
        ("graph relationships", "relationships"),
    )
    orders = tuple(
        PlatformOrders(
            platform=_text(row, "platform"),
            order_type=_text(row, "order_type"),
            orders=_count(row, "orders"),
        )
        for row in reader.platform_orders()
    )
    merchants = reader.merchant_resolution()
    runs: dict[str, int] = {}
    versions: set[str] = set()
    for row in reader.reconciliation_counts():
        runs[_text(row, "status")] = runs.get(_text(row, "status"), 0) + _count(row, "runs")
        versions.add(_text(row, "algorithm_version"))
    if len(versions) != 1:
        raise InsightsUnavailable("reconciliation runs must share one algorithm version")
    ranking = tuple(
        RankedMerchant(
            public_id=_public_alias(_text(row, "canonical_id")),
            name=_text(row, "name"),
            orders=_count(row, "orders"),
            sources=_count(row, "sources") if "sources" in row else 0,
        )
        for row in reader.merchant_ranking(limit=RANKING_LIMIT)
    )
    total_orders = sum(row.orders for row in orders)
    ranked_orders = _count(merchants, "ranked_orders")
    if ranked_orders > total_orders:
        raise InsightsUnavailable("ranked orders exceed all orders")
    insights = PublicInsights(
        disclosure=(
            "Computed by code from the graph, with exact decimals and no model arithmetic. "
            "Restaurant names and one bill's amounts are shown; order numbers, dates, people "
            "and addresses are not."
        ),
        pipeline=tuple(
            PipelineStage(label=label, count=_count(pipeline, key)) for label, key in stages
        ),
        orders=orders,
        total_orders=total_orders,
        restaurants=_count(merchants, "restaurants"),
        outlets=_count(merchants, "outlets"),
        ranked_orders=ranked_orders,
        checks=sum(runs.values()),
        exact_checks=runs.get("exact", 0),
        conflicting_checks=runs.get("conflicting", 0),
        algorithm_version=versions.pop(),
        ranking=ranking,
        bill=_bill(reader.example_bill()),
    )
    assert_public_payload(insights.model_dump(mode="json"))
    return insights


class GraphInsightsSource:
    """The insights a reader's graph holds, built afresh on each call."""

    def __init__(self, reader: InsightReader) -> None:
        self._reader = reader

    def insights(self) -> PublicInsights:
        return build_public_insights(self._reader)


# An order reaches its restaurant directly or through its resolved platform outlet; the same rule
# as the governed merchant ranking in lunarbit.retrieval.
_CANONICAL_ORDERS = (
    "CALL (identity) { "
    "MATCH (identity)<-[:ORDERED_FROM]-(order:Order) RETURN order UNION "
    "MATCH (identity)<-[:CANONICAL_OF]-(:Merchant)<-[:OUTLET_OF]-(:Outlet)"
    "<-[:ORDERED_FROM]-(order:Order) RETURN order } "
)

_PIPELINE_CYPHER = (
    "CALL () { MATCH (n:SourceMessage) RETURN count(n) AS messages } "
    "CALL () { MATCH (n:Document) RETURN count(n) AS documents, "
    "sum(coalesce(n.page_count, 0)) AS pages } "
    "CALL () { MATCH (n:EvidenceChunk) RETURN count(n) AS chunks } "
    "CALL () { MATCH (n:MoneyComponent) RETURN count(n) AS money_components } "
    "CALL () { MATCH (n:LunarbitNode) RETURN count(n) AS nodes } "
    "CALL () { MATCH (:LunarbitNode)-[r]->(:LunarbitNode) RETURN count(r) AS relationships } "
    "RETURN messages, documents, pages, chunks, money_components, nodes, relationships"
)

_PLATFORM_ORDERS_CYPHER = (
    "MATCH (order:Order) "
    "RETURN order.platform AS platform, coalesce(order.order_type, 'food') AS order_type, "
    "count(*) AS orders ORDER BY platform DESC, order_type"
)

_MERCHANT_RESOLUTION_CYPHER = (
    "CALL () { MATCH (outlet:Outlet)-[:OUTLET_OF]->(:Merchant)-[:CANONICAL_OF]->"
    "(:MerchantIdentity) RETURN count(DISTINCT outlet) AS outlets } "
    "CALL () { MATCH (identity:MerchantIdentity) "
    + _CANONICAL_ORDERS
    + "RETURN count(DISTINCT identity) AS restaurants, count(DISTINCT order) AS ranked_orders } "
    "RETURN outlets, restaurants, ranked_orders"
)

_RECONCILIATION_CYPHER = (
    "MATCH (run:ReconciliationRun) "
    "RETURN run.status AS status, run.algorithm_version AS algorithm_version, count(*) AS runs "
    "ORDER BY status"
)

_RANKING_CYPHER = (
    "MATCH (identity:MerchantIdentity) "
    + _CANONICAL_ORDERS
    + "WITH identity, collect(DISTINCT order) AS orders "
    "WITH identity, orders, size(orders) AS order_count "
    "ORDER BY order_count DESC, identity.canonical_name_private LIMIT $limit "
    "CALL (orders) { UNWIND orders AS order "
    "MATCH (order)-[:DOCUMENTED_BY]->(source:LunarbitNode) "
    "RETURN count(DISTINCT source) AS sources } "
    "RETURN identity.node_id AS canonical_id, identity.canonical_name_private AS name, "
    "order_count AS orders, sources ORDER BY orders DESC, name"
)

# The bill with the most checks among those holding both a balanced and a conflicting check,
# then the busiest restaurant: a fixed rule, so each export shows the same bill.
_EXAMPLE_BILL_CYPHER = (
    "MATCH (order:Order)-[:RECONCILED_BY]->(run:ReconciliationRun) "
    "WITH order, collect(run) AS runs "
    "WHERE any(run IN runs WHERE run.status = 'exact') "
    "AND any(run IN runs WHERE run.status = 'conflicting') "
    "MATCH (identity:MerchantIdentity) "
    "WHERE EXISTS { (identity)<-[:ORDERED_FROM]-(order) } "
    "OR EXISTS { (identity)<-[:CANONICAL_OF]-(:Merchant)<-[:OUTLET_OF]-(:Outlet)"
    "<-[:ORDERED_FROM]-(order) } "
    "CALL (identity) { "
    "MATCH (identity)<-[:ORDERED_FROM]-(listed:Order) RETURN listed UNION "
    "MATCH (identity)<-[:CANONICAL_OF]-(:Merchant)<-[:OUTLET_OF]-(:Outlet)"
    "<-[:ORDERED_FROM]-(listed:Order) RETURN listed } "
    "WITH order, runs, identity, count(DISTINCT listed) AS busy "
    "ORDER BY size(runs) DESC, busy DESC, identity.canonical_name_private, order.node_id "
    "LIMIT 1 "
    "RETURN identity.node_id AS canonical_id, identity.canonical_name_private AS name, "
    "order.platform AS platform, "
    "[run IN runs | {formula: run.formula, expected_amount: run.expected_amount, "
    "calculated_amount: run.calculated_amount, residual: run.residual, "
    "status: run.status}] AS checks"
)


class Neo4jInsightReader:
    """Fixed read-only queries for the figures; it returns graph ids only for aliasing.

    It borrows a driver (``Neo4jAggregateReader.driver``) and leaves closing it to the owner.
    """

    def __init__(self, driver: Driver, *, database: str = "neo4j") -> None:
        self._driver = driver
        self._database = database

    def _rows(self, cypher: str, **parameters: object) -> tuple[Mapping[str, object], ...]:
        with self._driver.session(
            database=self._database, default_access_mode=READ_ACCESS
        ) as session:
            return tuple(dict(record) for record in session.run(cypher, parameters))

    def _one(self, cypher: str) -> Mapping[str, object]:
        rows = self._rows(cypher)
        if len(rows) != 1:
            raise InsightsUnavailable("the graph returned no figures")
        return rows[0]

    def pipeline_counts(self) -> Mapping[str, object]:
        return self._one(_PIPELINE_CYPHER)

    def platform_orders(self) -> tuple[Mapping[str, object], ...]:
        return self._rows(_PLATFORM_ORDERS_CYPHER)

    def merchant_resolution(self) -> Mapping[str, object]:
        return self._one(_MERCHANT_RESOLUTION_CYPHER)

    def reconciliation_counts(self) -> tuple[Mapping[str, object], ...]:
        return self._rows(_RECONCILIATION_CYPHER)

    def merchant_ranking(self, *, limit: int) -> tuple[Mapping[str, object], ...]:
        return self._rows(_RANKING_CYPHER, limit=limit)

    def example_bill(self) -> Mapping[str, object] | None:
        rows = self._rows(_EXAMPLE_BILL_CYPHER)
        return rows[0] if rows else None
