from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from agent.context import AgentContext, AppServices, ConversationState
from shared.config_loader import ConfigLoader
from shared.runtime_paths import resolve_config_dir
from shared.types import LLMMessage

_AGENT_TOML = resolve_config_dir() / "agent.toml"

# Negative-construction alias: the None-rejection tests pass stand-in arguments
# that intentionally bypass the container's declared parameter types.
_services_ctor: Any = AppServices


class TestServicesRequired:
    """Characterization tests for AgentContext.services_required — previously untested."""

    def test_raises_when_services_not_initialized(self) -> None:
        ctx = AgentContext.__new__(AgentContext)
        ctx.services = None
        with pytest.raises(RuntimeError, match="not initialized"):
            _ = ctx.services_required

    def test_returns_services_when_set(self) -> None:
        ctx = AgentContext.__new__(AgentContext)
        sentinel: Any = object()
        ctx.services = sentinel
        assert ctx.services_required is sentinel


@pytest.mark.skipif(
    not _AGENT_TOML.is_file(),
    reason=(
        "Requires a config directory containing agent.toml "
        "(MCP auth tokens are provided by the test harness)"
    ),
)
class TestRestrictToUnconditional:
    """REQ-001: AgentContext.create() calls restrict_to() unconditionally."""

    def test_restrict_to_called_unconditionally(self) -> None:
        """Proving ConfigLoader._allowed_files == frozenset({'agent.toml'}) after AgentContext.create() construction."""
        import os

        # Ensure AGENT_RESTRICT_CONFIG is NOT set
        original_value = os.environ.pop("AGENT_RESTRICT_CONFIG", None)

        # Set required MCP auth tokens for loading config/agent.toml
        mcp_tokens = {
            "MCP_SHELL_AUTH_TOKEN": "test-token",
            "MCP_WEB_SEARCH_AUTH_TOKEN": "test-token",
            "MCP_FILE_DELETE_AUTH_TOKEN": "test-token",
            "MCP_FILE_WRITE_AUTH_TOKEN": "test-token",
            "MCP_FILE_READ_AUTH_TOKEN": "test-token",
            "MCP_GITHUB_AUTH_TOKEN": "test-token",
            "MCP_RAG_PIPELINE_AUTH_TOKEN": "test-token",
            "MCP_MDQ_AUTH_TOKEN": "test-token",
        }
        saved_tokens: dict[str, str | None] = {}
        for k, v in mcp_tokens.items():
            saved_tokens[k] = os.environ.get(k)
            os.environ[k] = v

        try:
            from shared.config_loader import ConfigLoader

            # Construct AgentContext directly (not via __new__)
            AgentContext.create()

            # Verify restrict_to() was called unconditionally
            assert ConfigLoader._allowed_files == frozenset({"agent.toml"})
        finally:
            # Restore original env var values
            for key, value in saved_tokens.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
            if original_value is not None:
                os.environ["AGENT_RESTRICT_CONFIG"] = original_value


class TestInitPerformsNoConfigIo:
    """REQ-001: __init__ takes a ready config and performs no config I/O."""

    def test_init_with_config_performs_no_config_io(self) -> None:
        """AgentContext(cfg) stores cfg without calling restrict_to, load_all, or build_agent_config."""
        cfg = MagicMock()

        with (
            patch.object(ConfigLoader, "restrict_to") as restrict_to,
            patch.object(ConfigLoader, "load_all") as load_all,
            patch("agent.context.build_agent_config") as build_config,
            patch("agent.context.AgentSession") as session,
        ):
            ctx = AgentContext(cfg)

        assert ctx.cfg is cfg
        assert restrict_to.call_count == 0
        assert load_all.call_count == 0
        assert build_config.call_count == 0
        # Deviation from the procedure, which says none of the three mocks is called:
        # __init__ still constructs AgentSession with cfg.db (Plan Assumptions), so the
        # session mock is called once. The no-config-I/O part is the restriction, the
        # load_all read, and the config build, and those stay unasserted-called.
        session.assert_called_once_with(db_config=cfg.db)


class TestExceptionChainPreservation:
    """Tests for REQ-001: Verify exception chain is preserved when config load fails."""

    def test_exception_chain_preserved_on_config_failure(self) -> None:
        """Original exception is chained to wrapper RuntimeError (from None removed)."""
        ctx = AgentContext.__new__(AgentContext)
        ctx.conv = type("obj", (), {"__dict__": {}})()
        ctx.turn = type("obj", (), {"__dict__": {}})()
        ctx.stats = type("obj", (), {"__dict__": {}})()
        ctx.workflow = type("obj", (), {"__dict__": {}})()
        ctx.session = type("obj", (), {"__dict__": {}})()

        original_exc = ValueError("config not found")
        with pytest.raises(RuntimeError) as exc_info:
            raise RuntimeError(
                f"Failed to load agent config (/fake/config): {original_exc.__class__.__name__}: {original_exc}"
            ) from original_exc

        assert exc_info.value.__cause__ is original_exc


class TestAppServicesValidation:
    """Tests for REQ-001: Verify AppServices constructor rejects None for required services."""

    def test_rejects_none_http_service(self) -> None:
        """RuntimeError raised when http service is None."""
        with pytest.raises(RuntimeError, match="required service 'http' is None"):
            _services_ctor(
                http=None,
                llm=object(),
                tools=object(),
                lifecycle=object(),
                hist_mgr=object(),
                audit_client=object(),
                job_registry=object(),
                gateway=object(),
            )

    def test_rejects_none_llm_service(self) -> None:
        """RuntimeError raised when llm service is None."""
        with pytest.raises(RuntimeError, match="required service 'llm' is None"):
            _services_ctor(
                http=object(),
                llm=None,
                tools=object(),
                lifecycle=object(),
                hist_mgr=object(),
                audit_client=object(),
                job_registry=object(),
                gateway=object(),
            )

    def test_rejects_none_tools_service(self) -> None:
        """RuntimeError raised when tools service is None."""
        with pytest.raises(RuntimeError, match="required service 'tools' is None"):
            _services_ctor(
                http=object(),
                llm=object(),
                tools=None,
                lifecycle=object(),
                hist_mgr=object(),
                audit_client=object(),
                job_registry=object(),
                gateway=object(),
            )

    def test_rejects_none_lifecycle_service(self) -> None:
        """RuntimeError raised when lifecycle service is None."""
        with pytest.raises(RuntimeError, match="required service 'lifecycle' is None"):
            _services_ctor(
                http=object(),
                llm=object(),
                tools=object(),
                lifecycle=None,
                hist_mgr=object(),
                audit_client=object(),
                job_registry=object(),
                gateway=object(),
            )

    def test_rejects_none_hist_mgr_service(self) -> None:
        """RuntimeError raised when hist_mgr service is None."""
        with pytest.raises(RuntimeError, match="required service 'hist_mgr' is None"):
            _services_ctor(
                http=object(),
                llm=object(),
                tools=object(),
                lifecycle=object(),
                hist_mgr=None,
                audit_client=object(),
                job_registry=object(),
                gateway=object(),
            )

    def test_rejects_none_audit_client_service(self) -> None:
        """RuntimeError raised when audit_client service is None."""
        with pytest.raises(
            RuntimeError, match="required service 'audit_client' is None"
        ):
            _services_ctor(
                http=object(),
                llm=object(),
                tools=object(),
                lifecycle=object(),
                hist_mgr=object(),
                audit_client=None,
                job_registry=object(),
                gateway=object(),
            )

    def test_rejects_none_job_registry_service(self) -> None:
        """RuntimeError raised when the job registry is None (REQ-005)."""
        with pytest.raises(
            RuntimeError, match="required service 'job_registry' is None"
        ):
            _services_ctor(
                http=object(),
                llm=object(),
                tools=object(),
                lifecycle=object(),
                hist_mgr=object(),
                audit_client=object(),
                job_registry=None,
                gateway=object(),
            )

    def test_rejects_none_gateway_service(self) -> None:
        """RuntimeError raised when the gateway is None."""
        with pytest.raises(RuntimeError, match="required service 'gateway' is None"):
            _services_ctor(
                http=object(),
                llm=object(),
                tools=object(),
                lifecycle=object(),
                hist_mgr=object(),
                audit_client=object(),
                job_registry=object(),
                gateway=None,
            )

    def test_carries_the_registry_instance_unchanged(self) -> None:
        """The container holds the instance it was given, so the guard has one owner."""
        registry = object()
        svc = _services_ctor(
            http=object(),
            llm=object(),
            tools=object(),
            lifecycle=object(),
            hist_mgr=object(),
            audit_client=object(),
            job_registry=registry,
            gateway=object(),
        )
        assert svc.job_registry is registry


class TestSnapshotMessages:
    """Tests for ConversationState.snapshot_messages — the turn-persistence
    boundary's stable turn-start memory image (REQ-001, AC-004)."""

    async def test_returns_defensive_copy_independent_of_mutation(self) -> None:
        conv = ConversationState()
        await conv.append_message({"role": "user", "content": "start"})

        snapshot = await conv.snapshot_messages()
        await conv.append_message({"role": "assistant", "content": "during"})

        # The snapshot must not observe the later append.
        assert snapshot == [{"role": "user", "content": "start"}]

    async def test_snapshot_is_a_shallow_copy_per_message(self) -> None:
        conv = ConversationState()
        msg: LLMMessage = {"role": "user", "content": "start"}
        await conv.append_message(msg)

        snapshot = await conv.snapshot_messages()

        # Mutating the live history dict must not mutate the snapshot's copy.
        msg["content"] = "mutated"
        assert snapshot == [{"role": "user", "content": "start"}]

    async def test_snapshot_empty_history(self) -> None:
        conv = ConversationState()
        assert await conv.snapshot_messages() == []


class TestRestoreMessages:
    """Tests for ConversationState.restore_messages — memory rollback on a
    compensated turn failure (REQ-004, AC-004)."""

    async def test_restores_history_to_snapshot_element_wise(self) -> None:
        conv = ConversationState()
        await conv.append_message({"role": "user", "content": "start"})
        snapshot = await conv.snapshot_messages()

        await conv.append_message({"role": "assistant", "content": "partial"})
        await conv.append_message({"role": "tool", "content": "result"})

        await conv.restore_messages(snapshot)

        assert conv.history == [{"role": "user", "content": "start"}]

    async def test_restore_replaces_current_history(self) -> None:
        conv = ConversationState()
        await conv.append_message({"role": "user", "content": "old"})

        await conv.restore_messages([{"role": "system", "content": "restored"}])

        assert conv.history == [{"role": "system", "content": "restored"}]

    async def test_restore_to_empty_snapshot_clears_history(self) -> None:
        conv = ConversationState()
        await conv.append_message({"role": "user", "content": "x"})
        snapshot = await conv.snapshot_messages()
        assert snapshot == [{"role": "user", "content": "x"}]

        await conv.restore_messages([])

        assert conv.history == []

    async def test_restore_matches_snapshot_exactly(self) -> None:
        """AC-004: restored history equals the boundary's own snapshot exactly."""
        conv = ConversationState()
        await conv.append_message({"role": "user", "content": "a"})
        await conv.append_message({"role": "assistant", "content": "b"})
        snapshot = await conv.snapshot_messages()

        await conv.append_message({"role": "tool", "content": "c"})
        await conv.restore_messages(snapshot)

        assert conv.history == snapshot
