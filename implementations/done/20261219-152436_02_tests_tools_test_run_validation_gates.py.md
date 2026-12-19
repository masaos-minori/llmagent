## Goal

Add tests proving the fast ruff gate selects a changed `tests/` or `tools/` Python file and reports `Fail` on a formatting finding (`REQ-004`, prove the extended scope fails locally before push).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new tests and one new fixture in `tests/tools/test_run_validation_gates.py`.
- Out of scope: the gate definition (row 1); running a real `uv run ruff` inside a committed test.

## Assumptions

- The file's existing design injects a runner (`_runner_for`) so no committed test executes `uv run ruff`; the committed `Fail` verdict is produced by the injected runner, and the real ruff verdict for `AC-005` is the `T-003` probe recorded in the Plan's Validation plan. Corrected in the procedure cycle: the file has no repository-fixture pattern, so the fixture is new here.
- `select_gates` matches path strings, not files on disk, so the fixture path passed to selection must be repository-root-relative (`tests/tools/...py`); `run_gate` filters `changed_files` by the same patterns.
- No existing test asserts an exact selection set for a `tests/` or `tools/` Python path, so extending the patterns cannot break one (`test_parity_gate_triggers_mirror_hook_filters` intersects only `_PARITY_GATES`, which excludes the ruff gate).
- `tests/` and `tools/` are format-clean at HEAD, so the new tests cannot surface a pre-existing finding.

## Design decisions

- Keep the injectable-runner pattern rather than shelling out to `uv run ruff`: a real run adds runtime and environment dependence, and the Plan records the real-verdict check as `T-003`, not a committed test (`REQ-006`).
- Add one pytest fixture that writes the badly formatted file under `tmp_path` and expose its repository-root-relative path for selection, so `AC-004`'s fixture case is reproducible without writing into the repository.

## Alternatives considered

- Asserting selection only: rejected, `AC-004` requires the `Fail` verdict.
- Creating the fixture file inside `tests/`: rejected, pytest would collect it and `check_mock_patch_targets` would see a new test module.

## Implementation
### Target file
`tests/tools/test_run_validation_gates.py`

### Procedure
1. Add the fixture `_fixture_repo_file` (new): it creates `tests/tools/test_ruff_gate_fixture_repo_file.py` (new) under `tmp_path` with one 89-character top-level statement and yields that path as the fixture-repository-relative changed path. `tmp_path` is the fixture repository root, so the path string matches the gate globs.
2. Add `test_ruff_gate_selects_changed_tests_and_tools_python_files` (new): `select_gates` in fast mode includes `ruff_format_check_changed` for a changed `tests/` path and for a changed `tools/` path (`REQ-001`).
3. Add `test_ruff_gate_fails_on_reformatted_changed_tests_file` (new): `run_gate` with `_runner_for(1)` and the fixture path returns `Fail`, and the expanded argv carries only the changed matched path, not a bare directory (`REQ-004`, `AC-002`).
4. Add `test_ruff_gate_does_not_select_a_changed_markdown_file` (new): a changed `tests/*.md` path does not select the gate (`T-002`).

### Method
Reuse the existing helpers `_ruff_gate` (line 868) and `_runner_for` (line 55); do not import `unittest.mock`. Keep each new test under 88 characters per line, which is the contract the test itself asserts (`pyproject.toml` `line-length = 88` with `E501` ignored).

### Details
- Docstrings name the acceptance criterion in the style of the file, for example `"""A changed tests/ Python file selects the ruff gate in fast mode (AC-001)."""`.
- The fixture file content is documentation of the case: an 89-character top-level statement. The assertion does not depend on ruff reading it.
- Corrected during the cycle: the statement must be a formattable shape (a dict), not a string-literal-only line. At `line-length = 88`, `ruff format` 0.15.16 does not rewrite a single-token 89-character line (string literals are never split), so a string-literal fixture would document a case the formatter does not rewrite. The committed fixture writes an 89-character dict statement, which `ruff format --check` does flag.

## Compatibility considerations

The existing selection, drift, and classification tests stay green: no checker id changes, so `drift` and `test_drift_still_passes_after_ruff_gate_added` are unaffected.

## Security considerations

N/A: no external input; a temporary file written by the fixture.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/tools/test_run_validation_gates.py -q` — new tests pass, existing tests unaffected (`AC-004`).
- `T-003` probe: `uv run ruff format --check` on the fixture file and the same file through `uv run python tools/run_validation_gates.py`; both produce the same verdict (`AC-005`). Recorded as a validation item, not a committed test.
- `uv run ruff format --check tests/tools/test_run_validation_gates.py` and `uv run ruff check tests/tools/test_run_validation_gates.py` — clean.
- Module size: the file is 58026 B and is not covered by the module-size gate (`scripts/` and `tools/` only).

## Completion criteria

- `AC-004` holds through the fixture and the injected runner; `AC-001` holds for both `tests/` and `tools/`; the negative Markdown case is asserted; `AC-005` holds by the `T-003` probe.

## Out of Scope

- Running the real ruff binary inside a committed test; Python files outside `scripts/`, `tests/`, `tools/` (`UNK-03`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the fixture and the four tests | Completed | 2026-12-19 | 2026-12-19 | `REQ-004`; the Procedure section lists three tests plus the fixture (this row's "four" was a miscount, recorded during the cycle); fixture content corrected to an 89-char dict statement (see Details) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | 135 tests green (3 new); ruff clean on the target; `T-003` probe: an 89-char dict statement is `Would reformat` directly and `Fail` through the gate — same verdict (`AC-005`); `tests/` and `tools/` confirmed format-clean at HEAD (968 files) |
| 3 | Run the gates for the changed files | Completed | 2026-12-19 | 2026-12-19 | fast run: all selected gates Pass; the ruff gate now selects the changed `tests/` file itself |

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
- **Requirement ID**: `REQ-004` (a unit test proves the gate reports `Fail` for a changed `tests/` Python file that `ruff format` would rewrite)
- **Source issue**: issues/done/20261219-100836_cigat001_close-ruff-format-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-143853_cigat001_close-ruff-format-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-152436
- **Related target files**: `tests/tools/test_run_validation_gates.py`
