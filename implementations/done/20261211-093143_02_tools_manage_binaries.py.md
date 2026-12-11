## Goal
Report a possibly mixed set when the compensating restore of `swap` or the replacement in `rollback` fails, and correct the `swap` docstring: `REQ-001`, `REQ-002`, `REQ-003` (existing outcomes unchanged), `REQ-005` (docstring states the real guarantee).

## Scope
**Release unit**: binary-swap-report

- In scope: `swap` (lines 314-343) and `rollback` (lines 346-368) bodies and the `swap` docstring (line 321).
- Out of scope: `_replace_files`, checks, freshness, `record_revision`, `main`, exit codes, the failure of the copy into `prev_dir` that precedes the replacement.

## Assumptions
- `main` already converts an uncaught `OSError` into `error: ...` and a failure exit (lines 492-493); the new handlers return `EXIT_FAIL` directly so the report is the only message.
- The tool is 18468 bytes against the 32768-byte gate with no baseline row; about 25 added lines are safe.
- `_replace_files` replaces a binary and then its info file per name; a failure between them is covered by the same handlers and shows later as a checksum `mismatch` in `check`.

## Design decisions
- Wrap the compensating block (restore of `existing` and removal of new-only names) in `try/except OSError as restore_exc`, keeping the original `exc` in the message.
- In `rollback` wrap `_replace_files(prev_dir, bin_dir, selected)` in `try/except OSError`.
- Messages go to stderr; wording as in Details.

## Alternatives considered
N/A: the Plan fixed the strategy (report only; no directory-swap or symlink scheme, no change of the swap strategy).

## Implementation
### Target file
`tools/manage_binaries.py`

### Procedure
1. In `swap`, put the compensating block (the restore `_replace_files(prev_dir, bin_dir, existing)` and the loop removing new-only names) inside `try:`; add `except OSError as restore_exc:` that prints the mixed-set message (below) and returns `EXIT_FAIL`.
2. In `rollback`, wrap `_replace_files(prev_dir, bin_dir, selected)` in `try/except OSError as exc`; on failure print the rollback message and return `EXIT_FAIL`.
3. Replace the `swap` docstring with one that states: each file is replaced atomically, a failed swap restores the previous set, and a failed restore leaves a possibly mixed set reported with the previous set kept in `prev_dir`; no whole-set atomicity is claimed.

### Method
- Keep the existing first message `swap failed ({exc}); restoring the previous set` unchanged.
- Swap message (stderr): `swap failed and the restore also failed ({restore_exc}); {bin_dir} may hold a mixed set of new and old binaries. The previous set is kept in {prev_dir}; restore it with: bash deploy/build_binaries.sh --rollback`.
- Rollback message (stderr): `rollback failed ({exc}); {bin_dir} may hold a mixed set of new and old binaries. The previous set is unchanged in {prev_dir}; run the rollback again: bash deploy/build_binaries.sh --rollback`.

### Details
- No new symbols. Messages contain the words `mixed` and the `prev_dir` path, which seq 01 asserts.

## Compatibility considerations
- Exit codes of every existing outcome are unchanged; only a path that previously raised now returns `EXIT_FAIL` with a report. No caller parses the old messages (`rg` found none).

## Security considerations
N/A: file-system error reporting only; messages carry paths already known to the operator and no secrets.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_manage_binaries.py -q`.
- `uv run ruff format tools/manage_binaries.py`, `uv run ruff check tools/manage_binaries.py`, `uv run mypy tools/manage_binaries.py`, `uv run bandit tools/manage_binaries.py`.
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`.
- Mutation check: remove the new handling and confirm the seq 01 mixed-set test fails.

## Completion criteria
- A failed restore in `swap` and a failed replacement in `rollback` each print the mixed-set report naming `prev_dir` and return `EXIT_FAIL`; the single-failure path is unchanged; the docstring claims no whole-set atomicity (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`).

## Out of Scope
- Swap strategy, checks, freshness, `.prev` retention, other scripts.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Guard the restore in `swap` and print the mixed-set report | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 2 | Guard the replacement in `rollback` and print the report | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 3 | Correct the `swap` docstring | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 4 | Run the tests, lint, type, bandit, size gate, and the mutation check | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`
- **Source issue**: issues/20261210-095630_binswap001_binary-swap-atomicity-claim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-091158_binswap001_binary-swap-atomicity-claim.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093143
- **Related target files**: `tools/manage_binaries.py`
