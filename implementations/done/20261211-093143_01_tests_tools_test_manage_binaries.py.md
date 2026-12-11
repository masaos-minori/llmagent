## Goal
Add injected-failure tests for the binary swap and rollback: `REQ-004` (three cases), `REQ-001` (double failure reported as a mixed set), `REQ-002` (rollback failure reported), `REQ-003` (later-replacement failure with a working restore keeps the previous set and exit 1). The mixed-set tests fail until seq 02 lands.

## Scope
**Release unit**: binary-swap-report

- In scope: three new tests appended after `test_rollback_restores_previous_set` (line 404).
- Out of scope: edits to existing tests, the tool, the scripts.

## Assumptions
- `swap(stage_dir, bin_dir, prev_dir, names, consume)` and `rollback(bin_dir, prev_dir, names)` are called directly; `EXIT_FAIL` is 1 (`tools/manage_binaries.py` lines 52-54).
- Injection: `monkeypatch.setattr(mod.os, "replace", wrapper)` where the wrapper counts calls whose destination parent is `bin_dir` and raises `OSError("injected")` for chosen call numbers, otherwise calls the saved real `os.replace`. Copies of the current set into `prev_dir` have a different destination parent and are not counted.
- Reproduced in the planning step: failing calls 2 alone restores both old files (exit 1); failing calls 2 and 3 leaves `agent` new and `mcp_shell` old (with `names = ["agent", "mcp_shell"]`, calls into `bin` are agent-new, mcp_shell-new, then the first restore).

## Design decisions
- Reuse `_make_binary` (line 20) and `_stage` (line 357); each test builds `bin` with `agent` and `mcp_shell` as `old`, a stage with both as `new`, and a `bin.prev` path next to `bin`.
- Assert on stable fragments (`mixed`, the `prev_dir` path), not the whole message.

## Alternatives considered
N/A: the Plan fixed the injection approach (`os.replace` patching in scratch directories).

## Implementation
### Target file
`tests/tools/test_manage_binaries.py`

### Procedure
1. Add `test_swap_restore_succeeds_after_a_later_replacement_fails` (new): fail call 2 only; assert `swap(...) == 1` (the existing failure code), both `bin` files end with `old`, and `prev_dir` holds both `old` files.
2. Add `test_swap_reports_a_mixed_set_when_the_restore_also_fails` (new): fail calls 2 and 3; capture stderr with `capsys`; assert the return value is 1, stderr contains `mixed` and `str(prev_dir)`, `agent` in `bin` ends with `new` and `mcp_shell` with `old`, and both files in `prev_dir` end with `old`.
3. Add `test_rollback_reports_a_mixed_set_when_a_replacement_fails` (new): first perform a clean swap so `prev_dir` holds the old set, then fail the second replacement into `bin` during `rollback(bin_dir, prev_dir, ["agent", "mcp_shell"])`; assert return 1, stderr contains `mixed` and `str(prev_dir)`, and `prev_dir` is intact.
4. Run the file against the unchanged tool and confirm tests 2 and 3 fail (the unchanged tool raises the injected `OSError`).

### Method
- A small module-level helper `_fail_replacements(monkeypatch, bin_dir, fail_on)` (new) installs the counting wrapper; keep it next to the new tests.
- New test names: `test_swap_restore_succeeds_after_a_later_replacement_fails` (new), `test_swap_reports_a_mixed_set_when_the_restore_also_fails` (new), `test_rollback_reports_a_mixed_set_when_a_replacement_fails` (new).
- Use `capsys` for stderr; scratch directories under `tmp_path` only.

### Details
- Names in this document are the new test names and the helper, each marked (new) where first defined.

## Compatibility considerations
- Additive; existing tests unchanged.

## Security considerations
N/A: tests write only under `tmp_path`.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_manage_binaries.py -q`: tests 2 and 3 fail before seq 02 and all pass after it.
- `uv run ruff format` and `uv run ruff check` on the file.
- Mutation check after seq 02: remove the new handling and confirm test 2 fails.

## Completion criteria
- Three new tests exist; the mixed-set tests fail against the unchanged tool and pass after seq 02; the later-replacement test passes both ways (`REQ-001` to `REQ-004`).

## Out of Scope
- Changes to the tool, scripts, or docs; tests of `.info` metadata corner cases.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the injection helper | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 2 | Add the three tests | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 3 | Run against the unchanged tool and confirm the mixed-set tests fail | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 4 | Run ruff format and ruff check | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261210-095630_binswap001_binary-swap-atomicity-claim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-091158_binswap001_binary-swap-atomicity-claim.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093143
- **Related target files**: `tests/tools/test_manage_binaries.py`
