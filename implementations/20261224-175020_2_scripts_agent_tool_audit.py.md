## Goal
Make `scripts/agent/tool_audit.py` take the `mandatory` flag of `audit_approval` from one shared audit-required decision, shared with `audit_tool_exec`, and make `audit_workflow_start`, `audit_stage_completed` and `write_round_exec` best-effort, for `REQ-001`, `REQ-002` and `REQ-004`. Plan: `plans/20261224-172235_auditrec001_lifecycle-audit-best-effort.md`.

## Scope
**Release unit**: best-effort-switch
- In scope: the helper, `audit_tool_exec` (expression replaced by the helper, behavior identical), `audit_approval`, `audit_workflow_start`, `audit_stage_completed`, `write_round_exec`.
- The module stays below the 32768 B size gate (22190 B before the change).

## Assumptions
- `append_event` and `append_event_async` with `mandatory=False` already count and report a refusal once through `count_and_report` (`_append_core`), including the missing-client case, so no new counting code is needed.
- `AuditAppendUnknownError` subclasses `AuditUnavailableError`, so an unknown append result is handled on the same best-effort path.
- Pre-change confirmation (UNK-03, non-blocking in the Plan): a refused `stage_completed` is today raised out of the execute stage and retried as an `exception` up to three times unless a side effect was attempted (`scripts/agent/workflow/workflow_engine.py`, `config/workflows/default.json`). After this change that audit-induced retry no longer happens. Confirm with the maintainer before the code phase; this document does not decide it.
- Denied side-effecting approvals are best-effort (UNK-01 default), mirroring `audit_tool_exec`.

## Design decisions
- Add one private helper `_audit_required` (new) taking the context, the tool name and a denied flag, returning true when the call is side-effecting (`is_side_effecting` with `ctx.services_required.runtime_tools`) and not denied. `audit_tool_exec` replaces its inline expression at the `mandatory =` assignment with `_audit_required(ctx, tool_name, error_type == _ERROR_TYPE_DENIED)`; `audit_approval` calls it with `decision_outcome(decision) == "rejected"` as the denied flag, which covers `denied`, `plan_blocked` and every `denied_*` free-text decision through the existing prefix rule.
- The three lifecycle writers pass `mandatory=False` at their single append call; no new exception handling is added.

## Alternatives considered
- Copying the expression into `audit_approval`: rejected, two rules would drift (Plan Design).
- A new `mandatory` parameter on each public writer: rejected, callers do not decide the policy and the Plan keeps call sites unchanged.

## Implementation
### Target file
`scripts/agent/tool_audit.py`

### Procedure
1. Add `_audit_required` (new) near `is_side_effecting` imports' first use, above `audit_approval`.
2. In `audit_tool_exec`, replace the `mandatory = error_type != _ERROR_TYPE_DENIED and is_side_effecting(...)` expression with a call to the helper; leave every later use of `mandatory` unchanged.
3. In `audit_approval`, compute `mandatory = _audit_required(...)` after the workflow-id check and pass `mandatory=mandatory` to `append_event_async`.
4. In `audit_workflow_start`, `audit_stage_completed` and `write_round_exec`, pass `mandatory=False`.
5. Update the docstrings of these writers to say the record is best-effort and counted, and of `audit_approval` to state the operation-dependent rule.

### Method
- Verify the import shape first: `rg -n "^from|^import" scripts/agent/tool_audit.py`; `is_side_effecting` and `classify_operation_type` are already imported from `agent.tool_policy`, so no import edit is expected.
- Keep `_workflow_id_or_count(ctx, "audit_approval", tool_name, counted=True)` as it is: a missing workflow id stays counted and returns before the append.
- Because `_workflow_id_or_count` in `audit_tool_exec` uses `counted=not mandatory`, the helper must give the same value as the old expression for every input; the existing `audit_tool_exec` tests prove it.

### Details
- Helper body: one boolean expression with a docstring citing ADR-018 Decision Detail 7 (audit-required means side-effecting operation) and the denied-is-best-effort rule; comments in English.
- Do not touch `append_event`, `append_event_async`, `count_and_report` or `_append_core`.

## Compatibility considerations
- Public names and signatures are unchanged; the only behavior change is that the four writers no longer raise `AuditUnavailableError` for non-audit-required records.
- Tests that patch `append_event_async` to raise (`tests/agent/test_orchestrator.py` Case H and I) are unaffected because they patch the emitter's import.
- `tests/agent/test_turn_path_write_offload.py` passes an explicit `mandatory=True` at the append level and is unaffected.

## Security considerations
- ADR-018 INV-04 stays intact: a side-effecting, non-denied `tool_exec` or `tool_approval` is still refused when the Writer is unreachable.
- Counted warnings name the writer and the tool only, never argument values (`count_and_report`).

## Rollback considerations
- Revert the commit; the change is local to one module and its tests, and no persisted data or schema is involved.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle_audit_best_effort.py tests/agent/test_tool_audit.py tests/agent/test_tool_approval_preflight.py -q` passes; the `test_tool_audit.py` assertions are unchanged.
- `uv run pytest tests/agent tests/audit_store -q` shows no new failure.
- `uv run ruff check scripts/agent/tool_audit.py`, `uv run mypy scripts/agent/tool_audit.py`, `lint-imports`, and `wc -c scripts/agent/tool_audit.py` below 32768.

## Completion criteria
- `audit_tool_exec` and `audit_approval` share the helper; no inline duplicate of the expression remains (`rg -n "is_side_effecting" scripts/agent/tool_audit.py` shows the helper as the only caller in the module).
- Refused `workflow_start`, `stage_completed` and `round_exec` appends are counted once and not raised; a side-effecting non-denied approval still raises.

## Out of Scope
- The emitters, `session_title.py`, the orchestrator, the Writer and the MCP-side emitters.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_audit_required` (new) and switch `audit_tool_exec` to it with identical behavior (`REQ-002`, `REQ-004`) | Completed | 20261224-184621 | 20261224-184621 |  |
| 2 | Make `audit_approval` choose `mandatory` through the helper (`REQ-002`) | Completed | 20261224-184621 | 20261224-184621 |  |
| 3 | Pass `mandatory=False` in `audit_workflow_start`, `audit_stage_completed` and `write_round_exec` (`REQ-001`) | Completed | 20261224-184621 | 20261224-184621 |  |
| 4 | Update the writer docstrings (`REQ-001`, `REQ-002`) | Completed | 20261224-184621 | 20261224-184621 |  |
| 5 | Run the validation sequence for `scripts/agent/tool_audit.py` (`rules/toolchain.md`) | In Progress | 20261224-184621 | — | Blocked: full suite fails in tests/agent/test_tool_runner.py (3 cases pin the old round_exec refusal); the file is outside this procedure scope |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-004
- **Source issue**: issues/20261224-170116_auditrec001_lifecycle-audit-best-effort.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-172235_auditrec001_lifecycle-audit-best-effort.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-175020
- **Related target files**: `scripts/agent/tool_audit.py`
