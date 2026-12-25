## Goal
Create the failing-first tests that pin the best-effort contract of the lifecycle audit records and the shared audit-required decision, for `REQ-001` (lifecycle writers do not raise), `REQ-002` (approval follows the operation) and `REQ-003` (session-title refusal is counted), with `REQ-004` kept as a regression guard. Plan: `plans/20261224-172235_auditrec001_lifecycle-audit-best-effort.md`.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: one new test module; no production change here.
- The module is written and observed failing before any `scripts/` edit.

## Assumptions
- The shared fixture `audit_client_fixture` (`tests/conftest.py`) and its writer stand-in `set_unavailable(False)` make every append raise `AuditUnavailableError`; this is how `tests/agent/test_tool_audit.py` `test_approval_refuses_when_the_client_is_unavailable` already drives the refusal.
- `audit_failure_count()` is a process-wide counter, so every assertion compares against a value read just before the call.
- The READ tool name `read_text_file` with the producer registry (`tests/agent/_producer_registry.py` `make_producer_registry`) is classified READ, as the existing `audit_tool_exec` tests rely on; an unregistered `write_file` with no registry is classified UNKNOWN and therefore side-effecting.
- Needs confirmation (non-blocking): whether the adapter-level stage-retry test (step 5) can be built in about 30 lines. If it cannot, write only the unit assertion and record the gap in the progress report; do not add scaffolding to production code.

## Design decisions
- One module, plain pytest, no new fixture in `tests/conftest.py`; a local helper builds a `MagicMock` context in the shape of `_make_ctx` in `tests/agent/test_tool_audit.py` (service slot wired to the fixture client, a workflow id, a task id, `ctx.cfg.tool.masked_fields` set to an empty tuple).
- Each test asserts three things: no exception, counter increased by exactly one, and exactly one warning record containing `audit failure counted`; the fixture event list stays empty because nothing was written.
- Tests drive the public writers, not the new helper, so they fail first on behavior rather than on an import error.

## Alternatives considered
- Patching `append_event_async` to raise, as Case H and I in `tests/agent/test_orchestrator.py` do: rejected, because the production path would then still look raising and the test would not fail before the change.
- Adding cases to `tests/agent/test_tool_audit.py`: rejected to keep that module's existing assertions unchanged (`REQ-004`) and to keep the new contract in one reviewable place.

## Implementation
### Target file
`tests/agent/test_lifecycle_audit_best_effort.py`

### Procedure
1. Create the module with the future import, the module docstring naming the contract (best-effort lifecycle records, counted and reported, never raised) and `pytestmark = pytest.mark.characterization` as `test_tool_audit.py` does.
2. Add the local context helper described above and a helper that sets the writer unavailable and returns the pre-call counter.
3. Add the lifecycle group (`REQ-001`).
4. Add the approval matrix and the tool_exec parity case (`REQ-002`, `REQ-004`).
5. Add the session-title case (`REQ-003`) and the stage-retry case.
6. Run the module and record that the lifecycle, approval and session-title cases fail before the production change.

### Method
- Lifecycle group, parametrized over five writers: `AuditEventEmitter(ctx).emit_turn_start()`, `AuditEventEmitter(ctx).emit_turn_end("", "", time.perf_counter(), error_kind=None)` (set `ctx.workflow.workflow_id`, `ctx.workflow.current_task_id` and `ctx.services_required.llm` to `None` first, as `tests/agent/services/test_session_transition.py` does), `audit_workflow_start(ctx, "t1", "1.0.0", workflow_id="wf", session_id="1")`, `await audit_stage_completed(ctx, "t1", "execute", 1.0, workflow_id="wf", session_id="1")`, and `write_round_exec(ctx, round_id="r1", tool_count=1, mode="serial", has_side_effect=False, trigger_tool=None, elapsed_ms=1.0)`. Run async writers with `asyncio.run` in a sync test body, as `test_tool_audit.py` does for `audit_approval`.
- Approval matrix, parametrized over tool and decision: `read_text_file` with the registry and decisions `approved`, `denied` and `denied_dry_run_error` expect no raise and a counted warning; `write_file` without a registry and decision `approved` expects `AuditUnavailableError`; `write_file` with decision `denied` expects a counted warning (the default recorded as UNK-01 in the Plan, mirroring `audit_tool_exec`).
- Parity case: for the same two tools, a refused `audit_tool_exec` and a refused `audit_approval` with an approved decision agree on raise versus count (`write_file` raises in both, `read_text_file` counts in both).
- Session-title case: build `SessionTitleGen(ctx, out)` with `out` a `MagicMock`, call `_emit_fallback_audit` with a `SessionTarget` (build it as `tests/agent/services/test_session_title.py` does) and the unavailable client; assert no exception, counter +1, one counted warning, and one call of `out.write_warning`.
- Stage-retry case: drive one execute attempt through `WorkflowEngineAdapter` with an unavailable client and a stubbed LLM executor; assert the attempt finishes without a stage retry. If this cannot be built compactly, replace it with the `audit_stage_completed` unit assertion and report `Needs confirmation`.

### Details
- Imports come from `agent.tool_audit` (`audit_approval`, `audit_failure_count`, `audit_stage_completed`, `audit_tool_exec`, `audit_workflow_start`, `write_round_exec`), `agent.audit_event_emitter` (`AuditEventEmitter`), `agent.commands.session_title` (`SessionTitleGen`), `agent.tool_enums` (`RiskLevel`) and `audit_store.client` (`AuditUnavailableError`); check each with `rg -n "^from|^import" tests/agent/test_tool_audit.py` before writing the import block, and extend, not duplicate, any shape you reuse.
- Use `caplog` at WARNING for the logger `agent.tool_audit` and count records whose message contains `audit failure counted`.
- Test names state behavior (`refused_<record>_append_is_counted_not_raised`); do not cite line numbers in the module.

## Compatibility considerations
- Test-only; no public contract changes. Existing assertions in `tests/agent/test_tool_audit.py`, `tests/agent/test_orchestrator.py` and `tests/agent/services/test_session_transition.py` are not touched.

## Security considerations
- No secret, path or argument value enters an assertion; the warning text is checked only for the fixed phrase.

## Rollback considerations
- Delete the new module; nothing else depends on it.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle_audit_best_effort.py -q`: before the production change the lifecycle, approval (read-only and denied rows) and session-title cases fail, and the side-effecting approval and tool_exec rows pass.
- After the production change every case passes.
- `uv run ruff check tests/agent/test_lifecycle_audit_best_effort.py` and `uv run mypy tests/agent/test_lifecycle_audit_best_effort.py` are clean.

## Completion criteria
- The module exists, covers the five lifecycle writers, the approval matrix, the parity case, the session-title case and the stage-retry case (or its recorded fallback).
- The failing-first run is recorded in the progress report.

## Out of Scope
- Any edit to `scripts/`, `docs/`, or existing test modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the test module with the context helper and the unavailable-writer helper (`REQ-001`, `REQ-002`) | Completed | 20261224-184621 | 20261224-184621 |  |
| 2 | Add the lifecycle group, approval matrix, parity, session-title and stage-retry cases (`REQ-001` to `REQ-004`) | Completed | 20261224-184621 | 20261224-184621 |  |
| 3 | Run the module and record that the new cases fail before the production change (`REQ-001`) | Completed | 20261224-184621 | 20261224-184621 |  |
| 4 | Run `uv run ruff check` and `uv run mypy` on the module (`rules/toolchain.md`) | Completed | 20261224-184621 | 20261224-184621 |  |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-004
- **Source issue**: issues/20261224-170116_auditrec001_lifecycle-audit-best-effort.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-172235_auditrec001_lifecycle-audit-best-effort.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-175020
- **Related target files**: `tests/agent/test_lifecycle_audit_best_effort.py`
