## Goal
- Delete the two dead fields `last_session_id` and `current_workflow_version` from `WorkflowState`, together with their only production write and five test assignments, so that `_activate_workflow()` and `deactivate_workflow()` set and clear exactly the same four live fields.

## Priority
Medium

## Scope
- **In-Scope**: Removing the two field declarations at `scripts/agent/context.py:335-336`; removing the adapter write at `scripts/agent/workflow_engine_adapter.py:309`; removing the five test assignments in `tests/agent/test_orchestrator.py` (lines 497, 590, 689, 1069, 1159); confirming no reference-table drift.
- **Out-of-Scope**: Adding any diagnostics or audit read of the workflow version; changing activation/deactivation pairing of `active`, `current_task_id`, `tool_call_recorder`, `workflow_id`; session-transition behavior of `ctx.workflow`; the `ToolCallRecorder` protocol above `WorkflowState`; removing `WorkflowEngine.version` or `orchestrator._workflow_def`; any docstring change on `WorkflowState`; alias assertions in `tests/agent/workflow/test_adapter_alias_surface.py`.
- **Dependencies**: N/A: none blocking. The Issue is independent of flowrev001-flowrev008. Sequencing note only: the flowrev011 item (type the workflow engine injection) also edits `workflow_engine_adapter.py` (a different region: engine/tracer injection); the two are compatible and land in either order.

## Background
- `scripts/agent/context.py:326-336` defines `WorkflowState` with six fields; the dead ones are the last two (`current_workflow_version: str | None = None` at line 335, `last_session_id: str | None = None` at line 336). The docstring ("Per-session workflow runtime state; transient, not persisted. Display cache only ...") describes the four remaining fields accurately.
- Re-verified in Step 2 at HEAD db23b905: `rg "last_session_id|current_workflow_version" scripts tests docs registry` returns exactly eight lines: the two declarations, one production write (`scripts/agent/workflow_engine_adapter.py:309`, `ctx.workflow.current_workflow_version = self._workflow_engine.version`) and five test writes in `tests/agent/test_orchestrator.py` (497, 590, 689, 1069, 1159; each inside a `_fake_activate` helper, same form `ctx_obj.workflow.current_workflow_version = orch._workflow_def.version`). No site reads either field; `docs/` and `registry/` have no match.
- `_activate_workflow()` (`workflow_engine_adapter.py:302-310`) writes five attributes; `deactivate_workflow()` (lines 312-318) clears only four, so the version write is the only unbalanced one.
- Live readers of the four remaining fields are out of scope (audit emitter, tool runner, orchestrator, session transition per the Issue).
- `WorkflowEngine.version` is a documented property (`scripts/agent/workflow/workflow_engine.py:175-177`) and stays.
- `WorkflowState` appears only as a class row in `registry/manifests/agent_api.yaml:269-270` and `docs/23_agent/agent_13_reference-api-generated.md:65` (summary line only); `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:194` lists it as a keyword. Line numbers differ from the Issue (309-310 and 66); the content claim (class-level only, no field rows) holds.
- Other constructors: `tests/integration/test_replay_directive_across_restart.py:156` builds `WorkflowState(current_task_id=_TASK)` and `tests/agent/test_orchestrator.py:853` builds `WorkflowState()`; both use neither removed field and are unaffected (keyword and no-arg construction).
- Consumer scan (`tools/scan_change_consumers.py --seed` for each field) lists only the eight sites above plus six ADR test-citation candidates that cite whole test classes in `docs/10_adr/`; those are `not affected` (they cite test classes by name, not the field).

## Problem
- The dataclass advertises itself as a display cache, yet two fields are never read: one is never written, the other is written into a cache nobody consults and is not cleared on deactivation. `ctx.workflow` survives session transitions, so a set-but-never-cleared field would report the previous session's value if anyone read it. Dead state forces every maintainer of the activation/deactivation pair to re-decide whether the missing clear is a bug.

## Reason for Change
- The workflow-state surface was reworked by toolstate001 (recorder wiring at `workflow_engine_adapter.py:305-308`) and the session-restore consolidation, and both passes left these fields. Deleting them is a small change with no behavior to preserve and removes the only unbalanced write.

## Implementation Intent
- Delete rather than repair. Per the Issue's AI Implementation Instruction: delete the two fields, the one adapter write and the five test assignments; add no replacement feature. The alternative (keep the version field, clear it on deactivation, and consume it in the audit emitter) is a feature decision and is not taken here (see assumption A-1).
- Step 3a re-verification (plan-to-implementation-procedure, HEAD after db23b905): the eight sites are unchanged in content but shifted: the declarations are at `scripts/agent/context.py:353-354`, the adapter write at `scripts/agent/workflow_engine_adapter.py:309` and the five test assignments at `tests/agent/test_orchestrator.py` lines 504, 597, 696, 1076, 1166; locate by content.
- Corrected understanding for the Plan: line numbers are as re-verified above (declarations at 335-336, not 332-333; registry rows at 269-270; generated reference row at line 65).

## Requirements
- `REQ-001`: `_activate_workflow()` in `scripts/agent/workflow_engine_adapter.py` no longer writes `current_workflow_version`; it and `deactivate_workflow()` then set and clear exactly the same four fields (`active`, `current_task_id`, `tool_call_recorder`, `workflow_id`), with order and values of the remaining writes unchanged.
- `REQ-002`: The five `ctx_obj.workflow.current_workflow_version = orch._workflow_def.version` assignments in `tests/agent/test_orchestrator.py` are deleted, and the surrounding `_fake_activate` bodies and all other assertions are otherwise unchanged.
- `REQ-003`: `WorkflowState` in `scripts/agent/context.py` no longer declares `current_workflow_version` or `last_session_id`; the four remaining fields keep their order, types, defaults and the class docstring unchanged.
- `REQ-004`: No replacement feature is added and no other file changes: `rg "last_session_id|current_workflow_version" scripts tests docs registry` returns no match, `tools/generate_reference_table.py --check` reports no drift, and the orchestrator, adapter alias surface, workflow and agent test suites pass.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | Delete the single line `ctx.workflow.current_workflow_version = self._workflow_engine.version` from `_activate_workflow()`; leave the other four writes and `deactivate_workflow()` untouched | The only production write of a field nobody reads; it is the unbalanced write of the activate/deactivate pair | REQ-001, AC-1 | Line 309 write; `deactivate_workflow()` at 312-318 clears four fields only; `rg` finds no reader of the field anywhere (checked in Step 3) | `tests/agent/test_orchestrator.py`, `tests/agent/workflow/test_adapter_alias_surface.py` | Verified |
| `tests/agent/test_orchestrator.py` | Delete the five `current_workflow_version` assignments at lines 497, 590, 689, 1069, 1159 inside the `_fake_activate` helpers | These assignments would raise or type-fail once the field is gone from the dataclass (mypy error; runtime sets a stray attribute) and mirror a write that is being removed | REQ-002, AC-2 | Each of the five lines read in Step 3: same form inside `_fake_activate`, followed by `ctx_obj.workflow.active = True`; no reader of the field in the file (checked in Step 3) | itself | Verified |
| `scripts/agent/context.py` | Delete the two optional-string declarations `current_workflow_version` and `last_session_id` (both default `None`) from `WorkflowState`; do not reorder, retype or re-default the four remaining fields; leave the docstring and the `ToolCallRecorder` protocol unchanged | Two fields with no reader (one with no writer either) | REQ-003, REQ-004, AC-3, AC-4 | Declarations at lines 335-336 (trailing fields); `rg` finds no other reference; docstring at 326-331 describes the remaining four (checked in Step 3) | `tests/agent/test_orchestrator.py`, `tests/integration/test_replay_directive_across_restart.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow/workflow_engine.py` | `WorkflowEngine.version` property (lines 175-177) must remain; confirms the version stays reachable without the state field | REQ-001, REQ-004 |
| `tests/agent/workflow/test_adapter_alias_surface.py` | Pins the adapter's public surface; must pass unmodified | REQ-001, REQ-004 |
| `tests/integration/test_replay_directive_across_restart.py` | Builds `WorkflowState(current_task_id=_TASK)` at line 156; must still construct | REQ-003 |
| `registry/manifests/agent_api.yaml` | `WorkflowState` is a class-only row (lines 269-270); no per-field entry to edit | REQ-004 |
| `docs/23_agent/agent_13_reference-api-generated.md` | Generated row at line 65 carries the class summary only; `generate_reference_table.py --check` guards it | REQ-004 |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Lists `WorkflowState` as a keyword (line 194) and documents no fields | REQ-004 |

## Acceptance Criteria
- `AC-1` (REQ-001): `_activate_workflow()` sets exactly `current_task_id`, `tool_call_recorder`, `workflow_id` and `active`, and `deactivate_workflow()` clears those same four; `git diff` of `scripts/agent/workflow_engine_adapter.py` shows only the one deleted line.
- `AC-2` (REQ-002): `git diff` of `tests/agent/test_orchestrator.py` shows exactly five deleted lines, each the version assignment, and no other change.
- `AC-3` (REQ-003): `git diff` of `scripts/agent/context.py` shows exactly two deleted lines (the two declarations); `WorkflowState` has the fields `active`, `current_task_id`, `tool_call_recorder`, `workflow_id` in that order with unchanged defaults and docstring.
- `AC-4` (REQ-004): `rg "last_session_id|current_workflow_version" scripts tests docs registry` returns no match; `uv run python tools/generate_reference_table.py --check` reports no drift; `uv run pytest tests/agent/test_orchestrator.py tests/agent/workflow/test_adapter_alias_surface.py`, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent` pass; `uv run mypy scripts/agent scripts/agent/workflow` and `uv run ruff check scripts/agent tests/agent/test_orchestrator.py` are clean.

## Tests
- No new test is required (REQ-001 to REQ-003 delete dead code). Existing coverage: `tests/agent/test_orchestrator.py` exercises activation through `_fake_activate` and the adapter's real `_activate_workflow()`; `tests/agent/workflow/test_adapter_alias_surface.py` pins the adapter surface (REQ-001, REQ-004).
- Order (REQ-004): `uv run pytest tests/agent/test_orchestrator.py tests/agent/workflow/test_adapter_alias_surface.py`, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- Mutation check (REQ-003): in a scratch file outside the repository tree (scratchpad), read `ctx.workflow.last_session_id` and confirm `uv run mypy` reports a missing attribute; delete the scratch file afterward. This proves the field is gone, not merely defaulted.

## Documentation Impact
N/A: no `docs/*.md` documents either field (`rg` over `docs/` and `registry/` returns no match); the generated reference row and manifest list `WorkflowState` at class level only (REQ-004). Run `uv run python tools/generate_reference_table.py --check` and regenerate (never hand-edit the generated block) only if it reports drift; at planning time it reports `No drift found` and the class docstring is unchanged.

## Assumptions
- A-1: The owner accepts the Issue's default (delete both fields; no diagnostics surface planned). The Issue's two Unresolved Questions (was the version field preparation for a diagnostics surface; is `last_session_id` reserved) have no owner decision recorded, but the AI Implementation Instruction names the default. Falsifiable: an owner statement at implementation time that a diagnostics surface is planned would switch to "keep the field and clear it in `deactivate_workflow()`", which changes the same three rows (no new file); and `rg` shows no reference to either field in `docs/`, `registry/`, issues or plans that are not this work item's own text.
- A-2: Path A is correct: three files, no database schema change, and no public or runtime-facing interface change because `WorkflowState` is registered class-level only and no consumer reads the removed fields. Falsifiable by a hit of `rg "last_session_id|current_workflow_version"` outside the eight known sites, or by the ADR test-citation candidates turning out to cite the field.
- A-3: Removing the five test assignments leaves each `_fake_activate` helper valid (the `orch` closure variable remains used elsewhere in each test). Falsifiable by ruff or pytest failing after the edit; if a helper's `orch` reference becomes unused it is a fallout fix in the same row.
- A-4: Overlap with the flowrev011 item on `workflow_engine_adapter.py` is compatible (different regions: this change touches one line in `_activate_workflow()`). Falsifiable by `tools/finalize_plan.py --stage post-freeze` listing the file once that Plan is frozen.
- A-5: Overlap judgment (Step 8b, `finalize_plan.py --stage post-freeze`): the flowrev015 Plan (correct verify-stage docs) also targets `scripts/agent/workflow_engine_adapter.py`; judged compatible. Its row edits only the comment at lines 170-171 inside `verify_fn`, while this Plan deletes one line at 309 in `_activate_workflow()`; no shared lines, no contradicting design. Falsifiable by a diff of either change touching the other's lines.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `current_workflow_version` was prepared for a future diagnostics or audit surface (Issue Unresolved Question 1) | No owner statement; no code, doc or plan references a planned version surface | Default A-1 applies; owner may veto at the procedure stage before the field is deleted | False |
| UNK-02 | Whether `last_session_id` is a leftover or reserved for cross-session continuity (Issue Unresolved Question 2) | No reference anywhere in `scripts/`, `tests/`, `docs/`, `registry/` | Default A-1 applies; same owner veto path | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | Modify | Low | N/A | N/A | Deploys to `/opt/llm/scripts/agent/`; the agent service picks it up on restart (hand-off to `skills/deploy/SKILL.md`) |
| `tests/agent/test_orchestrator.py` | Modify | Low | N/A | N/A | None (tests are not deployed) |
| `scripts/agent/context.py` | Modify | Low | N/A | N/A | Deploys to `/opt/llm/scripts/agent/`; the agent service picks it up on restart (hand-off to `skills/deploy/SKILL.md`) |

## Design
- Removal order inside the Plan is adapter write, then test writes, then the declarations, so every phase leaves the tree green: deleting the writers first leaves the fields as unused defaults, and deleting the declarations last cannot break any remaining writer. No release unit is needed.
- Consumer scan results (`tools/scan_change_consumers.py`, both seeds): `scripts/agent/context.py:335-336` and `scripts/agent/workflow_engine_adapter.py:309` are target rows; `tests/agent/test_orchestrator.py:497,590,689,1069,1159` are a target row; the six `docs/10_adr/` candidates (`adr_01_index.md:190,248,249`, `adr_02_02_001_agent-workflow-engine-mandatory.md:183,222`) are `not affected: they cite test classes by name and none reads or writes the removed fields`. The scan reports candidates only; the `rg` evidence in Background covers text references.
- Predictable fallout check: module size not affected (all three files shrink; `context.py` 21560 B, `workflow_engine_adapter.py` 18527 B, both under the 32768 B gate); skill size not affected (no covered instruction file edited); pinned counts not affected (no test asserts the dataclass field count: no match for the field names in `tests/`); tool inventory not affected (no `tools/` change); generated blocks not affected (`generate_reference_table.py --check` reports `No drift found` before the change and the class docstring is unchanged).
- Validation baseline (Step 5, Path A, Python targets under `scripts/`): `radon cc` on both source files reports grade A for `WorkflowState`, `_activate_workflow`, `deactivate_workflow` (complexity 1); `vulture --min-confidence 80` reports only five pre-existing unused-parameter findings on the `ToolCallRecorder` protocol stubs at `context.py:314-320` (not touched by this Plan); `bandit -c pyproject.toml` reports no finding. diff-cover baseline (`rules/toolchain.md` section 7): the change deletes lines only, so no added line needs coverage; the 90% threshold in section 7 is met trivially by this diff.

## Implementation steps
1. **Phase 1: Remove the production write**
   - [ ] Delete the `ctx.workflow.current_workflow_version = self._workflow_engine.version` line from `_activate_workflow()` in `scripts/agent/workflow_engine_adapter.py` (REQ-001, AC-1).
   - [ ] Run `uv run pytest tests/agent/workflow/test_adapter_alias_surface.py` (REQ-001).
2. **Phase 2: Remove the test assignments**
   - [ ] Delete the five `ctx_obj.workflow.current_workflow_version = orch._workflow_def.version` lines in `tests/agent/test_orchestrator.py` (lines 497, 590, 689, 1069, 1159 at planning time; re-locate with `rg` before editing), leaving every other line of each `_fake_activate` helper intact (REQ-002, AC-2).
   - [ ] Run `uv run pytest tests/agent/test_orchestrator.py` (REQ-002).
3. **Phase 3: Remove the field declarations**
   - [ ] Delete the `current_workflow_version` and `last_session_id` declarations from `WorkflowState` in `scripts/agent/context.py`, keeping the docstring and the four other fields as they are (REQ-003, AC-3).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] `rg "last_session_id|current_workflow_version" scripts tests docs registry` returns no match; run the mutation check from Tests; run `uv run python tools/generate_reference_table.py --check`; run the Tests-section pytest order, `uv run mypy scripts/agent scripts/agent/workflow` and `uv run ruff check scripts/agent tests/agent/test_orchestrator.py` (REQ-004, AC-4; covers `scripts/agent/context.py`, `scripts/agent/workflow_engine_adapter.py`, `tests/agent/test_orchestrator.py`).
   - [ ] Deployment: `scripts/` changes, so hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (approval gate). No `config/` change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | Unit: adapter alias surface and orchestrator activation tests | `uv run pytest tests/agent/test_orchestrator.py tests/agent/workflow/test_adapter_alias_surface.py` | Pass; diff is one deleted line |
| `tests/agent/test_orchestrator.py` | Unit: whole file | `uv run pytest tests/agent/test_orchestrator.py`, `uv run ruff check tests/agent/test_orchestrator.py` | Pass; diff is five deleted lines |
| `scripts/agent/context.py` | Unit and integration: construction sites of `WorkflowState`, type check | `uv run pytest tests/agent/workflow`, `uv run pytest tests/agent`, `uv run mypy scripts/agent scripts/agent/workflow`, `uv run ruff check scripts/agent` | Pass; scratch read of `last_session_id` is a mypy attribute error |
| Reference tables | Generated-block drift | `uv run python tools/generate_reference_table.py --check` | `No drift found` |
| Whole change | Text search and gates | `rg "last_session_id\|current_workflow_version" scripts tests docs registry`; `uv run python tools/run_validation_gates.py` | No match; gates pass |

## Risks
- **Risk**: A test or helper outside the eight known sites sets or reads one of the fields dynamically (`setattr`, mock spec), which text search cannot see → **Mitigation**: the scan reported only text candidates; the Tests-section pytest order and mypy run over `tests/agent` and `scripts/agent` catch an attribute use, and `WorkflowState` is a plain dataclass so a stray write would also fail the mutation check's mypy pass.
- **Risk**: The owner intended a diagnostics surface for the version (UNK-01) → **Mitigation**: the version stays reachable via `WorkflowEngine.version` (kept); restoring the field later is a three-line change; the owner may veto before procedure generation.
- **Risk**: Deleting trailing dataclass fields reorders or retypes the remaining ones → **Mitigation**: the fields removed are the last two, AC-3 checks the diff shows exactly two deleted lines, and the integration test constructs `WorkflowState(current_task_id=...)` by keyword.
- **Risk**: Concurrent edit of `scripts/agent/workflow_engine_adapter.py` by the flowrev011 item causes a merge conflict → **Mitigation**: regions differ (one line in `_activate_workflow()` versus engine/tracer injection); re-locate by `rg` before editing and run `tools/finalize_plan.py --stage post-freeze` overlap report.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the version write from `_activate_workflow()` in `scripts/agent/workflow_engine_adapter.py` | Completed | — | 20261217-221117 |  |
| 2 | Delete the five version assignments in `tests/agent/test_orchestrator.py` | Completed | — | 20261217-221117 |  |
| 3 | Delete the two field declarations from `WorkflowState` in `scripts/agent/context.py` | Completed | — | 20261217-221117 |  |
| 4 | Verify (rg, mutation check, reference-table check, pytest, mypy, ruff) and hand off deployment of `scripts/agent/context.py` and `scripts/agent/workflow_engine_adapter.py` | Completed | — | 20261217-221117 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-191416_01_scripts_agent_workflow_engine_adapter.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261217-191416_02_tests_agent_test_orchestrator.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261217-191416_03_scripts_agent_context.py.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135109_flowrev009_drop-dead-workflow-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-201104
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`, `tests/agent/test_orchestrator.py`, `scripts/agent/context.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (adapter write); Background `workflow_engine_adapter.py:309` | `scripts/agent/workflow_engine_adapter.py` | 1, 4 | AC-1 | `tests/agent/test_orchestrator.py`, `tests/agent/workflow/test_adapter_alias_surface.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (five test assignments); Background `test_orchestrator.py` lines | `tests/agent/test_orchestrator.py` | 2, 4 | AC-2 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (field declarations); Constraints (docstring and remaining fields unchanged) | `scripts/agent/context.py` | 3, 4 | AC-3, AC-4 | `tests/agent/test_orchestrator.py`, `tests/integration/test_replay_directive_across_restart.py` | Explicit in issue |
| REQ-004 | Issue Acceptance Criteria and AI Implementation Instruction (no replacement feature, no drift) | `scripts/agent/context.py` | 3, 4 | AC-3, AC-4 | `tests/agent/test_orchestrator.py`, `tests/integration/test_replay_directive_across_restart.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-191416 -->
