## Goal
File arguments given relative to the repository root work, and the allowlist comment states what the allowlist does (REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `tools/check_suppression_justification.py`.
- Out of scope: The check logic, the allowlist contents, and the whole-repository scan without arguments.

## Assumptions
- `check_all` and the allowlist keep absolute paths, so the allowlist semantics do not change.
- `main` gains an optional `argv` parameter so a test can call it; the command line form is unchanged.

## Design decisions
- Resolve each file argument in `main` only: a relative path is joined to `ROOT_DIR`, then `resolve()`.
- Print the path relative to `ROOT_DIR` when the file is under it, otherwise as given, so a file outside the repository cannot raise.

## Alternatives considered
Rejected: register the violations in `DEFAULT_ALLOWLIST` (a file-level entry hides new violations in that file).

## Implementation
### Target file
`tools/check_suppression_justification.py`

### Procedure
Change `main` to take `argv`, resolve file arguments, print a safe relative path, and correct the `DEFAULT_ALLOWLIST` comment.

### Method
Edit `tools/check_suppression_justification.py`.

### Details
- `def main(argv: list[str] | None = None) -> int:` and `parser.parse_args(argv)`.
- Replace `files = [Path(f) for f in args.files]` with a list of resolved paths (`ROOT_DIR / f` when `f` is relative).
- Replace `filepath.relative_to(ROOT_DIR)` with a helper `_display_path(filepath)` that returns the relative path or the path as given on `ValueError`.
- Comment above `DEFAULT_ALLOWLIST`: a listed file is skipped entirely, so a new violation in it is not reported; an entry is removed when its file is fully justified.

### Companion test files
- `tests/tools/test_check_suppression_justification.py`
  - Procedure: Add a class `TestMainFileArguments` (new) (`ROOT_DIR` monkeypatched to `tmp_path`): a relative file argument with a bare suppression exits 1 and prints its relative path; an allowlisted file given relatively exits 0; a file outside `ROOT_DIR` does not raise.
  - Validation: `uv run pytest tests/tools/test_check_suppression_justification.py`: all pass.

## Compatibility considerations
The no-argument scan and the absolute-path form behave as before; a relative argument that used to raise `ValueError` now works.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_suppression_justification.py`: all pass.
- `uv run mypy tools/check_suppression_justification.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-2`, `AC-3` (comment), `AC-4`: relative arguments resolve and the unit tests pin it.

## Out of Scope
- The check logic, the allowlist contents, and the whole-repository scan without arguments.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-102602 | 20261223-102602 | Implemented; gates pass |
| 2 | Add or update tests per the companion test file | Completed | 20261223-102602 | 20261223-102602 | Implemented; gates pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-102602 | 20261223-102602 | Implemented; gates pass |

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261223-093241_wf006_suppression-grandfather-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-095906_wf006_suppression-grandfather-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-102326
- **Related target files**: `tools/check_suppression_justification.py`, `tests/tools/test_check_suppression_justification.py`
