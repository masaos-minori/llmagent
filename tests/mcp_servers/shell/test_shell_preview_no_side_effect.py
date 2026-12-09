"""
tests/mcp_servers/shell/test_shell_preview_no_side_effect.py
Contract tests for the four boundaries a preview call must not reach: process creation,
`setrlimit`, the audit append, and the dedup acquisition, lease, heartbeat, finalization, and
overlay write (REQ-005, REQ-014, AC-3).

Each case asserts the absence of a call at one boundary rather than the shape of the result, so a
preview that reports the right plan but reaches a side-effect boundary still fails. One case runs a
full preview through the dispatch route with all four patches active on the same call.

The audit assertion is made at the preview path: the service handler through the dispatch route. It
is not the HTTP route's per-call guard, which appends one record for every authenticated call,
including a path that returns before the command runs
(`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` item 9).

Source issue: issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from unittest.mock import patch

import pytest
from mcp_servers import dispatch
from mcp_servers.dispatch import dispatch_tool
from mcp_servers.execution_context import ExecutionContext
from mcp_servers.shell import shell_execution_plan
from mcp_servers.shell.shell_models import ShellRunRequest
from mcp_servers.shell.shell_service import ShellService
from mcp_servers.shell.shell_service_static_helpers import compute_effective_limits

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers.shell.test_shell_mcp_service import (
    _make_executable,
    _make_service,
)

pytestmark = pytest.mark.contract

# Each patch raises when the preview path reaches its boundary, so a failure names the boundary
# instead of reporting an unexpected result.
_NO_PROCESS = RuntimeError("a preview must not create a process")
_NO_LIMIT_APPLIED = RuntimeError("a preview must not apply resource limits")
_NO_ACQUISITION = RuntimeError("a preview must not acquire a dedup row")
_NO_LEASE = RuntimeError("a preview must not hold a dedup lease")
_NO_FINALIZATION = RuntimeError("a preview must not finalize a dedup row")
_NO_OVERLAY_WRITE = RuntimeError("a preview must not write the dedup overlay")


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to the boundary the preview path reaches.

    The assertion target is the recorded event list, so the case does not depend on the formatter.
    The boundary is bound for every case here, so a preview that appended would be recorded.
    """
    fixture = build_audit_fixture(service="shell")
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch.configure_audit_client(previous)


@pytest.fixture(autouse=True)
def _firejail_present() -> Iterator[None]:
    """Report the firejail binary as present, so no case here depends on the host."""
    with patch(
        "mcp_servers.shell.shell_service_static_helpers.shutil.which",
        return_value="/usr/bin/firejail",
    ):
        yield


@pytest.fixture
def service(tmp_path: Path) -> ShellService:
    """A service on the injected policy, with its search path in the test directory."""
    _make_executable(tmp_path, "git")
    return _make_service(tmp_path, default_cwd=str(tmp_path))


def _preview_request(service: ShellService) -> ShellRunRequest:
    """A request every stage allows, so the branch under test is the preview branch."""
    return ShellRunRequest(
        argv=("git", "log"),
        cwd=str(service._policy.cwd_allowed_dirs[0]),
        env={"HOME": "/home/agent"},
        timeout_sec=10,
        max_output_kb=64,
        dry_run=True,
    )


def _preview_args(req: ShellRunRequest) -> dict[str, object]:
    """The handler arguments for the same request, so both entry points read one input."""
    return {
        "argv": list(req.argv),
        "cwd": req.cwd,
        "env": dict(req.env),
        "timeout_sec": req.timeout_sec,
        "max_output_kb": req.max_output_kb,
        "dry_run": True,
    }


class TestNoSideEffectDuringPreview:
    """One case per boundary the preview path must not reach (REQ-005, AC-3)."""

    @pytest.mark.asyncio
    async def test_preview_creates_no_process(self, service: ShellService) -> None:
        """REQ-005, AC-3: the single subprocess-creation point is not reached by a preview."""
        args = _preview_args(_preview_request(service))
        with patch(
            "mcp_servers.shell.subprocess_runner.asyncio.create_subprocess_exec",
            side_effect=_NO_PROCESS,
        ) as spawned:
            await service.fmt_run_command(args)
        assert not spawned.called

    @pytest.mark.asyncio
    async def test_preview_computes_limits_without_calling_setrlimit(
        self, service: ShellService
    ) -> None:
        """REQ-005, AC-3: the effective limits are computed without applying them.

        The computation is read through the plan builder, so the case shows the compute-without-apply
        path the split in `shell_service_static_helpers.py` exists for. Enforceability is not claimed:
        the parent observes only the exit result (UNK-01).
        """
        args = _preview_args(_preview_request(service))
        with (
            patch.object(
                shell_execution_plan,
                "compute_effective_limits",
                side_effect=compute_effective_limits,
            ) as computed,
            patch(
                "mcp_servers.shell.shell_service_static_helpers.resource.setrlimit",
                side_effect=_NO_LIMIT_APPLIED,
            ) as applied,
        ):
            await service.fmt_run_command(args)
        # The values are decided on the preview path, so what the case asserts is that deciding them
        # does not apply them.
        assert computed.called
        assert not applied.called

    @pytest.mark.asyncio
    async def test_preview_appends_no_audit_event(
        self, service: ShellService, audit: AuditClientFixture
    ) -> None:
        """REQ-005, AC-3: the preview path appends nothing through the bound audit client."""
        args = _preview_args(_preview_request(service))
        with patch(
            "mcp_servers.shell.subprocess_runner.asyncio.create_subprocess_exec",
            side_effect=_NO_PROCESS,
        ):
            await service.fmt_run_command(args)
        assert audit.events == []

    @pytest.mark.asyncio
    async def test_preview_takes_no_dedup_acquisition_lease_or_overlay_write(
        self, service: ShellService, audit: AuditClientFixture, isolated_dedup: Path
    ) -> None:
        """REQ-005, REQ-014, AC-3: the preview branch touches no dedup boundary."""
        args = _preview_args(_preview_request(service))
        key = "preview-no-side-effect"
        with (
            patch.object(
                dispatch, "_acquire_dedup", side_effect=_NO_ACQUISITION
            ) as acquire,
            patch.object(
                dispatch, "_LeaseHeartbeat", side_effect=_NO_LEASE
            ) as heartbeat,
            patch.object(
                dispatch, "_finalize_dedup", side_effect=_NO_FINALIZATION
            ) as finalize,
            patch.object(
                dispatch, "_idem_store", side_effect=_NO_OVERLAY_WRITE
            ) as overlay_write,
        ):
            result = await dispatch_tool(
                service.get_dispatch_table(),
                "shell_run",
                args,
                context=ExecutionContext.for_programmatic_call("shell_run", args, key),
            )
        # The mode is the resolver's answer, so the call is on the preview branch and the four
        # assertions are not vacuous.
        assert result.execution_mode == "preview"
        assert not acquire.called
        assert not heartbeat.called
        assert not finalize.called
        assert not overlay_write.called
        assert len(dispatch._duplicate_cache) == 0
        store = dispatch._dedup_store
        assert store is not None
        assert store.get_execution(key) is None

    @pytest.mark.asyncio
    async def test_full_preview_call_reaches_none_of_the_four_boundaries(
        self,
        service: ShellService,
        audit: AuditClientFixture,
        isolated_dedup: Path,
    ) -> None:
        """REQ-005, REQ-014, AC-3: all four boundaries hold on the same call."""
        args = _preview_args(_preview_request(service))
        key = "preview-full-call"
        with (
            patch(
                "mcp_servers.shell.subprocess_runner.asyncio.create_subprocess_exec",
                side_effect=_NO_PROCESS,
            ) as spawned,
            patch(
                "mcp_servers.shell.shell_service_static_helpers.resource.setrlimit",
                side_effect=_NO_LIMIT_APPLIED,
            ) as applied,
            patch.object(
                dispatch, "_acquire_dedup", side_effect=_NO_ACQUISITION
            ) as acquire,
            patch.object(
                dispatch, "_idem_store", side_effect=_NO_OVERLAY_WRITE
            ) as overlay_write,
            patch.object(
                shell_execution_plan,
                "compute_effective_limits",
                side_effect=compute_effective_limits,
            ),
        ):
            result = await dispatch_tool(
                service.get_dispatch_table(),
                "shell_run",
                args,
                context=ExecutionContext.for_programmatic_call("shell_run", args, key),
            )
        assert result.execution_mode == "preview"
        assert not spawned.called
        assert not applied.called
        assert not acquire.called
        assert not overlay_write.called
        assert audit.events == []
        assert len(dispatch._duplicate_cache) == 0
        store = dispatch._dedup_store
        assert store is not None
        assert store.get_execution(key) is None
