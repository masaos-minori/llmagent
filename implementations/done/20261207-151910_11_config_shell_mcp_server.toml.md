## Goal
Make the shipped shell configuration consistent with the policy the code enforces: remove the `pytest` allowlist entry whose contract denies everything, and state deny-by-default plus the contract requirement in the comment (REQ-012, REQ-009).

## Scope
**Release unit**: normalized input form
One shipped configuration file: one entry removed from a list, and the comment block rewritten. No new key, no value changes.

## Assumptions
- `pytest` is listed at `config/shell_mcp_server.toml:18` while its contract is `deny_all`, and the comment at `config/shell_mcp_server.toml:10` already states it is denied entirely, so the file contradicts itself; the Plan resolves the contradiction by removing the entry rather than by widening the contract.
- The shipped file is read by `tests/mcp_servers/shell/test_shell_server_auth.py` (reference row: asserts auth behavior only, so not affected) and by `tests/mcp_servers/shell/test_shell_health_posture.py` through the module-level config load.
- Comment language follows `rules/coding.md` (English, single-line comments).
- The Plan-level gate recorded in the Notes cells.

## Design decisions
- Keep the entry removal as the change: an allowlist entry whose contract denies everything publishes a capability the service would refuse, so the shipped file must not advertise it (REQ-012, AC-11).
- The comment states two facts: the default is deny-all, and an allowlisted entry needs an argument-shape contract to be executable (the statement row 26 adds to the documentation).

## Alternatives considered
- Keep `pytest` and add a permissive contract: rejected, because `pytest` imports and runs repository code, which the contract intentionally denies.

## Implementation
### Target file
`config/shell_mcp_server.toml`
### Procedure
1. Remove `pytest` from `command_allowlist` (`config/shell_mcp_server.toml:18`).
2. Rewrite the comment block above it (`config/shell_mcp_server.toml:3-17`) as a deny-by-default statement that an allowlist entry requires an argument-shape contract entry, and drop the per-command `pytest` line from the enumerated shapes.
3. Keep the enumerated shapes for the remaining entries (`python`, `python3`, `git`, `ruff`, `mypy`) and the operator note that shapes are narrowed by editing the Python contract table.

### Method
Configuration edit only; no code reads the comment. The remaining keys (`max_timeout_sec`, `max_output_kb`) are unchanged.

### Details
- The entry list order does not matter to the code; the comment must stay within the length gate `tools/check_config_comment_length.py` enforces.
- `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` records the shell section's declared key set, which row 28 updates; this row does not change documentation.
- Executed 2026-12-08: `pytest` is gone and the comment is a deny-by-default statement in two blocks of at most five lines, separated by a blank line, because `tools/check_config_comment_length.py` counts every line whose first non-whitespace character is `#`.
- The grandfathered shell entry was removed from `EXCEPTIONS` in `tools/check_config_comment_length.py` (that file is not in the Plan's Target Files; the change is needed for this file's comment to be checked rather than exempted). The gate reports 0 errors, and `tests/tools/test_check_config_comment_length.py` (13 tests) passes.
- Owner decision 2026-12-08: the `execution_user` comment in the same file was rewritten to the fail-closed wording, because row 4 makes an unappliable identity a startup failure rather than a logged warning; that comment is outside the line range this procedure cites.

### Companion test files
N/A: no companion test row for this file. The shipped config is read by `tests/mcp_servers/shell/test_shell_health_posture.py` (row 20), which asserts the shipped config produces a validated posture, and by `tests/mcp_servers/shell/test_shell_command_arg_contract.py` (row 17), which asserts `pytest` is denied. Row 17's `pytest` denial assertion must be rewritten to assert that no allowlist entry has a deny-everything contract, otherwise the entry removal breaks it.

## Compatibility considerations
- The deployed copy of `config/shell_mcp_server.toml` must be synced by `skills/deploy/SKILL.md`; the file is not built into a binary, so a stale deployed copy keeps the `pytest` entry (Plan step 8).
- Ordering risk: `server.command_allowlist_contract_coverage` (row 4, Phase 3) reports an entry whose contract denies everything, so `test_shipped_config_produces_a_validated_posture` fails if the check lands before this row removes `pytest`. The two phases belong to the same release units, so the check and the entry removal must land in the same commit sequence.

## Security considerations
- The shipped allowlist is what operators inherit; an entry that contradicts its contract makes the deny-by-default claim unverifiable (REQ-012, AC-11).

## Rollback considerations
N/A: revert the commit. Reverting only this row re-advertises an entry that the contract denies, which the startup check reports as a posture failure.

## Validation plan
- `uv run python tools/check_config_comment_length.py`.
- Read the file against `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` (the Plan's validation row for this file; no config-comment checker beyond the length gate exists).
- `uv run pytest tests/mcp_servers/shell/test_shell_command_arg_contract.py tests/mcp_servers/shell/test_shell_health_posture.py -q` (rows 17, 20).
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `command_allowlist` contains no entry whose contract denies everything (REQ-012, AC-11).
- The comment states deny-by-default and that an allowlisted entry requires a contract entry.

## Out of Scope
- The documentation statements of the same policy (rows 26, 28).
- The startup contract-coverage check (row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: the allowlist comment is a deny-by-default statement in two blocks of at most five lines, the grandfathered EXCEPTIONS entry was removed, and the execution_user comment was rewritten to the fail-closed wording by owner decision; comment-length gate reports 0 errors and 13 tests pass; full suite and diff-cover pass. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; companion rows 17 and 20 carry their own documents. Executed 2026-12-08: the allowlist comment is a deny-by-default statement in two blocks of at most five lines, the grandfathered EXCEPTIONS entry was removed, and the execution_user comment was rewritten to the fail-closed wording by owner decision; comment-length gate reports 0 errors and 13 tests pass; full suite and diff-cover pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: the allowlist comment is a deny-by-default statement in two blocks of at most five lines, the grandfathered EXCEPTIONS entry was removed, and the execution_user comment was rewritten to the fail-closed wording by owner decision; comment-length gate reports 0 errors and 13 tests pass; full suite and diff-cover pass. |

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
- **Requirement ID**: REQ-012 (the shipped allowlist contains no entry whose contract denies everything), REQ-009 (declared key set and deny-by-default statement)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `config/shell_mcp_server.toml`
