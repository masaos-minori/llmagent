# Report a missing file per entry in read_multiple_files

## Priority
Medium

## Summary
One missing path makes `read_multiple_files` fail the whole batch. Return the error in that entry's `FileResult`.

## Background
`read_multiple_files` documents that it continues when individual errors occur.

## Problem
`read_single_file` (`read_business.py`) calls `target.stat()` outside any `try`, and `_resolve_safe` does not require existence. Reproduced on 20261225: paths `[<root>/a, <root>/ghost]` raised `FileNotFoundError`. `test_read_multiple_with_errors` passes only because its missing path is outside the allowed directories.

## Reason for Change
Callers lose every successful result because of one absent file.

## Implementation Intent
Capture `OSError` from the `stat()` call the same way read errors are captured.

## Target Files or Areas
- `scripts/mcp_servers/file/read_business.py`
- `tests/mcp_servers/file/test_read_service.py`

## Required Changes
- Handle `OSError` from `stat()` in `read_single_file`.
- Add a test with a missing path inside an allowed directory.

## Constraints
`read_text_file` keeps raising `FileNotFoundError` for a missing file (pinned by an existing test). Path authorization is unchanged.

## Acceptance Criteria
- The batch `[existing, missing-inside-root]` returns two results: content for the first, `error` for the second.
- Existing file read tests pass.

## Testing Expectations
`uv run pytest tests/mcp_servers/file`. Then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
N/A: the documented behaviour already matches the intent.

## Out of Scope
Changing single-file read errors.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## Verification (20261225)
- Confirmed in current code (`read_single_file` calls `stat()` outside `try`).

## AI Implementation Instruction
Re-verify each cited fact with `rg` or a test before editing. Keep the diff to the listed files and their tests. Fix only the batch path.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210915
- **Related target files**: `scripts/mcp_servers/file/read_business.py`, `tests/mcp_servers/file/test_read_service.py`
