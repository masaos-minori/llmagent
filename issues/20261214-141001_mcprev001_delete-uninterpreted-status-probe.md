# Delete the uninterpreted health probe

## Priority
High

## Summary
`McpStatusService._get_http_status()` is a five-tuple health probe that no production code calls, and its body-extraction block is a verbatim copy of the same block inside `_get_http_status_with_interpretation()`. The interpreted variant is the only one the service uses. Delete the uninterpreted variant and the two tests that call it directly, or record why the narrower probe is being kept.

## Background
- `scripts/agent/services/mcp_status.py:239-283` defines `async def _get_http_status(self, probe, url, headers=None, *, timeout_sec=None) -> tuple[McpAvailability, str, bool, bool, str]`.
- Production callers: none. `rg -n "_get_http_status\b" scripts tests` returns the `def` at `mcp_status.py:239` plus three hits in `tests/agent/services/test_agent_mcp_status.py` (the docstring at line 93 "_get_http_status reads sandbox_backend from details dict.", and the two calls at lines 117 and 148: `) = await service._get_http_status(_FakeClient(), "http://localhost:8009")`).
- The interpreted variant: `scripts/agent/services/mcp_status.py:288-...` `async def _get_http_status_with_interpretation(...)`, returning the ten-element tuple `(availability, sandbox, restart_rec, op_action, reason, self_reported_status, dep_summary, detail_summary, parse_failure_reason, probe_result)`. Its one production call site is `mcp_status.py:167` inside `_probe_single_server_with_interpretation()`, which is itself called only from `probe_all()` (`mcp_status.py:128`).
- The duplicated block. Uninterpreted variant, `mcp_status.py:257-269`:
  ```
  sandbox = ""
  reason = ""
  if probe_result.body and isinstance(probe_result.body, dict):
      details = probe_result.body.get("details", {})
      if isinstance(details, dict):
          sb = details.get("sandbox_backend", "")
          if sb:
              sandbox = str(sb)
      reason_raw = probe_result.body.get("reason") or probe_result.body.get("message")
      if reason_raw is not None:
          reason = str(reason_raw)
  ```
  Interpreted variant, `mcp_status.py:340-356`: the same statements, character for character, followed by the `interpret_health_body(probe_result.body)` block that the uninterpreted variant lacks.
- Both variants start from the same `_probe_mcp_health_detail(probe, url, headers, timeout_sec=timeout_sec)` call (`mcp_status.py:253` and `:334`), imported from `agent.services.mcp_health` (`mcp_status.py:22`).
- The uninterpreted variant's status-code mapping (`OK` / `HTTP_ERROR` / `FAIL` / `NO_URL`, `mcp_status.py:271-283`) is also present in the interpreted variant, so deleting the former does not remove any mapping logic.
(Explicit in code, Confidence: High.)

## Problem
Two probes of the same endpoint in one class, one of them unreachable. The dead one is not a smaller, cheaper alternative to the live one: it re-implements the body-extraction block verbatim, so a change to how `details.sandbox_backend` or `reason`/`message` are read must be applied twice, and the tests for the dead variant (`test_agent_mcp_status.py:93`, `:117`, `:148`) keep exercising the copy. A reader comparing the two methods cannot tell which is canonical, and the name pair (`_get_http_status` vs `_get_http_status_with_interpretation`) suggests the "with interpretation" suffix is an optional decoration rather than the only supported path.

The dead variant also fixes a return shape nobody consumes: `tuple[McpAvailability, str, bool, bool, str]`. If a future caller wanted only availability plus reason, the correct move is a narrow wrapper over the interpreted probe, not a second full probe with its own extraction code.

## Reason for Change
This is the largest finding in the MCP-call batch by removal size (roughly 45 lines plus three test cases), and it is the batch's only pure dead-code-plus-duplication item: the rest of the batch is type and duplication hygiene that keeps the code in place. Removing it also shrinks the surface the other batch items touch - `mcp_status.py` is edited by `mcprev003`, `mcprev007`, and `mcprev008`, and one fewer probe in that file makes those edits smaller.

## Implementation Intent
Delete rather than merge:
- Remove `_get_http_status()` from `McpStatusService`.
- Remove `tests/agent/services/test_agent_mcp_status.py`'s two direct calls (lines 117 and 148) and their class docstring sentence (line 93), keeping the sandbox/reason coverage on the interpreted path - confirm an equivalent assertion already exists for `_get_http_status_with_interpretation`, and if it does not, move the two assertions to the interpreted variant rather than dropping the behavior.
- If the maintainer decides the narrow probe is worth keeping, the alternative is to make it a one-line adapter that calls the interpreted variant and discards the interpretation fields, so the extraction block exists exactly once. Record which option was chosen.

## Target Files or Areas
- `scripts/agent/services/mcp_status.py` (`_get_http_status`, lines 239-283)
- `tests/agent/services/test_agent_mcp_status.py` (lines 93, 117, 148)

## Required Changes
- Delete the method, or rewrite it as a wrapper over `_get_http_status_with_interpretation()` that contains no body-extraction code of its own.
- Keep `_get_http_status_with_interpretation()` behavior unchanged: same ten-element tuple, same `NO_URL` early return, same `interpret_health_body` handling and `parse_failure_reason` semantics.
- Update the tests so the sandbox_backend and reason extraction behavior remains covered after the deletion.

## Constraints
- The interpreted probe's contract is requirement-pinned: `timeout_sec` is the server's effective `health_timeout` (REQ-001) - the docstrings on both variants state this, and `probe_all()` passes `get_effective_health_timeout(cfg)` (`mcp_status.py:123`). Any surviving path must keep passing the effective timeout.
- `McpAvailability`, `McpTier`, and the rest of `agent/services/enums.py` vocabulary stays the single source for availability labels; do not introduce new availability members for a narrower probe.
- `interpret_health_body()` (`agent/shared/health_models.py`) stays the only interpreter of a health body; a retained narrow probe must not parse the body again.
- Deleting a private method requires no manifest change: `rg -n "_get_http_status" registry/manifests` must be checked, but private underscore-prefixed members are not manifest entries (verify with `uv run python tools/generate_reference_table.py --check`).
- `tests/agent/services/test_agent_mcp_status.py` must not lose its coverage of `details.sandbox_backend` and `reason`/`message` extraction; that behavior is user-visible in `/mcp status` output.

## Acceptance Criteria
- `rg -n "_get_http_status\b" scripts tests` returns no match for the deleted variant (only `_get_http_status_with_interpretation` matches remain), or exactly one probe implementation whose extraction block appears once (`rg -c "sandbox_backend" scripts/agent/services/mcp_status.py` drops by one occurrence).
- `uv run pytest tests/agent/services/test_agent_mcp_status.py` passes.
- `uv run mypy scripts/agent/services` and `uv run ruff check scripts/agent/services` pass with no new suppression (`rules/coding.md:42`), and `rg -c "type: ignore" scripts/agent/services/mcp_status.py` is unchanged (that file currently has none).
- `uv run python tools/check_module_size.py` stays ALL OK (the file is 16133 B today and shrinks).

## Testing Expectations
- Run `uv run pytest tests/agent/services/test_agent_mcp_status.py` first, then `uv run pytest tests/agent/services`, then `uv run pytest tests/agent`.
- Confirm the interpreted path still covers the two behaviors the deleted tests asserted (sandbox_backend read from `details`, reason read from `reason` or `message`); if a new assertion is needed, add it to the interpreted variant's test class.
- `uv run mypy scripts/agent/services`, `uv run ruff check scripts/agent/services`.

## Documentation Impact
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md` documents health probing and the health-body fields; it names no private method (no `rg "MCP_MAX_RESPONSE_BYTES"`-style code claim here). `rg -n "_get_http_status" docs registry` currently returns no match, so no prose or manifest change is expected. Run the `rules/tool-gates.md` doc gates only if a document is actually edited.

## Out of Scope
- The `_probe_single_server_with_interpretation()` parameter typing (`issues/20261214-141003_mcprev003_type-status-probe-config.md`) and the redundant `cast()` in `_resolve_health_state()` (`issues/20261214-141007_mcprev007_delete-redundant-health-cast.md`), which edit the same file.
- `_probe_mcp_health_detail()` itself and the health-body contract in `agent/shared/health_models.py`.
- `/mcp status` renderer behavior (`cmd_mcp.py`), owned by `issues/20261214-102125_replrev007_dedup-runtime-tools-reporting.md`.
- Response-size truncation on the MCP-server side (`scripts/mcp_servers/server.py`), which is a separate docs/code contradiction recorded in the MCP-server batch rather than here.

## Dependencies
- Independent of the other `mcprev` items behaviorally, but four items edit `scripts/agent/services/mcp_status.py` (`mcprev001`, `mcprev003`, `mcprev007`, `mcprev008`); land one at a time.
- No dependency on the startup batch (`startuprev003`) or the REPL batch (`replrev007`): both were checked against this candidate and neither covers a cross-module duplicate probe.

## Unresolved Questions
- Needs confirmation: whether the uninterpreted probe is intentionally retained for a planned caller (for example a cheap readiness check that must not pay for `interpret_health_body`). No caller, comment, or document states that intent (`不明`).
- Needs confirmation: whether the intended resolution is deletion or a thin wrapper over the interpreted probe. The wrapper keeps a public-ish narrow API for `cmd_mcp`-style callers; deletion assumes none are planned (`不明`).
- Needs confirmation: whether `tests/agent/services/test_agent_mcp_status.py:93-148` cover any behavior not covered on the interpreted path. Both tests call the private method directly, which is what makes them look like coverage of the deletion candidate rather than of the behavior (`不明`).

## AI Implementation Instruction
Delete `_get_http_status()` and its two direct-call tests. Before deleting, confirm with the tests that the same assertions pass against `_get_http_status_with_interpretation()`; if they do not, port the assertions first and then delete. Do not merge the two methods by making the uninterpreted one call the interpreted one unless the maintainer chooses that option.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-141001
- **Related target files**: `scripts/agent/services/mcp_status.py`, `tests/agent/services/test_agent_mcp_status.py`
