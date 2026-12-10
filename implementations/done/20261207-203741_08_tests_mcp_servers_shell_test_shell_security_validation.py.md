## Goal
State the refusal rule that `tests/mcp_servers/shell/test_shell_security_validation.py` pins at line 56 instead of the requirement id it carries (REQ-003, REQ-004, REQ-005).

## Scope
**Release unit**: runner constructor state

Phase 3 belongs to this unit, so the plan assigns this row to it; the row's own responsibility is wording inside one test module and shares no line with the parameter removal.

Wording only, inside one test module. No assertion changes; the startup-support cases are another plan's row.

## Assumptions
- Inventory re-run at the recorded revision (`f2606be795e4`) confirms one marker: `(REQ-005)` in the test docstring at line 56. The module docstring already names the real repository path, and the helper file it names, `scripts/mcp_servers/shell/shell_service_static_helpers.py`, exists today, so REQ-002 and REQ-003 are already satisfied for this file.
- Inventory re-run at execution HEAD (`9639ff0d6`): 21 lines carry the four kinds, so the recorded marker is a subset of the scope and the recorded line number is stale. No citation is required, and the gate accepts the module on the Canonical Source Registry path its docstring names, which is not one of AC-2's four kinds. Grammar repair is part of the cycle: docstring openings that read as clauses after the strip were capitalized, and the clause that named the plan as the source of a rule was rewritten to name the rule.
- The module carries no taxonomy marker and is outside `tools/check_test_taxonomy.py`'s classified areas, so no citation is required after removal.
- `tests/conftest.py:356-364` reports the sandbox binary as present when it is not, which is what lets collection succeed on a host without it; that fixture and the patch at line 34 are plan shellmcp005's row. The wording here must not state that a real sandbox binary ran, because the assertions run against the patched lookup.
- Baseline measured at the recorded revision: `uv run pytest tests/mcp_servers/shell -q` 147 passed, `uv run python tools/check_test_taxonomy.py` no findings.

## Design decisions
- The test docstring states the rule as a behavior: no backend value reaches the caller unless the validator proves it safe, which is what the assertion checks, so the identifier is not needed.

## Alternatives considered
- Keep the id as a citation: rejected, because the module is not marker-carrying, so the gate requires no citation, and AC-2 forbids a requirement id in a test docstring.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_security_validation.py`
### Procedure
1. Rewrite the test docstring at line 56 so it states that every backend value is refused unless the validator proves it safe.
2. Leave the module docstring unchanged: it already names the real path and the helper module that exists.
3. Change no assertion, no fixture, and no test name, and do not touch the startup-support cases.
### Method
One test-docstring rewrite inside one test module; no marker, no assertion change.
### Details
- The rewrite keeps the distinction the module asserts between a refusal and a runtime degradation, which is the shape the health contract depends on.
### Companion test files
N/A: this row is the test row and the plan lists no companion for it.

## Compatibility considerations
- Module-local; the startup-support cases belong to plan shellmcp005, so this file cannot be read as the readiness contract until that row lands.

## Security considerations
- The module is the fail-closed control for backend selection; the wording must not soften a refusal into a warning, and must not describe a sandbox that did not run.

## Rollback considerations
N/A: comment-only change; revert the file.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_security_validation.py`, `uv run mypy tests/mcp_servers/shell/test_shell_security_validation.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_security_validation.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `uv run python tools/check_test_taxonomy.py` — no finding.

## Completion criteria
- No requirement id remains in the module, the docstring names the real path, and the startup-support cases are unchanged until their owning plan lands (REQ-003, REQ-004, REQ-005, AC-1, AC-5).

## Out of Scope
- The startup-support and readiness cases, which plan shellmcp005 owns.
- The `conftest.py` sandbox-lookup patch, which plan shellmcp005 owns.
- `docs/*.md`: this plan has no documentation target row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261210-140000 | Runs after plans shellmcp001 to shellmcp005 land (Phase 1 stop condition). Executed at execution HEAD: 21 marked lines rewritten; the wording describes the patched sandbox lookup, not a real binary. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261210-140000 | This row is the test row; no test is added or deleted. This row is the test row; no test is added or deleted and no assertion is weakened. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261210-140000 | Wording describes the patched sandbox lookup, not a real binary. Per-file gates clean: ruff, ruff format, mypy, `check_test_taxonomy.py` no findings; 45 passed for the module, 362 passed for `tests/mcp_servers/shell` against the recorded 147. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261210-140000 | No `docs/*.md` row in this plan. No `docs/*.md` row. |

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
- **Related target files**: `tests/mcp_servers/shell/test_shell_security_validation.py`
