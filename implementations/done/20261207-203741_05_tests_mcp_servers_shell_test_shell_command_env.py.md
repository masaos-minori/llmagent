## Goal
State the environment contract in `tests/mcp_servers/shell/test_shell_command_env.py` without a provenance marker (REQ-003, REQ-004, REQ-005).

## Scope
**Release unit**: runner constructor state

Phase 3 belongs to this unit, so the plan assigns this row to it; the row's own responsibility is wording inside one test module and shares no line with the parameter removal.

Wording only, inside one test module, and the row is a verified no-op at the recorded revision: the module already satisfies the two requirements it is cited for.

## Assumptions
- Inventory re-run at the recorded revision (`f2606be795e4`) finds no plan name, plan row, requirement id, or acceptance id anywhere in this file, and the module docstring at line 1 already names the real repository path of the module it documents. The row therefore requires no edit unless the owner confirms that a wording rewrite is wanted for style; Needs-Confirmation. Resolved at execution: the row is not a no-op, because the landed rows added markers.
- Inventory re-run at execution HEAD (`9639ff0d6`): 3 lines carry requirement ids, so the strip applies to them. No grammar repair was needed, because each comment states a complete rule once the id is removed.
- The module carries no taxonomy marker and is outside `tools/check_test_taxonomy.py`'s classified areas (`tools/check_test_taxonomy.py:66-70`), so no citation is required.
- `tools/check_docstrings.py` scans `scripts/` only, so this test module has no entry in `tools/check_docstrings_baseline.txt`; the baseline row (plan row 12) does not cover this file, and the plan's baseline claim concerns the two source modules.
- The `PATH`-override assertion at lines 101-103 is plan shellmcp001's row; this plan changes no assertion here.
- Baseline measured at the recorded revision: `uv run pytest tests/mcp_servers/shell -q` 147 passed, `uv run python tools/check_test_taxonomy.py` no findings, `uv run python tools/check_docstrings.py` no new violations.

## Design decisions
- The row is executed as a confirmation pass rather than an edit, because the plan's requirement is already met; an edit would change wording that carries no provenance and would not move the row's acceptance criterion.

## Alternatives considered
- Rewrite the docstring to restate the environment contract in prose: rejected for now, because it produces a change the plan does not require and cannot be judged against the row's criterion until the owner states the intended wording.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_command_env.py`
### Procedure
1. Re-run the identifier search across the file before editing, as Phase 1 requires, and record the result: no provenance marker is present.
2. Do not edit the module unless the owner confirms that the docstring wording must change; if confirmed, state the environment contract — the allowlisted environment variables passed to the sandboxed child, and that an explicit request value can still override `PATH` — without any identifier.
3. Change no assertion, no fixture, and no test name.
### Method
Verification pass, with an optional docstring rewrite after owner confirmation; no marker, no assertion change.
### Details
- The recorded docstring states the environment contract and names the real path, so `tools/check_test_taxonomy.py` and `tools/check_docstrings.py` both report nothing for this file today.
### Companion test files
N/A: this row is the test row and the plan lists no companion for it.

## Compatibility considerations
- Module-local; the taxonomy gate reads it only when a marker is added.
- The `PATH`-override assertion stays until plan shellmcp001's row lands, so this file's behavior cannot be judged as changed by this plan.

## Security considerations
- The module pins the environment given to a sandboxed child; the wording must not describe a variable set the code does not pass, because that is the control that keeps secrets out of the child environment.

## Rollback considerations
N/A: no change is planned; if a wording rewrite is confirmed and applied, revert the file.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_shell_command_env.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `uv run python tools/check_test_taxonomy.py` — no finding.
- `ruff` and `mypy` over the file only if an edit is applied.

## Completion criteria
- The module docstring names the real repository path and states the environment contract with no provenance marker, and the override assertion is unchanged until its owning plan lands (REQ-003, REQ-004, REQ-005, AC-1, AC-5). The row is satisfied at the recorded revision without an edit, subject to the owner's confirmation of the wording question.

## Out of Scope
- The `PATH`-override replacement, which plan shellmcp001 owns.
- `docs/*.md`: this plan has no documentation target row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261210-140000 | Verified no-op at the recorded revision; an edit needs owner confirmation. Executed at execution HEAD as an edit rather than a no-op: the three comments the landed rows added were rewritten to state the rule without the id. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261210-140000 | This row is the test row; no test is added or deleted. This row is the test row; no test is added or deleted and no assertion is weakened. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261210-140000 | Confirmation pass: the gates already report nothing for this file. Per-file gates clean: ruff, ruff format, mypy, `check_test_taxonomy.py` no findings; 31 passed for the module, 362 passed for `tests/mcp_servers/shell` against the recorded 147. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261210-140000 | No `docs/*.md` row in this plan. No `docs/*.md` row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The row's stated change is already satisfied at the recorded revision, so whether any wording change is required needs owner confirmation. | Yes | 20261210: not satisfied at execution HEAD, because the landed rows added three requirement citations to this module, which AC-2 strips. Executed with the recommended option: the comments state the rule without the id. |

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
- **Related target files**: `tests/mcp_servers/shell/test_shell_command_env.py`
