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
    MAX_ENTRIES,
    MIN_USER_CONTENT_CHARS,
    ExtractionPolicy,
    _classify_event_type,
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
        stamped = score(0.0, EpisodicHit(event=event, score=0.0), "")
        unstamped = score(
            0.0,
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

    def test_message_supporting_several_types_yields_several_events(self) -> None:
        """Each evidence group that matches contributes its own event for the same message."""
        content = (
            "The job failed on the missing index, so the fix is documented; the "
            "decision is to rebuild the database instead of migrating it."
        )
        history = _hist(("user", "Summary?"), ("assistant", content))
        result = extract_memories(history)
        assert {e.event_type for e in result} == {
            EventType.FAILURE,
            EventType.DECISION_HISTORY,
        }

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
        assert EventType.INVESTIGATION_RESULT in {e.event_type for e in result}
        assert EventType.DECISION_HISTORY in {e.event_type for e in result}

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
            assert sorted({"EMAIL", "API_KEY"}) == event.entities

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

    def test_per_call_cap_is_separate_from_the_session_limit(self) -> None:
        policy = ExtractionPolicy(max_events_per_session=200, max_entries=2)
        content = (
            "The job failed with an exception and the retry crashed again "
            "before the report was written to the database."
        )
        msgs: list[HistoryMessage] = []
        for i in range(10):
            msgs.append(HistoryMessage(role="user", content=f"question {i}"))
            msgs.append(HistoryMessage(role="assistant", content=f"{content} {i}"))
        result = extract_memories(msgs, policy=policy)
        assert len(result) <= MAX_ENTRIES
        assert len(result) == 2

    def test_over_limit_message_yields_multiple_events_sharing_identity_fields(
        self,
    ) -> None:
        content = (
            "The job failed with an exception on the first attempt. "
            "The retry crashed before the report was written to the database."
        )
        history = _hist(("user", "What happened?"), ("assistant", content))
        result = extract_memories(
            history,
            session_id=42,
            turn_id="turn-1",
            repo="r",
            branch="b",
            max_content_chars=50,
        )
        assert len(result) > 1
        for event in result:
            assert event.session_id == 42
            assert event.turn_id == "turn-1"
            assert event.repository == "r"
            assert event.branch == "b"
            assert event.event_type == result[0].event_type
        assert len({e.event_id for e in result}) == len(result)
        assert "".join(e.content for e in result) == content

    def test_under_limit_message_still_yields_single_event(self) -> None:
        content = (
            "The job failed with an exception on the first attempt. The retry crashed "
            "before the report was written to the database."
        )
        history = _hist(("user", "What happened?"), ("assistant", content))
        result = extract_memories(history, max_content_chars=200)
        assert len(result) == 1
        assert result[0].content == content


class TestSplitContent:
    """Unit tests for the chunking-aware _split_content helper."""

    def test_content_under_limit_returns_single_chunk(self) -> None:
        from agent.memory.extract import _split_content

        content = "short content well under the limit"
        assert _split_content(content, 100) == [content]

    def test_content_over_limit_splits_on_paragraph_boundary(self) -> None:
        from agent.memory.extract import _split_content

        para1 = "A" * 20
        para2 = "B" * 20
        content = f"{para1}\n\n{para2}"
        result = _split_content(content, 25)
        assert result == [para1, para2]

    def test_single_paragraph_exceeding_limit_hard_cuts(self) -> None:
        from agent.memory.extract import _split_content

        content = "x" * 55
        max_chars = 20
        result = _split_content(content, max_chars)
        assert all(len(chunk) <= max_chars for chunk in result)
        assert "".join(result) == content
        assert len(result) == -(-len(content) // max_chars)  # ceil division

    def test_max_chars_zero_or_negative_disables_splitting(self) -> None:
        from agent.memory.extract import _split_content

        content = "z" * 1000
        assert _split_content(content, 0) == [content]
        assert _split_content(content, -5) == [content]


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
        assert event.entities == ["SECRET"]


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
