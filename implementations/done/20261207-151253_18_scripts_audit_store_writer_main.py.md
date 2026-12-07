## Goal
- Give the Writer entry point its second socket and the exit code that reports a failed startup verification, so an operator can see why a Writer with a broken chain refuses to start (REQ-002, REQ-004; AC-2, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/writer_main.py`: the second socket path, its directory and stale-socket handling, the `--maintenance-socket` option, and one new exit code.
- The existing exit codes 0 to 3, the probe behavior and the signal handling are not changed. The file exists at the evidence revision, so this is a Modify row, not a Create row.

## Assumptions
- The run directory is shared by both sockets, so `prepare_socket_dir` (line 54) is called once with either path and its owner-only mode rule applies to both.
- A stale maintenance socket is removed by the same rule as the runtime socket: only when nothing answers on it, so a live Writer is never displaced (exit code 2 still applies).
- A failed startup verification reports through the new code 4, not through the existing refusal code 1: this bullet previously said code 1, which contradicted Design decisions, Alternatives considered, and Completion criteria, all of which require a distinguishable code. Corrected by Step 3b verification on 2026-12-07; the code 4 requirement is the Plan's, so the Assumptions line is the error, not the design.
- Amendment 2026-12-07 (owner decision): `run_check` reports readiness only, so the status reply cannot carry a verification result. Procedure line 31 said `run_check` reports "the last verification result from the status reply", which is impossible while `status_snapshot` keeps its fields unchanged (procedure 17, Implementation line 36). `status_snapshot` is the runtime status contract the capacity plan reads, so the reply was not extended; the impossible clause is cancelled and exit 4 comes only from the start path, where the worker's verification failure is re-raised by `server.start()`.
- Amendment 2026-12-07 (owner decision): the default maintenance path is the runtime path with `writer_server.MAINTENANCE_SOCKET_SUFFIX`, which the server already implements, not the fixed constant `audit_writer_maint.sock` the Plan's Assumptions named as an example. The Plan's Assumptions line is amended to the derived rule, because `--socket` can name any path.

## Design decisions
- `EXIT_INTEGRITY_FAILURE` (new) with value 4, so a broken chain is distinguishable from a missing, drifted or corrupt store (exit 1) in a shell check. The module docstring's exit-code list gains the entry.
- `--maintenance-socket` (new) takes an optional path; when absent the maintenance socket is the runtime socket path with the `.maintenance` suffix in the same run directory, so an operator does not have to configure two paths for the common case.
- `remove_stale_socket` and `prepare_socket_dir` are called per path rather than duplicated, so the permission and staleness rules stay in one place.

## Alternatives considered
- Reuse exit code 1 for a verification failure: rejected, the operator needs to tell "the store shape is refused" from "the chain is broken", and the shell contract is the only observable surface here.
- A separate configuration key for the maintenance socket path: rejected, the socket path is not a configuration key in this repository's convention; the shared constant and the command-line option are the contract.

## Implementation
### Target file
`scripts/audit_store/writer_main.py`
### Procedure
- Add `EXIT_INTEGRITY_FAILURE` (new) with value 4 and update the docstring's exit-code line.
- `parse_args` (line 43): add `--maintenance-socket`.
- `main`: call `prepare_socket_dir` for the runtime path and the maintenance path, call `remove_stale_socket` for both, and refuse with exit 2 when either is live.
- `run_check` (line 88): unchanged. It reports readiness only; the cancelled clause that asked it to read a verification result from the status reply is recorded in Assumptions. `--check` never returns code 4.
- Print the integrity failure to stderr with the stream and sequence, the same shape as the existing refusal print.
### Method
- The entry point owns socket lifecycle and exit codes only; verification itself runs in the worker through `scripts/audit_store/integrity.py`, so no algorithm is added here.
- `run_check` uses `scripts/audit_store/ipc_protocol.py`'s `status` kind, so the maintenance check does not need a maintenance kind on the runtime socket.
### Details
- The docstring's `Run as` line gains the new option.
- The maintenance socket file is created 0600 by the server, as the runtime socket is.

## Compatibility considerations
- `tests/audit_store/test_writer_main.py` keeps the diff-coverage gate for this file; its row is the companion below.
- The exit-code list is a documented contract; the change must be reflected in the same commit as the test update.

## Security considerations
- The owner-only run directory rule is applied to both sockets, so a maintenance socket cannot be created in a directory others can enter.

## Rollback considerations
- Revert the commit; the option and the exit code disappear together.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_main.py -q` — the second socket lifecycle (create, stale removal, live refusal) and exit code 4.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on this file.

## Completion criteria
- The entry point prepares and cleans both sockets, refuses a live Writer on either, and reports a failed startup verification with exit code 4 before any socket serves.

## Out of Scope
- The maintenance listener itself, the authorizer, and the operator commands.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-07 | 2026-12-07 | Implemented in scripts/audit_store/writer_main.py: `EXIT_INTEGRITY_FAILURE = 4` added and the docstring's exit-code line and `Run as` line updated; `parse_args` gained `--maintenance-socket`; `main` derives the maintenance path and calls `prepare_socket_dir` and `remove_stale_socket` for both paths, refusing exit 2 when either is live, and passes the derived path to the server as `maintenance_socket_path`; `_serve` reports a failed startup verification with code 4, printing `audit store refused: {exc}`, whose text already carries the stream and sequence (`IntegrityError.__str__` is `stream <id> sequence <n>: <reason>`), so the print keeps the existing refusal shape. Verification findings written into the procedure: (1) the `run_check` clause that read a verification result from the status reply is cancelled by owner decision of 2026-12-07, see the Blocker Log row; `run_check` is unchanged and `--check` cannot return 4. (2) Line reference corrected: the Procedure cited `run_check` at line 98, the file at the evidence revision has it at line 88; `parse_args` 43 and `prepare_socket_dir` 54 are as cited. (3) The derived default path uses `writer_server.MAINTENANCE_SOCKET_SUFFIX`, imported rather than restated, so the entry point and the server state the rule once; the Plan Assumptions example `audit_writer_maint.sock` is amended to this rule by the owner decision of 2026-12-07. (4) `integrity.IntegrityError` is a `RuntimeError`, so the new except branch does not overlap the existing `(sqlite3.Error, OSError)` branch; it is placed after the identity branch because a broken chain is a different refusal. (5) The live-socket refusal print keeps its existing wording and does not name which of the two paths is live; recorded, not changed, because the exit code is the contract. (6) `stop` in the server removes the maintenance socket file while `_serve` removes the runtime one; the asymmetry is recorded in procedure 17 and is left as it is. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-07 | 2026-12-07 | Added to tests/audit_store/test_writer_main.py, in the same in-process style this file already uses: `--maintenance-socket` in `test_all_options` and the defaults, the derived default path, the option overriding it, both stale files removed before serving with the run directory rule checked, the run directory rule applied to a maintenance path in a directory others can enter, a live Writer on the maintenance socket refusing with exit 2 and keeping its file, `--check` reporting readiness only on the maintenance path, and the code 4 path through `_serve` with a stand-in server whose start raises `IntegrityError`. 23 tests pass. The two stand-ins exist so the diff-coverage gate sees `main`'s new lines without starting a real Writer in process. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-07 | 2026-12-07 | ruff format and check pass on the module and on this test file; mypy clean on both (`--no-namespace-packages`); bandit reports no finding on this file; `wc -c` below the 32768 B gate. `uv run lint-imports` keeps the layer contract, `check_test_taxonomy.py` reports no findings, `check_db_separation.py` exits 0. pytest: 23 passed for this file, 276 passed for tests/audit_store. diff-cover runs once at the end of the batch. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The `run_check` step asked the probe to report the last verification result from the status reply and exit 4 on a failure, but `status_snapshot` keeps its fields unchanged per procedure 17 (Implementation line 36), so the status reply has no field for a verification result: the fields are `store_open`, `queue_depth`, `protocol_version` (`writer_server.py`, `status_snapshot`). The runtime status contract is also what `plans/20261207-112511_auditops002_audit-capacity-health.md` reads, so extending it here would change another plan's contract. Resolution: the owner decided on 2026-12-07 that the clause is cancelled, `run_check` reports readiness only, and exit 4 is reported only by the start path when the worker's bounded verification fails. Recorded in Assumptions and in the Implementation line; the companion test plan is amended to match. | Yes | 2026-12-07 |
| 1 | The Plan's Assumptions named the maintenance socket `audit_writer_maint.sock` as a fixed constant, while this procedure's Design decisions define the default as the runtime path with the `.maintenance` suffix, which procedure 17 already implemented as `MAINTENANCE_SOCKET_SUFFIX`. A fixed constant cannot follow a `--socket` override, so the two cannot both hold. Resolution: the owner decided on 2026-12-07 to keep the suffix rule and amend the Plan's Assumptions line; the code imports the constant from `writer_server.py` so the rule is stated once. | Yes | 2026-12-07 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (the maintenance socket's lifecycle), `REQ-004` (the exit code for a failed startup verification)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `scripts/audit_store/writer_main.py`, `tests/audit_store/test_writer_main.py`

### Companion test files
- `tests/audit_store/test_writer_main.py`
  - Procedure: add the second socket's directory and stale-socket cases, the live-writer refusal on the maintenance socket, the derived default path and the option that overrides it, and the exit code 4 path through `_serve` when the worker reports a failed startup verification. `run_check` is covered as readiness-only, the clause that read a verification result from the status reply being cancelled (see Assumptions).
  - Validation: `uv run pytest tests/audit_store/test_writer_main.py -q` passes.
