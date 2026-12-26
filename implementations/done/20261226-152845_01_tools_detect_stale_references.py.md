## Goal
Let a target or companion marked `(new)` in a missing directory pass when the procedure's source Plan lists that exact path as a `Create` row (`REQ-001`: primary target; `REQ-002`: companion), keep the finding otherwise (`REQ-003`), and state the exception in the fix hint (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `_new_target_acceptable`, its two callers (`StaleResult.from_procedure` and `_check_companion`), a new Plan lookup, and the `new_target_dir_missing` entry of `_FIX_HINTS`.

## Assumptions
- `target_rows` (`tools/_workitem_markdown.py`) returns `TargetRow` objects with `path` and `responsibility`; `change_kind` (`tools/fill_affected_areas.py`) returns `Create`, `Delete`, or `Modify` for a `Change Responsibility` text (Plan Reference Files).
- Neither `tools/_workitem_markdown.py` nor `tools/fill_affected_areas.py` (nor the tools modules it imports) imports this module, so the new imports create no cycle (Plan Assumptions).
- Plan `UNK-01` (import start-up time) is measured in Step 3 of this document; a noticeable slowdown is reported, not fixed here.

## Design decisions
- `_plan_created_paths` (new) takes the procedure text and the source directory and returns a `frozenset[str]` of the paths of the source Plan's `Create` rows. It looks for `plans/<name>` and then `plans/done/<name>` under the source directory (`_PLAN_DIRS` (new)), using `_source_plan_basename`; a missing `Source plan`, a missing file, or an unreadable file (`OSError`, `UnicodeDecodeError`) gives an empty set.
- `_new_target_acceptable` gains a keyword argument `planned: bool = False`; a missing parent directory is a mismatch only when `planned` is false. The existing-file check (`new_target_exists`) is unchanged and runs in both cases.
- `StaleResult.from_procedure` computes the set once, after `source_dir` is resolved, and passes `planned=result.target_file.lstrip("/") in created`; it passes the set to `_check_companion` through a new keyword argument `created: frozenset[str] = frozenset()`, which passes `planned=path.lstrip("/") in created`.

## Alternatives considered
- Compute the set only when a missing directory is found: rejected for simplicity; the lookup is one small file read per run, and a lazy form would thread a callable through both call sites. Revisit only if Step 3 shows a cost.
- A local Plan-table regex: rejected (Plan Design D2).

## Implementation
### Target file
`tools/detect_stale_references.py`

### Procedure
1. Add the imports `from tools._workitem_markdown import target_rows` and `from tools.fill_affected_areas import change_kind` after the existing `tools._workitem_fields` import (keep ruff's import order).
2. Add `_PLAN_DIRS` (new) `= ("plans", "plans/done")` next to `_SIBLING_DIRS`.
3. Add `_plan_created_paths` (new) next to `_source_plan_basename`, per Design decisions.
4. Change `_new_target_acceptable` per Design decisions and update its docstring to name the exception.
5. In `StaleResult.from_procedure`, compute the set after `source_dir` is set and pass `planned` to `_new_target_acceptable`; pass the set to `_check_companion`.
6. In `_check_companion`, add the keyword argument and pass `planned`; update its docstring sentence "A (new) companion needs an existing directory and no file".
7. Reword the `new_target_dir_missing` entry of `_FIX_HINTS` to: `(new) needs an existing directory or a Create row for this exact path in the source Plan; otherwise create the directory first or correct the path.`
8. Update the module docstring where it states the new-target rule, if it does (`rg -n "directory" tools/detect_stale_references.py` lists the lines to check).

### Method
- Compare paths after `lstrip("/")` on both sides; the Plan rows hold repository-relative paths.
- Keep the function and argument names private (leading underscore), as the module's other helpers.

### Details
- Measure the module size after the change with `wc -c tools/detect_stale_references.py`; the procedure of `tools/check_module_size_tools_baseline.txt` records it.

## Compatibility considerations
- Callers (`tools/finalize_procedures.py`, `tools/_inprocess_checks.py`, the fast gate) see fewer `new_target_dir_missing` findings and nothing else; the CLI arguments, exit codes, and output format are unchanged.

## Security considerations
N/A: a read-only consistency checker over repository documents.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_detect_stale_references.py -q` (tests from the procedure of `tests/tools/test_detect_stale_references.py`).
- `uv run ruff format --check tools/detect_stale_references.py`, `uv run ruff check tools/detect_stale_references.py`, and the CI mypy command of `rules/toolchain.md`.
- Time `uv run python tools/detect_stale_references.py <procedure>` on one existing procedure before and after the change (Plan `UNK-01`).

## Completion criteria
- A (new) target or companion in a missing directory passes exactly when the source Plan has a `Create` row for that path; every other case reports `new_target_dir_missing` as before, and the hint names the exception.

## Out of Scope
- The tests, the size row, and the rule text, which have their own procedures.

- The detector's other checks (symbols, imports, line citations, `# Before:` blocks), creating directories from any tool, and the binmod001 Plan and its procedures (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_plan_created_paths` (new), change `_new_target_acceptable` and its callers, reword the hint | Completed | 20261226-154109 | 20261226-154109 | Files: tools/detect_stale_references.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-154109 | 20261226-154109 |  |
| 3 | Time the detector before and after (Plan `UNK-01`) | Completed | 20261226-154109 | 20261226-154109 | UNK-01: detector run about 0.10 s before, 0.12 s after (3 runs each) |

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
- **Requirement ID**: `REQ-001` (primary target), `REQ-002` (companion), `REQ-003` (keep the finding otherwise), `REQ-004` (hint text)
- **Source issue**: issues/20261226-151338_stalenewdir001_new-package-target-dir.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-151927_stalenewdir001_new-package-target-dir.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-152845
- **Related target files**: `tools/detect_stale_references.py`
