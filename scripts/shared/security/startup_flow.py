#!/usr/bin/env python3
"""scripts/shared/security/startup_flow.py — the one startup-validation ordering every MCP server runs.

Members: check_own_config_only, check_auth_token_present, check_published_tools_declared,
run_startup_validation, enforce_posture_gate. Consumers run the common checks and then their own
server checks in the order this module defines and gate HTTP bind on the posture they return.
"""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable, Iterable, Mapping

from shared.logger import Logger
from shared.security.posture_contract import (
    CHECK_ID_AUTH_TOKEN,
    CHECK_ID_OWN_CONFIG_ONLY,
    CHECK_ID_PUBLISHED_TOOLS,
    SECURITY_CONTRACT_VERSION,
    SecurityPosture,
    compute_config_fingerprint,
)
from shared.security.result_dto import (
    DEFAULT_POLICY_VERSION,
    REASON_AUTH_TOKEN_MISSING,
    REASON_CONFIG_INVALID,
    REASON_CONFIG_MISSING,
    REASON_OK,
    SecurityCheckResult,
    SecurityCheckStatus,
)

FLOW_VERSION = "1"

# The key a server's normalized config view must carry so the flow can prove the view came from
# ConfigLoader.restrict_to(own_config_file).
OWN_CONFIG_FILE_VIEW_KEY = "own_config_file"
_REJECTED_VIEW_MARKER = "config_view_rejected"

logger = logging.getLogger(__name__)


_COMMON_STAGE = "common_security_validation"
_SERVER_STAGE = "server_security_validation"

StageCallable = Callable[[], Iterable[SecurityCheckResult]]


def _ok(check_id: str, message: str) -> SecurityCheckResult:
    return SecurityCheckResult(
        check_id=check_id,
        status=SecurityCheckStatus.OK,
        reason_code=REASON_OK,
        message=message,
    )


def _failed(check_id: str, reason_code: str, message: str) -> SecurityCheckResult:
    return SecurityCheckResult(
        check_id=check_id,
        status=SecurityCheckStatus.FAILED,
        reason_code=reason_code,
        message=message,
    )


def check_own_config_only(
    server_key: str,
    own_config_file: str,
    config_view: Mapping[str, object],
) -> SecurityCheckResult:
    """Confirm the config view the server hands the flow came from its own config file only."""
    expected = f"{server_key}_mcp_server.toml"
    view_name = config_view.get(OWN_CONFIG_FILE_VIEW_KEY)
    if own_config_file == expected and view_name == own_config_file:
        try:
            compute_config_fingerprint(config_view)
        except ValueError:
            reason = REASON_CONFIG_INVALID
            message = (
                f"{server_key} config view carries a value no fingerprint may hash"
            )
            return _failed(CHECK_ID_OWN_CONFIG_ONLY, reason, message)
        return _ok(
            CHECK_ID_OWN_CONFIG_ONLY,
            f"{server_key} config view is restricted to {expected}",
        )
    reason = REASON_CONFIG_MISSING if not own_config_file else REASON_CONFIG_INVALID
    message = f"{server_key} config view is not restricted to {expected}"
    return _failed(CHECK_ID_OWN_CONFIG_ONLY, reason, message)


def check_auth_token_present(
    server_key: str, auth_token: str | None
) -> SecurityCheckResult:
    """Mirror the Agent-side mcp_auth rule on the server side (Plan UNK-06: WARNING, not FAILED)."""
    if auth_token:
        return _ok(CHECK_ID_AUTH_TOKEN, f"{server_key} auth_token is configured")
    message = f"{server_key} auth_token is empty"
    return SecurityCheckResult(
        check_id=CHECK_ID_AUTH_TOKEN,
        status=SecurityCheckStatus.WARNING,
        reason_code=REASON_AUTH_TOKEN_MISSING,
        message=message,
    )


def check_published_tools_declared(
    server_key: str,
    declared_tools: Iterable[str],
) -> SecurityCheckResult:
    """Confirm the server declares a usable tool set; a declared-but-disabled tool is not a violation."""
    names = tuple(declared_tools)
    if not names or not all(isinstance(name, str) and name for name in names):
        message = f"{server_key} declares no usable tool names"
        return _failed(CHECK_ID_PUBLISHED_TOOLS, REASON_CONFIG_INVALID, message)
    return _ok(
        CHECK_ID_PUBLISHED_TOOLS, f"{server_key} declares {len(names)} tool name(s)"
    )


def _run_server_checks(server_checks: StageCallable) -> list[SecurityCheckResult]:
    """Run the server-supplied checks, turning a raise into a FAILED check."""
    try:
        return list(server_checks())
    except Exception as exc:  # noqa: BLE001 — a stage that raises must yield a posture, not a crash
        message = f"{_SERVER_STAGE} stage raised {type(exc).__name__}"
        return [_failed("server.stage_error", REASON_CONFIG_INVALID, message)]


def _has_failure(checks: Iterable[SecurityCheckResult]) -> bool:
    return any(check.status is SecurityCheckStatus.FAILED for check in checks)


def run_startup_validation(
    server_key: str,
    *,
    own_config_file: str,
    config_view: Mapping[str, object],
    auth_token: str | None = None,
    declared_tools: Iterable[str] = (),
    server_checks: StageCallable | None = None,
) -> SecurityPosture:
    """Run the checks in order and return the posture; never raises, never binds HTTP.

    The caller binds only when the returned posture has validated=True and ready=True. The
    server checks run only when no common check failed.
    """
    checks = [
        check_own_config_only(server_key, own_config_file, config_view),
        check_auth_token_present(server_key, auth_token),
        check_published_tools_declared(server_key, declared_tools),
    ]
    if _has_failure(checks):
        _log_fatal_stage(_COMMON_STAGE, checks)
    elif server_checks is not None:
        server_results = _run_server_checks(server_checks)
        checks.extend(server_results)
        if _has_failure(server_results):
            _log_fatal_stage(_SERVER_STAGE, server_results)

    validated = not _has_failure(checks)
    return SecurityPosture(
        contract_version=SECURITY_CONTRACT_VERSION,
        server_key=server_key,
        policy_version=DEFAULT_POLICY_VERSION,
        validated=validated,
        ready=validated,
        fingerprint=_posture_fingerprint(server_key, config_view),
        checks=tuple(checks),
    )


def enforce_posture_gate(posture: SecurityPosture, logger: Logger, label: str) -> None:
    """Refuse HTTP bind when the posture is not validated; the one copy of the gate rule.

    The gate reads only `validated`: the payload `ready` is derived in
    `make_health_response()` from dependencies plus `validated`, so no server invents its own
    Ready rule. The log line carries check ids and reason codes only.
    """
    if posture.validated:
        return
    failed = ", ".join(
        f"{check.check_id}:{check.reason_code}"
        for check in posture.checks
        if check.status is SecurityCheckStatus.FAILED
    )
    logger.error("%s: security posture FAILED (%s) — refusing to bind", label, failed)
    raise SystemExit(1)


_POSTURE_GATE_RUNS: set[str] = set()


def mark_posture_gate_run(module_name: str) -> None:
    """Record that the startup posture gate already ran for a module in this process.

    The record is consulted only by the launch-path mechanisms that gate a server
    process (`_enforce_startup_posture_gate` in `mcp_servers.server` and the
    rag_pipeline lifespan); it holds module names only. Tests clear the record
    directly for per-test isolation.
    """
    _POSTURE_GATE_RUNS.add(module_name)


def posture_gate_has_run(module_name: str) -> bool:
    """Report whether this process already ran the startup posture gate for a module."""
    return module_name in _POSTURE_GATE_RUNS


def _log_fatal_stage(stage: str, checks: Iterable[SecurityCheckResult]) -> None:
    """Record which checks failed, by id and reason code only."""
    failed = ", ".join(
        f"{check.check_id}:{check.reason_code}"
        for check in checks
        if check.status is SecurityCheckStatus.FAILED
    )
    logger.warning(
        "security startup flow v%s: stage %s failed (%s)",
        FLOW_VERSION,
        stage,
        failed,
    )


def _posture_fingerprint(server_key: str, config_view: Mapping[str, object]) -> str:
    """Hash the server's own view, or a fixed marker when the view is not hashable."""
    try:
        return compute_config_fingerprint(config_view)
    except ValueError:
        digest_source = f"{server_key}:{_REJECTED_VIEW_MARKER}"
        return hashlib.sha256(digest_source.encode("utf-8")).hexdigest()
