## Goal
Delete the unused `McpStatusService._get_http_status` probe (`REQ-001`) and keep the sandbox-backend extraction covered by porting its two tests to `_get_http_status_with_interpretation` (`REQ-003`), leaving the interpreted probe unchanged (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the method deletion and the two ported tests in the companion test file. Not in scope: `cfg` typing, the redundant cast, the lifecycle getattr, `_probe_mcp_health_detail`, and the `/mcp status` renderer.

## Assumptions
- The interpreted probe has no test of its own for `sandbox_backend`: `rg -n sandbox_backend tests/agent/services/test_agent_mcp_status.py` matches only the two tests of the dead variant (Plan Step 2), so the tests are ported, not deleted.
- Overlap on `scripts/agent/services/mcp_status.py` with the `cfg` typing, redundant cast, and lifecycle getattr Plans was judged compatible: each edits a different function or import name; land one at a time and re-read the `typing` import line before editing.
- `registry/manifests/agent_api.yaml` changed upstream after the Plan's evidence revision; `rg` shows it still lists only the `McpStatusService` class and no private member, so the Plan's claim holds.

## Design decisions
- Delete rather than wrap: no caller, comment, or document states a planned narrow probe.
- Port the tests first and run them green while the dead variant still exists, so the deletion is provably behavior-neutral for the live path.

## Alternatives considered
A thin wrapper over the interpreted probe was rejected: it would keep a second public-ish shape with no caller and no stated need.

## Implementation
### Target file
`scripts/agent/services/mcp_status.py`

### Procedure
1. In `tests/agent/services/test_agent_mcp_status.py`, re-point `TestGetHttpStatusSandboxBackend` at `_get_http_status_with_interpretation`. 2. Run the two tests green. 3. Delete `_get_http_status` from `scripts/agent/services/mcp_status.py`. 4. Run the validation plan.

### Method
Both tests unpack the ten-tuple `(availability, sandbox, restart_rec, op_action, reason, self_reported_status, dep_summary, detail_summary, parse_failure_reason, probe_result)` and assert index 0 equals `McpAvailability.OK` and index 1 equals `"firejail"` or `""`. The fake client and response classes stay unchanged. Update the class docstring sentence that names `_get_http_status`.

### Details
The method to delete spans from `async def _get_http_status(` to the line before `async def _get_http_status_with_interpretation(`. After deletion `rg -n "_get_http_status\b" scripts tests` must return no match and `HTTPStatus`, `McpAvailability`, and `_probe_mcp_health_detail` imports must remain used by the interpreted variant (run ruff to confirm).

### Companion test files
- `tests/agent/services/test_agent_mcp_status.py`
  - Procedure: Re-point the two sandbox tests and the docstring at `_get_http_status_with_interpretation` and unpack its ten-tuple.
  - Validation: `uv run pytest tests/agent/services/test_agent_mcp_status.py` passes before and after the source deletion.

## Compatibility considerations
N/A: the method is private and has no non-test caller; the manifest lists only the class.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
Revert the commit; the deleted method and the original tests return together.

## Validation plan
- `uv run pytest tests/agent/services/test_agent_mcp_status.py` before and after the deletion
- `uv run pytest tests/agent/services` then `uv run pytest tests/agent`
- `uv run mypy scripts/agent/services` and `uv run ruff check scripts/agent/services`
- `uv run python tools/check_module_size.py` and `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- `rg -n "_get_http_status\b" scripts tests` returns no match (`REQ-001`).
- The two ported tests pass against the interpreted probe with the same assertions (`REQ-003`).
- `_get_http_status_with_interpretation` is byte-unchanged (`REQ-002`).
- All validation commands pass with no new suppression.

## Out of Scope
- Typing the `cfg` parameter, deleting the cast, and the lifecycle getattr (separate Plans).
- Any change to the `/mcp status` renderer or `agent/shared/health_models.py`.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Port the two sandbox tests to the interpreted probe and run them green (companion test file) | Completed | — | — | two tests re-pointed to _get_http_status_with_interpretation, unpacking its ten-tuple, assertions on index 0 and 1 unchanged; fake client and response classes unchanged. Finding, the procedure names a class docstring sentence: TestGetHttpStatusSandboxBackend has no class docstring at HEAD, the sentence naming _get_http_status is the first test's docstring, and that was updated; test names stayed so node ids are unchanged. Ran green (2 passed) while the dead variant still existed, as the Design decision requires. |
| 2 | Delete `_get_http_status` from `scripts/agent/services/mcp_status.py` | Completed | — | — | deleted the 49-line block from async def _get_http_status( to the line before the interpreted variant; the interpreted probe is byte-unchanged (the file diff contains no added lines); rg _get_http_status\b over scripts tests returns no match; HTTPStatus, McpAvailability and _probe_mcp_health_detail remain used by the interpreted variant, ruff reports no F401. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | validation plan green: test file 31 passed before and after, tests/agent/services 768 passed, tests/agent 5711 passed, ruff and mypy clean (731 files, no new suppression), check_module_size all modules under 32768 B, generate_reference_table --check no drift, gates pass. Full filtered suite confirmation: 19,718 passed, 1 skipped. |
| 4 | Update documentation: N/A, no document names the method | N/A | — | — | verified no document names the method: rg over docs returns no match. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003` (delete the dead probe, keep the live one unchanged, keep sandbox coverage)
- **Source issue**: issues/20261214-141001_mcprev001_delete-uninterpreted-status-probe.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-094652_mcprev001_delete-uninterpreted-status-probe.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-100921
- **Related target files**: `scripts/agent/services/mcp_status.py`, `tests/agent/services/test_agent_mcp_status.py`
