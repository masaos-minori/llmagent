## Goal
Add tests for the new viewer behavior and update the one test that pins the JSON key set (`REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`: each new behavior is tested; `REQ-007`: new behavior has tests).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/tools/test_view_workitem.py` only.
- Depends on the seq 04 behavior; the tests are written against the contract in that procedure.

## Assumptions
- `test_list_json_reports_every_field` compares the whole item dict, so adding the `release_unit` key changes its expected value; that is the only existing test whose expectation changes (Plan `AC-06`).
- The fixture `repo` and the helpers `_write`, `_lines`, `_paths` exist in the module and are reused (verified in Step 3a). The fixtures `ISSUE`, `PLAN`, and `PROCEDURE` may need a second Plan phase, a `Gated:` note, or a `**Release unit**` line; add small local fixture strings rather than editing the shared ones used by existing tests.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Build new fixtures with `_write` into the `repo` tree for each test, so existing tests keep their tree.
- Group new tests by feature in the order of the CLI: list filters, release unit, order, multi-show.

## Alternatives considered
N/A: extends the module that already tests the viewer; a separate test module would duplicate its fixtures.

## Implementation
### Target file
`tests/tools/test_view_workitem.py`

### Procedure
1. Update `test_list_json_reports_every_field` to expect `"release_unit": ""` for the plan item.
2. Add the tests listed under Method.
3. Keep existing tests unchanged.

### Method
- List filters: `--status Pending` keeps items whose status summary contains it and drops issues; `--status` combined with `--kind` and `--dir all`; `--priority high` matches `High` ignoring case and drops procedures.
- Release unit: a procedure with a `**Release unit**` line reports `release_unit` in JSON; one without reports an empty string; `--by-unit` prints a `Unit:` line with the member indented and leaves a unit-less procedure ungrouped; `show` of a procedure's `Execution Status` prints the `Release unit:` line, and a procedure without a unit prints no such line.
- Order: with a Plan of two phases and four procedures (one gated, one uncited, one of another Plan) the output lists phases in order, `seq` order within a phase, the `[gated]` marker, excludes the other Plan's procedure, writes the uncited warning to stderr, and exits 0; a Plan under `plans/done/` is found; a Plan with no procedures prints the no-procedures line; a missing Plan exits 1; `--format json` returns the phases.
- Multi-show: two paths and two sections print four sections with headers; one missing file reports on stderr and exits 1 while the others print; one missing section exits 3; JSON returns a list; one path with one section prints exactly the previous output.
- Regression: the viewer never modifies the tree for the new subcommands (extend `_snapshot` use as `test_the_viewer_never_modifies_the_tree` does).

### Details
- Use `capsys` for stdout and stderr; compare lines, not whole blobs, where order matters.
- Name tests for the behavior (`test_order_...`, `test_show_several_...`), matching the existing naming.

## Compatibility considerations
N/A: test-only change; the one edited expectation follows the viewer's added JSON key.

## Security considerations
N/A: tests write only under `tmp_path`.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_view_workitem.py -v` passes.
- `uv run ruff format tests/tools/test_view_workitem.py` and `uv run ruff check tests/tools/test_view_workitem.py`.
- `uv run python tools/check_test_taxonomy.py`.
- Confirm the test of each new flag fails against the pre-change viewer (run it once before seq 04 lands, or by temporarily disabling the flag, without keeping the change).

## Completion criteria
- Every case under Method has a passing test; the updated JSON test differs from the old only by the added key.
- All other tests of the module pass unchanged.
- ruff and the taxonomy gate pass.

## Out of Scope
- Editing `tests/tools/test_manage_workitem_stage.py`, `tests/tools/test_manage_workitem_stage_new.py`, or the helper tests (seq 02).
- Testing the index cache.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-094248 | 20261201-094404 | Files: tests/tools/test_view_workitem.py Stale check clean; 17 tests added, JSON key-set test updated by the release_unit key only |
| 2 | Run the updated test module and the test-taxonomy gate per Validation plan | Completed | 20261201-094404 | 20261201-094404 | 49 passed (default and -p no:randomly order); taxonomy gate: no findings |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-094404 | 20261201-095156 | ruff, mypy pass; awaiting end-of-batch full suite End-of-batch full suite 17098 passed, 4 skipped (-n logical, repo_scan deselected); diff-cover: no lines with coverage information (no scripts/ change), N/A |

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
- **Requirement ID**: `REQ-002` (filters), `REQ-003` (order), `REQ-004` (release unit), `REQ-005` (multi-show), `REQ-007` (new behavior has tests)
- **Source issue**: issues/20261201-090709_wkitem002_workitem-viewer-filters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-091248_wkitem002_workitem-viewer-filters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-092303
- **Related target files**: `tests/tools/test_view_workitem.py`
