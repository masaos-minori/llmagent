## Goal
Join the shell audit event with the Agent record and the dedup row through the hashed logical call id, the request id, and the session id (REQ-011).

## Scope
**Release unit**: N/A: not part of a release unit

One new integration test that reads three stores written by three components; it asserts the join, not the behavior of any single component.

## Assumptions
- The join rule is `idempotency_key_hash` plus `args_hash`, recorded in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:61` and implemented by `scripts/agent/tool_result_audit.py` (`record_tool_intent`, `record_tool_exec`). `idempotency_key_hash` is the only key all three stores can express, because the MCP-side builder `scripts/mcp_servers/audit.py` `build_event()` carries no `args_hash`, so the shell row stores the empty value (finding, Blocker Log).
- `args_hash` is an event field (`scripts/audit_store/events.py:221`) and a column of `dedup_call_state` (`scripts/shared/mcp_dedup_schema.py:52`), and `idempotency_key_hash` carries the logical call key as sha256 hex (`scripts/mcp_servers/audit.py`). The two rules that produce it are different: the ledger acquires with `scripts/mcp_servers/dispatch.py` `_normalize_args_hash()` (`json.dumps(..., sort_keys=True, default=str)`), the Agent builder uses `scripts/shared/json_utils.py` `dumps()` (canonical JSON, compact separators), so the same arguments hash differently.
- The `request_id` the boundary persists is the id its auth middleware generates (`scripts/mcp_servers/server.py:219`), not the `x-request-id` header the caller sends, and the caller receives it as the `X-Request-Id` response header, so the join on `request_id` holds only when the caller threads that returned value into the Agent-side record, which is the wiring `tests/integration` observes.
- The Agent-side record is appended through `scripts/agent/tool_audit.py` `build_event()` and `append_event()`, which `scripts/agent/tool_result_audit.py` `record_tool_exec()` calls; `record_tool_exec()` takes a full AgentContext, so the test supplies the contract context fields the builder reads (`tests/conftest.py:629`).
- The existing shape is `tests/agent/test_dedup_audit_correlation.py`, which builds the stores with `tmp_path` and joins on the logical call id with `args_hash` as the integrity check (that file's own statement at `:341`).
- Integration tests build `AuditStore` directly with `tmp_path` (`tests/integration/test_audit_emission_migration.py:84`) and carry `@pytest.mark.integration` (`:91`); `tests/integration` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:66-70`), so no gate-required marker is needed.
- The dedup store is opened on `tmp_path` through `open_dedup_store()` and injected through the dispatch module's configure seam, because `tests/mcp_servers/conftest.py:137` (`isolated_dedup`) is not visible from `tests/integration`.
- `AuditStore` keeps one connection per open with the same-thread check, and the test client runs the async handler on a worker thread, so the Writer stand-in opens one store handle per thread and the assertions read the committed rows through an independent connection.
- `operation_id` stays empty for a shell event (plan Assumptions), so the join cannot use it and the test asserts the three fields the shell record does carry.

## Design decisions
- The test drives one call through the boundary and the Agent path with the same logical call id, so the join is observed rather than constructed by hand.
- The assertion is the identity match across the three records plus the same `session_id` and `request_id`, because that is the join AC-11 names; nothing about the shell record's values is re-asserted here, which plan row 5 already covers.
- Only the join that actually holds is asserted, and the divergence is recorded in the Blocker Log instead of changing production code (owner decision, 2026-12-09): the shell row carries the empty `args_hash`, so the case asserts `args_hash` as observed behavior and names the two canonicalization rules that disagree.
- The canonical argument hash is taken from the Agent-side helper (`agent.tool_preparation._canonical_args_hash`), so the test does not re-implement the canonicalization rule.
- The `request_id` asserted as shared is the value the boundary persisted, read from the response's `X-Request-Id`, because the boundary replaces the caller's header with the middleware-generated id; the Agent record carries that value, which is how the runner wires it.

## Alternatives considered
- Assert the join inside the shell test file: rejected, because the join spans the Agent record and the dedup row, which belong to the integration layer and to the pattern the existing correlation test establishes.
- Join through the display text or the raw command: rejected, because the shell record stores hashes only, so no raw value is available to join on.

## Implementation
### Target file
`tests/integration/test_shell_audit_correlation.py` (new at generation time; created by this cycle on 2026-12-09)
### Procedure
1. Create the test module in `tests/integration/` following `tests/agent/test_dedup_audit_correlation.py`: `@pytest.mark.integration` on the class, the audit store built with `tmp_path`, and the dedup store opened with `open_dedup_store()` and injected through the dispatch configure seam.
2. Execute one shell call through the boundary and one record through the Agent bridge with the same logical call id and `session_id`, and read each persisted row through an independent connection.
3. Assert the join on `idempotency_key_hash` across the three records, and that the shell record carries the same `session_id` and `request_id` as the Agent record (REQ-011, AC-11). `args_hash` is asserted as observed behavior: the shell row holds the empty value, and the two stored hashes come from two different canonicalization rules, so no single join rule exists today.
4. Assert `operation_id` is empty on the shell record, which is the recorded boundary between the shell completion event and the Agent-side pair (REQ-010, REQ-011).
5. Assert the three rows link through hashed identifiers only, so the correlation test needs no raw command text, argument value, or absolute path (AC-1, AC-11).
6. Name the requirement ID in the case so the requirement-to-test mapping is readable from the file.

### Method
New integration test over three stores with test-local fixtures; no conftest fixture change and no schema change.

### Details
- The test reads persisted values, so it depends on plan row 2 for the stored hashes and on plan row 3 for the single shell record.
- The Writer stand-in implements only the protocol members the client reads (availability, the capacity decision, the peer identity, the append), and the store stays the destination, so the rows are what the client stamped.
- The two divergences are recorded as findings, not fixed here: `build_event()` in `scripts/mcp_servers/audit.py` carries no `args_hash`, and the ledger rule and the Agent rule hash the same arguments differently. Filing the follow-up issue for the gap is the owner's decision.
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
- The shell record, the Agent record, and the dedup row join through `idempotency_key_hash` and carry the same `session_id` and `request_id`, with `operation_id` empty on the shell record (REQ-011, AC-11). `args_hash` is asserted as observed behavior, and the divergence is recorded in the Blocker Log, because no single join rule exists today.

## Out of Scope
- The shell record's values and the exactly-once assertion (plan row 5).
- Retention, query, and export behavior, which the plan keeps out of scope.
- The dedup schema and the event schema, which are not changed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Landed 2026-12-09 as `tests/integration/test_shell_audit_correlation.py`, 4 cases: the three-store join on the hashed call id, the dedup join recomputed from the stored key, the `args_hash` divergence, and the no-raw-value assertion. |
| 2 | Add or update tests per Validation plan | Completed | — | — | This row is the test row. `uv run pytest tests/integration/test_shell_audit_correlation.py -q` = 4 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | ruff check and format pass. `uv run mypy tests/integration/test_shell_audit_correlation.py` is clean, and the authoritative full run (`--no-namespace-packages scripts/ tests/eventbus tools`, 726 source files) is clean. `check_test_taxonomy.py` reports no findings. `run_validation_gates.py` passes on every gate; `detect_stale_references` reported `new_target_exists` for the file this procedure creates, which is the premise a Create procedure cannot keep after executing, so the Target file line now records the creation and the check passes against the corrected document. Diff coverage is the batch's single run at batch close. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | N/A - documentation is plan row 11, which runs as its own procedure. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | `args_hash` cannot be asserted as a shared join key across the three stores: the MCP-side `build_event()` carries no `args_hash`, so the shell row stores the empty value, and `dispatch._normalize_args_hash()` and `shared.json_utils.dumps()` hash the same arguments differently. Resolved by the owner decision of 2026-12-09 to assert the join that actually holds and record the divergence, with no production change; which rule is the join rule stays open. | Yes | 2026-12-09 |
| 3 | `request_id` is not the value the caller sends: the boundary's auth middleware generates the persisted id (`scripts/mcp_servers/server.py:219`) and returns it as the `X-Request-Id` response header, so the join asserts the persisted value, which the runner threads into the Agent-side record. Resolved by asserting the persisted value as the join input. | Yes | 2026-12-09 |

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
