## Goal
`--file PATH...` restricts the reported findings to the named documents (REQ-002: per-document check).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `tools/check_workitem_traceability.py`.
- Out of scope: Discovery, other finding categories, and the exit-code rule.

## Assumptions
- A finding's `file` is the document's repository-relative POSIX path (`doc.rel_path`).
- The module is 31887 B of 32768 B; the addition is small (checked with the tools module-size gate).
- Overlap judgment (Step 8b of the Plan): `tools/TOOL_DESCRIPTIONS.md` is shared with the wf002 and wf004 Plans; compatible (different rows), and the three are implemented one after another.

## Design decisions
- `--file` is a filter on the findings list, applied after `--active-only`, before printing and the exit evaluation.
- The argument is normalized to a repository-relative POSIX path; a path outside the root is kept as given.

## Alternatives considered
Rejected: filter documents before analysis (cross-document findings such as `no-plan-yet` need all documents).

## Implementation
### Target file
`tools/check_workitem_traceability.py`

### Procedure
Add `--file` (`nargs="+"`, `metavar="PATH"`) to `build_arg_parser` and filter in `main`.

### Method
Edit `build_arg_parser` and `main`; add one small helper `_repo_relative(path)`.

### Details
- Help text: report only findings whose document is one of PATH...; read-only, exit rule unchanged.
- In `main`, after the `--active-only` filter: `if args.file: wanted = {_repo_relative(p) for p in args.file}; findings = [f for f in findings if f.file in wanted]`.
- `_repo_relative` (new): `Path(p).resolve().relative_to(ROOT_DIR.resolve()).as_posix()`, falling back to `Path(p).as_posix()` on `ValueError`.
- `--plan-coverage` mode is left as it is.

### Companion test files
- `tests/tools/test_check_workitem_traceability.py`
  - Procedure: Add a class `TestFileFilter` (new) with three cases through `cwt.main([...])` (`ROOT_DIR` monkeypatched to `tmp_path`): a named document with a missing source (exit 1, only its finding printed), a named clean document (exit 0), another document's finding suppressed.
  - Validation: `uv run pytest tests/tools/test_check_workitem_traceability.py`: all pass.

## Compatibility considerations
Without `--file` the behavior and output are unchanged.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_workitem_traceability.py`: all pass.
- The tools module-size gate runs inside `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-2`: `--file` reports only the named documents' findings and keeps the exit-code rule.

## Out of Scope
- Discovery, other finding categories, and the exit-code rule.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-101340 | 20261223-101340 | Implemented; gates pass |
| 2 | Add or update tests per the companion test file | Completed | 20261223-101340 | 20261223-101340 | Implemented; gates pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-101340 | 20261223-101340 | Implemented; gates pass |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261223-092803_wf001_traceability-citation-exact-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-100107_wf001_traceability-citation-exact-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-100921
- **Related target files**: `tools/check_workitem_traceability.py`, `tests/tools/test_check_workitem_traceability.py`
