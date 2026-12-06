from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from lunarbit.agent import build_query_plan
from lunarbit.api import (
    DEFAULT_PUBLIC_ORIGINS,
    PrivateGroundedAnswer,
    PrivateRetrievalTrace,
    create_app,
    parse_public_origins,
)
from lunarbit.conversation import ConversationStore
from lunarbit.langgraph_workflow import LangGraphExecutionError
from lunarbit.observability import InMemoryTraceSink
from lunarbit.public import PublicMetric, PublicSnapshot, assert_public_payload, build_demo_snapshot
from lunarbit.retrieval import EvidenceVerification, VerificationStatus
from lunarbit.runtime import GroundedContext, QuerySlots, RuntimeRequest, RuntimeStatus


def _client() -> TestClient:
    snapshot = build_demo_snapshot(
        metrics=(
            PublicMetric(label="Orders reconstructed", value="454"),
            PublicMetric(label="Graph relationships", value="70,010"),
        )
    )
    return TestClient(create_app(snapshot=snapshot))


def test_health_and_snapshot_endpoints_publish_only_reviewed_state() -> None:
    client = _client()

    health = client.get("/health")
    snapshot = client.get("/v1/public/snapshot")

    assert health.status_code == 200
    assert health.json() == {"status": "ok", "service": "lunarbit-api", "version": "1.0.0"}
    assert snapshot.status_code == 200
    assert snapshot.json()["mode"] == "synthetic_mirror"
    assert_public_payload(snapshot.json())


def test_readiness_distinguishes_synthetic_and_configured_graphs() -> None:
    response = _client().get("/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["graph"] == "synthetic"


def test_readiness_fails_closed_when_configured_graph_is_unavailable() -> None:
    from lunarbit.public_projection import PublicProjectionUnavailable

    class Unavailable:
        def snapshot(self) -> PublicSnapshot:
            raise PublicProjectionUnavailable("Aura unavailable")

    response = TestClient(create_app(public_snapshot_source=Unavailable())).get("/ready")

    assert response.status_code == 503
    assert response.json() == {"detail": "graph dependency is not ready"}


def test_default_snapshot_uses_the_current_private_corpus_rollup() -> None:
    response = TestClient(create_app()).get("/v1/public/snapshot")
    metrics = {item["label"]: item["value"] for item in response.json()["metrics"]}

    assert metrics["Orders reconstructed"] == "454"
    assert metrics["Evidence chunks"] == "24,675"
    assert metrics["Graph nodes"] == "53,983"
    assert metrics["Graph relationships"] == "85,607"


def test_api_emits_a_request_id_and_privacy_safe_plan_trace() -> None:
    traces = InMemoryTraceSink()
    response = TestClient(create_app(trace_sink=traces)).post(
        "/v1/query/plan",
        json={"question": "How much platform fee did I pay?"},
    )

    assert response.status_code == 200
    assert response.headers["x-request-id"].startswith("trace:")
    events = traces.snapshot()
    assert len(events) == 1
    assert events[0].event_type == "query.plan"
    assert events[0].attributes["intent"] == "financial_aggregation"
    assert "question" not in events[0].attributes


def test_public_api_allows_the_local_nexus_development_origin() -> None:
    response = _client().get(
        "/v1/public/snapshot",
        headers={"Origin": "http://127.0.0.1:5173"},
    )

    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"


def test_public_cors_origins_are_explicit_and_never_wildcarded() -> None:
    assert parse_public_origins(None) == DEFAULT_PUBLIC_ORIGINS
    assert parse_public_origins("https://demo.example, https://staging.example ") == (
        "https://demo.example",
        "https://staging.example",
    )
    with pytest.raises(ValueError, match="at least one origin"):
        parse_public_origins(" , ")
    with pytest.raises(ValueError, match="cannot contain a wildcard"):
        parse_public_origins("https://demo.example, *")


def test_public_snapshot_endpoint_refreshes_the_configured_safe_projection() -> None:
    expected = build_demo_snapshot(
        metrics=(PublicMetric(label="Graph nodes", value="18"),)
    ).model_copy(update={"mode": "neo4j_aggregate_projection"})

    class Source:
        def snapshot(self) -> PublicSnapshot:
            return expected

    response = TestClient(create_app(public_snapshot_source=Source())).get("/v1/public/snapshot")

    assert response.status_code == 200
    assert response.json()["mode"] == "neo4j_aggregate_projection"
    assert response.json()["metrics"] == [{"label": "Graph nodes", "value": "18", "detail": None}]


def test_public_merchant_neighborhood_endpoint_serves_canonical_hotel_projection() -> None:
    from lunarbit.public_projection import MerchantNeighborhoodSource, _public_alias

    class Reader:
        def merchant_identity_ids(self) -> tuple[str, ...]:
            return ("identity:kms",)

        def merchant_neighborhood_nodes(self, *, canonical_id: str, limit: int):
            assert canonical_id == "identity:kms"
            return (
                {
                    "canonical_id": "identity:kms",
                    "labels": ["LunarbitNode", "MerchantIdentity"],
                    "canonical_name_private": "KMS Hakkim",
                },
                {
                    "canonical_id": "listing:swiggy",
                    "labels": ["LunarbitNode", "Merchant"],
                    "display_name_private": "KMS Hakkim Swiggy",
                },
                {"canonical_id": "outlet:swiggy", "labels": ["LunarbitNode", "Outlet"]},
                {"canonical_id": "order:one", "labels": ["LunarbitNode", "Order"]},
                {
                    "canonical_id": "item:one",
                    "labels": ["LunarbitNode", "ItemObservation"],
                    "raw_name_private": "Chicken Biryani",
                },
            )

        def merchant_neighborhood_relationships(self, *, canonical_ids, limit: int):
            return (
                {
                    "source_id": "order:one",
                    "target_id": "outlet:swiggy",
                    "relationship": "ORDERED_FROM",
                },
                {
                    "source_id": "order:one",
                    "target_id": "item:one",
                    "relationship": "HAS_ITEM_OBSERVATION",
                },
            )

    response = TestClient(
        create_app(
            public_merchant_neighborhood_source=MerchantNeighborhoodSource(Reader()),
        )
    ).get(f"/v1/public/merchant/{_public_alias('identity:kms')}/neighborhood")

    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "neo4j_merchant_neighborhood"
    assert sum(node["label"] == "Merchant" for node in payload["nodes"]) == 1
    assert payload["metrics"][2]["value"] == "1"
    assert_public_payload(payload)


def test_live_public_snapshot_does_not_fallback_to_synthetic_data() -> None:
    from lunarbit.public_projection import PublicProjectionUnavailable

    class Unavailable:
        def snapshot(self) -> PublicSnapshot:
            raise PublicProjectionUnavailable("neo4j unavailable")

    response = TestClient(create_app(public_snapshot_source=Unavailable())).get(
        "/v1/public/snapshot"
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "live public graph projection is unavailable"}


def test_query_plan_does_not_echo_user_input_or_expose_cypher() -> None:
    client = _client()
    sensitive_question = "What did my meal cost three years ago?"

    response = client.post("/v1/query/plan", json={"question": sensitive_question})
    payload = response.json()

    assert response.status_code == 200
    assert sensitive_question not in response.text
    assert "cypher" not in response.text.casefold()
    assert payload["intent"] == "exact_graph"
    assert payload["selected_tools"] == ["merchant_item_price_history"]
    assert payload["action_budget"] == 12
    assert_public_payload(payload)


def test_demo_answer_returns_calculation_path_and_public_evidence() -> None:
    client = _client()

    response = client.get("/v1/demo/answers/price-history")
    payload = response.json()

    assert response.status_code == 200
    assert payload["status"] == "verified"
    assert payload["calculation"]
    assert len(payload["graph_path"]) >= 4
    assert payload["evidence"]
    assert_public_payload(payload)


def test_public_showcase_answer_returns_only_a_reviewed_synthetic_scenario() -> None:
    client = _client()
    question = "Did discounts offset the rise in platform and delivery fees?"

    response = client.post("/v1/public/showcase-answer", json={"question": question})
    payload = response.json()

    assert response.status_code == 200
    assert payload["status"] == "verified"
    assert payload["answer"]["direct_answer"].startswith("The synthetic INR 80.00 promotion")
    assert payload["plan"]["verification_required"] is True
    assert question not in response.text
    assert "cypher" not in response.text.casefold()
    assert_public_payload(payload)


def test_public_showcase_answer_abstains_outside_the_reviewed_scope() -> None:
    question = "Which restaurant should I order from tomorrow?"

    response = _client().post("/v1/public/showcase-answer", json={"question": question})
    payload = response.json()

    assert response.status_code == 200
    assert payload["status"] == "abstained"
    assert payload["answer"] is None
    assert "reviewed synthetic showcase scenarios" in payload["limitations"][0]
    assert question not in response.text
    assert_public_payload(payload)


def test_unknown_demo_answer_is_a_stable_not_found_contract() -> None:
    response = _client().get("/v1/demo/answers/not-a-query")

    assert response.status_code == 404
    assert response.json() == {"detail": "demo answer not found"}


class StubPrivateBackend:
    def retrieve(self, question: str) -> PrivateRetrievalTrace:
        assert question == "historic meal price"
        return PrivateRetrievalTrace(
            status="verified",
            dense_candidates=30,
            lexical_candidates=30,
            evidence_count=10,
            citation_count=10,
            reranking_status="applied",
            verification_status="verified",
            degradations=(),
        )


def test_private_retrieval_requires_constant_time_bearer_authentication() -> None:
    client = TestClient(
        create_app(
            private_backend=StubPrivateBackend(),
            private_api_token="local-secret-token",
        )
    )

    missing = client.post("/v1/private/retrieval", json={"question": "historic meal price"})
    wrong = client.post(
        "/v1/private/retrieval",
        json={"question": "historic meal price"},
        headers={"Authorization": "Bearer wrong-token"},
    )
    accepted = client.post(
        "/v1/private/retrieval",
        json={"question": "historic meal price"},
        headers={"Authorization": "Bearer local-secret-token"},
    )

    assert missing.status_code == 401
    assert missing.headers["www-authenticate"] == "Bearer"
    assert wrong.status_code == 403
    assert accepted.status_code == 200
    assert accepted.json()["verification_status"] == "verified"
    assert "historic meal price" not in accepted.text


def test_private_retrieval_is_unavailable_without_server_side_configuration() -> None:
    response = _client().post(
        "/v1/private/retrieval",
        json={"question": "historic meal price"},
        headers={"Authorization": "Bearer anything"},
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "private retrieval is not configured"}


def test_public_only_api_does_not_mount_private_graphrag_routes() -> None:
    client = TestClient(create_app(include_private_routes=False))

    retrieval = client.post("/v1/private/retrieval", json={"question": "historic meal price"})
    answer = client.post("/v1/private/answer", json={"question": "How much?", "slots": {}})
    showcase = client.post(
        "/v1/public/showcase-answer",
        json={"question": "Did discounts offset delivery fees?"},
    )

    assert retrieval.status_code == 404
    assert answer.status_code == 404
    assert showcase.status_code == 200
    assert "/v1/private/retrieval" not in client.get("/openapi.json").json()["paths"]


class StubPrivateAnswerBackend:
    def answer(self, request: RuntimeRequest) -> PrivateGroundedAnswer:
        assert request.slots.component_type == "platform_fee"
        assert request.slots.platform == "swiggy"
        return PrivateGroundedAnswer(
            status="verified",
            direct_answer="The evidence-backed total is INR 10.30.",
            calculation="INR 10.10 + INR 0.20 = INR 10.30",
            fact_count=2,
            citation_ids=("runtime:citation:1", "runtime:citation:2"),
            verification_status="verified",
            limitations=("Not a bank-confirmed debit.",),
            abstention_reason=None,
        )


def test_private_answer_returns_verified_calculation_without_raw_evidence() -> None:
    client = TestClient(
        create_app(
            private_answer_backend=StubPrivateAnswerBackend(),
            private_api_token="local-secret-token",
        )
    )

    response = client.post(
        "/v1/private/answer",
        headers={"Authorization": "Bearer local-secret-token"},
        json={
            "question": "How much platform fee did I pay?",
            "slots": {"platform": "swiggy", "component_type": "platform_fee"},
        },
    )

    assert response.status_code == 200
    assert response.json()["direct_answer"] == "The evidence-backed total is INR 10.30."
    assert response.json()["citation_ids"] == [
        "runtime:citation:1",
        "runtime:citation:2",
    ]
    assert "source_hash" not in response.text
    assert "evidence_text" not in response.text


def test_private_chat_stream_emits_ordered_progress_and_terminal_events() -> None:
    client = TestClient(
        create_app(
            private_answer_backend=StubPrivateAnswerBackend(),
            private_api_token="local-secret-token",
        )
    )

    response = client.post(
        "/v1/private/chat/stream",
        headers={"Authorization": "Bearer local-secret-token"},
        json={"question": "How much platform fee did I pay on Swiggy?"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    event_names = [
        line.removeprefix("event: ")
        for line in response.text.splitlines()
        if line.startswith("event: ")
    ]
    assert event_names[:2] == ["thinking", "thinking"]
    assert "calculation" in event_names
    assert event_names[-2:] == ["answer", "done"]
    assert "The evidence-backed total is INR 10.30." in response.text
    assert "source_hash" not in response.text


class AbstainingPrivateAnswerBackend:
    def answer(self, request: RuntimeRequest) -> PrivateGroundedAnswer:
        return PrivateGroundedAnswer(
            status="abstained",
            direct_answer=None,
            fact_count=0,
            citation_ids=(),
            verification_status="abstained",
            limitations=("No reviewed evidence supports this request.",),
            abstention_reason="insufficient_evidence",
        )


def test_private_chat_stream_terminates_cleanly_for_verified_abstention() -> None:
    client = TestClient(
        create_app(
            private_answer_backend=AbstainingPrivateAnswerBackend(),
            private_api_token="local-secret-token",
        )
    )

    response = client.post(
        "/v1/private/chat/stream",
        headers={"Authorization": "Bearer local-secret-token"},
        json={"question": "How much platform fee did I pay on Swiggy?"},
    )

    assert response.status_code == 200
    event_names = [
        line.removeprefix("event: ")
        for line in response.text.splitlines()
        if line.startswith("event: ")
    ]
    assert event_names[-2:] == ["answer", "done"]
    assert '"status":"abstained"' in response.text
    assert "insufficient_evidence" in response.text


def test_private_chat_stream_preserves_session_history_across_turns() -> None:
    client = TestClient(
        create_app(
            private_answer_backend=StubPrivateAnswerBackend(),
            private_api_token="local-secret-token",
        )
    )
    headers = {"Authorization": "Bearer local-secret-token"}
    first = client.post(
        "/v1/private/chat/stream",
        headers=headers,
        json={"question": "How much platform fee did I pay on Swiggy?"},
    )
    assert first.status_code == 200
    # The stream envelope is intentionally parsed from its terminal answer event.
    terminal = [
        line.removeprefix("data: ")
        for line in first.text.splitlines()
        if line.startswith("data: ") and '"session_id"' in line
    ][-1]
    first_payload = json.loads(terminal)
    second = client.post(
        "/v1/private/chat/stream",
        headers=headers,
        json={
            "question": "How much platform fee did I pay on Swiggy?",
            "session_id": first_payload["session_id"],
        },
    )

    assert second.status_code == 200
    history = client.get(
        f"/v1/private/chat/{first_payload['session_id']}/history",
        headers=headers,
    )
    assert history.status_code == 200
    assert len(history.json()["turns"]) == 2
    second_terminal = [
        line.removeprefix("data: ")
        for line in second.text.splitlines()
        if line.startswith("data: ") and '"session_id"' in line
    ][-1]
    assert json.loads(second_terminal)["context_reused"] is True


def test_private_chat_review_applies_one_authenticated_hitl_transition() -> None:
    sessions = ConversationStore()
    session_id = sessions.create()
    sessions.append(
        session_id,
        question="How many orders came from an ambiguous restaurant?",
        slots=QuerySlots(merchant_name="ambiguous restaurant"),
        status="abstained",
        review_required=True,
        review_reason="identity_ambiguity",
    )
    client = TestClient(
        create_app(
            private_api_token="local-secret-token",
            conversation_store=sessions,
        )
    )
    headers = {"Authorization": "Bearer local-secret-token"}

    approved = client.post(
        f"/v1/private/chat/{session_id}/review",
        headers=headers,
        json={"turn_index": 1, "decision": "approved"},
    )

    assert approved.status_code == 200
    assert approved.json()["review_status"] == "approved"
    history = client.get(f"/v1/private/chat/{session_id}/history", headers=headers)
    assert history.json()["turns"][0]["review_status"] == "approved"
    repeated = client.post(
        f"/v1/private/chat/{session_id}/review",
        headers=headers,
        json={"turn_index": 1, "decision": "rejected"},
    )
    assert repeated.status_code == 409


def test_private_chat_review_resume_reuses_approved_query_scope() -> None:
    sessions = ConversationStore()
    session_id = sessions.create()
    sessions.append(
        session_id,
        question="How much platform fee did I pay?",
        slots=QuerySlots(platform="swiggy", component_type="platform_fee"),
        status="abstained",
        review_required=True,
        review_reason="clarification_required",
    )
    client = TestClient(
        create_app(
            private_answer_backend=StubPrivateAnswerBackend(),
            private_api_token="local-secret-token",
            conversation_store=sessions,
        )
    )
    response = client.post(
        f"/v1/private/chat/{session_id}/review/resume",
        headers={"Authorization": "Bearer local-secret-token"},
        json={"turn_index": 1, "decision": "approved"},
    )

    assert response.status_code == 200
    assert response.json()["turn_index"] == 2
    assert response.json()["answer"]["status"] == "verified"
    history = client.get(
        f"/v1/private/chat/{session_id}/history",
        headers={"Authorization": "Bearer local-secret-token"},
    )
    assert len(history.json()["turns"]) == 2


class StubPrivateWorkflow:
    def invoke(self, question: str, *, slots: QuerySlots, thread_id: str) -> GroundedContext:
        assert slots.platform == "swiggy"
        assert thread_id.startswith("session:") or thread_id.startswith("answer:")
        return GroundedContext(
            status=RuntimeStatus.VERIFIED,
            question=question,
            plan=build_query_plan(question),
            fact_count=1,
            direct_answer="The workflow found one source-backed order.",
            calculation=None,
            limitations=(),
            citations=(),
            verification=EvidenceVerification(
                status=VerificationStatus.VERIFIED,
                covered_claim_ids=("claim:one",),
                missing_claim_ids=(),
                citation_ids=("runtime:citation:1",),
            ),
            abstention_reason=None,
        )


def test_private_chat_uses_checkpointed_langgraph_workflow() -> None:
    client = TestClient(
        create_app(
            private_workflow=StubPrivateWorkflow(),
            private_api_token="local-secret-token",
        )
    )

    response = client.post(
        "/v1/private/chat",
        headers={"Authorization": "Bearer local-secret-token"},
        json={
            "question": "How many orders came from Ember Kitchen on Swiggy?",
            "slots": {"platform": "swiggy", "merchant_name": "ember kitchen"},
        },
    )

    assert response.status_code == 200
    assert response.json()["answer"]["direct_answer"] == (
        "The workflow found one source-backed order."
    )


class FailingPrivateWorkflow:
    def invoke(self, question: str, *, slots: QuerySlots, thread_id: str) -> GroundedContext:
        raise LangGraphExecutionError("workflow execution failed")


def test_private_chat_maps_langgraph_failures_to_safe_http_status() -> None:
    client = TestClient(
        create_app(
            private_workflow=FailingPrivateWorkflow(),
            private_api_token="local-secret-token",
        )
    )

    response = client.post(
        "/v1/private/chat",
        headers={"Authorization": "Bearer local-secret-token"},
        json={"question": "How many orders came from Ember Kitchen?"},
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "private workflow execution failed"}


def test_private_chat_stream_does_not_leak_workflow_exception_text() -> None:
    class LeakingFailureWorkflow(FailingPrivateWorkflow):
        def invoke(self, question: str, *, slots: QuerySlots, thread_id: str) -> GroundedContext:
            raise LangGraphExecutionError(
                "provider response contains secret-cypher-and-source-details"
            )

    client = TestClient(
        create_app(
            private_workflow=LeakingFailureWorkflow(),
            private_api_token="local-secret-token",
        )
    )

    response = client.post(
        "/v1/private/chat/stream",
        headers={
            "Authorization": "Bearer local-secret-token",
            "Accept": "text/event-stream",
        },
        json={"question": "How many orders came from Ember Kitchen?"},
    )

    assert response.status_code == 200
    assert '"code":"answer_unavailable"' in response.text
    assert '"detail":"private answer unavailable"' in response.text
    assert "secret-cypher-and-source-details" not in response.text


def test_private_answer_uses_the_same_bearer_security_boundary() -> None:
    client = TestClient(
        create_app(
            private_answer_backend=StubPrivateAnswerBackend(),
            private_api_token="local-secret-token",
        )
    )

    missing = client.post(
        "/v1/private/answer",
        json={"question": "How much?", "slots": {}},
    )
    wrong = client.post(
        "/v1/private/answer",
        headers={"Authorization": "Bearer wrong-token"},
        json={"question": "How much?", "slots": {}},
    )

    assert missing.status_code == 401
    assert wrong.status_code == 403


def test_interactive_api_docs_are_not_served() -> None:
    client = _client()
    assert client.get("/docs").status_code == 404
    assert client.get("/redoc").status_code == 404
    # the release audit reads the route list to prove no private route is mounted
    assert client.get("/openapi.json").status_code == 200


def test_rate_limits_follow_the_visitor_named_by_the_signed_proxy() -> None:
    from lunarbit.guardrails import InMemoryRateLimiter

    secret = "proxy-secret-proxy-secret-proxy-se"
    client = TestClient(
        create_app(
            public_rate_limiter=InMemoryRateLimiter(limit=1, window_seconds=60),
            trusted_proxy_secret=secret,
        )
    )

    def visit(ip: str, signature: str | None) -> int:
        headers = {"X-Lunarbit-Client-IP": ip}
        if signature is not None:
            headers["X-Lunarbit-Proxy-Secret"] = signature
        return client.get("/v1/public/snapshot", headers=headers).status_code

    # two visitors behind the same proxy keep separate allowances
    assert visit("203.0.113.1", secret) == 200
    assert visit("203.0.113.2", secret) == 200
    assert visit("203.0.113.1", secret) == 429
    # an unsigned or wrongly signed claim is ignored: the caller is the connecting address
    assert visit("203.0.113.3", None) == 200
    assert visit("203.0.113.4", "wrong") == 429
    assert visit("not-an-address", secret) == 429
