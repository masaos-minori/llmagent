## Goal
Make the module docstring and the section headings in `tests/mcp_servers/shell/test_shell_command_arg_contract.py` name the argument contract they enforce instead of requirement ids (REQ-003, REQ-004).

## Scope
**Release unit**: runner constructor state

Phase 3 belongs to this unit, so the plan assigns this row to it; the row's own responsibility is wording inside one test module and shares no line with the parameter removal. Wording only. No assertion changes.

## Assumptions
- Inventory re-run at the recorded revision (`f2606be795e4`): the requirement ids are at lines 4, 57, 77, 97, 139, 176. The module has six section headings; the sixth, at line 166, carries no id and already names the behavior it pins, so it is not rewritten unless the owner confirms that its "backward compatibility" framing is in scope (Needs-Confirmation).
- Inventory re-run at execution HEAD (`9639ff0d6`): 10 lines carry the four kinds, so the recorded inventory is stale. The heading recorded at line 166 no longer exists, because the section plan shellmcp001's row replaced now carries its own heading with a requirement id and an acceptance id, which is in AC-2's scope. Six headings were rewritten, at lines 60, 82, 102, 144, 171, 183; the Needs-Confirmation about the recorded heading's framing no longer applies. Heading and docstring openings were capitalized after the strip.
- The module carries no taxonomy marker and is outside `tools/check_test_taxonomy.py`'s classified areas (`tools/check_test_taxonomy.py:66-70`), so no citation is required after the ids are removed. The gate reports no finding for it at the recorded revision.
- The uncontracted-command pass-through asserted under the heading at line 166 is plan shellmcp001's row; this plan changes no assertion there.
- Baseline measured at the recorded revision: `uv run pytest tests/mcp_servers/shell -q` 147 passed, `uv run python tools/check_test_taxonomy.py` no findings.

## Design decisions
- Each heading states the rejection or acceptance rule the section asserts, so the section is readable as the contract rather than as a record of a requirement.
- The module docstring keeps the statement of what `_check_command` enforces and drops the citation, because the citation form matters only for a marker-carrying module.

## Alternatives considered
- Keep one requirement id in the docstring as the citation: rejected for this module, because the taxonomy gate requires a citation only for a marker-carrying module, and AC-2 forbids an id here.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_command_arg_contract.py`
### Procedure
1. Rewrite the docstring at line 4 to state the contract: the per-command argument shape `_check_command` enforces, and that a listed command without a contract entry is denied.
2. Rewrite the headings at lines 57, 77, 97, 139, 176 so each names the rule the section asserts — code execution, mutating git, read-only git and static analysis, unrecognized shapes, and no subprocess launched on rejection.
3. Leave the heading at line 166 unchanged unless the owner confirms the framing change.
4. Change no assertion and no test name.
### Method
Docstring and comment rewrite inside one test module; no marker, no fixture, no assertion change.
### Details
- The rewrite must not weaken any assertion, so the completion check is the recorded test count, not a new case.
- If a `contract` marker were added here, the module would then need a citation in an accepted form (`tools/check_test_taxonomy.py`); this row does not add a marker.
### Companion test files
N/A: this row is the test row and the plan lists no companion for it.

## Compatibility considerations
- Module-local; the gate reads the module text only when a marker is present.

## Security considerations
- The module is the coverage for the fail-closed argument contract; the wording must not state a rule the code does not enforce, since a reader may treat the headings as the policy.

## Rollback considerations
N/A: comment-only change; revert the file.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_command_arg_contract.py`, `uv run mypy tests/mcp_servers/shell/test_shell_command_arg_contract.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_command_arg_contract.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `uv run python tools/check_test_taxonomy.py` — no finding, no citation required.

## Completion criteria
- No requirement id remains in the docstring or the headings, the headings name the behavior they pin, and the module passes unchanged in count (REQ-003, REQ-004, AC-1, AC-5).

## Out of Scope
- The uncontracted-command pass-through replacement, which plan shellmcp001 owns.
- `docs/*.md`: this plan has no documentation target row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261210-140000 | Runs after plans shellmcp001 to shellmcp005 land (Phase 1 stop condition); the heading at line 166 needs owner confirmation. Executed at execution HEAD: the docstring and the six surviving headings rewritten; the recorded heading at line 166 is gone with the section plan shellmcp001's row replaced, so the framing question does not apply. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261210-140000 | This row is the test row; no test is added or deleted. This row is the test row; no test is added or deleted and no assertion is weakened. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261210-140000 | Taxonomy gate must report no finding after the ids are removed. Per-file gates clean: ruff, ruff format, mypy, `check_test_taxonomy.py` no findings; 18 passed for the module, 362 passed for `tests/mcp_servers/shell` against the recorded 147. |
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
- **Requirement ID**: REQ-003, REQ-004
- **Source issue**: `issues/20261202-145120_shellmcp006_shell-test-docs-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-122723_shellmcp006_shell-test-docs-cleanup.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-203741
- **Related target files**: `tests/mcp_servers/shell/test_shell_command_arg_contract.py`
