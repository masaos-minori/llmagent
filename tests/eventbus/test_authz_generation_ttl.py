"""tests/eventbus/test_authz_generation_ttl.py
EBAUTHGEN001 Phase 2: generation semantics, TTL expiry sweep, and restart
baseline audit. Deterministic under the injected clock — no wall-clock sleeps.
"""

from __future__ import annotations

import asyncio
import dataclasses
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from eventbus.auth import AuthzGeneration, current_generation
from eventbus.authz_ttl import authz_sweep_loop, sweep_expired_authorizations
from eventbus.config import authorization_baseline_hash
from fastapi.testclient import TestClient

from tests.eventbus.eventbus_helpers import (
    current_principals,
    eventbus_test_config,
    eventbus_test_tokens,
    injectable_clock,
    post_topics_authorization,
    reset_generation_state,  # noqa: F401 — fixture import for this module
)

TEST_TOKENS = eventbus_test_tokens()
ADMIN_AUTH = {"Authorization": f"Bearer {TEST_TOKENS['auth_token']}"}
CONSUMER_TOKEN = TEST_TOKENS["consumer_tokens"]["c1"]


@pytest.fixture()
def gen_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """Production-lifespan TestClient through the shared eventbus helpers."""
    from tests.eventbus.eventbus_helpers import make_eventbus_client

    with make_eventbus_client(tmp_path, monkeypatch) as client:
        yield client


def _require_generation() -> AuthzGeneration:
    generation = current_generation()
    assert generation is not None
    return generation


class TestGenerationSemantics:
    def test_generation_monotonicity(self, gen_client: TestClient) -> None:
        """REQ-001/AC-1: N effective updates publish strictly increasing
        generation numbers, one generation object per update."""
        seen = [_require_generation()]
        topics = ["ttl-t1", "ttl-t2", "ttl-t3"]
        for i, topic in enumerate(topics, start=1):
            resp = post_topics_authorization(
                gen_client,
                {"consumer_authorization": {"c1": topics[:i]}},
                headers=ADMIN_AUTH,
            )
            assert resp.status_code == 200
            assert resp.json()["changed"] is True
            after = _require_generation()
            assert after is not seen[-1]
            assert after.generation == seen[-1].generation + 1
            seen.append(after)
        numbers = [gen.generation for gen in seen]
        assert numbers == sorted(numbers)
        assert len(set(numbers)) == len(numbers)

    def test_snapshot_immutability(self, gen_client: TestClient) -> None:
        """REQ-001: the published AuthzGeneration is frozen; two reads return
        the identical object between publications."""
        gen = _require_generation()
        assert current_generation() is gen
        with pytest.raises(dataclasses.FrozenInstanceError):
            gen.generation = gen.generation + 1  # type: ignore[misc]  # — the assignment to a frozen dataclass field is the behavior under test
        with pytest.raises(dataclasses.FrozenInstanceError):
            gen.baseline_hash = "0" * 64  # type: ignore[misc]  # — the assignment to a frozen dataclass field is the behavior under test
        assert current_generation() is gen

    def test_racing_updates_publish_one_generation(
        self, gen_client: TestClient
    ) -> None:
        """REQ-002 at the generation-object level: a 409-rejected update leaves
        the in-force generation object untouched."""
        before = _require_generation()
        ok = post_topics_authorization(
            gen_client,
            {"consumer_authorization": {"c1": ["race-topic"]}},
            expected_generation=before.generation,
            headers=ADMIN_AUTH,
        )
        assert ok.status_code == 200
        published = _require_generation()
        conflict = post_topics_authorization(
            gen_client,
            {"consumer_authorization": {"c1": ["other-topic"]}},
            expected_generation=before.generation,
            headers=ADMIN_AUTH,
        )
        assert conflict.status_code == 409
        assert current_generation() is published


class TestTTLExpirySweep:
    def test_expiry_publishes_one_removal_generation(
        self, gen_client: TestClient
    ) -> None:
        """REQ-005/AC-2: injected clock past expiry -> exactly one new
        generation, the pair gone from grants, one ttl_expiry audit record."""
        from unittest.mock import patch

        before = _require_generation()
        resp = post_topics_authorization(
            gen_client,
            {"consumer_authorization": {"c1": ["ttl-topic"]}},
            ttl_seconds=3600,
            headers=ADMIN_AUTH,
        )
        assert resp.status_code == 200
        effective_at = resp.json()["effective_at"]
        granted = _require_generation()
        assert ("c1", "ttl-topic") in current_principals()[
            CONSUMER_TOKEN
        ].consumer_grants

        clock, advance = injectable_clock(start=effective_at)
        # Not yet expired: the sweep publishes nothing.
        assert sweep_expired_authorizations(gen_client.app, clock) is None
        assert current_generation() is granted

        advance(3601)
        with patch("eventbus.authz_ttl.log_authorization_change") as mock_log:
            new_gen = sweep_expired_authorizations(gen_client.app, clock)

        assert new_gen is not None
        assert current_generation() is new_gen
        assert new_gen.generation == granted.generation + 1
        assert ("c1", "ttl-topic") not in current_principals()[
            CONSUMER_TOKEN
        ].consumer_grants
        assert new_gen.expiries == frozenset()
        assert mock_log.call_count == 1
        call_args = mock_log.call_args
        assert call_args.kwargs["consumer_id"] == "system"
        assert call_args.kwargs["target"] == "ttl_expiry"
        assert call_args.kwargs["route"] == "ttl_sweep"
        assert call_args.kwargs["previous_generation"] == granted.generation
        assert call_args.kwargs["new_generation"] == new_gen.generation
        assert before.generation <= granted.generation

    def test_sweep_with_no_expired_pairs_publishes_nothing(
        self, gen_client: TestClient
    ) -> None:
        from unittest.mock import patch

        resp = post_topics_authorization(
            gen_client,
            {"consumer_authorization": {"c1": ["ttl-topic"]}},
            ttl_seconds=3600,
            headers=ADMIN_AUTH,
        )
        assert resp.status_code == 200
        granted = _require_generation()
        clock, _ = injectable_clock(start=resp.json()["effective_at"])
        with patch("eventbus.authz_ttl.log_authorization_change") as mock_log:
            assert sweep_expired_authorizations(gen_client.app, clock) is None
        assert mock_log.call_count == 0
        assert current_generation() is granted

    def test_sweep_aborts_on_concurrent_generation_bump(
        self,
        gen_client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
        reset_generation_state: None,  # noqa: F811 — pytest fixture injection
    ) -> None:
        """Plan Risk: a generation bump during the sweep aborts the cycle; no
        out-of-order publish, the bumped generation stays in force."""
        from unittest.mock import patch

        import eventbus.auth as auth_module

        granted = _require_generation()

        def _bump_then_build(config: Any) -> Any:
            # Simulate a concurrent admin publish while this cycle is building.
            auth_module.publish_generation(
                dataclasses.replace(granted, generation=granted.generation + 100)
            )
            return auth_module._build_principal_map(config)

        monkeypatch.setattr("eventbus.authz_ttl._build_principal_map", _bump_then_build)
        clock, advance = injectable_clock(start=granted.effective_at)
        # Register an already-pending expiry so the sweep reaches the build.
        resp = post_topics_authorization(
            gen_client,
            {"consumer_authorization": {"c1": ["ttl-topic"]}},
            ttl_seconds=3600,
            headers=ADMIN_AUTH,
        )
        assert resp.status_code == 200
        granted = _require_generation()
        advance(3601)
        with patch("eventbus.authz_ttl.log_authorization_change") as mock_log:
            result = sweep_expired_authorizations(gen_client.app, clock)

        assert result is None
        assert mock_log.call_count == 0
        bumped = _require_generation()
        assert bumped.generation == granted.generation + 100
        # The bump did not remove the grant: the sweep aborted before publishing.
        assert ("c1", "ttl-topic") in current_principals()[
            CONSUMER_TOKEN
        ].consumer_grants

    def test_failed_rebuild_keeps_generation_unchanged(
        self,
        gen_client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """REQ-001/AC-3: a failing principal build during removal aborts the
        cycle; number, config, principals, and hash are unchanged."""
        from eventbus import app as eb_app

        resp = post_topics_authorization(
            gen_client,
            {"consumer_authorization": {"c1": ["ttl-topic"]}},
            ttl_seconds=3600,
            headers=ADMIN_AUTH,
        )
        assert resp.status_code == 200
        granted = _require_generation()
        config_before = eb_app.app.state.config
        map_before = current_principals()

        def _boom(config: Any) -> Any:
            raise ValueError("principal build failed")

        monkeypatch.setattr("eventbus.authz_ttl._build_principal_map", _boom)
        clock, advance = injectable_clock(start=granted.effective_at)
        advance(3601)
        with pytest.raises(ValueError, match="principal build failed"):
            sweep_expired_authorizations(gen_client.app, clock)

        assert current_generation() is granted
        assert granted.generation == _require_generation().generation
        assert granted.baseline_hash == _require_generation().baseline_hash
        assert eb_app.app.state.config is config_before
        assert current_principals() is map_before

    def test_carried_over_pair_keeps_expiry(self, gen_client: TestClient) -> None:
        """A pair an update carries over keeps its expiry; ttl_seconds applies
        only to the pairs that update newly grants."""
        first = post_topics_authorization(
            gen_client,
            {"consumer_authorization": {"c1": ["keep-a"]}},
            ttl_seconds=3600,
            headers=ADMIN_AUTH,
        )
        assert first.status_code == 200
        granted = _require_generation()
        (expiry_entry,) = granted.expiries
        assert expiry_entry[:2] == ("c1", "keep-a")

        second = post_topics_authorization(
            gen_client,
            {"consumer_authorization": {"c1": ["keep-a", "keep-b"]}},
            headers=ADMIN_AUTH,
        )
        assert second.status_code == 200
        updated = _require_generation()
        assert updated.generation == granted.generation + 1
        assert updated.expiries == frozenset({expiry_entry})
        assert ("c1", "keep-b") in current_principals()[CONSUMER_TOKEN].consumer_grants


class TestTTLExpiryIsNotDecommission:
    """ADR-006 Decision Detail 18: TTL expiry is not a retention-participant
    decommission."""

    def test_expiry_leaves_the_participant_row_unchanged(
        self, gen_client: TestClient
    ) -> None:
        """The grant leaves the in-force generation; the participant row stays as
        registered, with no transition to `decommissioned`."""
        from eventbus import app as eb_app

        db = eb_app.app.state.db
        db.execute(
            "INSERT INTO retention_participants "
            "(consumer_id, status, registered_at, updated_at) "
            "VALUES (?, 'active', ?, ?)",
            ("c1", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
        )
        db.commit()

        def row() -> tuple[Any, ...]:
            return tuple(
                db.execute(
                    "SELECT status, registered_at, updated_at "
                    "FROM retention_participants WHERE consumer_id = ?",
                    ("c1",),
                ).fetchone()
            )

        before = row()

        resp = post_topics_authorization(
            gen_client,
            {"consumer_authorization": {"c1": ["ttl-topic"]}},
            ttl_seconds=3600,
            headers=ADMIN_AUTH,
        )
        assert resp.status_code == 200
        clock, advance = injectable_clock(start=resp.json()["effective_at"])
        advance(3601)
        expired = sweep_expired_authorizations(gen_client.app, clock)

        # The expiry did run: the grant is gone from the in-force generation.
        assert expired is not None
        assert ("c1", "ttl-topic") not in current_principals()[
            CONSUMER_TOKEN
        ].consumer_grants
        # The participant set is untouched by it.
        assert row() == before
        assert row()[0] == "active"
        assert (
            db.execute("SELECT COUNT(*) FROM retention_participants").fetchone()[0] == 1
        )


class TestRestartBaselineAudit:
    def test_startup_emits_one_authz_baseline_record(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """REQ-006/AC-4: each lifespan startup emits one authz_baseline audit
        record carrying the loaded baseline hash; state is baseline-only."""
        from unittest.mock import patch

        from eventbus import app as eb_app

        cfg = eventbus_test_config(tmp_path)
        monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
        schema_path = (
            Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
        )
        monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

        with patch("eventbus.app.log_privileged_action") as mock_log:
            with TestClient(eb_app.app):
                pass
            startup_records = [
                call
                for call in mock_log.call_args_list
                if call.kwargs.get("target") == "authz_baseline"
            ]
            assert len(startup_records) == 1
            record = startup_records[0].kwargs
            assert record["consumer_id"] == "system"
            assert record["route"] == "startup"
            assert record["request_id"] == ""
            baseline_hash = authorization_baseline_hash(cfg)
            assert record["detail"] == (
                f"baseline_hash:{baseline_hash};runtime_overrides:removed"
            )

            # Second startup: baseline-only state again, one record per startup.
            with TestClient(eb_app.app):
                pass
            startup_records = [
                call
                for call in mock_log.call_args_list
                if call.kwargs.get("target") == "authz_baseline"
            ]
            assert len(startup_records) == 2
            gen = _require_generation()
            assert gen.baseline_hash == authorization_baseline_hash(cfg)
            assert gen.expiries == frozenset()

    def test_runtime_only_removal_is_restored_by_restart(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The sweep changes runtime state only: a pair the TOML baseline lists,
        removed and re-granted with a TTL, is gone after expiry and returns
        with the baseline when the application restarts."""
        from eventbus import app as eb_app

        cfg = eventbus_test_config(tmp_path)
        monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
        schema_path = (
            Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
        )
        monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)
        baseline_pair = ("c1", "t")
        assert baseline_pair[1] in cfg.consumer_authorization[baseline_pair[0]]

        with TestClient(eb_app.app) as client:
            removed = post_topics_authorization(
                client,
                {"consumer_authorization": {"c1": ["restore-other"]}},
                headers=ADMIN_AUTH,
            )
            assert removed.status_code == 200
            granted = post_topics_authorization(
                client,
                {"consumer_authorization": {"c1": ["restore-other", "t"]}},
                ttl_seconds=3600,
                headers=ADMIN_AUTH,
            )
            assert granted.status_code == 200
            clock, advance = injectable_clock(start=granted.json()["effective_at"])
            advance(3601)
            assert sweep_expired_authorizations(client.app, clock) is not None

            grants = current_principals()[CONSUMER_TOKEN].consumer_grants
            assert baseline_pair not in grants
            assert ("c1", "restore-other") in grants
            assert "t" in cfg.consumer_authorization["c1"]

        with TestClient(eb_app.app):
            gen = _require_generation()
            grants = current_principals()[CONSUMER_TOKEN].consumer_grants
            assert baseline_pair in grants
            assert ("c1", "restore-other") not in grants
            assert gen.expiries == frozenset()


class TestBaselineHashInvariance:
    def test_permuted_pair_sets_hash_equal(self, tmp_path: Path) -> None:
        """Plan Risk: the baseline hash is invariant to pair ordering in the mapping."""
        base = eventbus_test_config(tmp_path)

        cfg_a = dataclasses.replace(
            base,
            consumer_authorization={"c1": ["t1", "t2"]},
        )
        cfg_b = dataclasses.replace(
            base,
            consumer_authorization={"c1": ["t2", "t1"]},
        )
        cfg_c = dataclasses.replace(
            base,
            consumer_authorization={"c1": ["t1", "t2"]},
        )
        assert authorization_baseline_hash(cfg_a) == authorization_baseline_hash(cfg_b)
        assert authorization_baseline_hash(cfg_a) == authorization_baseline_hash(cfg_c)

    def test_ttl_expiries_do_not_change_baseline_hash(
        self, gen_client: TestClient
    ) -> None:
        """The baseline hash covers the pairs only: the same pairs hash alike
        whether the generation carries expiries or none."""
        mapping = {"c1": ["hash-topic"]}
        with_ttl = post_topics_authorization(
            gen_client,
            {"consumer_authorization": mapping},
            ttl_seconds=3600,
            headers=ADMIN_AUTH,
        )
        assert with_ttl.status_code == 200
        ttl_generation = _require_generation()
        assert ttl_generation.expiries

        for step in ({"c1": ["other-topic"]}, mapping):
            resp = post_topics_authorization(
                gen_client, {"consumer_authorization": step}, headers=ADMIN_AUTH
            )
            assert resp.status_code == 200
        plain_generation = _require_generation()
        assert plain_generation.expiries == frozenset()
        assert plain_generation.baseline_hash == ttl_generation.baseline_hash


class TestSweepLoopState:
    @staticmethod
    def _run_one_cycle(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sweep: Any
    ) -> Any:
        """Run authz_sweep_loop for exactly one cycle and return its app state."""
        app = SimpleNamespace(
            state=SimpleNamespace(config=eventbus_test_config(tmp_path))
        )

        async def _end_after_one_cycle(_seconds: float) -> None:
            raise asyncio.CancelledError

        monkeypatch.setattr("eventbus.authz_ttl.sweep_expired_authorizations", sweep)
        monkeypatch.setattr("eventbus.authz_ttl.asyncio.sleep", _end_after_one_cycle)
        with pytest.raises(asyncio.CancelledError):
            asyncio.run(authz_sweep_loop(app))
        return app.state

    def test_sweep_loop_records_ok_result_and_time(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        state = self._run_one_cycle(tmp_path, monkeypatch, lambda app, clock=None: None)

        assert state.last_authz_sweep_result == "ok"
        assert state.last_authz_sweep_time.endswith("Z")

    def test_sweep_loop_records_failed_result_on_oserror(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def _failing(app: Any, clock: Any = None) -> None:
            raise OSError("disk unavailable")

        state = self._run_one_cycle(tmp_path, monkeypatch, _failing)

        assert state.last_authz_sweep_result == "failed"
        assert state.last_authz_sweep_time.endswith("Z")


def test_sweep_audit_record_uses_internal_identifier(gen_client: TestClient) -> None:
    """T-013 (REQ-007/AC-005): the TTL sweep's audit record names the non-route
    internal identifier `ttl_sweep`, which no committed route entry can match."""
    from unittest.mock import patch

    resp = post_topics_authorization(
        gen_client,
        {"consumer_authorization": {"c1": ["ttl-identifier-topic"]}},
        ttl_seconds=3600,
        headers=ADMIN_AUTH,
    )
    assert resp.status_code == 200
    granted = _require_generation()
    clock, advance = injectable_clock(start=resp.json()["effective_at"])
    advance(3601)
    with patch("eventbus.authz_ttl.log_authorization_change") as mock_log:
        swept = sweep_expired_authorizations(gen_client.app, clock)

    assert swept is not None
    assert swept.generation == granted.generation + 1
    assert mock_log.call_count == 1
    route = mock_log.call_args.kwargs["route"]
    assert route == "ttl_sweep"

    # The identifier is not a route: every committed route-manifest key is a
    # registered path template, so the sweep record can never be read as one.
    import tools.generate_reference_table as grt

    committed = grt.load_manifest("eventbus_route_roles", grt.MANIFEST_DIR)
    assert committed is not None
    assert route not in {entry["route"] for entry in committed["entries"]}


class TestPublishIfCurrent:
    """REQ-001: `publish_generation_if_current` publishes only while `expected` is
    the generation in force."""

    def test_matching_expected_publishes_and_returns_true(
        self,
        gen_client: TestClient,
        reset_generation_state: None,  # noqa: F811 — pytest fixture injection
    ) -> None:
        from eventbus import auth as auth_module

        current = _require_generation()
        candidate = dataclasses.replace(current, generation=current.generation + 1)
        assert auth_module.publish_generation_if_current(current, candidate) is True
        published = _require_generation()
        assert published is candidate
        assert published.generation == current.generation + 1

    def test_stale_expected_publishes_nothing_and_returns_false(
        self,
        gen_client: TestClient,
        reset_generation_state: None,  # noqa: F811 — pytest fixture injection
    ) -> None:
        from eventbus import auth as auth_module

        stale = _require_generation()
        competitor = dataclasses.replace(stale, generation=stale.generation + 100)
        auth_module.publish_generation(competitor)
        candidate = dataclasses.replace(stale, generation=stale.generation + 1)
        assert auth_module.publish_generation_if_current(stale, candidate) is False
        assert current_generation() is competitor
        assert _require_generation().generation == stale.generation + 100


class TestAdminSweepRace:
    """REQ-001 / REQ-003: whichever writer publishes first keeps its generation;
    the loser publishes nothing and audits nothing."""

    def test_admin_update_during_sweep_build_aborts_the_cycle(
        self,
        gen_client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The sweep's builder hook performs an admin update: the sweep loses the
        race, writes no audit record, and the admin generation stays in force."""
        from unittest.mock import patch

        import eventbus.auth as auth_module

        granted = post_topics_authorization(
            gen_client,
            {"consumer_authorization": {"c1": ["race-sweep"]}},
            ttl_seconds=3600,
            headers=ADMIN_AUTH,
        )
        assert granted.status_code == 200
        before = _require_generation()
        clock, advance = injectable_clock(start=before.effective_at)

        def _admin_then_build(config: Any) -> Any:
            post_topics_authorization(
                gen_client,
                {"consumer_authorization": {"c1": ["race-sweep", "admin-topic"]}},
                headers=ADMIN_AUTH,
            )
            return auth_module._build_principal_map(config)

        monkeypatch.setattr(
            "eventbus.authz_ttl._build_principal_map", _admin_then_build
        )
        advance(3601)
        with patch("eventbus.authz_ttl.log_authorization_change") as mock_log:
            result = sweep_expired_authorizations(gen_client.app, clock)

        assert result is None
        assert mock_log.call_count == 0
        after = _require_generation()
        # One generation only: the admin update's number, with no duplicate at
        # `before.generation + 1` from the aborted sweep.
        assert after.generation == before.generation + 1
        grants = current_principals()[CONSUMER_TOKEN].consumer_grants
        assert ("c1", "admin-topic") in grants
        # The sweep aborted before publishing, so the expired pair is still granted.
        assert ("c1", "race-sweep") in grants

    def test_sweep_during_admin_build_returns_conflict(
        self,
        gen_client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The admin request's builder hook runs a sweep cycle: the sweep's removal
        generation wins and the admin update returns 409 with no audit record."""
        from unittest.mock import patch

        import eventbus.auth as auth_module

        granted = post_topics_authorization(
            gen_client,
            {"consumer_authorization": {"c1": ["race-admin"]}},
            ttl_seconds=3600,
            headers=ADMIN_AUTH,
        )
        assert granted.status_code == 200
        before = _require_generation()
        clock, advance = injectable_clock(start=before.effective_at)
        advance(3601)

        def _sweep_then_build(config: Any) -> Any:
            removal = sweep_expired_authorizations(gen_client.app, clock)
            assert removal is not None
            return auth_module._build_principal_map(config)

        monkeypatch.setattr(
            "eventbus.admin_route._build_principal_map", _sweep_then_build
        )
        with patch("eventbus.admin_route.log_authorization_change") as mock_log:
            resp = post_topics_authorization(
                gen_client,
                {"consumer_authorization": {"c1": ["race-admin", "extra-topic"]}},
                expected_generation=before.generation,
                headers=ADMIN_AUTH,
            )

        assert resp.status_code == 409
        body = resp.json()
        assert body["error"] == "generation_conflict"
        assert body["expected_generation"] == before.generation
        assert body["current_generation"] == before.generation + 1
        assert mock_log.call_count == 0
        after = _require_generation()
        assert after.generation == before.generation + 1
        grants = current_principals()[CONSUMER_TOKEN].consumer_grants
        # The sweep's removal is in force; the losing admin update granted nothing.
        assert ("c1", "race-admin") not in grants
        assert ("c1", "extra-topic") not in grants


class TestMixedGenerationConsistency:
    """REQ-003: after several updates and a sweep, the principals of the in-force
    generation are exactly the map built from that generation's own config."""

    def test_in_force_generation_matches_its_own_config(
        self, gen_client: TestClient
    ) -> None:
        from eventbus.auth import _build_principal_map

        snapshots: list[AuthzGeneration] = [_require_generation()]

        for topics in (["mix-a"], ["mix-a", "mix-b"], ["mix-c"]):
            resp = post_topics_authorization(
                gen_client,
                {"consumer_authorization": {"c1": topics}},
                ttl_seconds=3600 if "mix-c" in topics else None,
                headers=ADMIN_AUTH,
            )
            assert resp.status_code == 200
            snapshots.append(_require_generation())

        clock, advance = injectable_clock(start=_require_generation().effective_at)
        advance(3601)
        swept = sweep_expired_authorizations(gen_client.app, clock)
        assert swept is not None
        snapshots.append(swept)

        numbers = [gen.generation for gen in snapshots]
        assert numbers == sorted(numbers)
        assert len(set(numbers)) == len(numbers)
        for gen in snapshots:
            rebuilt = _build_principal_map(gen.config)
            assert gen.principals == rebuilt
            assert gen.baseline_hash == authorization_baseline_hash(gen.config)

        last = _require_generation()
        assert last is swept
        assert ("c1", "mix-c") not in current_principals()[
            CONSUMER_TOKEN
        ].consumer_grants


class TestServiceConfigStability:
    """REQ-002: neither writer replaces `app.state.config`; the published
    generation is the authority for the authorization map."""

    def test_updates_and_sweep_leave_service_config_untouched(
        self, gen_client: TestClient
    ) -> None:
        from unittest.mock import patch

        from eventbus import app as eb_app

        config_before = eb_app.app.state.config
        resp = post_topics_authorization(
            gen_client,
            {"consumer_authorization": {"c1": ["stable-topic"]}},
            ttl_seconds=3600,
            headers=ADMIN_AUTH,
        )
        assert resp.status_code == 200
        granted = _require_generation()
        assert granted.config.consumer_authorization == {"c1": ["stable-topic"]}

        clock, advance = injectable_clock(start=granted.effective_at)
        advance(3601)
        with patch("eventbus.authz_ttl.log_authorization_change") as mock_log:
            swept = sweep_expired_authorizations(gen_client.app, clock)
        assert swept is not None
        assert mock_log.call_count == 1

        assert eb_app.app.state.config is config_before
        assert eb_app.app.state.config.port == config_before.port
        assert eb_app.app.state.config.db_path == config_before.db_path
        assert (
            eb_app.app.state.config.authz_sweep_interval_seconds
            == config_before.authz_sweep_interval_seconds
        )
        # The generation in force carries the sweep's removal; the service config
        # still carries the startup-wide mapping.
        assert ("c1", "stable-topic") not in (
            _require_generation().config.consumer_authorization or {}
        ).get("c1", [])


class TestExpiredGrantUnderSweepFailure:
    """ADR-013 Decision Detail 19: a failed expiry sweep leaves the previous
    generation in force; the next successful cycle revokes the grant."""

    @staticmethod
    def _publish(client: TestClient, topic: str) -> str:
        import uuid

        body = {
            "event_id": str(uuid.uuid4()),
            "topic": topic,
            "payload": {},
            "producer": "p",
            "published_at": "2026-10-15T00:00:00Z",
        }
        resp = client.post(
            "/publish",
            json=body,
            headers={"Authorization": f"Bearer {TEST_TOKENS['publisher_token']}"},
        )
        assert resp.status_code == 200
        return str(body["event_id"])

    def test_failed_sweep_cycle_keeps_expired_grant_effective(
        self,
        gen_client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Decision Detail 19: after expiry, a failed sweep cycle (principal
        build raises) leaves the in-force generation unchanged and the expired
        grant still authorizes the consumer request (bounded fail-open)."""
        resp = post_topics_authorization(
            gen_client,
            {"consumer_authorization": {"c1": ["ttl-topic"]}},
            ttl_seconds=3600,
            headers=ADMIN_AUTH,
        )
        assert resp.status_code == 200
        granted = _require_generation()
        event_id = self._publish(gen_client, "ttl-topic")

        def _boom(config: Any) -> Any:
            raise ValueError("principal build failed")

        monkeypatch.setattr("eventbus.authz_ttl._build_principal_map", _boom)
        clock, advance = injectable_clock(start=granted.effective_at)
        advance(3601)
        with pytest.raises(ValueError, match="principal build failed"):
            sweep_expired_authorizations(gen_client.app, clock)

        assert current_generation() is granted
        ack = gen_client.post(
            f"/events/{event_id}/ack",
            params={"consumer_id": "c1"},
            headers={"Authorization": f"Bearer {CONSUMER_TOKEN}"},
        )
        assert ack.status_code == 200

    def test_next_successful_cycle_revokes_expired_grant(
        self,
        gen_client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """Decision Detail 19 and INV-05: the cycle after a failure revokes the
        expired grant with exactly one ttl_expiry audit record, the consumer
        request is then denied, and no bearer token appears in audit records
        or captured logs."""
        from unittest.mock import patch

        resp = post_topics_authorization(
            gen_client,
            {"consumer_authorization": {"c1": ["ttl-topic"]}},
            ttl_seconds=3600,
            headers=ADMIN_AUTH,
        )
        assert resp.status_code == 200
        granted = _require_generation()
        event_id = self._publish(gen_client, "ttl-topic")

        def _boom(config: Any) -> Any:
            raise ValueError("principal build failed")

        monkeypatch.setattr("eventbus.authz_ttl._build_principal_map", _boom)
        clock, advance = injectable_clock(start=granted.effective_at)
        advance(3601)
        with pytest.raises(ValueError, match="principal build failed"):
            sweep_expired_authorizations(gen_client.app, clock)
        assert current_generation() is granted

        monkeypatch.undo()
        with (
            patch("eventbus.authz_ttl.log_authorization_change") as mock_log,
            caplog.at_level("INFO"),
        ):
            swept = sweep_expired_authorizations(gen_client.app, clock)

        assert swept is not None
        assert current_generation() is swept
        assert swept.generation == granted.generation + 1
        assert ("c1", "ttl-topic") not in current_principals()[
            CONSUMER_TOKEN
        ].consumer_grants
        assert mock_log.call_count == 1
        call_args = mock_log.call_args
        assert call_args.kwargs["target"] == "ttl_expiry"
        assert call_args.kwargs["previous_generation"] == granted.generation
        assert call_args.kwargs["new_generation"] == swept.generation

        ack = gen_client.post(
            f"/events/{event_id}/ack",
            params={"consumer_id": "c1"},
            headers={"Authorization": f"Bearer {CONSUMER_TOKEN}"},
        )
        assert ack.status_code == 403

        captured = (
            ";".join(
                str(call.kwargs.get("detail", "")) for call in mock_log.call_args_list
            )
            + caplog.text
        )
        for token in (v for v in TEST_TOKENS.values() if isinstance(v, str)):
            assert token not in captured
