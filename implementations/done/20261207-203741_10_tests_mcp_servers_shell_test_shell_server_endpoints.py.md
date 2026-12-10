## Goal
State the wiring behavior `tests/mcp_servers/shell/test_shell_server_endpoints.py` pins instead of the plan-row and requirement citation in its audit-fixture docstring (REQ-003, REQ-004, REQ-005).

## Scope
**Release unit**: runner constructor state

Phase 3 belongs to this unit, so the plan assigns this row to it; the row's own responsibility is wording inside one test module and shares no line with the parameter removal.

Wording only, inside one test module. No assertion, fixture signature, or marker changes.

## Assumptions
- Inventory re-run at the recorded revision (`f2606be795e4`) confirms one identifier: `(Plan row 24, REQ-001)` in the audit-fixture docstring at line 38. The module docstring names the real repository path and carries no plan row, requirement id, or acceptance id, so the plan's claim that the module docstring also carries the citation is not supported at the recorded revision; whether its wording must change is Needs-Confirmation (Needs-Confirmation). Resolved at execution: the module docstring carries no identifier, so it is left unchanged.
- Inventory re-run at execution HEAD (`9639ff0d6`): 14 lines carry the four kinds, so the recorded citation is a subset of the scope and the recorded line number is stale. The recorded claim that the module carries no taxonomy marker is stale: five tests carry `contract` decorators, so the gate requires a citation, and it is satisfied by the Canonical Source Registry path the module docstring names, which AC-2 does not strip, so nothing was added. Grammar repair is part of the cycle: the openings that read as clauses after the strip were capitalized and the lines whose subject was a plan row were rewritten to name the behavior.
- The module carries no taxonomy marker and is outside `tools/check_test_taxonomy.py`'s classified areas, so no citation is required after the removal.
- The dispatch payload and schema assertions are plan shellmcp001 and shellmcp004 rows; this row changes no assertion.
- Baseline measured at the recorded revision: `uv run pytest tests/mcp_servers/shell -q` 147 passed, `uv run python tools/check_test_taxonomy.py` no findings.

## Design decisions
- The fixture docstring states what the fixture is: the shared audit-client fixture bound to this server's call boundary with the server key as its `service`, so an assertion reads the contract event through the fixture. That is behavior, not provenance.
- The module docstring is left as the statement of the wiring it documents unless the owner confirms the wording change, since it already satisfies REQ-003.

## Alternatives considered
- Rewrite the module docstring anyway: rejected until the owner confirms, because the row's acceptance criterion is already met and a speculative rewrite cannot be validated against the row.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_server_endpoints.py`
### Procedure
1. Rewrite the audit-fixture docstring at line 38 to state the binding and the recorded event list as the assertion target, without the plan-row and requirement citation.
2. Leave the module docstring unchanged unless the owner confirms that its wording is in scope.
3. Change no assertion, no fixture signature, and no test name.
### Method
One docstring rewrite inside one test module; no marker, no assertion change.
### Details
- The removed citation is provenance only; the module is not marker-carrying, so the taxonomy gate requires no replacement citation.
- The retired logger capture is named as a recorded event list, which is the current contract, so the wording does not read as change history (`check_docs_quality.py` reports migration-note wording in active documents).
### Companion test files
N/A: this row is the test row and the plan lists no companion for it.

## Compatibility considerations
- Module-local; the fixture is the shared audit fixture, so the fixture signature must stay compatible with `tests/conftest.py`.

## Security considerations
- The module pins the call boundary that produces one audit record per call; the wording must not describe an emission path the code does not use.

## Rollback considerations
N/A: comment-only change; revert the file.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_server_endpoints.py`, `uv run mypy tests/mcp_servers/shell/test_shell_server_endpoints.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `uv run python tools/check_test_taxonomy.py` — no finding.

## Completion criteria
- No plan row or requirement id remains in the module, and the audit-fixture docstring states the wiring behavior (REQ-003, REQ-004, REQ-005, AC-1, AC-5). The module-docstring part of the row is satisfied at the recorded revision, subject to the owner's confirmation of the scope question.

## Out of Scope
- The dispatch payload and schema-parity assertions, which plans shellmcp001 and shellmcp004 own.
- `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, which plan shellmcp005 owns and this plan reads only.
- `docs/*.md`: this plan has no documentation target row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261210-140000 | Runs after plans shellmcp001 to shellmcp005 land; the module-docstring scope needs owner confirmation. Executed at execution HEAD: 14 marked lines rewritten, the module docstring left unchanged, and no citation added because the gate accepts the registry path the docstring names. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261210-140000 | This row is the test row; no test is added or deleted. This row is the test row; no test is added or deleted and no assertion is weakened. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261210-140000 | The taxonomy gate reports nothing for this module. Per-file gates clean: ruff, ruff format, mypy, `check_test_taxonomy.py` no findings; 18 passed for the module, 362 passed for `tests/mcp_servers/shell` against the recorded 147. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261210-140000 | No `docs/*.md` row in this plan. No `docs/*.md` row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The module docstring carries no plan-row citation at the recorded revision, so the row's module-docstring responsibility needs owner confirmation. | Yes | 20261210: resolved in favour of the conservative reading, the module docstring is left unchanged, because it already names the real repository path and carries no identifier at execution HEAD; the strip covered the 14 lines the landed rows added. |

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
- **Related target files**: `tests/mcp_servers/shell/test_shell_server_endpoints.py`
