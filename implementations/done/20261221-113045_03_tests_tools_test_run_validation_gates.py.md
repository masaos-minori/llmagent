## Goal

- Extend `tests/tools/test_run_validation_gates.py` with the deletion-selection, existence-filter, rename-single-entry, and summary-count tests that pin this Plan's behavior (Plan REQ-004, AC-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Verified at HEAD `d4342e9ef`: the module tests drive `_changed_files` consumption by monkeypatching it (for example at `tests/tools/test_run_validation_gates.py:1144`) and drive gate execution through fake subprocess runners; the `report.render_summary` cases sit at lines 1251-1288; the fixture helper `_fixture_repo_file` is at line 928. The file holds no real git-repository fixture, so deletion tests monkeypatch `_git_diff_name_only` instead (Plan Tests wording, corrected at Step 3 of this cycle).
- The overlap report against the other Frozen Plans finds no shared target file for this Plan (`tools/check_plan_target_overlaps.py` run at Step 2 of this cycle).
- Real git rename detection (single `R` entry) is confirmed by the scratch-clone integration run in the Plan's Tests section, not by a unit test; the unit rename test pins only that `_changed_files` de-duplicates a path returned by both queries.

## Design decisions

- Test `_changed_files` through a monkeypatched `_git_diff_name_only` that returns deleted-path entries: the unit layer pins filter construction and union order without creating git repositories; end-to-end git behavior is the scratch-clone run's job (Plan Tests split).
- Pin gate selection at the `select_gates` level for the two removal-trigger gates and pin existence filtering at the `run_gate` expansion level, mirroring where the runner change lands (runner row document steps 1 and 3).

## Alternatives considered

- Build a real temporary git repository in the unit tests: rejected — slower, flakier on hosts without git config, and the Plan already routes end-to-end git behavior to the scratch-clone run.

## Implementation
### Target file
`tests/tools/test_run_validation_gates.py`

### Procedure
1. Add a deletion-inclusion test: monkeypatch `_git_diff_name_only` to return a deleted `tools/` path for the staged query and nothing for the unstaged query; assert `_changed_files` returns that path exactly once.
2. Add the two selection tests: call `select_gates` with a deleted `tools/x.py` path and assert the gate named `check_tool_descriptions_sync` is selected; call it with a deleted `skills/x.md` path and assert `check_skills_references` is selected.
3. Add the existence-filter test: drive `run_gate` with a sentinel-carrying ruff-pair gate and a changed list holding a deleted `scripts/` path plus an existing `scripts/` path (fake subprocess runner capturing argv, following the existing runner-capture fixtures); assert no captured command names the deleted path.
4. Add the rename/duplicate test: monkeypatch `_git_diff_name_only` so both queries return the same path; assert `_changed_files` returns one entry.
5. Extend the `report.render_summary` cases at lines 1251-1288: one call passes the new count parameter and the captured stdout shows `changed files: N, deleted files: M`; the existing calls without the parameter keep their current expected output unchanged.

### Method
- Reuse the file's existing monkeypatch and stdout-capture helpers rather than adding new fixture scaffolding; keep each new test named after the behavior it pins.

### Details
- Gate names to assert on are the `name` fields of the gates in `tools/_validation_gate_defs.py` (`check_tool_descriptions_sync` at line 196, `check_skills_references` at line 219).
- The ruff-pair gate's sentinel commands are the ones at `tools/_validation_gate_defs.py:714-715`; select it in the test by its gate name rather than re-spelling the command.

## Compatibility considerations

- Existing tests must keep passing unchanged (AC-005): the new `render_summary` parameter is optional, so the four `render_summary` cases at lines 1251-1288 need no edits unless the count text is asserted — only the count case is extended.

## Security considerations

- N/A: test additions only; the tests never touch the production repository or services.

## Rollback considerations

- `git revert` of the implementing commit removes the new tests.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tests/tools/test_run_validation_gates.py` | Unit | `uv run pytest tests/tools/test_run_validation_gates.py -m "not integration and not production_paths_allowed" --randomly-seed=1234` then `--randomly-seed=0` | All new and existing tests pass on both seeds (REQ-004) |
| `tests/tools/test_validation_gate_coverage.py` | Unit | `uv run pytest tests/tools/test_validation_gate_coverage.py -m "not integration and not production_paths_allowed"` | Passes, confirming the changed-list consumer tolerates deleted entries |

## Completion criteria

- The four new tests and the extended `render_summary` case pass alongside the unmodified existing tests on both random seeds (Plan AC-005).

## Out of Scope

- The runner and report changes themselves (the other two row documents). The scratch-clone integration run (manual, Plan Tests row 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261221-151144 | 20261221-151144 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261221-151144 | 20261221-151144 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-151144 | 20261221-151144 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — |  |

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
- **Requirement ID**: REQ-004 (unit tests pin deletion selection, existence filtering, rename single entry, summary count)
- **Source issue**: issues/20261220-122354_gatesdel001_gates-skip-deletions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-073836_gatesdel001_gates-skip-deletions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-113045
- **Related target files**: `tests/tools/test_run_validation_gates.py`
