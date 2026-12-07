## Goal
State the posture and bind-gate behavior that `tests/mcp_servers/shell/test_shell_health_posture.py` pins, instead of the acceptance ids and the plan-row reference it carries (REQ-003, REQ-004, REQ-005).

## Scope
**Release unit**: runner constructor state

Phase 3 belongs to this unit, so the plan assigns this row to it; the row's own responsibility is wording inside one test module and shares no line with the parameter removal.

Wording only, inside one test module. No assertion changes, and the readiness cases stay as another plan's row.

## Assumptions
- Inventory re-run at the recorded revision (`f2606be795e4`) confirms the markers at lines 4, 53, 91, 117: requirement ids in the docstring, `AC-002` in a test docstring, `AC-003` in a test docstring, and a reference to view row 42 with `REQ-009`.
- The module carries no taxonomy marker and is outside `tools/check_test_taxonomy.py`'s classified areas, so no citation is required after removal.
- The `sh` readiness pin and the per-state readiness assertions are plan shellmcp005's row. Until that row lands, the code still checks the `sh` dependency at `scripts/mcp_servers/shell/shell_server.py:153`, so the wording must describe what the module asserts today, not the readiness rule the other plan will introduce.
- Baseline measured at the recorded revision: `uv run pytest tests/mcp_servers/shell -q` 147 passed, `uv run python tools/check_test_taxonomy.py` no findings.

## Design decisions
- The rewrite names the observable contract: the posture is built once from the already loaded config, the published payload carries no secret, and the bind is refused when validation fails. That is what the module asserts, so the wording can be stated without an identifier.

## Alternatives considered
- Move the readiness wording to the language plan shellmcp005 will introduce: rejected, because that would assert a rule the code does not implement until that row lands, and the plan's rule is that a characterization test is replaced only by the plan that owns the behavior.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_health_posture.py`
### Procedure
1. Rewrite the docstring at line 4 to state the posture publication and the bind gate for `scripts/mcp_servers/shell/shell_server.py`, without requirement ids.
2. Rewrite the test docstring at line 53 to state that the health response publishes the posture with no secret in it.
3. Rewrite the test docstring at line 91 to state that the health payload carries scalars and counts only, with no plan-row reference.
4. Rewrite the test docstring at line 117 to state that the server does not bind HTTP when validation fails.
5. Change no assertion, no fixture, and no test name.
### Method
Docstring rewrite inside one test module; no marker, no assertion change.
### Details
- The plan-row reference at line 91 is the only provenance marker of that kind; the requirement citation inside it is removed with it, which is permitted because the module is not marker-carrying.
### Companion test files
N/A: this row is the test row and the plan lists no companion for it.

## Compatibility considerations
- Module-local; the readiness pins are another plan's row, so this file's assertions cannot be read as the readiness contract until plan shellmcp005 lands.

## Security considerations
- The module pins the fail-closed bind gate; the wording must keep the refusal as a refusal, since the statement is the security control the test exists to prove.

## Rollback considerations
N/A: comment-only change; revert the file.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_health_posture.py`, `uv run mypy tests/mcp_servers/shell/test_shell_health_posture.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `uv run python tools/check_test_taxonomy.py` — no finding.

## Completion criteria
- No acceptance id, requirement id, or plan-row reference remains, and the readiness pins are unchanged until their owning plan lands (REQ-003, REQ-004, REQ-005, AC-1, AC-5).

## Out of Scope
- The `sh` readiness removal and the per-state readiness assertions, which plan shellmcp005 owns.
- The documentation sections that describe the posture, which plan shellmcp005 owns.
- `docs/*.md`: this plan has no documentation target row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Runs after plans shellmcp001 to shellmcp005 land (Phase 1 stop condition). |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test row; no test is added or deleted. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Wording must state today's assertions, not the readiness rule another plan introduces. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | No `docs/*.md` row in this plan. |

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
- **Requirement ID**: REQ-003, REQ-004, REQ-005
- **Source issue**: `issues/20261202-145120_shellmcp006_shell-test-docs-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-122723_shellmcp006_shell-test-docs-cleanup.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-203741
- **Related target files**: `tests/mcp_servers/shell/test_shell_health_posture.py`
