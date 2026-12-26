"""
tests/test_memory_extract.py
Unit tests for agent.memory.extract canonical event extraction.
"""

from __future__ import annotations

import dataclasses
import re

import pytest
from agent.memory.enums import EventType, ResolutionState
from agent.memory.extract import (
    MIN_USER_CONTENT_CHARS,
    ExtractionPolicy,
    _classify_event_type,
    extract_indexed_memories,
    extract_memories,
)
from agent.memory.models import EpisodicHit, HistoryMessage
from agent.memory.scoring import score
from agent.memory.statement_filter import authored_text


def _hist(*pairs: tuple[str, str]) -> list[HistoryMessage]:
    """Build a history list from (role, content) pairs."""
    return [HistoryMessage(role=role, content=content) for role, content in pairs]


_FAILURE_CONTENT = (
    "The suite failed with an exception in the timeout handler and the "
    "worker crashed on the second retry."
)


class TestExtractedEventTimestamps:
    """An extracted event carries one real canonical timestamp (REQ-001, REQ-005)."""

    def _extract_one(self):
        history = _hist(("user", "What happened?"), ("assistant", _FAILURE_CONTENT))
        events = extract_memories(history)
        assert len(events) == 1
        return events[0]

    def test_the_three_timestamps_are_equal_and_canonical(self) -> None:
        event = self._extract_one()
        assert event.event_time
        assert event.event_time == event.created_at == event.updated_at
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", event.event_time)

    def test_the_recency_boost_applies_to_an_extracted_event(self) -> None:
        event = self._extract_one()
        stamped = score(-1.0, EpisodicHit(event=event, score=0.0), "")
        unstamped = score(
            -1.0,
            EpisodicHit(event=dataclasses.replace(event, event_time=""), score=0.0),
            "",
        )
        assert stamped > unstamped


class TestExtractedResolutionState:
    """The stored state follows the event type (REQ-004)."""

    def test_a_resolution_event_is_stored_resolved(self) -> None:
        content = (
            "The write path was repaired by serialising the access, and the root cause "
            "is documented as the mitigation for the next run."
        )
        events = extract_memories(
            _hist(("user", "How was it solved?"), ("assistant", content))
        )
        assert [e.resolution_state for e in events] == [ResolutionState.RESOLVED]

    def test_a_failure_event_stays_unresolved(self) -> None:
        events = extract_memories(
            _hist(("user", "What happened?"), ("assistant", _FAILURE_CONTENT))
        )
        assert [e.resolution_state for e in events] == [ResolutionState.UNRESOLVED]

    def test_a_multi_evidence_message_stores_each_state(self) -> None:
        content = (
            "The suite failed with an exception in the timeout handler and the worker "
            "crashed on the second retry. The write path was repaired by serialising "
            "the access, and the root cause is documented as the mitigation."
        )
        events = extract_memories(_hist(("user", "Summary?"), ("assistant", content)))
        states = {e.event_type: e.resolution_state for e in events}
        assert states.get(EventType.RESOLUTION) is ResolutionState.RESOLVED
        for event_type, state in states.items():
            if event_type is not EventType.RESOLUTION:
                assert state is ResolutionState.UNRESOLVED


class TestExtractMemories:
    def test_skips_short_history(self) -> None:
        history = _hist(("user", "hi"))
        assert extract_memories(history) == []

    def test_skips_when_assistant_content_too_short(self) -> None:
        history = _hist(
            ("user", "What is the policy?"),
            ("assistant", "Short answer."),
        )
        result = extract_memories(history)
        assert result == []

    def test_extracts_failure_event(self) -> None:
        content = (
            "The suite failed with an exception in the timeout handler and the "
            "worker crashed on the second retry."
        )
        history = _hist(("user", "What happened?"), ("assistant", content))
        result = extract_memories(history)
        assert [e.event_type for e in result] == [EventType.FAILURE]

    def test_extracts_resolution_event(self) -> None:
        content = (
            "The write path was repaired by serialising the access, and the root cause "
            "is documented as the mitigation for the next run."
        )
        history = _hist(("user", "How was it solved?"), ("assistant", content))
        result = extract_memories(history)
        assert [e.event_type for e in result] == [EventType.RESOLUTION]

    def test_extracts_review_finding_event(self) -> None:
        content = (
            "In the review, the finding is that the branch name is inconsistent and "
            "the helper should be renamed before it is merged."
        )
        history = _hist(("user", "Any comments?"), ("assistant", content))
        result = extract_memories(history)
        assert [e.event_type for e in result] == [EventType.REVIEW_FINDING]

    def test_extracts_investigation_result_event(self) -> None:
        content = (
            "Investigated the failing job and confirmed the evidence: the fixture "
            "reads the wrong database, verified by inspecting the connection string."
        )
        history = _hist(("user", "What did you find?"), ("assistant", content))
        result = extract_memories(history)
        assert [e.event_type for e in result] == [EventType.INVESTIGATION_RESULT]

    def test_extracts_work_result_event(self) -> None:
        content = (
            "Implemented the canonical mapper and added the row conversion, then "
            "completed the companion tests for the read path."
        )
        history = _hist(("user", "What is done?"), ("assistant", content))
        result = extract_memories(history)
        assert [e.event_type for e in result] == [EventType.WORK_RESULT]

    def test_extracts_decision_history_event(self) -> None:
        content = (
            "We decided to keep the frozen DTO and the trade-off is recorded: the "
            "rationale is that the read path must not own normalization."
        )
        history = _hist(("user", "Why that design?"), ("assistant", content))
        result = extract_memories(history)
        assert [e.event_type for e in result] == [EventType.DECISION_HISTORY]

    def test_message_supporting_several_types_yields_the_primary_one(self) -> None:
        """A message of several types is stored once, under the first type by priority."""
        content = (
            "The job failed on the missing index, so the fix is documented; the "
            "decision is to rebuild the database instead of migrating it."
        )
        history = _hist(("user", "Summary?"), ("assistant", content))
        result = extract_memories(history)
        assert [e.event_type for e in result] == [EventType.FAILURE]

    def test_japanese_evidence_uses_the_same_decision_path(self) -> None:
        """The word-boundary rule serves Japanese terms as it serves English ones."""
        content = (
            "調査した結果、設定ファイルの読み込み順序が原因で失敗することが判明した。"
            "解決策は単一プロセス化であり、その理由はプロセス間の競合をなくすことだからである。"
            "読み込み順序を固定する判断で収まる。"
        )
        assert len(content) >= 80
        history = _hist(("user", "何が原因ですか？"), ("assistant", content))
        result = extract_memories(history)
        assert [e.event_type for e in result] == [EventType.RESOLUTION]

    def test_generic_qa_without_evidence_is_not_persisted(self) -> None:
        """A long answer that states no canonical evidence produces no event."""
        content = "That is a good question about the config. " * 5
        history = _hist(("user", "What is the config?"), ("assistant", content))
        assert extract_memories(history) == []

    def test_unknown_root_cause_is_not_inferred(self) -> None:
        """An event is emitted only from text that states it, not from a guess."""
        content = (
            "The behavior is probably caused by something we have not looked at yet. "
            "I am not sure what happened in that run at all."
        )
        history = _hist(("user", "Why did it break?"), ("assistant", content))
        assert extract_memories(history) == []

    def test_raw_tool_result_is_not_persisted(self) -> None:
        """Tool output is not an event source, even when it carries evidence words."""
        history = [
            HistoryMessage(role="user", content="Run the command."),
            HistoryMessage(
                role="tool",
                content="The command failed and the exception is printed here.",
            ),
            HistoryMessage(role="assistant", content="Understood."),
        ]
        assert extract_memories(history) == []

    def test_full_code_block_is_not_persisted(self) -> None:
        content = (
            "```python\n"
            "def helper():\n"
            "    result = 1\n"
            "    for item in range(10):\n"
            "        result += item\n"
            "    return result\n"
            "```"
        )
        assert len(content) >= 80
        history = _hist(("user", "Show the code."), ("assistant", content))
        assert extract_memories(history) == []

    def test_full_log_block_is_not_persisted(self) -> None:
        content = (
            "2026-12-01T10:00:00Z ERROR worker failed\n"
            "2026-12-01T10:00:01Z ERROR worker failed again\n"
            "Traceback (most recent call last):\n"
            '  File "worker.py", line 12, in run\n'
        )
        history = _hist(("user", "Paste the log."), ("assistant", content))
        assert extract_memories(history) == []

    def test_secrets_and_personal_data_are_redacted(self) -> None:
        """The stored content carries the redaction markers, not the original value."""
        content = (
            "The decision is recorded for the contact team@example.com and the "
            "credential is the 40-character key AAAABBBBCCCCDDDDEEEEFFFFGGGGHHHHIIIIJJJJ."
        )
        history = _hist(("user", "What is recorded?"), ("assistant", content))
        result = extract_memories(history)
        assert result
        for event in result:
            assert "team@example.com" not in event.content
            assert "[REDACTED_EMAIL]" in event.content
            assert "[REDACTED_API_KEY]" in event.content
            assert event.entities == ["API_KEY", "EMAIL", "srcroleassistant"]

    def test_assistant_needs_a_neighboring_user_message(self) -> None:
        """Turn structure: a lone assistant statement is not a turn answer."""
        history = [
            HistoryMessage(
                role="assistant",
                content=(
                    "The job failed with an exception and the retry crashed before "
                    "the report was written to the database."
                ),
            ),
            HistoryMessage(role="user", content="What changed?"),
        ]
        assert extract_memories(history) == []

    def test_passes_session_and_turn_provenance(self) -> None:
        content = (
            "The job failed with an exception on the first attempt and crashed again "
            "on the retry, before the report was written."
        )
        history = _hist(("user", "What happened?"), ("assistant", content))
        result = extract_memories(
            history,
            session_id=42,
            turn_id="turn-1",
            repo="llmagent",
            branch="master",
        )
        assert result
        for event in result:
            assert event.session_id == 42
            assert event.turn_id == "turn-1"
            assert event.repository == "llmagent"
            assert event.branch == "master"

    def test_importance_in_range(self) -> None:
        content = (
            "The job failed with an exception, so the decision is to keep the "
            "canonical shape and the trade-off is recorded in the procedure."
        )
        history = _hist(("user", "Why?"), ("assistant", content))
        for event in extract_memories(history):
            assert 0.0 <= event.importance <= 1.0

    def test_summary_keeps_the_120_character_rule(self) -> None:
        content = ("word " * 40).strip() + " failed"
        history = _hist(("user", "Summary?"), ("assistant", content))
        result = extract_memories(history)
        assert result
        for event in result:
            assert len(event.summary) <= 120

    def test_user_message_without_evidence_is_not_extracted(self) -> None:
        """A user message long enough for the gate but stating nothing canonical is skipped."""
        user_content = "x" * MIN_USER_CONTENT_CHARS
        history = _hist(("user", user_content), ("assistant", "Understood."))
        assert extract_memories(history) == []

    def test_user_message_below_min_user_content_chars_is_not_extracted(self) -> None:
        history = _hist(("user", "failed"), ("assistant", "Understood."))
        assert extract_memories(history) == []

    def test_per_session_limit_stops_at_the_configured_count(self) -> None:
        """The fixture value is not the approved default, so the policy field is what is read."""
        policy = ExtractionPolicy(max_events_per_session=3)
        content = (
            "The job failed with an exception and the retry crashed again "
            "before the report was written to the database."
        )
        msgs: list[HistoryMessage] = []
        for i in range(10):
            msgs.append(HistoryMessage(role="user", content=f"question {i}"))
            msgs.append(HistoryMessage(role="assistant", content=f"{content} {i}"))
        result = extract_memories(msgs, policy=policy)
        assert len(result) == 3

    def test_over_limit_message_is_truncated_into_one_event(self) -> None:
        content = (
            "The job failed with an exception on the first attempt. "
            "The retry crashed before the report was written to the database."
        )
        history = _hist(("user", "What happened?"), ("assistant", content))
        result = extract_memories(history, max_content_chars=50)

        assert len(result) == 1
        assert result[0].content == content[:50] + "...[truncated]"

    def test_under_limit_message_still_yields_single_event(self) -> None:
        content = (
            "The job failed with an exception on the first attempt. The retry crashed "
            "before the report was written to the database."
        )
        history = _hist(("user", "What happened?"), ("assistant", content))
        result = extract_memories(history, max_content_chars=200)
        assert len(result) == 1
        assert result[0].content == content


class TestClassifyEventType:
    """Canonical event-type decision from the evidence groups."""

    def test_failure_evidence_classifies_as_failure(self) -> None:
        text = "The run failed with a traceback and a deadlock in the worker loop."
        assert _classify_event_type(text) == [EventType.FAILURE]

    def test_resolution_evidence_classifies_as_resolution(self) -> None:
        text = "The write path was repaired and the root cause is documented as the mitigation."
        assert _classify_event_type(text) == [EventType.RESOLUTION]

    def test_no_evidence_returns_no_event(self) -> None:
        assert _classify_event_type("That is a good question about the config.") == []

    def test_japanese_terms_are_matched_by_the_same_rule(self) -> None:
        assert _classify_event_type("調査して判明した事実を記録する。") == [
            EventType.INVESTIGATION_RESULT
        ]


def test_stored_events_hold_no_credentials_and_keep_hashes() -> None:
    token = "ghp_" + "a1B2" * 9
    commit = "0123456789abcdef" * 2 + "01234567"
    text = (
        f"the deploy failed with an error after commit {commit} because {token} "
        "and password=hunter2 were rejected by AKIAABCD1234ABCD1234"
    )
    history = [
        HistoryMessage(role="user", content=text),
        HistoryMessage(role="assistant", content="ok"),
    ]

    events = extract_memories(history)

    assert events
    for event in events:
        stored = event.content + event.summary
        assert token not in stored
        assert "hunter2" not in stored
        assert "AKIAABCD1234ABCD1234" not in stored
        assert commit in event.content
        assert event.entities[0] == "SECRET"
        assert event.entities[1:] in (["srcroleuser"], ["srcroleassistant"])


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("No error was raised.", []),
        ("エラーは出ませんでした。", []),
        ("Did the job fail with an error?", []),
        ("ログのエラーを確認してください。", []),
        ("Maybe the error comes from the cache.", []),
        ("The review says this should be a constant.", [EventType.REVIEW_FINDING]),
        ("No error on retry one. The second run hit an error.", [EventType.FAILURE]),
        ("Result follows.\n```\nerror without a closing fence", []),
    ],
)
def test_only_asserted_statements_are_classified(
    text: str, expected: list[EventType]
) -> None:
    assert _classify_event_type(authored_text(text)) == expected


def test_quoted_text_is_absent_from_stored_content() -> None:
    message = (
        "The deploy failed with a timeout after the merge of the branch.\n"
        "> quoted: the parser raised an exception\n"
        "```\ntraceback lines\n```\n"
    )
    history = [
        HistoryMessage(role="user", content=message),
        HistoryMessage(role="assistant", content="ok"),
    ]

    events = extract_memories(history)

    assert events
    assert all("quoted:" not in e.content for e in events)
    assert all("traceback lines" not in e.content for e in events)


def test_events_are_returned_in_source_order() -> None:
    history = _hist(
        (
            "user",
            "The connection pool failed with a timeout while the service was starting.",
        ),
        (
            "assistant",
            "I fixed the connection pool timeout by closing every cursor. The root"
            " cause was resolved and the workaround was patched.",
        ),
    )

    events = extract_memories(history)

    types = [e.event_type for e in events]
    assert types == [EventType.FAILURE, EventType.RESOLUTION]
    assert events[0].importance < events[-1].importance


def test_the_limit_keeps_the_most_important_events_in_source_order() -> None:
    history = _hist(
        ("user", "The first job failed with an error while the service was starting."),
        ("assistant", "I will look into that for you now, one moment please, thanks."),
        (
            "user",
            "A second error, a crash and a timeout: the build failed with an exception"
            " and a traceback after the retry.",
        ),
        ("user", "Then a third job failed with an error while it was shutting down."),
    )
    everything = extract_memories(history)

    limited = extract_memories(
        history, policy=ExtractionPolicy(max_events_per_session=2)
    )

    kept = sorted(everything, key=lambda e: e.importance, reverse=True)[:2]
    wanted = {e.content for e in kept}
    assert [e.content for e in limited] == [
        e.content for e in everything if e.content in wanted
    ]


def _events_of(text: str) -> list:
    return extract_memories(_hist(("user", text), ("assistant", "ok")))


def test_only_the_asserting_sentence_is_stored() -> None:
    events = _events_of(
        "Why is the session store so slow? Can you look at the schema? We decided to"
        " keep SQLite for the session store."
    )

    assert [e.content for e in events] == [
        "We decided to keep SQLite for the session store."
    ]


def test_a_long_message_of_several_types_yields_one_event() -> None:
    paragraph = (
        "I fixed the deadlock. We decided to keep SQLite. I investigated the logs and"
        " updated the docs after the review. " * 6
    )

    events = _events_of(f"{paragraph}\n\n{paragraph}")

    assert [e.event_type for e in events] == [EventType.RESOLUTION]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("I fixed the error and decided on a new rationale.", EventType.RESOLUTION),
        ("The job failed, and we decided to keep the queue.", EventType.FAILURE),
        ("We decided on it after the review.", EventType.DECISION_HISTORY),
        ("The review finding was checked.", EventType.REVIEW_FINDING),
        ("I checked the config and updated nothing.", EventType.INVESTIGATION_RESULT),
        ("Implemented the retention rule.", EventType.WORK_RESULT),
    ],
)
def test_the_primary_type_follows_the_priority(text: str, expected: EventType) -> None:
    events = _events_of(text + " This sentence only pads the message length.")

    assert [e.event_type for e in events] == [expected]


@pytest.mark.parametrize(
    "text",
    [
        "このエラーの原因は不明です。調査を続けるかどうかは後で話します。あとで共有します。",
        "The job failed and the root cause is unknown to everyone on the team today.",
        "The job failed with a timeout and it has not yet been resolved by anybody.",
    ],
)
def test_an_unknown_cause_is_not_a_resolution(text: str) -> None:
    events = _events_of(text + " これは長さを満たすための補足の文章です。")

    assert [e.event_type for e in events] == [EventType.FAILURE]


def test_a_resumed_suffix_needs_no_earlier_user_turn() -> None:
    history = _hist(
        (
            "assistant",
            "I fixed the connection pool timeout by closing every cursor right after"
            " its last use.",
        )
    )

    assert extract_indexed_memories(history) == []
    indexed = extract_indexed_memories(history, resumed=True)
    assert [(i, e.event_type) for i, e in indexed] == [(0, EventType.RESOLUTION)]
