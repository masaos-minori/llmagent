"""
Tests for the all-or-nothing rerank score validation contract in
`scripts/rag/llm_prompts.py::_apply_rerank_scores` (REQ-001, AC-1).

Each rejection class has its own test, so a partial or malformed response can never
promote an unevaluated candidate; valid complete responses keep their ordering.
"""

from __future__ import annotations

from typing import cast

import pytest
from rag.exceptions import RagRerankError
from rag.llm_prompts import _apply_rerank_scores
from shared.types import MergedHit, RankedHit, RawHit

# Candidate content is distinctive so an assertion can prove the exception message
# carries no candidate text (AC-3).
_CONTENTS = ["content-one", "content-two", "content-three"]


def _candidates() -> list[RawHit | MergedHit | RankedHit]:
    return [
        RawHit(chunk_id=index, content=content, url=f"http://example.com/{index}")
        for index, content in enumerate(_CONTENTS, start=1)
    ]


def _assert_rejection(raw: str, candidate_id: str) -> None:
    """Reject the response and report the class and candidate id, never candidate text."""
    candidates = _candidates()
    with pytest.raises(RagRerankError) as excinfo:
        _apply_rerank_scores(raw, candidates, top_k=len(candidates))
    message = str(excinfo.value)
    assert candidate_id in message
    for content in _CONTENTS:
        assert content not in message


# ── id set rejection classes ─────────────────────────────────────────────────


def test_duplicate_id_is_rejected() -> None:
    _assert_rejection('{"1": 5, "1": 6, "3": 5}', "1")


def test_missing_id_is_rejected() -> None:
    _assert_rejection('{"1": 5, "2": 6}', "3")


def test_unknown_id_is_rejected() -> None:
    _assert_rejection('{"1": 5, "2": 6, "4": 5}', "4")


def test_out_of_range_id_is_rejected() -> None:
    _assert_rejection('{"0": 5, "1": 6, "2": 5}', "0")


def test_empty_score_map_is_rejected() -> None:
    _assert_rejection("{}", "1")


def test_partial_score_map_is_rejected() -> None:
    """A response that scores only part of the candidate set is rejected as a whole."""
    _assert_rejection('{"1": 9, "2": 8}', "3")


def test_missing_json_object_is_rejected() -> None:
    with pytest.raises(RagRerankError, match="no JSON object"):
        _apply_rerank_scores("no scores here", _candidates(), top_k=3)


def test_malformed_json_is_rejected() -> None:
    with pytest.raises(RagRerankError, match="malformed"):
        _apply_rerank_scores('{"1": 5, "2": 6,}', _candidates(), top_k=3)


# ── value rejection classes ──────────────────────────────────────────────────


def test_boolean_score_is_rejected() -> None:
    _assert_rejection('{"1": true, "2": 6, "3": 5}', "1")


def test_string_score_is_rejected() -> None:
    _assert_rejection('{"1": "9", "2": 6, "3": 5}', "1")


def test_null_score_is_rejected() -> None:
    _assert_rejection('{"1": null, "2": 6, "3": 5}', "1")


def test_nan_score_is_rejected() -> None:
    # orjson rejects the non-standard NaN literal at parse time, so the response is
    # rejected as malformed rather than as an out-of-range value.
    with pytest.raises(RagRerankError, match="malformed"):
        _apply_rerank_scores('{"1": NaN, "2": 6, "3": 5}', _candidates(), top_k=3)


def test_infinity_score_is_rejected() -> None:
    with pytest.raises(RagRerankError, match="malformed"):
        _apply_rerank_scores('{"1": Infinity, "2": 6, "3": 5}', _candidates(), top_k=3)


def test_negative_score_is_rejected() -> None:
    _assert_rejection('{"1": -0.5, "2": 6, "3": 5}', "1")


def test_score_above_range_is_rejected() -> None:
    _assert_rejection('{"1": 10.5, "2": 6, "3": 5}', "1")


# ── valid responses keep their ordering ──────────────────────────────────────


def test_valid_map_keeps_sorted_order() -> None:
    candidates = _candidates()
    raw = '{"1": 4, "2": 9, "3": 7}'
    ranked = _apply_rerank_scores(raw, candidates, top_k=len(candidates))
    assert [hit.content for hit in ranked] == [
        "content-two",
        "content-three",
        "content-one",
    ]
    assert [cast("RankedHit", hit).rerank_score for hit in ranked] == [9.0, 7.0, 4.0]


def test_valid_map_truncates_to_top_k() -> None:
    candidates = _candidates()
    ranked = _apply_rerank_scores('{"1": 4, "2": 9, "3": 7}', candidates, top_k=2)
    assert len(ranked) == 2
    assert [hit.content for hit in ranked] == ["content-two", "content-three"]


def test_range_boundaries_are_accepted() -> None:
    candidates = _candidates()
    raw = '{"1": 0, "2": 10, "3": 5}'
    ranked = _apply_rerank_scores(raw, candidates, top_k=len(candidates))
    assert [hit.content for hit in ranked] == [
        "content-two",
        "content-three",
        "content-one",
    ]
