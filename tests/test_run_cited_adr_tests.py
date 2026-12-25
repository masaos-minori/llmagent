#!/usr/bin/env python3
"""Tests for .github/run_cited_adr_tests.py — the CI helper that runs the
pytest node ids cited in the ADR Invariant Verification Matrix (GV-012).

The helper lives outside ``tools/``/``scripts/`` so it is not covered by the
repo's tool linters; these tests pin its two pure behaviors: citation
extraction (dedup + ordering) and per-node-id outcome classification.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

import pytest

_HELPER_PATH = (
    Path(__file__).resolve().parent.parent / ".github" / "run_cited_adr_tests.py"
)
_REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_helper() -> Any:
    spec = importlib.util.spec_from_file_location("run_cited_adr_tests", _HELPER_PATH)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def helper() -> Any:
    return _load_helper()


def _fake_run(side_effect: Any) -> Any:
    """Return a stand-in for ``_run_pytest`` mapping arg-lists to ``(exit code, output)``."""

    def _run(args: list[str]) -> tuple[int, str]:
        return int(side_effect(args)), ""

    return _run


class TestExtractCitedNodeIds:
    def test_returns_file_and_node_id_pairs(self, helper: Any) -> None:
        lines = [
            "| INV-01 | desc | Unit Test | CI | Blocking | Confirmed (`tests/a/test_a.py::test_one`, passing) |"
        ]
        assert helper.extract_cited_node_ids(lines) == [
            ("tests/a/test_a.py", "test_one")
        ]

    def test_deduplicates_while_preserving_first_seen_order(self, helper: Any) -> None:
        lines = [
            "| INV-01 | a | | | | (`tests/a/x.py::t1`, x)",
            "| INV-02 | b | | | | (`tests/a/x.py::t1`, x) (`tests/b/y.py::t2`, y)",
        ]
        assert helper.extract_cited_node_ids(lines) == [
            ("tests/a/x.py", "t1"),
            ("tests/b/y.py", "t2"),
        ]

    def test_ignores_lines_without_citations(self, helper: Any) -> None:
        assert helper.extract_cited_node_ids(["no citations here", ""]) == []

    def test_requires_py_separator_not_bare_code_ref(self, helper: Any) -> None:
        # A bare code reference like `config_loader.py` (no ::) must not match.
        lines = ["| INV-01 | a | | | | (`config_loader.py`, x) |"]
        assert helper.extract_cited_node_ids(lines) == []


class TestEvaluateCitation:
    def test_passing_exit_is_ok(
        self, helper: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(helper, "_run_pytest", _fake_run(lambda _args: 0))
        ok, reason = helper.evaluate_citation("tests/a/x.py", "t1")
        assert ok is True
        assert reason == "passed"

    def test_failing_exit_is_not_ok(
        self, helper: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(helper, "_run_pytest", _fake_run(lambda _args: 1))
        ok, reason = helper.evaluate_citation("tests/a/x.py", "t1")
        assert ok is False
        assert reason == "failed"

    def test_no_tests_collected_but_node_exists_is_intentional(
        self, helper: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Exit 5 on the gated run (nothing ran) but the node resolves under a
        # marker-less collect-only -> integration-only citation, intentional.
        monkeypatch.setattr(
            helper,
            "_run_pytest",
            _fake_run(lambda args: 0 if "--collect-only" in args else 5),
        )
        ok, reason = helper.evaluate_citation("tests/a/x.py", "t1")
        assert ok is True
        assert reason == "integration-deselected"

    def test_no_tests_collected_and_node_missing_fails(
        self, helper: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Exit 5 on both the gated run and the collect-only -> missing citation.
        monkeypatch.setattr(helper, "_run_pytest", _fake_run(lambda _args: 5))
        ok, reason = helper.evaluate_citation("tests/a/x.py", "t1")
        assert ok is False
        assert reason == "missing"

    def test_usage_error_fails(
        self, helper: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(helper, "_run_pytest", _fake_run(lambda _args: 4))
        ok, reason = helper.evaluate_citation("tests/a/x.py", "t1")
        assert ok is False
        assert reason == "pytest-exit-4"


class TestRealMatrixRegression:
    def test_all_cited_files_exist_on_disk(self, helper: Any) -> None:
        lines = helper.ADR_INDEX.read_text(encoding="utf-8").splitlines()
        cited = helper.extract_cited_node_ids(lines)
        assert cited, "matrix should cite at least one node id"
        for file_part, _node_id in cited:
            assert (_REPO_ROOT / file_part).is_file(), (
                f"cited file missing: {file_part}"
            )

    def test_matrix_has_expected_unique_citation_count(self, helper: Any) -> None:
        # Pins the matrix size; a drift that adds/removes citations fails here.
        # 49 after 2026-11-10: the ADR-010 verification rows and the ADR-004 marker-guard
        # citation left the matrix when ADR-010 was withdrawn (adrrev003); earlier,
        # ADR-014 INV-02 gained its second counting-test citation.
        # 51 after 2026-11-12: the ADR-004 INV-14 row cites the registry loader's
        # unknown-component test and the unmocked startup-abort tests.
        # 52 after 2026-11-19: the ADR-014 INV-03 row became an automated gate citing
        # tests/agent/test_orchestrator.py::TestNoServerSideSafetyReimplementation (ADR-014
        # Manual Review -> Unit Test, adrchk003 row 31).
        # 70 after 2026-11-20: the ADR-016 and ADR-017 rows entered the matrix, the
        # ADR-003 INV-03 row became Partial with cited evidence, and the ADR-007 and
        # ADR-012 rows gained their own citations (adrchk013 Plan step 4, procedure 03).
        # 76 after 2026-11-23: the rows restored to Blocking by gov006 cite the tests added
        # by its procedures 01 to 06 — ADR-001 INV-02, ADR-002 INV-03, ADR-003 INV-04 and
        # INV-07, and ADR-012 INV-04 (six new node ids).
        # 75 after 2026-11-24: the ADR-006 INV-02 row lost its JSONL converse citation
        # tests/eventbus/test_eventbus_publish_contract.py::TestPublishContract::
        # test_publish_succeeds_if_jsonl_append_fails when the SQLite-only amendment rewrote
        # the row (adrdoc001, commit 5aea6013e; the pin update was missed in that commit).
        # 91 after 2026-11-29: adrr003 procedure 20261128-174125_02 registered the ADR-013
        # INV-01, INV-03, INV-04, INV-05 and INV-06 matrix rows (16 newly cited node ids).
        # 104 after 2026-11-29: adrr004 procedure 20261129-075743_18 turned the ADR-006
        # INV-19 to INV-22 rows Confirmed with retention, replay-floor, and health citations
        # (13 newly counted node ids).
        # 107 after 2026-11-29: adrr005 procedures 20261129-132519_08 turned the ADR-006
        # INV-18 row Confirmed and the ADR-008 INV-22 row Partial with the new no-JSONL tests
        # (3 newly counted node ids; the guard-test citation is deduplicated across the rows).
        # 110 after 2026-11-29: adrr013 procedure 20261129-193507_01 turned the ADR-002 INV-04
        # row Blocking / Partial with the three config-isolation boundary-test node ids
        # (3 newly counted node ids).
        # 114 after 2026-11-30: adrr008 procedure 20261130-075437_05 registered the ADR-009 INV-05,
        # INV-06, INV-08 and INV-11 rows with the four new chunk-splitter, ingester, and fts-sync node
        # ids (4 newly counted node ids; the node cited by both the INV-05 and INV-08 rows is
        # deduplicated).
        # 119 after 2026-11-30: adrr009 procedure 20261130-091329_04 turned the ADR-008 INV-19 row into
        # six-store Partial coverage citing five MDQ fixtures in tests/tools/test_check_db_separation.py
        # (5 newly counted node ids; test_live_repository_has_no_violations is deduplicated).
        # 122 after 2026-12-01: adrr018 procedure 20261130-210826_05 extended the ADR-012
        # INV-01, INV-02, INV-03 row with the HEAD-destination cases for git_add/git_commit
        # (3 newly counted node ids).
        # 125 after 2026-12-03: amem004 procedure 20261202-223503_11 extended the ADR-006 INV-19 row
        # with the bounds, lifecycle-stability, and TTL non-decommission node ids
        # (3 newly counted node ids).
        # 129 after 2026-12-03: amem005 procedures 20261203-102752_26 and 20261203-102752_01 turned
        # the ADR-008 INV-21 row Partial with the state-aware retention contract tests
        # (4 newly counted node ids).
        # 130 after 2026-12-04: amem006 procedure 20261203-171742_45 turned the ADR-008 INV-23 row
        # Confirmed with the capacity policy invariant citation
        # (1 newly counted node id).
        # 137 after 2026-12-10: memc006 procedure 20261210-085517_06 replaced the stale evidence claims
        # on the ADR-008 INV-21 and INV-22 rows with the Episodic table-ownership pair, the two
        # backup-recovery cases, the vector-disabled lifecycle case and the two retired-name scan cases
        # (7 newly counted node ids; the two EventBus publish cases the INV-22 row now names are
        # deduplicated against the ADR-006 INV-18 row that already cites them).
        # 139 after 2026-12-24: the ADR follow-up review (commit 700304617) added the two qualified
        # dedup and audit table access cases in tests/tools/test_check_db_separation.py.
        # 143 after 2026-12-24: the ADR directory review (commit 8ee905ac6) added four
        # token-redaction cases.
        # 145 after 2026-12-25: the ADR-008 amendment (commit fbc6c071a, adramd001) added the two
        # memory-model cases in tests/db/test_session_vector_mode.py.
        lines = helper.ADR_INDEX.read_text(encoding="utf-8").splitlines()
        assert len(helper.extract_cited_node_ids(lines)) == 145
