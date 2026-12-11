## Goal
Reword the swap failure message and the comment before it so they no longer promise that `BIN_DIR` is unchanged or restored (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the comment at line 677 and the `[FATAL]` echo at line 682.
- Out of scope: the build steps, the `--rollback` option (line 59, hint at line 699), the other `[FATAL]` messages (line 672 is still true).

## Assumptions
- The script already exits 1 on a non-zero swap and keeps doing so.
- The comment is in Japanese and the messages are English; keep each in its language.

## Design decisions
- Point the operator at the previous set and the rollback command in the message; do not claim any state of `BIN_DIR`.

## Alternatives considered
N/A: wording only; the Plan fixed the content.

## Implementation
### Target file
`deploy/build_binaries.sh`

### Procedure
1. Replace the comment at line 677 with Japanese text saying: BIN_DIR is not touched when a build step fails; the swap replaces files one at a time and restores the previous set on failure; if the restore also fails the set may be mixed and is recovered from `.prev` with `--rollback`.
2. Replace the echo at line 682 with `[FATAL] swap failed; ${BIN_DIR} may hold a mixed set if the tool reported one above; the previous set is in ${BIN_DIR}.prev (bash deploy/build_binaries.sh --rollback).`

### Method
- Keep `exit 1` and the `if ! python3 ... swap ...; then` structure untouched.

### Details
- Keep `>&2` on the echo.

## Compatibility considerations
- Message text only; no test pins the old message (`rg` found none); `test_shell_scripts_parse` runs `bash -n`.

## Security considerations
N/A: no security-relevant change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `bash -n deploy/build_binaries.sh`; `uv run pytest tests/tools/test_manage_binaries.py -q -k "shell_scripts_parse or build_binaries"`.

## Completion criteria
- Neither the comment nor the message claims that `BIN_DIR` is unchanged or restored after a swap failure, and the message names the previous set and the rollback command (`REQ-005`).

## Out of Scope
- Build logic, rollback option, other messages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the comment and the `[FATAL]` message | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 2 | Run `bash -n` and the shell-script tests | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261210-095630_binswap001_binary-swap-atomicity-claim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-091158_binswap001_binary-swap-atomicity-claim.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093143
- **Related target files**: `deploy/build_binaries.sh`
