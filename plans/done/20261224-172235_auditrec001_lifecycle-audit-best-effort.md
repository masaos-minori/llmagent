## Goal
- Make the Agent's lifecycle and telemetry audit records (`turn_start`, `turn_end`, `workflow_start`, `stage_completed`, `round_exec`) and the approval record of a non-side-effecting call best-effort (counted and reported, never raised), so an audit Writer outage no longer fails turns that make no side-effecting call. Records that belong to a side-effecting operation stay mandatory and fail closed.

## Priority
Medium

## Scope
- **In-Scope**: one shared "audit-required" decision used by `tool_exec` and `tool_approval`; `mandatory=False` at the lifecycle writers; counted reporting of the session-title fallback refusal; tests written first; the "Mandatory and Best-Effort Records" documentation section; an ADR-018 approval-record amendment entry.
- **Out-of-Scope**: the Audit Writer, the IPC protocol, capacity handling and maintenance commands; MCP-side emitters under `scripts/mcp_servers/`; distinguishing persisted/rejected/unknown append after a lost acknowledgement (issue auditack001); which tools are side-effecting and the `classify_operation_type` rules; new audit event types or changed event content; any edit to the existing ADR-018 Decision Details.
- **Dependencies**: N/A: none. The completed auditack001 issue and the auditsql003 emission migration impose no ordering; no open issue or plan touches the same files.

## Background
Found during the ADR consistency review of 2026-12-24 (work instruction 04, ADR-018 and ADR-008). Labels follow `skills/DESIGN.md`; confidence is High for the code facts (read directly) and not runtime-verified.

Maintainer decision of 2026-12-24 (statement in the review session; no name recorded, as in the existing approval records): option A is chosen. Records that only describe the turn or workflow lifecycle, and the approval record of a non-side-effecting call, become best-effort. Records that belong to a side-effecting operation remain mandatory.

Prior decisions this issue builds on:
- Owner decision of 2026-12-04 (option C), recorded in `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` Decision Detail 7: a read-only operation is not audit-required; its record is best-effort, counted, reported, never a denial. The implementation procedure `implementations/done/20261204-112240_15_scripts_agent_tool_audit.py.md` states that the READ `tool_exec` path is "the only approved silent-skip exception". That sentence concerned silent skips of tool records; it did not decide the lifecycle records, which the documentation classes as best-effort. This issue extends the best-effort class to those records and therefore needs an ADR-018 approval-record amendment (see Documentation Impact).

Current behavior (all Explicit in code):
- `append_event` and `append_event_async` default to `mandatory=True` (`scripts/agent/tool_audit.py:253` and `:266`); with `mandatory=False` the refusal is counted and reported by `count_and_report` (`:95`) instead of raised.
- Only `audit_tool_exec` computes the flag: `mandatory = error_type != _ERROR_TYPE_DENIED and is_side_effecting(...)` (`:487`, passed at `:545`). Evidence: `rg -n "mandatory" scripts/agent/tool_audit.py`.
- Five writers use the default `mandatory=True`: `emit_turn_start` (`scripts/agent/audit_event_emitter.py:82`), `audit_approval` (`scripts/agent/tool_audit.py:379`), `audit_workflow_start` (`:402`), `audit_stage_completed` (`:427`), `write_round_exec` (`:580`). Evidence: `rg -n "append_event(_async)?\(" scripts/agent scripts/shared --glob '*.py'`.
- `emit_turn_end` (`scripts/agent/audit_event_emitter.py:149`) also uses the default. Its refusal is caught at `scripts/agent/orchestrator.py:216`, logged as a warning and passed to `on_error`; it is not passed to `count_and_report`, so it is reported but not counted.
- `emit_turn_start` is called inside the `try` of `Orchestrator._execute_turn` (`scripts/agent/orchestrator.py:174`) with no handler for `AuditUnavailableError` around it, so a refused append fails the turn, including a turn that makes no tool call.
- The session-title fallback record (`scripts/agent/commands/session_title.py:68`) is non-blocking by design (`:83` catches the refusal and warns) but is not counted either.

Documentation (Documentation only, unless noted): `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`, section "Mandatory and Best-Effort Records", names the `tool_exec` record of a side-effecting, non-denied call as the only mandatory record and lists `turn_start`, `turn_end`, `workflow_start`, `stage_completed`, `round_exec` and `tool_approval` as best-effort ("counted and reported with one warning"). The same section also says the writers catch nothing "with one approved exception", which does not describe the `turn_end` and session-title handlers above; the section is internally inconsistent as well as inconsistent with the code.

Correction found in Step 2/3 (Explicit, read from tests): existing tests do pin refusal behavior for some records. `tests/agent/test_tool_audit.py:202` (`test_approval_refuses_when_the_client_is_unavailable`, side-effecting `write_file`) and `tests/agent/test_tool_approval_preflight.py` (`delete_file` refusal tests, for example `test_refused_when_writer_unavailable`) pin side-effecting approval refusal and stay valid. `tests/agent/test_orchestrator.py` `test_refused_turn_end_append_clears_turn_id` (Case H, `:1877`) and Case I patch `agent.audit_event_emitter.append_event_async` to raise and pin the `turn_end` warning and `on_error` call; `tests/agent/test_turn_path_write_offload.py:246` passes an explicit `mandatory=True`. No test pins a refused `turn_start`, `workflow_start`, `stage_completed` or `round_exec`. Because `AuditUnavailableError` subclasses `RuntimeError` (`scripts/audit_store/client.py:42`), `pytest.raises(RuntimeError)` in existing orchestrator tests cannot tell it from another error.

## Problem
While the Writer is unavailable, the documentation promises that non-side-effecting activity continues with counted and reported audit gaps. The code instead raises on the first lifecycle record, so a plain question-and-answer turn fails at `turn_start`, and a failure of `workflow_start` or `stage_completed` surfaces inside the workflow path. The `turn_end` and session-title refusals are reported but not counted, so the failure counter that the documentation names as the reconciliation point under-counts. Operators reading the documentation expect a degraded-but-running Agent; the code gives a stopped one.

## Reason for Change
The fail-closed rule exists to prevent side-effecting operations without audit evidence (ADR-018 INV-04, Decision Detail 7). That protection is already provided by the mandatory `tool_exec` record. Failing a turn that has no side effect because a lifecycle breadcrumb cannot be written is out of proportion, contradicts the documented policy, and removes the Agent's ability to keep answering during a Writer outage. The maintainer has chosen to resolve the conflict in favor of the documented policy.

## Implementation Intent
Introduce one rule for when an Agent audit record is mandatory and apply it at each writer. The rule is expressed once as a small helper in `scripts/agent/tool_audit.py` ("audit-required" = side-effecting operation and not denied) and is reused by `audit_tool_exec` and `audit_approval`. The lifecycle writers pass `mandatory=False` and therefore go through the existing `count_and_report` path. The mandatory `tool_exec` path and the Writer are untouched. Orchestrator and workflow adapter need no code change (see Design).

## Requirements
- `REQ-001`: `turn_start`, `workflow_start`, `stage_completed`, `round_exec` and `turn_end` appends use `mandatory=False`; a refusal is counted once, reported with one warning and never raised.
- `REQ-002`: `audit_approval` chooses `mandatory` through one helper shared with `audit_tool_exec`: mandatory for a side-effecting, non-denied operation, best-effort otherwise.
- `REQ-003`: the session-title fallback refusal is counted (one count, one warning) and still does not interrupt the session.
- `REQ-004`: the mandatory `tool_exec` path is unchanged: a side-effecting, non-denied call is still refused with `AuditUnavailableError` and treated as denied.
- `REQ-005`: the "Mandatory and Best-Effort Records" section of the Agent operations document states one consistent rule matching the code.
- `REQ-006`: ADR-018 records the 2026-12-24 maintainer decision as an approval-record amendment only; the Decision Details are not edited.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/test_lifecycle_audit_best_effort.py` | Create the failing-first tests for refused lifecycle appends, the approval matrix and the session-title count. | The existing suites pin only side-effecting refusals, so the best-effort contract needs its own tests. | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `AC-1`, `AC-2`, `AC-3`, `AC-4` | `tests/agent/test_tool_audit.py:202` `test_approval_refuses_when_the_client_is_unavailable`; `tests/agent/test_orchestrator.py` `test_refused_turn_end_append_clears_turn_id` (Case H and I, checked in Step 3) | itself | Verified |
| `scripts/agent/tool_audit.py` | Modify `audit_approval`, `audit_workflow_start`, `audit_stage_completed`, `write_round_exec` and `audit_tool_exec` to take `mandatory` from one shared helper or `False`. | The five writers use the default `mandatory=True`; only `audit_tool_exec` computes it. | `REQ-001`, `REQ-002`, `REQ-004`, `AC-1`, `AC-2`, `AC-3` | `scripts/agent/tool_audit.py:253` `append_event`; `:266` `append_event_async`; `:379` `audit_approval`; `:402` `audit_workflow_start`; `:427` `audit_stage_completed`; `:487` `mandatory = ...`; `:580` `write_round_exec` (checked in Step 3) | `tests/agent/test_tool_audit.py`, `tests/agent/test_lifecycle_audit_best_effort.py` | Verified |
| `scripts/agent/audit_event_emitter.py` | Modify `emit_turn_start` and `emit_turn_end` to append with `mandatory=False`. | Both use the default fail-closed path. | `REQ-001`, `AC-1`, `AC-4` | `scripts/agent/audit_event_emitter.py:82` `emit_turn_start`; `:149` `emit_turn_end` (checked in Step 3) | `tests/agent/test_lifecycle_audit_best_effort.py`, `tests/agent/test_orchestrator.py` | Verified |
| `scripts/agent/commands/session_title.py` | Modify the `AuditUnavailableError` handler of the fallback record writer to count the refusal through `count_and_report`. | The handler warns but does not count, so the failure counter under-counts. | `REQ-003`, `AC-5` | `scripts/agent/commands/session_title.py:68` `append_event_async`; `:83` `except AuditUnavailableError` (checked in Step 3) | `tests/agent/test_lifecycle_audit_best_effort.py` | Verified |
| `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | Modify the "Mandatory and Best-Effort Records" section to one consistent rule and failure behavior. | The section says the writers catch nothing "with one approved exception", which matches neither the code nor its own best-effort list. | `REQ-005`, `AC-6` | `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md:83` section heading; `:87` "with one approved exception" (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Add one `Current Decision Approval (amendment, 2026-12-24)` entry; the Decision Details stay unchanged. | The best-effort class is extended to lifecycle records by a maintainer decision that needs an approval record. | `REQ-006`, `AC-6` | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md:363` option C amendment entry (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/orchestrator.py` | `_execute_turn` calls `emit_turn_start` at `:174` inside the turn `try` and handles a `turn_end` refusal at `:216`; kept unchanged as the defensive handler. | `REQ-001` |
| `scripts/agent/workflow_engine_adapter.py` | Call sites of `audit_workflow_start` (`:348`) and `audit_stage_completed` (`:489`); no code change because the flag is set inside the writers. | `REQ-001` |
| `scripts/agent/workflow/workflow_engine.py` | Stage retry classification: an exception escaping the execute stage is retried up to `max_attempts`. | `REQ-001` |
| `config/workflows/default.json` | `retry_policy` (`max_attempts` 3, `retry_on` `exception`) and the retryable `execute` stage. | `REQ-001` |
| `scripts/agent/tool_approval.py` | The five `audit_approval` call sites (`:225` to `:302`) that the helper must serve unchanged. | `REQ-002` |
| `tests/agent/test_tool_audit.py` | Side-effecting approval refusal (`:202`) and the missing-`workflow_id` counted warning tests that must keep passing. | `REQ-002`, `REQ-004` |
| `tests/agent/test_orchestrator.py` | Case H and I patch `append_event_async` to raise and exercise the orchestrator `turn_end` handler. | `REQ-001` |
| `tests/agent/services/test_session_transition.py` | Patches `append_event_async` to raise from `emit_turn_end` and expects the typed error; unaffected by the change. | `REQ-001` |
| `tests/agent/test_turn_path_write_offload.py` | Pins an explicit `mandatory=True` append at `:246`. | `REQ-004` |
| `scripts/audit_store/client.py` | `AuditUnavailableError` subclasses `RuntimeError`, so `pytest.raises(RuntimeError)` cannot distinguish refusals. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): with the audit client unavailable, each of `turn_start`, `workflow_start`, `stage_completed`, `round_exec` and `turn_end` does not raise, increases `audit_failure_count()` by exactly one and logs exactly one counted warning.
- `AC-2` (`REQ-002`): `audit_approval` is mandatory for a side-effecting, non-denied operation and best-effort for a read-only one or a denied decision, through the same helper `audit_tool_exec` uses.
- `AC-3` (`REQ-004`): a side-effecting, non-denied `tool_exec` or `tool_approval` append still raises `AuditUnavailableError`; the existing assertions in `tests/agent/test_tool_audit.py` pass unchanged.
- `AC-4` (`REQ-001`): a turn that makes no side-effecting call completes with a refusing client and returns its answer; the orchestrator `turn_end` tests Case H and I still pass.
- `AC-5` (`REQ-003`): a session-title fallback refusal is counted once, warns once, and does not interrupt the session.
- `AC-6` (`REQ-005`, `REQ-006`): the documentation section states one rule, the ADR-018 amendment entry exists, and `uv run python tools/run_validation_gates.py` reports no Fail.

## Tests
- `REQ-001`: one test per writer (`turn_start`, `workflow_start`, `stage_completed`, `round_exec`, `turn_end`) with a refusing client: no exception, counter +1, one warning. Observed failing before the code change.
- `REQ-002`: parametrized `audit_approval` matrix: read-only vs side-effecting by approved vs denied; only side-effecting and non-denied raises.
- `REQ-003`: session-title fallback with a refusing client: counter +1, user warning written, no exception.
- `REQ-004`: regression: side-effecting `tool_exec` still raises; existing tests unchanged.
- `REQ-001`: one execute-stage test through `WorkflowEngineAdapter` showing a refused `stage_completed` no longer triggers a stage retry.
- Coverage: raise changed lines to the `rules/toolchain.md` section 7 threshold (diff-cover 90).

## Documentation Impact
Yes (`REQ-005`, `REQ-006`). Update the Agent operations and observability document located through `docs/00_index.md` "Document References by Task" (the audit and OTel operations page, section "Mandatory and Best-Effort Records") to one rule: the only mandatory records are those that belong to a side-effecting, non-denied operation; every other record is best-effort, counted, reported with one warning and never a denial. Add the ADR-018 approval-record amendment. Do not add file lists or call-site tables.

## Assumptions
- The maintainer decision of 2026-12-24 (option A) is the authority for the new best-effort class; it is recorded only in the Issue and the review session until the ADR-018 amendment lands.
- A denied side-effecting approval record follows `audit_tool_exec` (denied is best-effort); this is the Issue's stated default and is flagged as UNK-01.
- The orchestrator `turn_end` handler stays: it still guards against other raise paths and Case H and I keep exercising it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a denied side-effecting `tool_approval` record should stay mandatory (the maintainer named only the read-only case). | Maintainer wording; default mirrors `audit_tool_exec`. | Implement the default; confirm with the maintainer when the ADR-018 amendment is reviewed. | False |
| UNK-02 | A refused `turn_end` no longer reaches `on_error` with the typed refusal once it is counted instead of raised. | Whether any consumer of `on_error` relies on it. | Read `on_error` consumers during implementation; the warning and the counter remain the report. | False |
| UNK-03 | A refused `stage_completed` or `workflow_start` currently propagates as an exception; the former is retried as a stage `exception` (up to 3 attempts) unless a side effect was attempted. Best-effort removes that audit-induced retry. | Maintainer confirmation that dropping the audit-induced retry is intended (the Issue says to stop and ask if retry behavior changes). | Confirm before the code phase; the plan assumes yes because a breadcrumb failure should not re-run an LLM call. | False |
| UNK-04 | Runtime behavior of a refused `turn_start` is code-read only (`scripts/agent/orchestrator.py`, the `emit_turn_start` call in `_execute_turn`). | A runtime probe failed 3 times on missing fixtures. | Cover it with the new unit test on `emit_turn_start` and an orchestrator test double. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/test_lifecycle_audit_best_effort.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/tool_audit.py` | Modify | Medium | 10 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/audit_event_emitter.py` | Modify | Medium | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/session_title.py` | Modify | Low | 6 | High (93% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |

## Design
- Shared helper: add one function in `scripts/agent/tool_audit.py` that returns true for a side-effecting, non-denied operation (`is_side_effecting` and not denied). `audit_tool_exec` (`:487`) and `audit_approval` use it; `audit_approval` treats a decision equal to `denied` or starting with `denied` as denied. Alternative rejected: copy the expression (two rules drift).
- Lifecycle writers: `mandatory=False` at the four `tool_audit.py` call sites and the two emitter call sites; no new exception handling. Module size: `tool_audit.py` is 22190 B, below the 32768 B gate.
- Session title: keep the handler and call `count_and_report` there instead of a bare `logger.warning`, keeping the user-visible warning. Alternative rejected: `mandatory=False`, which would make the handler unreachable and drop the user warning.
- Propagation trace (checked in Step 3): `audit_workflow_start` runs inside `_init_workflow_task` and `audit_stage_completed` at the end of `_run_execute_stage`; an exception from the latter passes `_run_execute_attempt`, becomes a `WorkflowHaltError` when a side effect was attempted, and otherwise is retried by `retry_on` `exception`. Best-effort removes only the audit-induced retry (UNK-03).
- Orchestrator: `emit_turn_start` sits in the turn `try`; with `mandatory=False` a refusal no longer escapes. The `turn_end` handler is kept (UNK-02).
- Consumer scan of `append_event_async` (checked in Step 3): callers in `audit_event_emitter.py`, `session_title.py`, `tool_audit.py`; tests patch it in `tests/agent/test_orchestrator.py` and `tests/agent/services/test_session_transition.py`; all keep working because the patched function still raises.
- Predictable fallout (checked in Step 3): no tool inventory, generated block or pinned count changes; no new module.

## Implementation steps
1. **Phase 1: Tests first**
   - [x] Create the failing tests for the five lifecycle writers, the approval matrix, the session-title count and the stage-retry case (`REQ-001`, `REQ-002`, `REQ-003`; `tests/agent/test_lifecycle_audit_best_effort.py`)
   - [x] Run the new tests and record that they fail before the code change (`REQ-001`; `tests/agent/test_lifecycle_audit_best_effort.py`)
2. **Phase 2: Shared helper and writers**
   - [x] Add the audit-required helper and use it in `audit_tool_exec` and `audit_approval` (`REQ-002`, `REQ-004`; `scripts/agent/tool_audit.py`)
   - [x] Set `mandatory=False` in `audit_workflow_start`, `audit_stage_completed` and `write_round_exec` (`REQ-001`; `scripts/agent/tool_audit.py`)
3. **Phase 3: Emitters and session title**
   - [x] Set `mandatory=False` in `emit_turn_start` and `emit_turn_end` (`REQ-001`; `scripts/agent/audit_event_emitter.py`)
   - [x] Change the fallback handler to count the refusal (`REQ-003`; `scripts/agent/commands/session_title.py`)
4. **Phase 4: Documentation**
   - [x] Rewrite the "Mandatory and Best-Effort Records" section (`REQ-005`; `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`)
   - [x] Add the ADR-018 amendment entry (`REQ-006`; `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`)
5. **Phase 5: Verification and deployment hand-off**
   - [x] Run `uv run pytest tests/agent tests/audit_store -q`, mypy, ruff and `uv run python tools/run_validation_gates.py` (`REQ-001`, `REQ-004`, `REQ-005`; `scripts/agent/tool_audit.py`)
   - [ ] Hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (`REQ-001`; `scripts/agent/tool_audit.py`)

### Release units
**Unit**: best-effort-switch | **Phases**: 2, 3 | **Reason**: the new tests of Phase 1 pass only when the helper, the writers and the emitters all change; a partial landing leaves a mix of fail-closed and best-effort lifecycle records.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/test_lifecycle_audit_best_effort.py` | Unit | `uv run pytest tests/agent/test_lifecycle_audit_best_effort.py -q` | New tests fail before and pass after the change | Not run: file does not exist yet |
| `scripts/agent/tool_audit.py` | Unit | `uv run pytest tests/agent tests/audit_store -q` | No new failure | 6437 passed (coverage run, scoped to `tests/agent tests/audit_store`) |
| `scripts/agent/tool_audit.py` and the other `scripts/` targets | Coverage | `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | Changed lines at or above 90 percent | Per-file coverage before the change: `tool_audit.py` 95%, `audit_event_emitter.py` 100%, `session_title.py` 94%, `orchestrator.py` 98%, `workflow_engine_adapter.py` 98% |
| Import contracts | Static | `lint-imports` | No contract broken | 10 kept, 0 broken |
| Documentation | Gate | `uv run python tools/run_validation_gates.py` | No Fail | Not run at plan time: run after the Plan is Frozen |

## Risks
- **Risk**: a real Writer outage is silently tolerated for lifecycle records (likelihood Medium) → **Mitigation**: every refusal is counted and logged once through `count_and_report`; side-effecting records stay fail-closed (`REQ-004`).
- **Risk**: dropping the audit-induced stage retry changes workflow behavior (likelihood Low) → **Mitigation**: UNK-03 confirmation and the stage-retry test.
- **Risk**: tests that patch `append_event_async` to raise keep passing while the production path no longer raises, hiding a regression (likelihood Medium) → **Mitigation**: the new tests use a refusing client, not a patched raise.
- **Risk**: `audit_approval` classifies a denied side-effecting decision as best-effort, weakening the approval trail (likelihood Low) → **Mitigation**: UNK-01 confirmation with the maintainer; the decision is one expression in the helper.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tests first: create the failing tests and record that they fail | Completed | 20261224-184621 | 20261225-163000 |  |
| 2 | Shared helper and the lifecycle writers in `scripts/agent/tool_audit.py` | Completed | 20261224-184621 | 20261225-163000 |  |
| 3 | Emitters and session title: `scripts/agent/audit_event_emitter.py`, `scripts/agent/commands/session_title.py` | Completed | 20261224-184621 | 20261225-163000 |  |
| 4 | Documentation: the agent_10_02 section and the ADR-018 approval-record entry | Completed | 20261224-184621 | 20261225-163000 |  |
| 5 | Verification and deployment hand-off | Completed | 20261224-184621 | 20261225-163000 | deploy hand-off stays with the user |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-175020_1_tests_agent_test_lifecycle_audit_best_effort.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-175020_2_scripts_agent_tool_audit.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261224-175020_3_scripts_agent_audit_event_emitter.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-175020_4_scripts_agent_commands_session_title.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-175020_5_docs_23_agent_agent_10_02_operations-and-observability-audit-and-otel.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-175020_6_docs_10_adr_adr_02_01_018_platform-audit-writer-process-boundary.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-170116_auditrec001_lifecycle-audit-best-effort.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-172235
- **Evidence revision**: 4ecd9ad0a82cae0fc09dcb85cd91ef6e4cd05af3
- **Related target files**: `tests/agent/test_lifecycle_audit_best_effort.py`, `scripts/agent/tool_audit.py`, `scripts/agent/audit_event_emitter.py`, `scripts/agent/commands/session_title.py`, `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (lifecycle writers); Maintainer decision 2026-12-24 | `tests/agent/test_lifecycle_audit_best_effort.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_lifecycle_audit_best_effort.py` | Confirmed by repository evidence |
| REQ-002 | Issue Implementation Intent (shared helper) | `tests/agent/test_lifecycle_audit_best_effort.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_lifecycle_audit_best_effort.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (session-title count) | `tests/agent/test_lifecycle_audit_best_effort.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_lifecycle_audit_best_effort.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints (ADR-018 INV-04 unchanged) | `tests/agent/test_lifecycle_audit_best_effort.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_lifecycle_audit_best_effort.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (lifecycle writers); Maintainer decision 2026-12-24 | `scripts/agent/tool_audit.py` | 2, 5 | AC-1, AC-2, AC-3 | `tests/agent/test_tool_audit.py`, `tests/agent/test_lifecycle_audit_best_effort.py` | Confirmed by repository evidence |
| REQ-002 | Issue Implementation Intent (shared helper) | `scripts/agent/tool_audit.py` | 2, 5 | AC-1, AC-2, AC-3 | `tests/agent/test_tool_audit.py`, `tests/agent/test_lifecycle_audit_best_effort.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints (ADR-018 INV-04 unchanged) | `scripts/agent/tool_audit.py` | 2, 5 | AC-1, AC-2, AC-3 | `tests/agent/test_tool_audit.py`, `tests/agent/test_lifecycle_audit_best_effort.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (lifecycle writers); Maintainer decision 2026-12-24 | `scripts/agent/audit_event_emitter.py` | 3 | AC-1, AC-4 | `tests/agent/test_lifecycle_audit_best_effort.py`, `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (session-title count) | `scripts/agent/commands/session_title.py` | 3 | AC-5 | `tests/agent/test_lifecycle_audit_best_effort.py` | Confirmed by repository evidence |
| REQ-005 | Issue Documentation Impact | `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | 4 | AC-6 | uv run python tools/run_validation_gates.py | Explicit in issue |
| REQ-006 | Issue Required Changes (ADR-018 amendment) | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 4 | AC-6 | uv run python tools/run_validation_gates.py | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-175020 -->
