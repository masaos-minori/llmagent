## Goal
- `scripts/agent` decides whether a tool call is side-effecting with one predicate, equal or stricter than today for every declaration that passes startup.

## Priority
Low

## Scope
- **In-Scope**: Add `is_side_effecting()` to `tool_policy`; use it for the intent record and state-row writes, the grant requirement and the mandatory audit record; pin the existing declaration-consistency finding with a test.
- **Out-of-Scope**: The transport and MCP server side-effect sets; `check_write_classification()` itself; `repository_gateway`, `tool_approval` and `tool_result_audit`, which already read the declared classification.
- **Dependencies**: The issue's order (before mcpcallref009 and mcpcallref006) is recorded in those Plans.
  - **Depends on**: plans/20261223-011849_mcpcallref001_gateway-drops-execution-context.md | phase all | it changes the gateway call inside `_execute_prepared_call()`, which this Plan also edits

## Background
`classify_operation_type()` makes the declared `side_effect_class` the decision input; the static tool sets are reference data only.

## Problem
`tool_call_identity._side_effecting()` tests membership in `ALL_SIDE_EFFECTING_TOOLS`, `tool_runner._execute_prepared_call()` uses `classify_operation_type() != READ`, and `tool_audit.audit_tool_exec()` uses `_MANDATORY_AUDIT_OP_TYPES`, which excludes UNKNOWN.

## Reason for Change
Three rules for one safety property make a later change easy to apply to only one gate.

## Implementation Intent
One predicate, `classify_operation_type() != READ`, used at the three sites. UNKNOWN counts as side-effecting at every gate (resolved in the issue).

## Requirements
- `REQ-001`: `tool_policy.is_side_effecting(tool_name, registry)` returns True for every operation type other than READ, including UNKNOWN.
- `REQ-002`: The intent record and state-row writes, the grant requirement and the mandatory audit record use that predicate; the denied-result exemption of `audit_tool_exec()` stays.
- `REQ-003`: A declaration whose `is_write` and `side_effect_class` disagree produces a FATAL startup finding.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_policy.py` | Add `is_side_effecting()` after `classify_operation_type()`. | The shared predicate has to live with the classifier. | REQ-001 / AC-1 | `classify_operation_type` fails closed to UNKNOWN; `check_write_classification` (checked in Step 3) | `tests/agent/test_tool_policy.py` | Verified |
| `scripts/agent/tool_call_identity.py` | Modify: delete `_side_effecting()` and the `ALL_SIDE_EFFECTING_TOOLS` import. | It is the static-set rule. | REQ-002 / AC-1 | `_side_effecting` returns `tool_name in ALL_SIDE_EFFECTING_TOOLS` (checked in Step 2) | `tests/agent/test_tool_runner.py` | Verified |
| `scripts/agent/tool_runner.py` | Modify `_commit_intent`, `_record_pending_state`, `_finalize_state` and `_execute_prepared_call` to call the predicate with the runtime registry. | These sites use two different rules. | REQ-002 / AC-1, AC-3 | `_side_effecting(` at three sites and `op != OperationType.READ` in `_execute_prepared_call` (checked in Step 2) | `tests/agent/test_tool_runner.py` | Verified |
| `scripts/agent/tool_audit.py` | Modify the `mandatory` computation in `audit_tool_exec()`, delete `_MANDATORY_AUDIT_OP_TYPES` and correct the comment above the computation. | It is the third rule and leaves UNKNOWN best-effort. | REQ-002 / AC-1, AC-3 | `_MANDATORY_AUDIT_OP_TYPES` and the comment "UNKNOWN ... is NOT treated as side-effecting" (checked in Step 2) | `tests/agent/test_tool_audit.py` | Verified |
| `tests/agent/test_tool_policy.py` | Add cases for the predicate and for an `is_write`/`side_effect_class` disagreement. | Neither is pinned directly. | REQ-001, REQ-003 / AC-2, AC-4 | `TestWriteClassificationDrift` covers only a read-only declaration of a listed tool (checked in Step 3) | itself | Verified |
| `tests/agent/test_tool_audit.py` | Modify the fixtures of the read-only cases to use a registry, and give the unknown-tool case a logical call id. | Without a registry a read tool is now UNKNOWN and therefore mandatory. | REQ-002 / AC-3 | `_make_ctx(..., with_registry=False)` sets `runtime_tools` to None; 18 cases of this module failed in a scratch-copy trial of the change (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/mcp_tool_discovery.py` | `_build_write_classification_findings()` makes each finding FATAL. | REQ-003 |
| `scripts/agent/repository_gateway.py` | Passes READ through using the same classification. | REQ-002 |
| `tests/agent/test_tool_runner.py` | Stub registries feed the predicate; the module passed unchanged in the trial. | REQ-002 |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Already states that a disagreement with the reference sets is reported. | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001): `is_side_effecting()` is the only definition of side-effecting in `scripts/agent`; `rg` finds no `_side_effecting(` helper or `_MANDATORY_AUDIT_OP_TYPES`.
- `AC-2` (REQ-003): A declaration with `is_write` and `side_effect_class` in disagreement produces a FATAL startup finding.
- `AC-3` (REQ-002): Existing fail-closed tests pass; test fixtures change only to supply a registry, or, for the unknown-tool scope case, a logical call id.
- `AC-4` (REQ-001): An UNKNOWN classification is side-effecting.

## Tests
- `REQ-001`: parametrize over READ, WRITE, DELETE, EXECUTE, API_WRITE and UNKNOWN.
- `REQ-003`: a stub tool listed in the reference sets with `is_write=True`, `side_effect_class="read_only"`, and an unlisted tool with the two swapped, each yields a finding.
- `REQ-002`: the existing `TestFailClosedRecording`, `TestMandatoryAuditForSideEffects` and `TestDeniedResultAudit` classes, with fixtures adjusted.

## Documentation Impact
N/A: `docs/22_mcp/mcp_03_02_tool-registry.md` and ADR-003 already describe the drift report and no comparison is added.

## Assumptions
- The issue's premise that `check_write_classification()` compares only `is_write` is out of date: since commit e2d852150 it also compares `side_effect_class != "read_only"` with the same static sets. The two comparisons share one reference value, so any disagreement between the two fields already yields a finding; no source change is needed for REQ-003 and none is planned.
- An UNKNOWN name cannot reach execution (`tool_preparation` rejects it), so the stricter handling changes no production outcome.
- The `tool_runner.py` overlap with the sessref003 Plan is on other functions and is compatible.
- The issue asks to name the added comparison in ADR-003 and `mcp_03_02`; no comparison is added, so neither is edited.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_policy.py` | Modify | Low | 2 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/tool_call_identity.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_runner.py` | Modify | Medium | 10 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/tool_audit.py` | Modify | Medium | 6 | High (92% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_policy.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_audit.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |

## Design
- Predicate: `is_side_effecting(tool_name, registry=None) -> bool` in `tool_policy`, returning `classify_operation_type(tool_name, registry) != OperationType.READ`.
- `tool_call_identity` keeps its module path (ADR-003 cites it); `tool_runner` imports the predicate from `tool_policy` directly.
- `_finalize_state()` keeps its `tool_name` default; every production caller passes the name.
- Stricter or equal: for a registered tool the predicate equals `side_effect_class != "read_only"`, which a declaration passing startup makes equal to static-set membership and `is_write`.
- Consumer scan (`_side_effecting`, `_MANDATORY_AUDIT_OP_TYPES`): used only inside the four source targets; `_is_side_effecting` in `mcp_servers/dispatch.py` is not affected: a different function on the server side.
- Trial: the change was applied to a scratch copy of the repository; in `tests/agent`, `tests/integration` and `tests/shared` the only failures it caused were in `tests/agent/test_tool_audit.py`.
- Module size: `tool_runner.py` 29060 B shrinks; no split.
- Security: every gate becomes equal or stricter; no grant, audit or intent check is removed.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Add `is_side_effecting()` (REQ-001; `scripts/agent/tool_policy.py`)
   - [ ] Delete the static-set helper (REQ-002; `scripts/agent/tool_call_identity.py`)
   - [ ] Replace the rules in the runner (REQ-002; `scripts/agent/tool_runner.py`)
   - [ ] Replace the mandatory-audit rule (REQ-002; `scripts/agent/tool_audit.py`)
2. **Phase 2: Tests**
   - [ ] Add the predicate and disagreement cases (REQ-001, REQ-003; `tests/agent/test_tool_policy.py`)
   - [ ] Set a registry or call id in the affected cases (REQ-002; `tests/agent/test_tool_audit.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run the validation plan (REQ-001 to REQ-003)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push (user decision)

### Release units
**Unit**: one predicate | **Phases**: 1, 2 | **Reason**: phase 1 fails the audit test module until phase 2 adjusts its fixtures.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Five agent test modules | Unit | `uv run pytest tests/agent/test_tool_audit.py tests/agent/test_tool_policy.py tests/agent/test_tool_runner.py tests/agent/test_audit_log_format.py tests/agent/test_tool_approval_preflight.py` | All pass | 587 passed |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A stub registry without `side_effect_class` now classifies a read tool as side-effecting and hides a gap → **Mitigation**: review the stubs in `tests/agent/test_tool_runner.py` while running it and give read tools `read_only` if a case changes meaning
- **Risk**: Another Plan changes `tool_runner` first → **Mitigation**: apply after the `Depends on` Plan and re-check line anchors by symbol

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the predicate and use it at every site | Completed | — | 20261223-152141 |  |
| 2 | Add the pinning tests and adjust the audit fixtures | Completed | — | 20261223-152141 |  |
| 3 | Verify and hand off deployment | Completed | 20261223-152200 | 20261223-152200 | Validation plan run (gates pass, flaky rerun noted); deployment hand-off remains a user decision. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-094410_01_scripts_agent_tool_policy.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094410_02_scripts_agent_tool_call_identity.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094410_03_scripts_agent_tool_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094410_04_scripts_agent_tool_audit.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003813_mcpcallref005_one-side-effect-predicate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-020138
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/tool_policy.py`, `scripts/agent/tool_call_identity.py`, `scripts/agent/tool_runner.py`, `scripts/agent/tool_audit.py`, `tests/agent/test_tool_policy.py`, `tests/agent/test_tool_audit.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: shared predicate | `scripts/agent/tool_policy.py` | 1 | AC-1 | `tests/agent/test_tool_policy.py` | Explicit in issue |
| REQ-002 | Required Changes: replace the three rules | `scripts/agent/tool_call_identity.py` | 1 | AC-1 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: replace the three rules | `scripts/agent/tool_runner.py` | 1 | AC-1, AC-3 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: replace the three rules | `scripts/agent/tool_audit.py` | 1 | AC-1, AC-3 | `tests/agent/test_tool_audit.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: shared predicate | `tests/agent/test_tool_policy.py` | 2 | AC-2, AC-4 | `tests/agent/test_tool_policy.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria: disagreement is FATAL | `tests/agent/test_tool_policy.py` | 2 | AC-2, AC-4 | `tests/agent/test_tool_policy.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: replace the three rules | `tests/agent/test_tool_audit.py` | 2 | AC-3 | `tests/agent/test_tool_audit.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-094410 -->
