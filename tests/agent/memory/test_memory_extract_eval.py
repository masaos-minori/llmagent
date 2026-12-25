"""Precision and recall of rule-based event extraction over a labelled set.

Requirement source:
`issues/done/20261224-211817_ltm005_memory-extraction-false-positives.md`.

Baseline on this set before the sentence filter: precision 0.49, recall 1.00 (first 39 cases). The held-out cases
were added after the rules; 11 of 13 matched on their first run.
"""

from __future__ import annotations

import pytest
from agent.memory.enums import EventType
from agent.memory.extract import _classify_event_type
from agent.memory.statement_filter import authored_text

pytestmark = pytest.mark.contract

_BASELINE_RECALL = 1.0

F = EventType.FAILURE
R = EventType.RESOLUTION
V = EventType.REVIEW_FINDING
IR = EventType.INVESTIGATION_RESULT
W = EventType.WORK_RESULT
D = EventType.DECISION_HISTORY

CASES: list[tuple[str, set[EventType]]] = [
    # positive
    ("The nightly job failed with a timeout.", {F}),
    ("I fixed the deadlock in the writer.", {R, F}),
    ("We decided to keep SQLite for the session store.", {D}),
    ("I investigated the logs and confirmed the leak.", {IR}),
    ("Implemented the retention rule and added tests.", {W}),
    ("Review finding: the guard is inconsistent.", {V}),
    ("I suggest renaming it; the current name is a typo.", {V}),
    ("We could not fix the error yesterday.", {F}),
    ("The crash happens on startup, but I have not found why.", {F}),
    ("Not only did the job fail, it also raised an exception.", {F}),
    ("夜間ジョブがタイムアウトで失敗しました。", {F}),
    ("原因を特定して修正しました。", {R}),
    ("ログを調査して競合を確認しました。", {IR}),
    ("保持ルールを実装してテストを追加しました。", {W}),
    ("方針として SQLite を選択しました。", {D}),
    ("レビュー指摘: 条件が誤りです。", {V}),
    ("エラーが直らないままです。", {F}),
    # negation
    ("No error was raised during the run.", set()),
    ("The job did not crash this time.", set()),
    ("It never failed again.", set()),
    ("The service no longer fails on startup.", set()),
    ("起動時にエラーは出ませんでした。", set()),
    ("失敗はありません。", set()),
    ("クラッシュしなかった。", set()),
    # question
    ("Did the job fail last night?", set()),
    ("Is there a bug in the parser?", set()),
    ("エラーは出ていますか？", set()),
    ("修正しましたか。", set()),
    ("ログを確認してください。", set()),
    # proposal
    ("Let's refactor the retry loop tomorrow.", set()),
    ("We could add a cache for this.", set()),
    ("Maybe we should consider the other decision.", set()),
    ("I will investigate the timeout.", set()),
    ("キャッシュを追加しましょう。", set()),
    ("明日調査する予定です。", set()),
    ("修正することを提案します。", set()),
    # quoted output
    ("Here is the output:\n```\nerror: failed to start\n```\nThat is all.", set()),
    ("> Traceback: exception in worker\nPlease take a look at it.", set()),
    ("The tool printed this.\n```\nfatal error", set()),
    # held out: written after the rules, to judge them
    ("The build failed again after the merge.", {F}),
    ("We resolved the lock contention with a busy timeout.", {R}),
    ("I checked the config and found no problem.", {IR}),
    ("There was no timeout at all.", set()),
    ("Can you fix the bug?", set()),
    ("We should add retries.", set()),
    ("接続に失敗したため再試行を追加しました。", {F, W}),
    ("特に問題点はありません。", set()),
    ("タイムアウトは発生していません。", set()),
    ("この方法は理由があって選択しました。", {D}),
    ("The test is not failing, but the crash remains.", {F}),
    ("Updated the docs and completed the migration.", {W}),
    ("バグを直せませんでした。", {F}),
]


def test_precision_and_recall_meet_the_thresholds() -> None:
    tp = fp = fn = 0
    for text, expected in CASES:
        got = set(_classify_event_type(authored_text(text)))
        tp += len(got & expected)
        fp += len(got - expected)
        fn += len(expected - got)

    assert tp / (tp + fp) >= 0.80
    assert tp / (tp + fn) >= _BASELINE_RECALL


@pytest.mark.parametrize(
    "text",
    [
        "We could not fix the error yesterday.",
        "Not only did the job fail, it also raised an exception.",
    ],
)
def test_real_failures_are_not_read_as_negated(text: str) -> None:
    assert F in _classify_event_type(text)
