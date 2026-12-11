# Make the audit restore refusal test independent of the host's production store

## Priority
Medium

## Summary
`tests/audit_store/test_maintenance_cli.py::TestOfflineRestore::test_restore_refused_before_opening_a_store_that_does_not_exist` passes only on a host where the default audit store path does not exist. On a host where the Audit Writer was installed, the test fails because the offline restore command resolves the production store path, finds the file, and refuses for a different reason. Pin the store path inside the test sandbox so the verdict does not depend on `/opt/llm`.

## Background
- The test sets `maintenance_protocol.SOCKET_ENV_VAR` and `CONFIG_ENV_VAR` (the latter to `workdir / "writer.toml"`, a file the test never writes), then calls `mod.main(["restore", "--backup-id", "job-1"])` and expects a refusal whose stderr contains "recreates" (`tests/audit_store/test_maintenance_cli.py` lines 517-535) (Explicit in tests).
- With no config file the command resolves `WriterConfig` defaults, whose `store_path` is `DEFAULT_STORE_PATH` (`scripts/audit_store/writer_config.py`; `/opt/llm/db/audit.sqlite`). The pre-open check `if not store_path.is_file()` (`scripts/audit_store/maintenance_cli.py` lines 203-206) raises the "recreates" refusal only when that file is absent (Explicit in code).
- On this host `/opt/llm/db/audit.sqlite` exists (installed 2026-12-09), so the check passes and the command proceeds to `validate_candidate`, which refuses with `manifest for generation 'job-1' is missing or unreadable` (`scripts/audit_store/maintenance_restore.py` lines 85-89). The assertion on "recreates" then fails (Operationally observed: the test fails alone, with `-p no:randomly`, and on a clean `HEAD` worktree).
- The test file was added by `e31ce577a` (2026-12-08), before the store existed on this host (git history).
- The test runs the command without a sandboxed `store_path`, so its outcome reads the production path (Derived from confirmed evidence).

## Problem
The full test suite is red on any host with the Audit Writer installed, for a reason unrelated to the code under test. The failure was seen in a full-suite run of 2026-12-11 (19116 passed, 2 failed), where it is indistinguishable from a real regression of the restore refusal order.

## Reason for Change
A test must give the same result for the same code regardless of the host's deployed state. The failing test also makes the REQ-007 behavior (an absent store is refused before anything is opened) unverified on production-like hosts.

## Implementation Intent
Write a `writer.toml` into the sandbox directory (or otherwise set `store_path`) so that the resolved store path is a file that does not exist under `workdir`, keeping the assertions unchanged. Check the sibling tests of `TestOfflineRestore` for the same dependence on the default path and fix only those that read it.

## Target Files or Areas
- `tests/audit_store/test_maintenance_cli.py`

## Required Changes
- In the failing test, create `workdir / "writer.toml"` with a `store_path` pointing at a non-existent file under `workdir` (other required keys at their defaults), keeping the environment variable that selects it.
- Search the other tests of `TestOfflineRestore` and the module for use of `CONFIG_ENV_VAR` without a written config file, and give each the same sandbox path when its result depends on the default store path.
- Keep the assertions (`EXIT_REFUSED`, "recreates" in stderr, `opened == []`).

## Constraints
- No file under `scripts/` changes; the refusal order in `maintenance_cli.py` stays as is.
- The test must not read, open, or write anything under `/opt/llm`.
- Tests stay under the existing markers and run time.

## Acceptance Criteria
- The test passes on a host where `/opt/llm/db/audit.sqlite` exists and on a host where it does not.
- `uv run pytest tests/audit_store/test_maintenance_cli.py -q` passes.
- A mutation check (making the missing-store refusal unreachable, for example by swapping the pre-open checks) still fails the test.

## Testing Expectations
- Run the module on this host (store present) and confirm all 36 tests pass.
- Mutation check as above.
- `uv run ruff check` and `uv run ruff format --check` on the file.

## Documentation Impact
N/A: test-only change; no documentation changes.

## Out of Scope
- The refusal order or messages of the restore command.
- Cleaning or moving the production store.
- The other failing test of the same full-suite run (`issues/20261211-100603_testfail002_mdq-test-fixed-timeout.md`).

## Dependencies
- N/A: none. No open Issue or Plan targets this test file.

## Unresolved Questions
- Whether other tests in `tests/audit_store/` resolve `WriterConfig` defaults without a sandboxed path (`Needs confirmation`; only `test_maintenance_cli.py` was checked, and the required search covers the module).

## AI Implementation Instruction
Edit only `tests/audit_store/test_maintenance_cli.py`. Do not change the command or its refusal order. Do not touch `/opt/llm`. Run the module before and after and report the commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-100603
- **Related target files**: `tests/audit_store/test_maintenance_cli.py`
