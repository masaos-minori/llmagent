# Decide whether the legacy `context=None` fixture path can be removed from `PreparedToolCall`

## Goal
- Apply the decision: make `PreparedToolCall.context` required, delete the `None`-shape branches in the identity and runner modules, and retarget the fixture helpers so the fail-closed denial is exercised through the real contract with an empty logical call id.

## Priority
Medium

## Scope
- **In-Scope**: make the `context` field required (drop the `= None` default); delete the `_logical_call_id` empty-string fallback branch; delete the `context is None` / `context is not None` guards in `tool_runner` while preserving the `not key` fail-closed denial; update the three fixture helpers that rely on the default and the one test that intentionally builds the `None` shape; update the field comment and the `tool_call_identity` docstring.
- **Out-of-Scope**: the idempotency-key contract itself (mcpdl001 REQ-003); the approval-grant behavior; the four test files that already construct a real context.
- **Dependencies**: `N/A: none` (per the Issue; confirmed in Step 3 — no runtime dependency on the `None` shape).

## Background
- Fixture count, the Issue's `Needs confirmation` item, resolved in Step 3: `PreparedToolCall(` is constructed at 9 sites in 7 test files; only 3 files depend on the `None` default — `tests/agent/test_tool_approval_preflight.py` helper (line 1233), `tests/agent/test_tool_run_recorder.py` helper (line 43), and `tests/agent/test_tool_runner.py`, whose helper builds `None` only when its documented `context=False` flag is set, used by exactly one test, `test_missing_logical_id_denies_side_effecting_call` (line 2827), which locks the fail-closed denial (`Explicit in code`).
- The single production construction site is `scripts/agent/tool_preparation.py` (line 309), and it always supplies a real context through `new_execution_context()` (line 315), the single construction site (`Confirmed by repository evidence`).
- The fail-closed denial is in `_record_pending_state` (raise `IntentRecordUnavailableError` for a side-effecting call with `not key`, REQ-005/REQ-007, `Confirmed by repository evidence`) and in `execute_one_tool_call` (no-executor denial for an ungranted or id-less side-effecting call, lines 235-241, `Confirmed by repository evidence`); no test asserts the `context is None` branch specifically — no test asserts its error message either (checked in Step 3).
- The Issue attributes `tool_call_identity` to a Path C extraction from `tool_runner` per ADR-018 (`Confirmed by repository evidence`): the module docstring says so itself ("ADR-018 draft, python-refactoring Path C", checked in Step 3).

## Problem
A production dataclass carries a default that exists only for tests, keeping a reachable-but-deny path open; fixtures continue to exercise the legacy shape instead of the real contract (Confidence High).

## Reason for Change
Backward-compat evaluation per the memo batch: decide whether to make the context required and retire the legacy fixture shape.

## Implementation Intent
Recorded decision (see Design): make `context` required. Update the three fixture helpers to construct a real context, retarget the one intentional `None`-shape denial test to the empty-`call_id` shape, delete the empty-string fallback in `_logical_call_id`, and delete the `context is None` branches in `tool_runner` so the fail-closed denial runs through the real contract. Chosen over keep-and-document because the single production construction site always supplies the context, so the default serves no production path, and option B leaves the Problem statement unresolved.

## Requirements
- `REQ-001`: `PreparedToolCall.context` is a required field (no `= None` default); the field comment matches the decision.
- `REQ-002`: `_logical_call_id` has no empty-string fallback branch; its docstring matches the decision.
- `REQ-003`: no `context is None` branch remains in production modules; the `not key` fail-closed denial for side-effecting calls is preserved exactly.
- `REQ-004`: the three fixture helpers construct a real context; the intentional denial test exercises the fail-closed gate through an empty-`call_id` context; existing assertions keep passing.
- `REQ-005`: no change to the approval-grant behavior (Issue Constraint).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_preparation.py` | Modify: make `context` required, update the field comment | The single production construction site always supplies a context, so the default serves tests only | REQ-001, REQ-003; AC-1 | `context: ToolExecutionContext \| None = None` (line 85), "None only in legacy fixtures" comment (lines 83-84), production construction always passes `context=new_execution_context(...)` (lines 309, 315) | `tests/agent/test_tool_runner.py` (row 4) | Verified |
| `scripts/agent/tool_call_identity.py` | Modify: delete the empty-string fallback branch, update the docstring | The Issue's decision removes the fallback when the default is removed | REQ-002, REQ-003; AC-1 | `return pc.context.call_id if pc.context else ""` (line 25); module docstring cites ADR-018 Path C extraction (line 3) | `tests/agent/test_tool_runner.py` (row 4) | Verified |
| `scripts/agent/tool_runner.py` | Modify: delete the `context is None` guard in `_record_pending_state` and the three `pc.context is not None` guards; keep the `not key` denial | AC-1 requires no `context is None` branch in production modules once the decision is applied | REQ-003, REQ-005; AC-1, AC-2 | `if not key or context is None or ...` (line 235), `pc.context is not None` guards (lines 228, 335, 337), denial `if pc.grant is None or pc.context is None` (line 337), no test asserts the None branch or its message (checked in Step 3) | `tests/agent/test_tool_runner.py` (row 4) | Verified |
| `tests/agent/test_tool_runner.py` | Modify: retarget the helper so `context=False` builds a real context with an empty `call_id`; update the helper docstring; retarget `test_missing_logical_id_denies_side_effecting_call` | This test locks the fail-closed denial (Constraint); it must keep passing through the real contract | REQ-004; AC-2 | helper `context: bool = True` flag (line 209), docstring sentence "context=False / grant=False build the id-less ... shapes the fail-closed gates deny" (line 222), construction (line 227), denial test (lines 2824-2827) | itself (row 4) | Verified |
| `tests/agent/test_tool_approval_preflight.py` | Modify: the `_pc` helper constructs a real context | The helper relies on the removed default (line 1233); its tests assert only approval outcomes and are insensitive to the context value (checked in Step 3) | REQ-004; AC-2 | helper `_pc` (lines 1231-1240), usages at lines 1114, 1148, 1247, 1257; `ToolExecutionContext` already imported (line 54) | itself (row 5) | Verified |
| `tests/agent/test_tool_run_recorder.py` | Modify: the `_call` helper constructs a real context | The helper relies on the removed default (line 43); the recorder reads `pc.call_id`/`original_call`, not the context, so assertions are unaffected (checked in Step 3) | REQ-004; AC-2 | helper construction (line 43), assertions on plan-shape payload keys only (`mode`, `scheduling_mode`, `has_side_effect`, lines 83-94) | itself (row 6) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/transport_dto.py` | `ToolExecutionContext` is the field type; `call_id: str` is required with no validation, so an empty-`call_id` context is constructible for the retargeted denial test (line 43) | REQ-004 |
| `scripts/mcp_servers/dispatch.py` | Gateway-side denial of calls with no logical call id (`key = context.idempotency_key`, checked in Step 3); read to confirm the transport-side invariant is untouched | REQ-003 |
| `tests/shared/test_http_transport.py` | Locks the transport-side "no logical call id" denial (line 380); must keep passing unchanged | REQ-003; AC-2 |

## Acceptance Criteria
- AC-1 (decision record): the decision is recorded in this Plan; after implementation no `context is None` branch remains in production modules (Issue AC).
- AC-2: the fail-closed denial tests pass in the retargeted empty-`call_id` shape, and the tool-runtime test group keeps passing, including `tests/shared/test_http_transport.py`.
- AC-3: the field comment, `tool_call_identity` docstring, and the fixture helper docstring match the decision.

## Tests
- T-01 (REQ-004): retargeted `test_missing_logical_id_denies_side_effecting_call` asserts the fail-closed denial through an empty-`call_id` context; no new test code beyond the retarget.
- T-02 (REQ-004): tool-runtime test group passes: `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_approval_preflight.py`, `tests/agent/test_tool_run_recorder.py`, `tests/agent/test_tool_approval_paths.py`, `tests/agent/test_dedup_audit_correlation.py`, `tests/agent/test_safety_tier_single_source.py`.
- T-03 (REQ-003): transport-side invariant tests pass unchanged (`tests/shared/test_http_transport.py`, integration `test_agent_mcp_integration.py` AC-3).
- T-04 (REQ-005): existing approval-grant tests pass unchanged (part of T-02).

## Documentation Impact
N/A: no `docs/*.md` asserts the `None` default or the empty-string branch (checked in Step 3); `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` line 81 reads `context.call_id` without claiming the fallback, so it stays correct. The affected text is in-code only: the field comment (REQ-001), the `tool_call_identity` docstring (REQ-002), and the fixture helper docstring (REQ-004).

## Assumptions
- Recorded decision is option A (make `context` required), per the memo-batch instruction to proceed with the recommended option: the single production construction site always supplies the context, so the default has no production consumer.
- Implementation-phase ordering assumes the test retarget lands first so each step leaves the codebase testable (see Implementation steps); the retargeted helper builds a real context, which is valid under both the old and new source shape.
- `run_approval_checks` compares the grant's hash against the context at the gateway; adding a real context to the preflight helper is behavior-preserving for the assertions in that file (its existing gate-stub already asserts the context is not `None`, line 934, checked in Step 3).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none; the Issue's fixture-count question is resolved in Step 3 (9 sites, 7 files, 3 files depend on the default) | N/A: none | Resolved in Step 3 | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_preparation.py` | Modify | Medium | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_call_identity.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_runner.py` | Modify | Medium | 7 | High (94% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_approval_preflight.py` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_run_recorder.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B classification: 6 target files (> 3); the dataclass field-signature change removes a default, a runtime-facing contract change on the production module. Recorded change from the provisional classification: Path A → Path B at Step 5.
- Path B analyses (Step 5):
  - Architecture: `agent` → `shared` imports only (`shared.tool_spec`, `shared.transport_dto`, `shared.tool_constants`, `shared.tool_metadata`); no import cycle (`tool_preparation` does not import `tool_call_identity`; `tool_call_identity` imports `tool_preparation` for the type); `uv run lint-imports`: 10 contracts kept, 0 broken. No new boundary is introduced.
  - Dependency graphing: `tool_call_identity` has one production consumer (`tool_runner`); `PreparedToolCall` construction sites: 1 production (`tool_preparation.py` line 309, always context-bearing) + 9 test sites in 7 files; the 4 files that already pass a real context (`test_tool_approval_paths.py`, `test_dedup_audit_correlation.py`, `test_repository_gateway.py`, `test_safety_tier_single_source.py`) need no change. Files requiring changes: the 6 rows above.
  - Historical: `Churn (30d)` in the Affected areas table (`tool_runner.py` 7, `tool_preparation.py` 5, `tool_call_identity.py` 1); no regression is described, so no `git bisect` or `git log -S` localization was needed.
  - Operational: not applicable — no MCP server, port, or database is touched; no lock check required; `pip-audit` not applicable (no dependency change).
- Fail-closed semantics are preserved exactly by keeping the `not key` gates: with `context` required, a call lacking a logical call id is now represented as a context with an empty `call_id` instead of a `None` context, and both denial gates (`_record_pending_state` raise, `execute_one_tool_call` denial) key on `not key` alone. The denial error message branch `if not key else ...` stays as is.
- The retargeted helper keeps its existing flag names (`context`, `grant`) so the existing denial test body needs no assertion change beyond the shape it builds; this keeps the mutation surface minimal.

## Implementation steps
1. **Phase 1: Tests (fixture retarget, lands first to keep every step testable)**
   - [ ] Retarget `tests/agent/test_tool_runner.py`: the helper builds a real `ToolExecutionContext` always; the `context=False` shape becomes an empty-`call_id` context; update the helper docstring (line 222) to say the id-less shape is an empty `call_id`, not `None` (REQ-004; row 4). Confirm `test_missing_logical_id_denies_side_effecting_call` passes under the current source (the empty-`call_id` shape already reaches the `not key` gate before any source change).
   - [ ] Make the `_pc` helper in `tests/agent/test_tool_approval_preflight.py` and the `_call` helper in `tests/agent/test_tool_run_recorder.py` construct a real context (REQ-004; rows 5, 6).
2. **Phase 2: Core Logic Implementation**
   - [ ] Apply the decision in source: make `PreparedToolCall.context` required in `scripts/agent/tool_preparation.py` (row 1), delete the empty-string branch in `scripts/agent/tool_call_identity.py` (row 2), delete the four `context is None` / `is not None` guards in `scripts/agent/tool_runner.py` keeping the `not key` denial (row 3); update the field comment and the `tool_call_identity` docstring (REQ-001, REQ-002, REQ-003).
3. **Phase 3: Deployment & Verification**
   - [ ] Run the tool-runtime test group (T-02) plus the transport invariant tests (T-03): `uv run pytest tests/agent/test_tool_runner.py tests/agent/test_tool_approval_preflight.py tests/agent/test_tool_run_recorder.py tests/agent/test_tool_approval_paths.py tests/agent/test_dedup_audit_correlation.py tests/agent/test_safety_tier_single_source.py tests/shared/test_http_transport.py`, then the full suite and fast gates per `rules/toolchain.md` via `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the three `scripts/agent/` files (rows 1-3): the change is committed and pushed first, and deploying is the user's decision (it has an approval gate).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/tool_preparation.py`, `scripts/agent/tool_call_identity.py`, `scripts/agent/tool_runner.py` | Static baseline | `uv run radon cc scripts/agent/tool_preparation.py scripts/agent/tool_call_identity.py scripts/agent/tool_runner.py -s` | Recorded baseline in Step 3: highest `_prepare_one` C (18), `execute_one_tool_call` B (10), `_record_pending_state` C (11); branch deletions lower counts, no change required |
| the three source files | Dead-code and security baseline | `uv run vulture scripts/agent/tool_preparation.py scripts/agent/tool_call_identity.py scripts/agent/tool_runner.py --min-confidence 80`; `uv run bandit -c pyproject.toml scripts/agent/tool_preparation.py scripts/agent/tool_call_identity.py scripts/agent/tool_runner.py` | No findings; the three files were scanned in Step 5 |
| import contract | Architecture baseline | `uv run lint-imports` | 10 kept, 0 broken; recorded in Step 5 |
| `tests/` tool-runtime group | Unit | `uv run pytest tests/agent/test_tool_runner.py tests/agent/test_tool_approval_preflight.py tests/agent/test_tool_run_recorder.py tests/agent/test_tool_approval_paths.py tests/agent/test_dedup_audit_correlation.py tests/agent/test_safety_tier_single_source.py tests/shared/test_http_transport.py` | All pass, including the retargeted denial test |
| `scripts/` coverage for this Plan's change | Diff-scoped coverage | `rules/toolchain.md` section 7 sequence without `--fail-under`, run at plan time | Baseline recorded in Step 5: no measurable diff-coverage lines at HEAD `67112f4fe` (no code change yet); the Plan must raise diff coverage to the section 7 threshold of 90 percent when the change lands |

## Risks
- **Risk**: retargeting the denial test from the `None` shape to the empty-`call_id` shape could accidentally weaken the fail-closed lock → **Mitigation**: the denial gates key on `not key`, so the retargeted test exercises the same gate; the helper docstring change keeps the intent visible; run T-02 before the source step lands (Phase 1 ordering proves the shape is equivalent under the current source).
- **Risk**: `test_tool_approval_preflight.py` grant-comparison behavior could change when the helper builds a real context → **Mitigation**: the file's own gate stub already asserts a non-`None` context on the execution path (line 934); the helper's tests assert approval outcomes only; grant behavior is unchanged (REQ-005).
- **Risk**: `Churn (30d)` of 7 on `tool_runner.py` makes it the riskiest file in the change → **Mitigation**: the deletions are guard-branch removals only, with the denial test and the tool-runtime group run in the same pass.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tests: fixture and denial-test retarget (`tests/agent/test_tool_runner.py`, `test_tool_approval_preflight.py`, `test_tool_run_recorder.py`) | Completed | — | 20261220-095921 |  |
| 2 | Core logic: required field, identity branch deletion, runner guard deletion | Completed | — | 20261220-095921 |  |
| 3 | Deployment & verification: tool-runtime group, transport invariant tests, full suite, gates, deploy hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-080504_01_scripts_agent_tool_preparation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-080504_02_scripts_agent_tool_call_identity.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-080504_03_scripts_agent_tool_runner.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-080504_04_tests_agent_test_tool_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-080504_05_tests_agent_test_tool_approval_preflight.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-080504_06_tests_agent_test_tool_run_recorder.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-215124_mcpcallrev004_legacy-null-context.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-000602
- **Evidence revision**: 67112f4fe188c71e814035747b4bc1e48ffff194
- **Related target files**: `scripts/agent/tool_preparation.py`, `scripts/agent/tool_call_identity.py`, `scripts/agent/tool_runner.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_approval_preflight.py`, `tests/agent/test_tool_run_recorder.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent (recorded decision); Summary; production site always supplies the context (checked in Step 3) | `scripts/agent/tool_preparation.py` | 2 | AC-1 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria; guard locations checked in Step 3 | `scripts/agent/tool_preparation.py` | 2 | AC-1 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-002 | Implementation Intent ("If removed, delete the empty-string fallback") | `scripts/agent/tool_call_identity.py` | 2 | AC-1 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria; branch location checked in Step 3 | `scripts/agent/tool_call_identity.py` | 2 | AC-1 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria; guard locations checked in Step 3; no test asserts the None branch | `scripts/agent/tool_runner.py` | 2 | AC-1, AC-2 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-005 | Constraints | `scripts/agent/tool_runner.py` | 2 | AC-1, AC-2 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-004 | Unresolved Questions resolved in Step 3 (fixture scan: 9 sites, 7 files, 3 files depend on the default) | `tests/agent/test_tool_runner.py` | 1 | AC-2 | `tests/agent/test_tool_runner.py` | Derived from confirmed evidence |
| REQ-004 | Unresolved Questions resolved in Step 3 (fixture scan) | `tests/agent/test_tool_approval_preflight.py` | 1 | AC-2 | `tests/agent/test_tool_approval_preflight.py` | Derived from confirmed evidence |
| REQ-004 | Unresolved Questions resolved in Step 3 (fixture scan) | `tests/agent/test_tool_run_recorder.py` | 1 | AC-2 | `tests/agent/test_tool_run_recorder.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-080504 -->
