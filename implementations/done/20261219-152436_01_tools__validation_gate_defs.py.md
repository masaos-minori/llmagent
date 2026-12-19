## Goal

Add the `tests/` and `tools/` globs to the `ruff_format_check_changed` gate's `patterns` tuple so the fast gate selects a changed Python file in those directories (`REQ-001`, fast gate selects changed `tests/` and `tools/` Python files as well as `scripts/`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `patterns` tuple of the one `Gate` entry.
- Out of scope: `tools/run_validation_gates.py`; a new gate entry; the hook rev; CI.

## Assumptions

- No code change is needed in `tools/run_validation_gates.py`: `select_gates` matches the changed paths against `gate.patterns` and `run_gate` filters `changed_files` by the same patterns, so the pattern change alone extends the scope (`REQ-006`, fast mode stays changed-file-only).
- No test pins this gate's `patterns`. `test_tools_size_gate_is_mapped_with_its_own_checker_id` asserts a different gate's patterns, and `test_parity_gate_triggers_mirror_hook_filters` intersects only `_PARITY_GATES`, which does not contain the ruff gate (checked in the procedure cycle).
- The Plan's source issue is archived at `issues/done/20261219-100836_cigat001_close-ruff-format-scope.md`; its content is unchanged since the recorded revision (rename only).

## Design decisions

- Extend the existing entry instead of adding a `tests/`-only gate, so the checker id, the `rules/tool-gates.md` Run cell, and the drift mapping stay unchanged (Plan Decision D1).
- Keep the gate changed-file-only; the full-mode `pre-commit` gate remains the batch-close step (Plan Decision D2).

## Alternatives considered

- A separate `tests/` gate: rejected, it adds a checker id and a `rules/tool-gates.md` row.

## Implementation
### Target file
`tools/_validation_gate_defs.py`

### Procedure
1. At line 719, append the four globs to the existing tuple.

### Method
```
patterns=("scripts/*.py", "scripts/**/*.py", "tests/*.py", "tests/**/*.py", "tools/*.py", "tools/**/*.py"),
```

Keep the existing `scripts/` globs first so the entry's diff is an addition only.

### Details
- `Gate` is a dataclass holding data; no behavior change beyond selection.
- The single-segment glob (`tests/*.py`) covers a top-level test file; the double-segment glob covers nested ones, mirroring the existing `scripts/` pair.

## Compatibility considerations

`drift` derives checker ids from the `rules/tool-gates.md` Run cell only, so the row wording change in row 3 cannot break it; the Run cell stays byte-identical.

## Security considerations

N/A: no external input; a path-matching tuple.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/tools/test_run_validation_gates.py -q` — selection tests pass for a changed `tests/` and `tools/` path, and a changed Markdown path still selects nothing (`AC-001`).
- `uv run ruff format --check tools/_validation_gate_defs.py` and `uv run ruff check tools/_validation_gate_defs.py` — clean.
- `uv run python tools/run_validation_gates.py drift` — zero errors (`AC-003`).

## Completion criteria

- `AC-001` and `AC-002` hold: the gate is selected for a changed `tests/` or `tools/` Python file, and the expanded command carries only the changed matched paths.
- `AC-006` holds: fast mode stays changed-file-only and runtime stays in the seconds range.

## Out of Scope

- Python files outside `scripts/`, `tests/`, `tools/` (`UNK-03`); the hook rev (`UNK-01`); whole-tree scanning; `tests/tools/test_run_validation_gates.py` (row 2).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the `ruff_format_check_changed` `patterns` tuple | Completed | 2026-12-19 | 2026-12-19 | `REQ-001`; tuple split over lines, `scripts/` globs kept first |
| 2 | Add or update tests per Validation plan | N/A | — | — | tests are row 2's own document |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | 132 selection tests green; ruff clean on the target; drift 0 errors; fast run selected the ruff gate for the changed `tools/` file (AC-001 direct evidence) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | rows 3 and 5 hold the wording changes |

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
- **Requirement ID**: `REQ-001`, `REQ-006` (fast gate selects changed `tests/` and `tools/` files; fast mode stays changed-file-only)
- **Source issue**: issues/done/20261219-100836_cigat001_close-ruff-format-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-143853_cigat001_close-ruff-format-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-152436
- **Related target files**: `tools/_validation_gate_defs.py`
