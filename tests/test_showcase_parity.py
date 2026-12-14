"""The browser's static Ask must pick the same reviewed answer as the API's showcase endpoint."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from lunarbit.api import _showcase_answer_key

CASES = json.loads(
    (Path(__file__).parent / "fixtures" / "showcase_questions.json").read_text(encoding="utf-8")
)


@pytest.mark.parametrize("case", CASES, ids=[case["question"] or "empty" for case in CASES])
def test_the_shared_question_table_matches_the_api(case: dict[str, str | None]) -> None:
    assert _showcase_answer_key(str(case["question"])) == case["key"]
