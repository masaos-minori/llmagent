## Goal
Assert the contract at the wire boundary: `GET /v1/tools` returns the generated schema through the real application, and the dispatch route returns the preview payload shape for a preview call (REQ-006, REQ-008, REQ-010, REQ-014).

## Scope
**Release unit**: generated schema source

Modification of one existing endpoint test module: the tool-list assertions gain schema content, and the dispatch-route section gains the preview payload shape.

## Assumptions
- The existing `TestToolsListEndpoint` cases (`tests/mcp_servers/shell/test_shell_server_endpoints.py:95-124`) assert tool presence, `server_key`, and the disabled gating, not schema content, so the new assertion is an addition rather than a replacement (AC-10). Corrected citation, 2026-12-09.
- **Step 3a correction (2026-12-09)**: the dispatch-route section is `TestShellMCPServerDispatch` at `tests/mcp_servers/shell/test_shell_server_endpoints.py:421`, not `:130-216`; `:147-226` is `TestCallToolEndpoint`, which uses the `_FakeService` stand-in (`:58-60`), the `isolated_dedup` fixture, and asserts tool names and audit records, not a plan record. The stand-in exposes only what `scripts/mcp_servers/shell/shell_server.py` touches, so the preview case binds the real `ShellService` with the subprocess-creation boundary patched, because the plan record must reach the wire.
- The audit assertion uses `build_audit_fixture(service="shell")` with the client configured through `dispatch.configure_audit_client()` (`tests/mcp_servers/shell/test_shell_server_endpoints.py:48-56`), so a preview that emits no event is asserted through the same fixture (REQ-005, AC-3). Corrected citation, 2026-12-09.
- The wire pattern is `tests/mcp_servers/github/test_github_tool_schema.py`, which reads the payload through the real FastAPI application; this file already reads the real application through `TestClient` (`tests/mcp_servers/shell/test_shell_server_endpoints.py:91-92`). Corrected citation, 2026-12-09.
- `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:66-70`), so no gate-required marker is needed for this file. **Correction, 2026-12-09**: the file's existing cases do carry a marker in `TestErrorEnvelope` (`tests/mcp_servers/shell/test_shell_server_endpoints.py:393`, `:417`, `:438`), so the new cases follow the file's existing usage of `@pytest.mark.contract` rather than adding a marker the file does not use. The gate reports no findings either way, because the area is not classified.
- Baseline: `uv run pytest tests/mcp_servers/shell -q` = 147 passed, and this file is the highest-churn test target in the Plan (6 commits in 30 days, plan Historical analysis). New cases add to the count. Re-baselined 2026-12-09: 262 passed.

## Design decisions
- Assert the schema through the route rather than only in-process, because the plan names the wire boundary as the guard against contract drift (plan Test seams, AC-4); plan row 8 keeps the in-process equality as the source pin.
- Assert the preview payload as the shape the dispatch branch produces (`execution_mode="preview"`, `side_effect_applied=False`, `is_error` false for an allowed request), so the test does not depend on the response envelope shape owned by the frozen shellmcp002 Plan.
- Keep the existing disabled-gate and field-order cases unchanged, since AC-10 names this file as a passing consumer.

## Alternatives considered
- Assert the preview payload through `_FakeService` by making the stand-in return a plan: rejected, because the point is that the route reports the record the real service builds through the plan builder, and a stand-in cannot show that.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_server_endpoints.py`
### Procedure
1. Add a `GET /v1/tools` case asserting `shell_run`'s `inputSchema` equals `build_input_schema(ShellRunRequest)`, including the bounds, the `required` list, and the per-field descriptions (REQ-006, REQ-008, AC-4).
2. Add a dispatch-route case for a preview call that asserts `execution_mode` is `preview`, `side_effect_applied` is false, and the output is the plan record rendered, with no dedup acquisition recorded in the isolated fixture (REQ-010, REQ-005, AC-4, AC-3).
3. Add the wire-boundary denial case: a request the policy refuses reaches the existing error-result shape with the same outcome and code, so the route reports the denial the plan builder returns (REQ-004, AC-2).
4. Keep the existing tool-presence, disabled-gating, field-order, and dispatch cases unchanged (AC-10).
5. Name the requirement ID in each new case so the requirement-to-test mapping is readable from the file.

### Method
Three added cases in an existing module; no fixture change, no marker change, no change to the stand-in's contract.

### Details
- The route itself is coverage-omitted (`pyproject.toml`), so the assertions here read the published contract through the application while the plan logic is measured through the modules that build it (plan Design).
- The preview case patches the subprocess-creation boundary, so no real process is created and no case depends on the host `firejail` binary.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- **Audit boundary, 2026-12-09 (same decision as plan row 7)**: `dispatch_tool`'s preview branch performs no audit decision (`scripts/mcp_servers/dispatch.py:561-577`), so the programmatic-path case asserts the audit fixture's event list stays empty, while the wire denial case asserts the record the FastAPI route's per-call guard appends for an authenticated call. The two assertions are different decision points and neither is the service handler.
- Post-implementation positions, 2026-12-09: the schema case is `tests/mcp_servers/shell/test_shell_server_endpoints.py:134` in `TestToolsListEndpoint`; the wire denial case is `:459` in `TestErrorEnvelope`; the preview case is `:530` in `TestShellMCPServerDispatch`. The file reads 18 passed (15 baseline cases + 3 new cases).

### Companion test files
N/A: this row's path is named only in its own Related Tests cell, so it carries its own document and no companion.

## Compatibility considerations
- The same file is targeted by the frozen shellmcp001, shellmcp002, and shellmcp003 Plans; each adds assertions for its own contract, and the cases this row adds assert no other Plan's contract, so apply this row after those rows (plan Assumptions).
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` and `tests/mcp_servers/test_tool_schema.py` must keep passing unchanged (AC-10).
- The file depends on plan rows 3, 4, and 5 landing in plan order, because the generated schema and the preview payload are produced there.

## Security considerations
- The wire assertion is the control that keeps a published contract from differing from what the server enforces at the Agent boundary (AC-5 is asserted by plan row 11).

## Rollback considerations
N/A: revert the commit; the added cases belong to the generated-schema-source unit and must roll back with plan rows 3 and 4.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_server_endpoints.py`, `uv run mypy tests/mcp_servers/shell/test_shell_server_endpoints.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline, re-baselined 2026-12-09 to 262 passed (plan Validation plan).
- `uv run pytest tests/mcp_servers/test_tool_schema.py tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -q` for the unchanged consumers.
- `uv run python tools/check_test_taxonomy.py`; `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `GET /v1/tools` returns the generated schema for `shell_run` through the real application, and the dispatch route reports the preview payload shape with no dedup acquisition (AC-4, AC-3, AC-7 through the error shape).

## Out of Scope
- The in-process schema equality, which plan row 8 asserts.
- The Agent-boundary bounds enforcement, which plan row 11 asserts.
- The response envelope shape, which the frozen shellmcp002 Plan owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-190500 | 20261209-190500 | Depends on plan rows 3, 4, and 5; apply after the frozen shellmcp001, shellmcp002, shellmcp003 rows. Applied 2026-12-09. Three cases: wire schema case at :134, wire denial case at :459, preview payload case at :530. Existing cases unchanged, no fixture change, no stand-in contract change. Marker follows the file's existing usage; see the Assumptions correction. |
| 2 | Add or update tests per Validation plan | Completed | 20261209-190500 | 20261209-190500 | This row is the test row; existing cases unchanged per AC-10. 18 passed in this file, 15 baseline plus 3 new. tests/mcp_servers/shell = 292 passed. Consumers test_tool_schema.py and cicd/test_tool_server_layer_consistency.py = 70 passed unchanged, AC-10. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-190500 | 20261209-195000 | Highest-churn test target in the Plan (6 commits in 30 days). ruff check and format, mypy with only the pre-existing tests/conftest.py:364 finding, check_test_taxonomy, check_mock_patch_targets, check_docstrings, detect_stale_references, run_validation_gates pass. Coverage and the full-suite run are pending at end of batch, AC-11. Full-suite run at end of batch (2026-12-09): 18663 passed, 4 skipped, 0 failed with the plan marker filter; diff-cover 95 percent against the 90 threshold. The first run reported one failure in tests, and no target file of this batch is affected: the failing case tests/agent/test_agent_session.py TestSessionIdConcurrency test_concurrent_starts_all_persisted passes in isolation and on rerun, so it is a flaky parallel-execution failure unrelated to this batch. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is plan row 14. Documentation is plan rows 13 and 14. |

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
- **Requirement ID**: REQ-006, REQ-008, REQ-010, REQ-014
- **Source issue**: `issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-183002
- **Related target files**: `tests/mcp_servers/shell/test_shell_server_endpoints.py`
