"""tests/mcp_servers/test_audit_reconciler.py — Audit-backed reconciler: the four outcomes, the unverifiable cases, the no-replay guard, the key hash, and the registration helper.

Rows are stand-in dicts shaped like the query reply, so the tests read the reply
contract, not the store. `run_command` is stubbed, so no socket is opened, and the
control-API cases follow the registration pattern of
`tests/mcp_servers/test_call_state_api.py` and assert the ledger is not written
(REQ-002, REQ-003, REQ-004; AC-1, AC-2, AC-5, AC-6).
"""

from __future__ import annotations

import hashlib
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from audit_store import maintenance_protocol as protocol
from audit_store.maintenance_cli import MaintenanceUnreachableError
from mcp_servers import audit_reconciler as mod
from mcp_servers import control_api
from mcp_servers.audit import idempotency_key_hash
from shared.mcp_call_state_contract import ReconcileEvidence
from shared.mcp_dedup import DedupStore, DedupStoreConfig, open_dedup_store

TOOL_NAME = "file_write"
CALL_KEY = "call-1"
ARGS_HASH = "abcdef1234567890"
SNAPSHOT = {"file_write": "snapshot-value-not-in-any-response"}
OWNER = "owner-1"
_PAST = time.time() - 120.0


def row(**overrides: object) -> dict[str, Any]:
    """One reply row built from the reply contract field set, outcome fields included."""
    base: dict[str, Any] = {name: "" for name in protocol.QUERY_ROW_FIELDS}
    base.update(
        {
            "event_type": "mcp_tool_exec",
            "event_seq": 7,
            "outcome": "ok",
            "write_outcome": "applied",
        }
    )
    base.update(overrides)
    return base


def stub_reply(rows: list[dict[str, Any]], truncated: bool = False) -> dict[str, Any]:
    """A reply in the shape `run_command` returns for the query kind."""
    return {
        "ok": True,
        "kind": protocol.KIND_QUERY,
        "rows": rows,
        "truncated": truncated,
    }


def _spy(monkeypatch: Any, reply: dict[str, Any] | Exception, calls: list[Any]) -> None:
    """Stub `run_command`; the spy records the request or raises the failure."""

    def fake(request: Any, **kwargs: Any) -> dict[str, Any]:
        calls.append(request)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(mod, "run_command", fake)


def _expected_digest(seqs: list[int]) -> str:
    """The digest rule: sha256 hex of the comma-joined sorted `event_seq` values."""
    joined = ",".join(str(seq) for seq in sorted(seqs))
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def _lookup(key: str) -> float | None:
    return _PAST


def _ambiguous_rows() -> list[dict[str, Any]]:
    """Two completion rows that disagree on whether the write landed."""
    return [row(), row(event_seq=8, write_outcome="confirmed_not_applied")]


def _store(tmp_path: Path) -> DedupStore:
    """A tmp_path ledger with the registry and the policy map reset; one row is seeded by the test."""
    control_api.clear_reconcilers()
    control_api.configure_reconciliation_policies([])
    config = DedupStoreConfig(
        db_path=str(tmp_path / "reconciler_test.sqlite"),
        lease_seconds=1,
        max_attempts=3,
    )
    return open_dedup_store(config)


def _seed(store: DedupStore, key: str, tool_name: str = TOOL_NAME) -> None:
    # A lease of one second against a past acquisition is expired, so the reconcile
    # path is reached without a lease refusal.
    store.try_acquire_execution(
        key, tool_name, ARGS_HASH, SNAPSHOT, OWNER, now_epoch=_PAST
    )


class _StubReconciler:
    """Fixed-outcome reconciler registered through the registry seam."""

    def __init__(self, outcome: str) -> None:
        self._outcome = outcome

    def reconcile(
        self, tool_name: str, call_key: str, snapshot: Mapping[str, str]
    ) -> ReconcileEvidence:
        return ReconcileEvidence(outcome=self._outcome, digest="stub-digest")


class TestOutcomes:
    def test_completion_row_with_an_applied_outcome_is_evidence_found(
        self, monkeypatch: Any
    ) -> None:
        _spy(monkeypatch, stub_reply([row()]), [])
        evidence = mod.AuditReconciler(_lookup).reconcile(TOOL_NAME, CALL_KEY, SNAPSHOT)
        assert evidence.outcome == "evidence_found"
        assert evidence.digest == _expected_digest([7])

    def test_completion_rows_that_disagree_are_ambiguous(
        self, monkeypatch: Any
    ) -> None:
        _spy(monkeypatch, stub_reply(_ambiguous_rows()), [])
        evidence = mod.AuditReconciler(_lookup).reconcile(TOOL_NAME, CALL_KEY, SNAPSHOT)
        assert evidence.outcome == "ambiguous"
        assert evidence.digest == _expected_digest([7, 8])

    def test_intent_row_only_is_no_evidence(self, monkeypatch: Any) -> None:
        _spy(monkeypatch, stub_reply([row(event_seq=5, outcome="allowed")]), [])
        evidence = mod.AuditReconciler(_lookup).reconcile(TOOL_NAME, CALL_KEY, SNAPSHOT)
        assert evidence.outcome == "no_evidence"
        assert evidence.digest == _expected_digest([5])

    def test_no_rows_is_no_evidence(self, monkeypatch: Any) -> None:
        _spy(monkeypatch, stub_reply([]), [])
        evidence = mod.AuditReconciler(_lookup).reconcile(TOOL_NAME, CALL_KEY, SNAPSHOT)
        assert evidence.outcome == "no_evidence"
        assert evidence.digest == _expected_digest([])

    def test_intent_is_told_apart_by_event_type_and_allowed(
        self, monkeypatch: Any
    ) -> None:
        # The documented intent definition names intent event types; a row outside them
        # with outcome `allowed` is a completion row the table names no case for.
        _spy(
            monkeypatch,
            stub_reply([row(event_type="tool_exec", event_seq=5, outcome="allowed")]),
            [],
        )
        evidence = mod.AuditReconciler(_lookup).reconcile(TOOL_NAME, CALL_KEY, SNAPSHOT)
        assert evidence.outcome == "no_evidence"
        _spy(
            monkeypatch,
            stub_reply([row(event_type="maintenance_op", outcome="allowed")]),
            [],
        )
        evidence = mod.AuditReconciler(_lookup).reconcile(TOOL_NAME, CALL_KEY, SNAPSHOT)
        assert evidence.outcome == "unverifiable"

    def test_rows_the_table_does_not_name_are_unverifiable(
        self, monkeypatch: Any
    ) -> None:
        for overrides in (
            {"outcome": "error"},
            {"write_outcome": "outcome_unknown"},
            {"write_outcome": "applied_audit_failed"},
            {"write_outcome": "confirmed_not_applied"},  # agrees on not landed alone
        ):
            _spy(monkeypatch, stub_reply([row(**overrides)]), [])
            evidence = mod.AuditReconciler(_lookup).reconcile(
                TOOL_NAME, CALL_KEY, SNAPSHOT
            )
            assert evidence.outcome == "unverifiable"


class TestUnverifiable:
    def test_unreachable_writer_is_unverifiable(self, monkeypatch: Any) -> None:
        _spy(monkeypatch, MaintenanceUnreachableError("socket cannot be reached"), [])
        evidence = mod.AuditReconciler(_lookup).reconcile(TOOL_NAME, CALL_KEY, SNAPSHOT)
        assert evidence.outcome == "unverifiable"

    def test_a_refused_query_reply_is_unverifiable(self, monkeypatch: Any) -> None:
        _spy(monkeypatch, {"ok": False, "error": "bad_request"}, [])
        evidence = mod.AuditReconciler(_lookup).reconcile(TOOL_NAME, CALL_KEY, SNAPSHOT)
        assert evidence.outcome == "unverifiable"

    def test_a_period_beyond_the_query_bound_is_unverifiable(
        self, monkeypatch: Any
    ) -> None:
        _spy(monkeypatch, protocol.ProtocolError("period beyond the query bound"), [])
        evidence = mod.AuditReconciler(_lookup).reconcile(TOOL_NAME, CALL_KEY, SNAPSHOT)
        assert evidence.outcome == "unverifiable"

    def test_a_truncated_reply_is_unverifiable(self, monkeypatch: Any) -> None:
        _spy(monkeypatch, stub_reply([row()], truncated=True), [])
        evidence = mod.AuditReconciler(_lookup).reconcile(TOOL_NAME, CALL_KEY, SNAPSHOT)
        assert evidence.outcome == "unverifiable"

    def test_an_unknown_creation_time_is_unverifiable_before_the_socket(self) -> None:
        # The period cannot be built, so the module never reaches the socket.
        evidence = mod.AuditReconciler(lambda key: None).reconcile(
            TOOL_NAME, CALL_KEY, SNAPSHOT
        )
        assert evidence.outcome == "unverifiable"
        assert evidence.digest == _expected_digest([])


class TestKeyHashAgreement:
    def test_the_filter_value_is_the_stored_call_key_hash(
        self, monkeypatch: Any
    ) -> None:
        calls: list[Any] = []
        _spy(monkeypatch, stub_reply([]), calls)
        mod.AuditReconciler(_lookup).reconcile(TOOL_NAME, CALL_KEY, SNAPSHOT)
        request = calls[0]
        assert request.arguments["filter_column"] == "idempotency_key_hash"
        # The ledger key and the audit `idempotency_key` are the same header value, so the
        # ledger key hashed equals the stored hash (UNK-03).
        assert request.arguments["filter_value"] == idempotency_key_hash(CALL_KEY)
        assert hashlib.sha256(
            CALL_KEY.encode("utf-8")
        ).hexdigest() == idempotency_key_hash(CALL_KEY)


class TestNoReplay:
    def test_the_run_reaches_only_the_lookup_and_the_query(
        self, monkeypatch: Any, tmp_path: Path
    ) -> None:
        store = _store(tmp_path)
        _seed(store, CALL_KEY)
        before = store.get_execution(CALL_KEY)
        interactions: list[str] = []
        calls: list[Any] = []

        def lookup(key: str) -> float | None:
            interactions.append("lookup")
            return _PAST

        def fake(request: Any, **kwargs: Any) -> dict[str, Any]:
            calls.append(request)
            return stub_reply(_ambiguous_rows())

        monkeypatch.setattr(mod, "run_command", fake)
        control_api.register_reconciler(TOOL_NAME, mod.AuditReconciler(lookup))
        _status, payload = control_api.build_reconcile(store, CALL_KEY)

        # No tool handler is called: the only recorded interactions are the lookup and the
        # query, and the query is the only record the run causes (its own `maintenance_op`
        # record inside the Writer in production). The ledger row is not written.
        assert interactions == ["lookup"]
        assert len(calls) == 1
        assert calls[0].kind == protocol.KIND_QUERY
        assert payload["outcome"] == "ambiguous"
        assert payload["evidence_digest"] == _expected_digest([7, 8])
        assert store.get_execution(CALL_KEY) == before


class TestRegistrationHelper:
    def _entry(self, name: str, policy: str) -> dict[str, str]:
        return {"name": name, "reconciliation_policy": policy}

    def test_declared_policy_tools_are_registered(
        self, monkeypatch: Any, tmp_path: Path
    ) -> None:
        store = _store(tmp_path)
        _seed(store, "call-git", tool_name="git")
        _spy(monkeypatch, stub_reply(_ambiguous_rows()), [])
        registered = mod.register_audit_reconcilers(
            [
                self._entry("git", "local_state"),
                self._entry("github", "external_state"),
            ],
            _lookup,
        )
        assert registered == 2
        assert sorted(control_api.reconciled_tools()) == ["git", "github"]
        _status, payload = control_api.build_reconcile(store, "call-git")
        # The registered entry is the audit reconciler: its answer is the classified rows,
        # not a fixed digest.
        assert payload["outcome"] == "ambiguous"
        assert payload["evidence_digest"] == _expected_digest([7, 8])

    def test_skips_a_tool_already_registered(
        self, monkeypatch: Any, tmp_path: Path
    ) -> None:
        store = _store(tmp_path)
        _seed(store, CALL_KEY)
        control_api.register_reconciler(TOOL_NAME, _StubReconciler("ambiguous"))
        _spy(monkeypatch, stub_reply(_ambiguous_rows()), [])
        registered = mod.register_audit_reconcilers(
            [self._entry(TOOL_NAME, "local_state")], _lookup
        )
        assert registered == 0
        _status, payload = control_api.build_reconcile(store, CALL_KEY)
        # The dispatch reconciler's registration stays in place.
        assert payload["evidence_digest"] == "stub-digest"
        row_after = store.get_execution(CALL_KEY)
        assert row_after is not None
        assert row_after.status == "pending"

    def test_skips_a_tool_declared_not_required(
        self, monkeypatch: Any, tmp_path: Path
    ) -> None:
        store = _store(tmp_path)
        _seed(store, CALL_KEY)
        _spy(monkeypatch, stub_reply(_ambiguous_rows()), [])
        registered = mod.register_audit_reconcilers(
            [
                self._entry(TOOL_NAME, "not_required"),
                {"reconciliation_policy": "local_state"},
            ],
            _lookup,
        )
        assert registered == 0
        # The helper's contract is the registry: a tool declared `not_required` is not
        # registered, so the reconcile path never sees an audit reconciler for it.
        assert control_api.reconciled_tools() == []
