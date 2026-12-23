#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_server.py — MCP server for sandboxed shell command execution (port 8009).

Provides an HTTP API via FastAPI for executing whitelisted shell commands.
Security:
  - argv[0] must be in the configured command allowlist
  - cwd must be under shell_cwd_allowed_dirs
  - Resource limits applied via setrlimit in child process
  - All executions append one audit record through the audit client; there is no dedicated
    shell audit log file
  - Service runs as llm-agent (non-root) OS user

Provided endpoints:
  GET  /health      Health check
  GET  /v1/tools    List available MCP tools
  POST /v1/call_tool Dispatch an MCP tool call through the shared path
"""

from collections.abc import Mapping
from typing import Any, cast

from audit_store.client import AuditUnavailableError
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from shared.error_codes import EXCEPTION_CODE_FIELD, derive_audit_outcome
from shared.logger import Logger, server_log_path
from shared.mcp_health_contract import (
    CAPABILITY_STATE_OK,
    derive_readiness,
    prerequisite_result,
    prerequisites_by_name,
)
from shared.security.posture_contract import SecurityPosture
from shared.security.result_dto import (
    REASON_ALLOWLIST_EMPTY,
    REASON_CAPABILITY_UNAVAILABLE,
    REASON_NOT_APPLICABLE,
    REASON_OK,
    SecurityCheckResult,
    SecurityCheckStatus,
)
from shared.security.startup_flow import enforce_posture_gate, run_startup_validation
from shared.tool_metadata import TOOL_FIELD_SET_VERSION

from mcp_servers.audit import AuditEmission, count_and_report
from mcp_servers.dispatch import (
    DispatchResult,
    _to_call_tool_response,
    audit_client,
    audit_client_available,
    dispatch_tool,
)
from mcp_servers.execution_context import ExecutionContext, ExecutionContextError
from mcp_servers.health_response import dedup_health_details, make_health_response
from mcp_servers.models import CallToolRequest, CallToolResponse, McpTool, ToolArgs
from mcp_servers.request_contract import build_input_schema
from mcp_servers.server import (
    MCPServer,
    attach_auth_middleware,
    build_tools_response,
    extract_execution_context,
    extract_request_context,
    require_auth_token,
)
from mcp_servers.shell.shell_audit_details import (
    command_identity,
    cwd_identifier,
    hash_arguments,
    hash_command,
)
from mcp_servers.shell.shell_error_codes import AUDIT_UNAVAILABLE, code_for_exception
from mcp_servers.shell.shell_models import (
    _COMMAND_ARG_CONTRACT,
    SHELL_OWN_CONFIG_FILE,
    ShellAuthorizationError,
    ShellConfig,
    ShellRunRequest,
    ShellValidationError,
    build_shell_policy,
)
from mcp_servers.shell.shell_outcome_mapping import CODE_OUTCOME
from mcp_servers.shell.shell_service import (
    ShellService,
    build_service,
)
from mcp_servers.shell.shell_service_static_helpers import validate_shell_security

SERVER_NAME = "shell-mcp"
logger = Logger(__name__, server_log_path(SERVER_NAME))

SHELL_SERVER_KEY = "shell"

TOOL_LIST: list[McpTool] = [
    {
        "name": "shell_run",
        "description": (
            "Execute a sandboxed shell command. "
            "argv[0] must be in the configured allowlist. "
            "cwd must be under an allowed directory."
        ),
        # The request model is the single source of the published schema (REQ-006): the bounds and
        # the required list are the model's, so the wire contract cannot drift from runtime
        # validation. Tool metadata stays outside the input schema (REQ-007).
        "inputSchema": build_input_schema(ShellRunRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": True,
        "agent_safety_tier": "ADMIN",
        "side_effect_class": "local_write",
        "retry_policy": "never",
        "reconciliation_policy": "local_state",
        "idempotency_required": True,
        "preview_capability": "dry_run",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": True,
        "resource_scope_kind": "process",
        "resource_scope_keys": {},
    },
]
# The capability the tool catalog names for shell (`config/tool_catalog.toml`), so the state the
# server reports is the state the Agent's startup proof reads.
SHELL_CAPABILITY = "shell.execution"

_cfg: ShellConfig = ShellConfig.load()
_service: ShellService = build_service(build_shell_policy(_cfg))


def _shell_security_view(cfg: ShellConfig) -> dict[str, object]:
    """Build the non-secret view the posture fingerprint is computed from.

    Only scalars and counts are carried: allowlist entries, cwd values, the audit log
    path, the execution user, the shell path, and auth_token are never hashed by value.
    """
    return {
        "own_config_file": SHELL_OWN_CONFIG_FILE,
        "sandbox_backend": cfg.shell_sandbox_backend,
        "command_allowlist_count": len(cfg.command_allowlist),
        "cwd_allowed_dirs_count": len(cfg.shell_cwd_allowed_dirs),
        "env_allowlist_count": len(cfg.env_allowlist),
        "max_timeout_sec": cfg.max_timeout_sec,
        "max_output_kb": cfg.max_output_kb,
        "max_memory_mb": cfg.max_memory_mb,
        "kill_policy": cfg.kill_policy,
    }


def _shell_checks(cfg: ShellConfig) -> list[SecurityCheckResult]:
    """The one validated result the posture, health, discovery, and the bind gate read.

    `validate_shell_security` is called with the config values the checks are defined on, so a
    published availability statement cannot disagree with the policy the startup gate reports.
    """
    return validate_shell_security(
        cfg.shell_sandbox_backend,
        cfg.command_allowlist,
        contract_entries=_COMMAND_ARG_CONTRACT.keys(),
        cwd_allowed_dirs=cfg.shell_cwd_allowed_dirs,
        execution_user=cfg.execution_user,
        shell_path=cfg.shell_path,
    )


# The disabled-tool reason text the wire contract asserts. The decision is the validated result;
# this table only fixes the published wording for a rule whose reason a caller reads.
_DISABLED_REASON_BY_CODE: dict[str, str] = {
    REASON_ALLOWLIST_EMPTY: "command_allowlist is empty",
}


def _build_security_posture() -> SecurityPosture:
    """Run the shared ordering against the already loaded config and return the posture.

    The flow never raises, so a policy violation still produces a posture the Agent can
    read. Only the server-security stage is supplied: the flow's built-in common stage
    covers own-config, auth-token, and published-tool checks, and this module does not
    re-read shell_mcp_server.toml or the shell policy.
    """
    return run_startup_validation(
        SHELL_SERVER_KEY,
        own_config_file=SHELL_OWN_CONFIG_FILE,
        config_view=_shell_security_view(_cfg),
        auth_token=_cfg.auth_token,
        declared_tools=tuple(tool["name"] for tool in TOOL_LIST),
        server_checks=lambda: _shell_checks(_cfg),
    )


_security_posture: SecurityPosture = _build_security_posture()


def _shell_prerequisites(
    cfg: ShellConfig, dedup_details: Mapping[str, object]
) -> dict[str, SecurityCheckResult]:
    """The prerequisite results the single derivation reads.

    The published check ids are grouped through the contract mapping, so the grouping rule is
    the contract's, not this module's. `dedup_readiness` and `audit_writer_readiness` have no
    published check id, so they are built from the state their existing boundary reports, read-only:
    a boundary that cannot be observed is `not_applicable`, and an observed denial is the code the
    vocabulary names. No policy rule is decided here.
    """
    prerequisites = dict(prerequisites_by_name(_shell_checks(cfg)))
    dedup_proven = bool(dedup_details)
    prerequisites["dedup_readiness"] = prerequisite_result(
        "dedup_readiness",
        SecurityCheckStatus.OK if dedup_proven else SecurityCheckStatus.NOT_APPLICABLE,
        REASON_OK if dedup_proven else REASON_NOT_APPLICABLE,
    )
    audit_available = audit_client_available()
    prerequisites["audit_writer_readiness"] = prerequisite_result(
        "audit_writer_readiness",
        SecurityCheckStatus.OK if audit_available else SecurityCheckStatus.FAILED,
        REASON_OK if audit_available else REASON_CAPABILITY_UNAVAILABLE,
    )
    return prerequisites


def _shell_counts(cfg: ShellConfig) -> dict[str, int]:
    """The count this server supplies to the derivation: covered contract entries.

    A count, never a value: the number is reported so the readiness body exposes no allowlist entry,
    path, or user name. The derivation adds `prerequisites_proven` itself.
    """
    covered = sum(
        1 for entry in cfg.command_allowlist if entry in _COMMAND_ARG_CONTRACT
    )
    return {"command_contract_coverage": covered}


def _shell_tool_availability(cfg: ShellConfig, tool_name: str) -> tuple[bool, str]:
    """Return (enabled, disabled_reason) for a single shell tool by name.

    `tool_name` identifies the tool's contract entry, and availability reads the same derivation
    `/health` reports, so the four readers cannot disagree for the same state.
    A name this server does not declare is not a disabled tool: the dispatch path reports it as
    unknown, so availability reports it available.

    A prerequisite denial reports the code the derivation produced. The published wording table stays
    for a rule the derivation does not read, and it is read first, in the order the checks emit,
    which is how an empty command allowlist keeps its documented reason
    (`tests/mcp_servers/shell/test_shell_server_endpoints.py:125`).
    """
    if not any(tool["name"] == tool_name for tool in TOOL_LIST):
        return True, ""
    results = _shell_checks(cfg)
    derivation = derive_readiness(
        _shell_prerequisites(cfg, dedup_health_details()), _shell_counts(cfg)
    )
    failing = [
        result for result in results if result.status is SecurityCheckStatus.FAILED
    ]
    if derivation.state == CAPABILITY_STATE_OK and not failing:
        return True, ""
    for result in failing:
        if result.reason_code in _DISABLED_REASON_BY_CODE:
            return False, _DISABLED_REASON_BY_CODE[result.reason_code]
    if derivation.codes:
        return False, derivation.codes[0]
    return False, failing[0].message


app = FastAPI(
    title="shell-mcp",
    version="1.0.0",
    description="MCP server for sandboxed shell command execution",
)

attach_auth_middleware(
    app, require_auth_token("shell-mcp", "MCP_SHELL_AUTH_TOKEN", _cfg.auth_token)
)


def _error_body(exc: BaseException) -> dict[str, str]:
    """Build the error envelope, where `detail` is the display reason and `error_type` is the code.

    The code is written only when the exception carries one, so an error with no recorded reason
    keeps the current body shape and the transport's `tool` fallback. The server states no code
    table of its own: the value is the name the mapping module decides.
    """
    body = {"detail": str(exc)}
    if getattr(exc, EXCEPTION_CODE_FIELD, None) is not None:
        body["error_type"] = code_for_exception(exc)
    return body


@app.exception_handler(ShellAuthorizationError)
async def _on_shell_auth_error(_req: Any, exc: ShellAuthorizationError) -> JSONResponse:
    """Handle authorization errors by returning a 403 response that carries the stable code."""
    return JSONResponse(_error_body(exc), status_code=403)


@app.exception_handler(ShellValidationError)
async def _on_shell_validation_error(
    _req: Any, exc: ShellValidationError
) -> JSONResponse:
    """Handle validation errors by returning a 422 response that carries the stable code."""
    return JSONResponse(_error_body(exc), status_code=422)


# ──────────────────────────────────────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────────────────────────────────────


@app.get("/health")
async def health() -> JSONResponse:
    """Health check endpoint. Readiness is the single derivation over the static prerequisites.

    `sh` is not a readiness input: the handler reports what `derive_readiness()` derives from the
    prerequisite results, so the status display, tool availability, and dispatch read the same
    state, codes, and counts. No dependency entry is written here.
    """
    deps: dict[str, str] = {}
    dedup_details = dedup_health_details()
    details: dict[str, object] = {
        "service": "shell-mcp",
        "sandbox_backend": _service.sandbox_backend,
    }
    details.update(dedup_details)
    result: JSONResponse = make_health_response(
        deps,
        details,
        security=_security_posture,
        prerequisites=_shell_prerequisites(_cfg, dedup_details),
        counts=_shell_counts(_cfg),
        declared_capabilities=(SHELL_CAPABILITY,),
    )
    return result


# ──────────────────────────────────────────────────────────────────────────────
# Tool dispatch and unified call endpoint
# ──────────────────────────────────────────────────────────────────────────────


async def _dispatch_shell_tool(
    name: str, args: ToolArgs, context: ExecutionContext | None = None
) -> DispatchResult:
    """Route shell tool calls through the service's dispatch table."""
    return await dispatch_tool(
        _service.get_dispatch_table(), name, args, context=context
    )


@app.get("/v1/tools")
async def list_tools(include_disabled: bool = False) -> dict[str, Any]:
    """List available shell tools with schema_version and server_key="shell"."""
    annotated = [
        {**t, "enabled": enabled, "disabled_reason": reason}
        for t in TOOL_LIST
        for enabled, reason in [_shell_tool_availability(_cfg, t["name"])]
    ]
    return build_tools_response(
        cast("list[McpTool]", annotated),
        SHELL_SERVER_KEY,
        include_disabled=include_disabled,
    )


def _audit_failure_response(response: CallToolResponse) -> CallToolResponse:
    """Return the response the boundary reports when the Writer refused this call's append.

    The code and the write outcome are read from the vocabulary source and the mapping table, so
    neither is named here. `is_error` is the handler-level failure for this case: a
    refused append leaves no record, so the call must not read as a plain success.
    """
    return response.model_copy(
        update={
            "is_error": True,
            "error_type": AUDIT_UNAVAILABLE,
            "write_outcome": CODE_OUTCOME[AUDIT_UNAVAILABLE],
        }
    )


@app.post("/v1/call_tool", response_model=CallToolResponse)
async def call_tool(req: CallToolRequest, request: Request) -> CallToolResponse:
    """Dispatch an MCP tool call through the shell service with one audit record.

    One emission helper is called on every path, so the record is appended whichever branch the
    call takes, including the path that raises. A `finally` cannot change the response the handler
    already returned, so the append decision has to be read before a response is chosen. The guard is
    built at call entry with the shell kind, before the disabled-tool and the
    malformed-context branches, so every path shares it, and the detail values are the redacted ones
    `shell_audit_details` returns. The correlation fields are the three request values the boundary
    reads, and `operation_id` stays empty. Shell writes the completion record only.
    """
    session_id, request_id, idempotency_key = extract_request_context(request)
    emission = AuditEmission(
        audit_client(),
        session_id=session_id,
        request_id=request_id,
        action=req.name,
        target_type="command",
        idempotency_key=idempotency_key,
    )
    argv = [str(value) for value in (req.args.get("argv") or ())]
    details = {
        "cmd": hash_command(argv[0] if argv else ""),
        "argv": hash_arguments(argv),
        "cwd": cwd_identifier(
            str(req.args.get("cwd") or ""), _cfg.shell_cwd_allowed_dirs
        ),
    }
    target = command_identity(argv, _cfg.command_allowlist)

    def emit(outcome: str, error_code: str) -> bool:
        """Append this path's record and report whether the append landed (INV-04)."""
        try:
            return emission.emit(
                target=target, outcome=outcome, error_code=error_code, details=details
            )
        except AuditUnavailableError as exc:
            count_and_report(str(exc), req.name)
            return False

    def respond(
        outcome: str, error_code: str, response: CallToolResponse
    ) -> CallToolResponse:
        """Return the response the append result decides for a path that has one."""
        return (
            response if emit(outcome, error_code) else _audit_failure_response(response)
        )

    enabled, reason = _shell_tool_availability(_cfg, req.name)
    if not enabled:
        # Rejected before dispatch, so no command runs and no state is created.
        return respond(
            "rejected",
            "tool_disabled",
            CallToolResponse(result=f"Tool disabled: {reason}", is_error=True),
        )

    try:
        exec_ctx = extract_execution_context(request, req.name, req.args)
    except ExecutionContextError as exc:
        return respond(
            "rejected",
            "validation_error",
            CallToolResponse(result=f"Validation error: {exc}", is_error=True),
        )

    try:
        r = await _dispatch_shell_tool(req.name, req.args, context=exec_ctx)
    except (ShellAuthorizationError, ShellValidationError) as exc:
        # A path that raises has no response to change, so the record is appended here and the
        # status-code handlers keep reporting the code the exception carries. The outcome is the
        # value the shared rule derives from that code, so a failure is not recorded as `ok`.
        code = code_for_exception(exc)
        emit(derive_audit_outcome(code, failed=True), code)
        raise
    return respond(r.outcome, r.error_type or "", _to_call_tool_response(r))


# ──────────────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────────────


class ShellMCPServer(MCPServer):
    """MCPServer subclass for shell-mcp."""

    server_name = SERVER_NAME
    server_version = "1.0.0"
    # The key this process's audit client stamps as its `service`.
    server_key = SHELL_SERVER_KEY
    http_port = 8009
    own_config_file = SHELL_OWN_CONFIG_FILE
    app_module = "mcp_servers.shell.shell_server:app"
    mcp_tools = TOOL_LIST

    async def dispatch(
        self,
        name: str,
        args: dict[str, Any],
        context: ExecutionContext | None = None,
    ) -> DispatchResult:
        """Dispatch a tool by name with the given arguments via the shell service."""
        return await _dispatch_shell_tool(name, args, context=context)


def _enforce_posture_gate() -> None:
    """Refuse HTTP bind when the posture is not validated; the one copy of the gate rule is in
    `shared.security.startup_flow.enforce_posture_gate`.

    This wrapper supplies only its posture, logger, and label "shell-mcp".
    """
    enforce_posture_gate(_security_posture, logger, "shell-mcp")


if __name__ == "__main__":
    server = ShellMCPServer()
    server.run_http()
