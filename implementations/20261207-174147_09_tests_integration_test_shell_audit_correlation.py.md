## Goal
Join the shell audit event with the Agent record and the dedup row through the hashed logical call id, the request id, and the session id (REQ-011).

## Scope
**Release unit**: N/A: not part of a release unit

One new integration test that reads three stores written by three components; it asserts the join, not the behavior of any single component.

## Assumptions
- The join rule is `idempotency_key_hash` plus `args_hash`, recorded in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:61` and implemented by `scripts/agent/tool_result_audit.py` (`record_tool_intent`, `record_tool_exec`).
- `args_hash` is an event field (`scripts/audit_store/events.py:245`) and a column of `dedup_call_state` (`scripts/shared/mcp_dedup_schema.py:52`), and `idempotency_key_hash` carries the logical call key as sha256 hex (`scripts/mcp_servers/audit.py`).
- The existing shape is `tests/agent/test_dedup_audit_correlation.py`, which builds the stores with `tmp_path` and joins on the logical call id with `args_hash` as the integrity check (that file's own statement at `:341`).
- Integration tests build `AuditStore` directly with `tmp_path` (`tests/integration/test_audit_emission_migration.py:84`); `tests/integration` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:66-70`), so no gate-required marker is needed.
- `operation_id` stays empty for a shell event (plan Assumptions), so the join cannot use it and the test asserts the three fields the shell record does carry.

## Design decisions
- The test drives one call through the boundary and the Agent path with the same logical call id, so the join is observed rather than constructed by hand.
- The assertion is the identity match across the three records plus the same `session_id` and `request_id`, because that is the join AC-11 names; nothing about the shell record's values is re-asserted here, which plan row 5 already covers.
- The canonical argument hash is taken from the Agent-side helper (`agent.tool_preparation._canonical_args_hash`), so the test does not re-implement the canonicalization rule.

## Alternatives considered
- Assert the join inside the shell test file: rejected, because the join spans the Agent record and the dedup row, which belong to the integration layer and to the pattern the existing correlation test establishes.
- Join through the display text or the raw command: rejected, because the shell record stores hashes only, so no raw value is available to join on.

## Implementation
### Target file
`tests/integration/test_shell_audit_correlation.py` (new)
### Procedure
1. Create the test module in `tests/integration/` following `tests/agent/test_dedup_audit_correlation.py`: the audit store and the dedup store built with `tmp_path`, and the Agent path driven with a fixed logical call id.
2. Execute one shell call through the boundary and one call through the Agent tool path with the same `session_id`, `request_id`, and idempotency key.
3. Assert the three records join on `idempotency_key_hash` and `args_hash`, and that the shell event carries the same `session_id` and `request_id` as the Agent record (REQ-011, AC-11).
4. Assert `operation_id` is empty on the shell record, which is the recorded boundary between the shell completion event and the Agent-side pair (REQ-010, REQ-011).
5. Name the requirement ID in the case so the requirement-to-test mapping is readable from the file.

### Method
New integration test over three stores; no new fixture and no schema change.

### Details
- The test reads persisted values, so it depends on plan row 2 for the stored hashes and on plan row 3 for the single shell record.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is a standalone test row with no code row of its own.

## Compatibility considerations
- `tests/agent/test_dedup_audit_correlation.py` must keep passing unchanged; this file follows its shape instead of sharing its fixtures.
- The join depends on the archived plan's code field for the reported code, not for the identity, so the test is stable if the response shape changes.
- The documentation statement of the correlation fields is plan row 11, which must match the fields this test asserts.

## Security considerations
- The join uses hashed identifiers, so the correlation test asserts no raw command text, argument value, or absolute path is needed to link the records (AC-1, AC-11).

## Rollback considerations
N/A: delete the new test file; it has no production caller.

## Validation plan
- `uv run ruff check tests/integration/test_shell_audit_correlation.py`, `uv run mypy tests/integration/test_shell_audit_correlation.py`.
- `uv run pytest tests/integration/test_shell_audit_correlation.py -q`.
- `uv run python tools/check_test_taxonomy.py`; `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The shell event, the Agent record, and the dedup row join through `idempotency_key_hash` and `args_hash` and carry the same `session_id` and `request_id`, with `operation_id` empty on the shell record (REQ-011, AC-11).

## Out of Scope
- The shell record's values and the exactly-once assertion (plan row 5).
- Retention, query, and export behavior, which the plan keeps out of scope.
- The dedup schema and the event schema, which are not changed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | New test file; depends on plan rows 2 and 3. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is plan row 11. |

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
- **Requirement ID**: REQ-011
- **Source issue**: `issues/20261202-145117_shellmcp003_shell-audit-writer-events.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-091718_shellmcp003_shell-audit-writer-events.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-174147
- **Related target files**: `tests/integration/test_shell_audit_correlation.py`
