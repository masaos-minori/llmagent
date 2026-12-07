## Goal
Move the dispatch payloads in the endpoint test to the normalized vector, so the pinned wire shape matches the published schema (REQ-001).

## Scope
**Release unit**: normalized input form
Test-only row: the request payloads sent to `/v1/call_tool` and to `ShellMCPServer.dispatch()`.

## Assumptions
- The published schema is declared by `scripts/mcp_servers/shell/shell_tools.py` (row 7); this row asserts the shape through the real application, so it reads the schema the schema row produces.
- The module's docstring describes these tests as characterization tests of the FastAPI wiring, and the module carries no `pytestmark`; `tools/check_test_taxonomy.py` classifies modules in the classified areas `tests/agent` and `tests/shared` only, so this module is not required to carry a marker, and no marker change is made here. Sibling shell modules that assert contracts already carry `pytestmark = pytest.mark.contract` (`tests/mcp_servers/shell/test_shell_mcp_service.py:39`), so the change is a payload edit, not a re-classification.
- The handler is monkeypatched (`fake_service._dispatch_table["shell_run"]`), so no subprocess or filesystem access occurs; the change is the payload only.
- The Plan-level gate recorded in the Notes cells.

## Design decisions
- Rewrite the payloads to `{"argv": ["echo", "hi"]}` rather than keeping `command` as an accepted alias, so the test asserts the single input form (REQ-001, AC-1).
- Keep the audit-record field-order assertions unchanged: this row does not touch the event shape (`shellmcp003` owns it).

## Alternatives considered
- Add a second test for `argv` and leave the `command` payloads: rejected, because the model rejects `command` (row 3), so the retained tests would assert a form that no longer parses.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_server_endpoints.py`
### Procedure
1. Replace the five `json={"name": "shell_run", "args": {"command": ...}}` payloads (`tests/mcp_servers/shell/test_shell_server_endpoints.py:119`, `:144`, `:185`) with `{"argv": [...]}` vectors.
2. Update the idempotency case payload (`tests/mcp_servers/shell/test_shell_server_endpoints.py:224-227`) to the vector form.
3. Keep the asserted outcomes (status codes, `is_error`, the disabled-tool reason, the audit field order) unchanged, so only the input form moves.
4. Do not add a marker: the module is outside the classified areas `tests/agent` and `tests/shared`, so `tools/check_test_taxonomy.py` reports no finding for it either way; run the checker to confirm the change stays clean.

### Method
Payload edits inside existing test bodies; no new test class.

### Details
- Executed 2026-12-08. The payloads moved to the vector form as planned (42 changed lines), and the asserted outcomes are unchanged. `echo` and `true` were replaced by `["git", "log"]`, because under row 5 a command with no argument-shape contract entry is denied outright, so the previous payloads would no longer reach the handler; the disabled-allowlist fixture therefore uses `command_allowlist=["git"]` while the case still exercises the refusal path. The idempotency case reads the vector form and the handler assertion compares the same vector object.
- The disabled-allowlist case asserts the refusal text through the real application, so it still exercises the authorization path with the vector form.
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` pins the shell tool-name sets, not the payload shape, so it is unaffected.

### Companion test files
N/A: this row is itself a test-only row with no companion.

## Compatibility considerations
- Callers that send `command` break at the wire boundary; this is the intended breaking change of the release unit, and this test is the wire-level assertion of it.
- `rules/tool-gates.md` `check_module_size.py` gates `scripts/` and `tools/` modules only, so this test file's size is not gated; the source it covers, `scripts/mcp_servers/shell/shell_tools.py` at 2,476 B, is below the 32,768 B threshold.

## Security considerations
- A wire test that still sends `command` would keep the shlex re-derivation path alive in the test suite even after the model removes it, which is the divergence AC-1 closes.

## Rollback considerations
N/A: revert the commit together with row 7, the schema row of the same phase.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q`.
- `uv run python tools/check_test_taxonomy.py` and `uv run python tools/check_mock_patch_targets.py` for the monkeypatch usage, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Every `shell_run` dispatch payload in this file uses the normalized vector, and the module passes with the published schema (REQ-001, AC-1).

## Out of Scope
- The published schema declaration (row 7).
- The audit event shape (`shellmcp003`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: payloads converted to the vector form with the asserted outcomes unchanged; echo and true replaced by git log because a command with no contract entry is denied; module passes; full suite and diff-cover pass. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; this row is itself a test row. Executed 2026-12-08: payloads converted to the vector form with the asserted outcomes unchanged; echo and true replaced by git log because a command with no contract entry is denied; module passes; full suite and diff-cover pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: payloads converted to the vector form with the asserted outcomes unchanged; echo and true replaced by git log because a command with no contract entry is denied; module passes; full suite and diff-cover pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - documentation is out of scope for this row (rows 25-29 own it). |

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
- **Requirement ID**: REQ-001 (the single input form, asserted at the wire boundary)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `tests/mcp_servers/shell/test_shell_server_endpoints.py`
