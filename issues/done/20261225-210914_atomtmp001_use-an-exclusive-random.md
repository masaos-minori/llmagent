# Use an exclusive random temp file for atomic file writes

## Priority
Medium

## Summary
`WriteFileService._atomic_write` writes through the predictable name `.tmp_<name>`, following a pre-existing symlink there. Create the temp file exclusively with a random name.

## Background
`_resolve_safe` checks the target path; the temp path is never resolved or checked. `_atomic_write` is the single writer for `write_file` and `edit_file`.

## Problem
Reproduced on 20261225: with `<root>/.tmp_a.txt` a symlink to a file outside the root, `_atomic_write(<root>/a.txt, ...)` overwrote the outside file and left `<root>/a.txt` as a symlink. Such a link can arrive through a checked-out repository or a shell command. Two writes to the same file also share the temp name.

## Reason for Change
The write escapes `allowed_dirs`, the file-write server's main boundary.

## Implementation Intent
Use `tempfile.mkstemp(dir=target.parent, prefix=".tmp_")` and write through the returned descriptor, then `replace`.

## Target Files or Areas
- `scripts/mcp_servers/file/write_service.py`
- `tests/mcp_servers/file`
- `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`

## Required Changes
- Create the temp file with `mkstemp` and write through its descriptor.
- Restore the permission bits the current code produces (umask default), since `mkstemp` creates 0600.
- Keep temp cleanup on every failure path.
- Add a symlink regression test.

## Constraints
Keep the exception mapping (`FileAuthorizationError`, `FileValidationError`), the returned size, and the atomic replace.

## Acceptance Criteria
- With a planted `.tmp_<name>` symlink, the outside file is unchanged and the target is a regular file with the new content.
- The resulting file mode equals the mode produced today.
- No temp file remains after a success or a failed replace.

## Testing Expectations
`uv run pytest tests/mcp_servers/file`. Then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Update the `.tmp_<name>` wording in `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`.

## Out of Scope
`move_file` semantics; preserving an existing target's mode (today's behaviour does not).

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## Verification (20261225)
- Confirmed. Decision: create the file with `os.open(O_CREAT|O_EXCL, 0o666)` and a random name instead of `mkstemp`; the kernel applies the umask, so no mode restore and no `os.umask` call is needed.

## AI Implementation Instruction
Re-verify each cited fact with `rg` or a test before editing. Keep the diff to the listed files and their tests. Do not call `os.umask` in a way that races other threads.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210914
- **Related target files**: `scripts/mcp_servers/file/write_service.py`, `tests/mcp_servers/file`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
