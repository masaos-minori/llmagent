## Goal
- Give operators the `query`, `export` and `backup` commands on the maintenance socket and `restore` as the offline command that refuses while the Writer answers (REQ-001, REQ-007; AC-3, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/maintenance_cli.py`: `parse_command()`, `run_command()`, `print_reply()`, and the argument names. The socket-path resolution rule and the exit-code vocabulary are not changed.

## Assumptions
- The command is not matched against a list in this module: `parse_maintenance_request()` is the rule that knows the kind set, the argument names and the required arguments (`scripts/audit_store/maintenance_cli.py:47-53`), so the new commands need no new refusal logic here, only the argument names for the typed options.
- `_ARGUMENT_FIELDS` at `scripts/audit_store/maintenance_cli.py:35` is the set of request attributes sent as arguments; it must gain the query and export argument names (row 3) or the new commands send nothing.
- `run_command()` reads the reply with `proto.DEFAULT_MAX_FRAME_BYTES` (16384) at `scripts/audit_store/maintenance_cli.py:85`, which cannot read a reply built for the configured maintenance limit. This document changes the CLI to read with the configured maintenance limit, resolved through `load_writer_config()`; the default is used only when no configuration file is present.
  - Corrected (this cycle): the configured limit is 1048576 B, not 524288 B, per the owner decision recorded in rows 3 and 7. The pin in the companion test is the amended value.
- The help text that lists the commands (`scripts/audit_store/maintenance_cli.py:58`) must name the new commands, otherwise the usage line contradicts the accepted kinds.
- Corrected (this cycle, matching row 18's owner decision of 2026-12-08): the export reply is the `manifest` object, not `rows`, so the print branch reads `format`, `rows_returned`, `truncated` and `path_hash` from the manifest. The query reply is `rows` plus `truncated`, and the backup reply is `manifest`.
- `restore` is outside `MAINTENANCE_KINDS` (row 18), so `parse_maintenance_request()` cannot accept it; this module is the only place that names it. Its missing `backup_id` is refused by this module with the same `ProtocolError` shape the other commands print, so the exit code stays in the existing vocabulary.
- A configuration error on the offline path is a refusal, not a new exit code: it maps to `EXIT_REFUSED` (1). The exit-code vocabulary is unchanged.
- `restore` appends its record through the store the CLI opens itself, because no socket stands between the operator and the store (ADR-018's process boundary applies while the Writer runs, so the CLI must not open the store while the socket answers). The liveness check runs before the store is opened, and a missing store file is refused there rather than recreated (REQ-007).
- Cross-plan overlap: this module's reply-field vocabulary and the socket rule come from the executed retention Plan; re-read before editing.

## Design decisions
- `restore` is the only command that refuses before connecting, because it is the offline one (AC-5): the CLI refuses when the maintenance socket answers, and the refusal is the same typed error shape the other commands already print.
- `print_reply()` keeps the rule that no finding is interpreted here: the new branches print the reply's counters and the manifest identifier, not a judgment about the store.

## Alternatives considered
- A shell wrapper around the CLI: rejected by the owner decision of 2026-12-08, the operator surface is the CLI itself.
- Reading the reply with the runtime limit: rejected, a capped query reply would be truncated by the CLI rather than by the query module.

## Implementation
### Target file
`scripts/audit_store/maintenance_cli.py`

### Procedure
- Extend `_ARGUMENT_FIELDS` with `period_start`, `period_end`, `filter_column`, `filter_value`, `limit`, `format`.
- Add the typed options for the new commands in `parse_command()` and update the usage text.
- Add the branches for `query`, `export` and `backup` in `print_reply()`, and the pre-connect refusal for `restore`.

### Method
- `run_command()` takes the frame limit from the loaded configuration; the argument order and the one-connection-one-request shape stay.

### Details
- Query prints `rows` and `truncated`; export prints the reply's `manifest` (format, `rows_returned`, `truncated`, `path_hash`), which is the record's dict; backup prints `manifest.backup_id` and its `row_count`; restore prints the activated path as the module reports it, not a path the CLI constructs.
- The offline path is separate from the socket path: `run_offline()` resolves the configuration, runs `maintenance_restore.refuse_live_writer()`, refuses a store that does not exist, opens `AuditStore` itself, and passes `store.append` and the socket path to `run_restore()`. The CLI imports `maintenance_restore`, not the reverse, so no cycle appears (row 16's CLI-socket-path argument).

### Companion test files
- `tests/audit_store/test_maintenance_cli.py`
  - Procedure: cover the new commands, the argument refusal for a missing required argument, the frame limit used for the reply read, and `restore` refusing while a maintenance socket answers. Model: the module's existing cases, which call the entry-point functions in process.
  - Validation: `uv run pytest tests/audit_store/test_maintenance_cli.py -q`.

## Compatibility considerations
- The roundtrip test (row 22) runs the CLI as a subprocess, so the printed lines are part of the observable contract; the roundtrip must assert the new commands' output.
- `docs/22_mcp/mcp_06_05_reading-audit-logs.md` (row 29) is the runbook that names the commands, so its wording must match the command names written here.

## Security considerations
- No new path is constructed here: the directories and files are the Writer's, and the CLI only names the request.

## Rollback considerations
- N/A: revert the commit; the CLI has no persisted state.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/maintenance_cli.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_cli.py -q` | The command, refusal, frame-limit and restore cases pass |
| End to end | Integration | `uv run pytest tests/integration/test_audit_maintenance_roundtrip.py -q -m integration` | Each command runs through a real Writer |
| All changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run lint-imports` | No new finding |

## Completion criteria
- Each new command sends its typed arguments, refuses a missing required argument before connecting, reads a reply up to the configured maintenance limit, prints the reply's counters without interpreting them, and `restore` refuses while the Writer answers.

## Out of Scope
- The kind vocabulary and argument rules (row 3), the modules behind the commands (rows 10, 12, 14, 16), the socket routing (row 18).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-121006 | 20261208-121006 | Files: scripts/audit_store/maintenance_cli.py, tests/audit_store/test_maintenance_cli.py. Findings: the configured limit is 1048576 B (rows 3 and 7), the export reply is the manifest object only (row 18), restore is the one command this module names because it is outside MAINTENANCE_KINDS, and its configuration error maps to EXIT_REFUSED. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-121006 | 20261208-121006 | 35 targeted tests pass; new cases: query payload and print, export manifest print, backup manifest print, the configured frame limit governs the reply read, no configuration file leaves the writer default, restore refused before connecting, restore refused for a store it would recreate, the offline run prints what the module activated. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-121006 | 20261208-121006 | Targeted run passes; gates clean (ruff format/check, mypy CI invocation, bandit on the changed file, check_docstrings, check_mock_patch_targets, check_workitem_structure, check_evidence_freshness, lint-imports, run_validation_gates fast). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261208-121006 | 20261208-121006 | Runbook row 29; not this document's target |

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
- **Requirement ID**: `REQ-001` (the operator commands for the new kinds), `REQ-007` (restore refuses while the Writer is live)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `scripts/audit_store/maintenance_cli.py`, `tests/audit_store/test_maintenance_cli.py`
