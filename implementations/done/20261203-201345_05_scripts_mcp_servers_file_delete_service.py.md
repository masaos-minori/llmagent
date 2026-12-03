## Goal

Set the structured outcome on the delete response models when the completion audit fails after the deletion landed, for file and directory paths, per `REQ-004` (populate from completion-audit failures).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- This service is the only producer of `applied_audit_failed` (Plan evidence); the intent-audit fail-closed behavior is unchanged (out of scope).

## Design decisions

- The value lands on the typed field from document 04, not only on the display text.
- Carrier decision (user-confirmed 2026-12-03): the dispatch handler contract is extended to a text-plus-outcome pair so the service outcome can reach `DispatchResult`; the service layer itself keeps returning the structured response, and the handler wrapper in document 06 forms the pair.

## Alternatives considered

- Keep the outcome only in `file_info`/`dir_info` display strings and parse text downstream: rejected per the Plan's authoritative-vs-display rule (REQ-005).

## Compatibility considerations

- Normal successes set no classified outcome (empty default, AC-4).

## Security considerations

- N/A: producer path unchanged in behavior.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`scripts/mcp_servers/file/delete_service.py`

### Procedure

- In `delete_file` and `delete_directory`, when the completion audit fails after the side effect landed, set the `write_outcome` field (from document 04) to the `applied_audit_failed` member of the shared vocabulary.
- Keep the display text rendering secondary; the formatter (document 07) reads the structured field.

### Method
- Verified producer sites: lines 180 and 280 write the outcome into `file_info`/`dir_info` display strings; set the typed field at the same points.
- Do not change the fail-closed intent-audit behavior.

### Details
- The pair contract with the dispatcher is implemented in documents 26 and 28; this document changes the service module only: the response field, the two handler bodies, and the dispatch-table annotation.
- Verification correction (2026-12-03 recheck): the producer sites 180 and 280 match the current source. Carrier decision resolved (user-confirmed 2026-12-03): the text-plus-outcome pair is formed here, so the dispatch-table handler annotation `Callable[[ToolArgs], Awaitable[str]]` (`get_dispatch_table`) and the handler bodies (`fmt_delete_file`, `fmt_delete_directory`) change in this file and document 06 executes as a no-op.
- Blast radius of the handler return-type change: 4 pins in `tests/mcp_servers/file/test_delete_service.py` and 2 in `tests/mcp_servers/file/test_file_delete_mcp_service.py` assert plain-text handler returns and must unpack the pair (documents 13 and 14).

## Validation plan

- Producer assertions on file and directory audit failures: `uv run pytest tests/mcp_servers/file/test_delete_service.py` (standalone test row, document 13).
- Fail-closed intent audit unaffected (out-of-scope check per Plan Validation plan); full sequence per `rules/toolchain.md`.

## Completion criteria

- An applied deletion with a failed completion audit carries the outcome on the typed field for both file and directory paths; existing behavior tests pass.

## Out of Scope

- The dispatch table wiring, the `DispatchResult` field, and the response mapping (documents 06, 26, 28).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-214202 | 20261203-214202 | Carrier decision resolved (user-confirmed 2026-12-03): the pair is formed here; producer sites 180/280 verified, handler bodies and the dispatch-table annotation changed |
| 2 | Add or update tests per Validation plan | Completed | 20261203-221022 | 20261203-221022 | Pins live in document 13; targeted tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-221022 | 20261203-221022 | ruff/format, mypy, lint-imports, bandit and run_validation_gates pass; full suite at end of batch |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-004` (populate from completion-audit failures)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `scripts/mcp_servers/file/delete_service.py`
