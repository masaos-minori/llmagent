## Goal
- Single-source the synthetic `global:write` scope constant: the scheduler imports the shared constant from `scripts/shared/resource_scope.py` instead of defining its own duplicate.

## Priority
Low

## Scope
- **In-Scope**: delete the scheduler-local `_GLOBAL_WRITE_SCOPE`, import the shared `_FALLBACK_WRITE_SCOPE` and use it at the scheduler's two use sites, update or remove the comment block that explains the duplicate constant.
- **Out-of-Scope**: the fallback behavior itself; the conflict-graph algorithm.
- **Dependencies**: `N/A: none`

## Background
The scheduler module's own comment (lines 42-47) acknowledges that `resolve_resource_scopes()` applies the same fallback and says the local copy exists only so directly-constructed `ToolSpec` instances behave the same way (`Explicit in code`, verified in Step 3). The import direction (`agent` importing `shared`) is already established: `scripts/agent/tool_scheduler.py` imports `shared.resource_scope._scopes_conflict` (line 37, checked in Step 3).

## Problem
Two sources of truth for the synthetic scope can drift: a change to `scripts/shared/resource_scope.py` would leave the scheduler's conflict classification (`global_write_scope` reason label) inconsistent. The duplication itself is Confidence High; the drift risk is Confidence Medium.

## Reason for Change
Drift-prevention only; no behavior change is required today.

## Implementation Intent
Import the constant from `scripts/shared/resource_scope.py` in the scheduler, keeping the conflict-reason label semantics unchanged.

## Requirements
- `REQ-001`: `global:write` is defined in exactly one module; the scheduler references the shared `_FALLBACK_WRITE_SCOPE` at its two use sites (`_effective_scopes`, `_classify_conflict_reason`).
- `REQ-002`: The `global_write_scope` reason label keeps its current string value and the existing behavior is unchanged.
- `REQ-003`: The comment block explaining the duplicate constant is updated or removed.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_scheduler.py` | Modify: delete the duplicate `_GLOBAL_WRITE_SCOPE`, import `shared.resource_scope._FALLBACK_WRITE_SCOPE`, replace the two use sites, and update the comment block | The local constant duplicates the shared one and can drift from it | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `scripts/agent/tool_scheduler.py` `_GLOBAL_WRITE_SCOPE` (line 48), use sites in `_effective_scopes` (line 121) and `_classify_conflict_reason` (line 134), acknowledging comment (lines 42-47); no test imports either constant (checked in Step 3) | `tests/agent/test_tool_scheduler.py`, `tests/agent/test_tool_scheduler_serialization.py` (existing, unchanged) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/resource_scope.py` | Holds the canonical `_FALLBACK_WRITE_SCOPE` (line 71) that becomes the single source; not modified | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): `global:write` is defined in exactly one module.
- AC-2 (REQ-002): existing scheduler tests keep passing, including `test_global_write_scope_event_fields` which locks the `global_write_scope` reason label.
- AC-3 (REQ-003): the scheduler comment no longer explains a duplicate constant.

## Tests
- T-01 (REQ-002): existing scheduler tests keep passing (`tests/agent/test_tool_scheduler.py`, `tests/agent/test_tool_scheduler_serialization.py`).
- T-02 (REQ-001): existing resource-scope tests keep passing (`tests/shared/test_resource_scope.py`).

## Documentation Impact
N/A: no `docs/*.md` describes the duplicate constant; the affected text is the in-code comment block in the target file (REQ-003).

## Assumptions
- Importing the private shared constant is acceptable: the scheduler already imports the private `shared.resource_scope._scopes_conflict` (checked in Step 3), so no rename to a public name is needed and no new boundary is introduced.
- No test imports either constant name, so the import change requires no test edit.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none (the Issue has no unresolved questions) | N/A: none | N/A: none | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_scheduler.py` | Modify | Low | N/A: Path A | N/A: Path A | applies to production on the next deploy (`deploy.sh` syncs `scripts/`) |

## Design
- Path A classification: 1 target file; constant consolidation only, no behavior change, no interface change, no new import boundary (`agent` → `shared` is established).
- The shared module keeps its private constant; the scheduler imports it directly. The `global_write_scope` label remains a literal string in `_classify_conflict_reason`, so its value cannot change.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Delete `_GLOBAL_WRITE_SCOPE` in `scripts/agent/tool_scheduler.py`, import `shared.resource_scope._FALLBACK_WRITE_SCOPE`, replace the two use sites, and update or remove the acknowledging comment block (REQ-001, REQ-002, REQ-003; row 1).
2. **Phase 2: Deployment & Verification**
   - [ ] Run the existing scheduler and resource-scope test files, then the fast validation gates for the changed file (REQ-001, REQ-002; row 1): `uv run pytest tests/agent/test_tool_scheduler.py tests/agent/test_tool_scheduler_serialization.py tests/shared/test_resource_scope.py`, then `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for `scripts/agent/tool_scheduler.py` (row 1): the change is committed and pushed first, and deploying is the user's decision (it has an approval gate).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/tool_scheduler.py` | Static baseline | `uv run radon cc scripts/agent/tool_scheduler.py -s` | Recorded baseline in Step 3: highest is `_build_phase_batch` C (18); `_effective_scopes` A (3), `_classify_conflict_reason` B (6); no change required |
| `scripts/agent/tool_scheduler.py` | Dead-code and security baseline | `uv run vulture scripts/agent/tool_scheduler.py --min-confidence 80`; `uv run bandit -c pyproject.toml scripts/agent/tool_scheduler.py` | No findings; the file was scanned in Step 5 |
| `scripts/agent/tool_scheduler.py` | Unit (existing tests) | `uv run pytest tests/agent/test_tool_scheduler.py tests/agent/test_tool_scheduler_serialization.py tests/shared/test_resource_scope.py` | All existing tests keep passing |
| `scripts/` coverage for this Plan's change | Diff-scoped coverage | `rules/toolchain.md` section 7 sequence without `--fail-under`, run at plan time | Baseline recorded in Step 5: no measurable diff-coverage lines at HEAD `67112f4fe` (no code change yet); the Plan must raise diff coverage to the section 7 threshold of 90 percent when the change lands |

## Risks
- **Risk**: a future change to the shared constant's value diverges from the scheduler's expectation of the `global_write_scope` label → **Mitigation**: single-source definition removes the drift path; the label string stays literal and is locked by `test_global_write_scope_event_fields`.
- **Risk**: importing a private symbol crosses a convention boundary → **Mitigation**: the same-module private import precedent already exists in this file (line 37); no new boundary is introduced.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Core logic: constant consolidation in `scripts/agent/tool_scheduler.py` | Completed | — | 20261220-094720 |  |
| 2 | Deployment & verification: existing tests, gates, deploy hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-080345_01_scripts_agent_tool_scheduler.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-215123_mcpcallrev003_duplicate-write-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-235939
- **Evidence revision**: 67112f4fe188c71e814035747b4bc1e48ffff194
- **Related target files**: `scripts/agent/tool_scheduler.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary; Required Changes; duplication confirmed in Step 2 | `scripts/agent/tool_scheduler.py` | 1, 2 | AC-1, AC-2, AC-3 | `tests/agent/test_tool_scheduler.py`, `tests/agent/test_tool_scheduler_serialization.py` | Confirmed by repository evidence |
| REQ-002 | Constraints | `scripts/agent/tool_scheduler.py` | 1, 2 | AC-1, AC-2, AC-3 | `tests/agent/test_tool_scheduler.py`, `tests/agent/test_tool_scheduler_serialization.py` | Explicit in issue |
| REQ-003 | Documentation Impact (in-code comment) | `scripts/agent/tool_scheduler.py` | 1, 2 | AC-1, AC-2, AC-3 | `tests/agent/test_tool_scheduler.py`, `tests/agent/test_tool_scheduler_serialization.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-080345 -->
