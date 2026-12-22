## Goal
- Delete the dead public surface of `BgTaskMonitor` — `clear_first_failure`, `reset_consecutive_failures`, and the `bg_pause_state` property setter — which has zero call sites in `scripts/` and `tests/`, and correct the class docstring so it names the real resume mechanism (`on_task_done` clearing the streak and pause entry on clean completion) instead of the deleted API.

## Priority
Low

## Scope
- **In-Scope**: removal of the three members in `scripts/agent/bg_task_monitor.py`; rewrite of the class docstring "Note" paragraph to state automatic resume in `on_task_done`.
- **Out-of-Scope**: `on_task_done`'s resume path (bgmonitor001's wired mechanism, unchanged); `pause_on_critical_failure` opt-in semantics and its config-activation follow-up (tracked on bgmonitor001); the `bg_pause_state` getter and `check_pause_state` (live surface used by orchestrator/tests).
- **Dependencies**: the landed flowrev008 issue (archived, `issues/done/`) — dead-surface deletion precedent; the landed bgmonitor001 issue (archived, `issues/done/`) — the resume mechanism the docstring must name. No `Depends on` bullet: both already landed.

## Background
`scripts/agent/bg_task_monitor.py` carries `clear_first_failure` (line 281) and `reset_consecutive_failures` (line 285, identical bodies setting `self._consecutive_failures[task_name] = 0`) and a `bg_pause_state` property setter (lines 152-155). `rg` over `scripts/` and `tests/` finds no call to either method and no assignment through the setter; tests use only the getter (`tests/agent/test_orchestrator_bg_failure_threshold.py` lines 306-343; `tests/agent/test_orchestrator.py` lines 2842-2901, including item mutation through the getter-returned dict). The class docstring Note (lines 98-100) advertises `reset_consecutive_failures(task_name)` as the API. Actual resume happens inside `on_task_done`: clean completion resets the streak and pops the pause entry (line 184), the mechanism bgmonitor001 wired; `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` line 94 already describes this ("the next success of that type resumes it").

## Problem
The docstring directs maintainers to an API nobody calls while the live resume mechanism is undocumented on that surface; a maintainer "fixing" resume by calling the dead methods would add a second resume path.

## Reason for Change
Dead public surface on a monitoring class actively used by the orchestrator is the drift class the repository already deletes (flowrev008), and here it also mis-describes the live contract.

## Implementation Intent
Delete the two methods and the property setter (keep the getter), and replace the docstring Note with a statement that failure streaks and pause entries clear automatically inside `on_task_done` on clean completion. No behavior changes.

## Requirements
- `REQ-001`: `clear_first_failure`, `reset_consecutive_failures`, and the `bg_pause_state` property setter are removed from `scripts/agent/bg_task_monitor.py`; the getter, `check_pause_state`, and `get_consecutive_failures` stay.
- `REQ-002`: The class docstring names the internal resume mechanism (`on_task_done` clears the streak and pops the pause entry on clean completion) and no longer advertises a reset API.
- `REQ-003`: `on_task_done` resume behavior and `pause_on_critical_failure` opt-in semantics are unchanged.
- `REQ-004`: Targeted bg-failure-threshold and orchestrator bg-monitor tests pass unchanged (they exercise only the kept surfaces).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/bg_task_monitor.py` | Modify: delete `clear_first_failure`, `reset_consecutive_failures`, and the `bg_pause_state` setter; rewrite the docstring Note to name `on_task_done` resume | Zero-call-site surface plus a docstring advertising it live on a used class | REQ-001; REQ-002 | `scripts/agent/bg_task_monitor.py` `def clear_first_failure` line 281, `def reset_consecutive_failures` line 285 (identical body `self._consecutive_failures[task_name] = 0`), `@bg_pause_state.setter` lines 152-155, docstring Note lines 98-100 advertising `reset_consecutive_failures` (checked in Step 2) | `tests/agent/test_orchestrator_bg_failure_threshold.py`, `tests/agent/test_orchestrator.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/test_orchestrator_bg_failure_threshold.py` | characterization: getter-only usage (`bg_pause_state` reads lines 306-343, `get_consecutive_failures` lines 109-138); no pin on the removed names, so it is run unchanged | REQ-004 |
| `tests/agent/test_orchestrator.py` | characterization: orchestrator-level `bg_pause_state` getter use and item mutation through the returned dict (lines 2842-2901) — proves the setter is unneeded | REQ-004 |
| `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | line 94 already states the `on_task_done` resume contract the new docstring must match | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg "clear_first_failure\|reset_consecutive_failures" scripts/ tests/` returns no matches, and `rg "bg_pause_state" scripts/agent/bg_task_monitor.py` shows only the getter and internal `_bg_pause_state` uses (no `@...setter`).
- `AC-2` (REQ-002): the class docstring contains no reference to a caller-invoked reset API and names `on_task_done` as the resume point.
- `AC-3` (REQ-004): `uv run pytest tests/agent/test_orchestrator_bg_failure_threshold.py -q` and the bg-monitor section of `tests/agent/test_orchestrator.py` pass unchanged.

## Tests
- Characterization only (no test edits — Step 2 found no pin on the removed names): `uv run pytest tests/agent/test_orchestrator_bg_failure_threshold.py -q` plus `uv run pytest tests/agent/test_orchestrator.py -q` (getter consumers). No full-suite run per the Issue.

## Documentation Impact
N/A (verified): `agent_03_01_turn-processing-flow-overview.md` lines 93-94 already describe the pause/resume contract as automatic via clean completion, matching the shipped `on_task_done` behavior; no doc names the removed APIs (Step 2 `rg` over `docs/` found only `_bg_pause_state` flow mentions). No new content.

## Assumptions
- Deletion (not wiring) is the recommended resolution: no operator-facing reset is planned anywhere in the repository (no config field, CLI, or doc requests one; the only external mutation today is tests assigning dict items through the getter), so the Issue's "wire it instead" branch does not apply.
- The docstring getter note also references `get_consecutive_failures`, which stays (live, test-used); only the `reset_consecutive_failures` half of the Note is replaced.

- Adversarial check (Step 3a, this pass): a repository-wide `rg` (excluding `implementations/`, `plans/`, `issues/`) finds `clear_first_failure` and `reset_consecutive_failures` only at their definitions (`bg_task_monitor.py:281,285`) and the docstring mention (`:99`); no `setattr`, `patch`, or assignment form targets `bg_pause_state` (the only mutation is the item write through the getter at `tests/agent/test_orchestrator.py:2905`, which the getter keeps); `docs/` and the generated reference tables do not name the three members, so no docs edit is needed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: the Issue states none blocking | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/bg_task_monitor.py` | Modify | Low | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |

## Design
Consumer check (Path A direct verification, `rg` over `scripts/` and `tests/` for the three names): `clear_first_failure` and `reset_consecutive_failures` have zero matches beyond the definitions; `bg_pause_state` matches are getter reads and dict-item assignment through the getter-returned dict (`tests/agent/test_orchestrator.py` lines 2883/2901), never a property-setter call — the setter has no consumers. Internally the class touches only `self._bg_pause_state` (lines 119/159/184/276), unaffected. No public API outside the class imports the removed members; no `import-linter` contract concerns (single file, no import changes). Predictable fallout check: module shrinks from 11062 B (well under the 32768 B gate); no covered instruction file gains text; no pinned counts, tool inventory, or generated blocks. Validation quality baseline (Step 5): tree clean against `master`, so `diff-cover` measures no changed lines before implementation; suite baseline recorded 2026-12-21 at `8f5dad4e0`: 20308 passed, 1 skipped (filtered run per `rules/toolchain.md` section 7); the 90% diff-coverage threshold applies to this Plan's changed `scripts/` lines.

Decision D1 (Issue Required Changes offered removal-vs-wired-use): remove. Wired-use rejected — nothing in config (`config/agent.toml`), CLI, or docs requests an operator reset; the resume contract is already automatic and documented in `agent_03_01` line 94. Adding an operator reset would create the second resume path the Issue Problem warns about.

## Implementation steps
1. **Phase 1: Delete the dead surface**
   - [ ] Remove `clear_first_failure`, `reset_consecutive_failures`, and the `bg_pause_state` setter in `scripts/agent/bg_task_monitor.py` (`REQ-001`; `scripts/agent/bg_task_monitor.py`).
2. **Phase 2: Fix the docstring**
   - [ ] Rewrite the class docstring Note to state that failure streaks and pause entries clear automatically in `on_task_done` on clean completion (`REQ-002`; `scripts/agent/bg_task_monitor.py`).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run `uv run pytest tests/agent/test_orchestrator_bg_failure_threshold.py tests/agent/test_orchestrator.py -q` and `uv run python tools/run_validation_gates.py` (`REQ-004`; `scripts/agent/bg_task_monitor.py`).
   - [ ] Hand-off to `skills/deploy/SKILL.md` (deploy is the user's decision, approval gate; prerequisite: the change is committed and pushed first; the running agent restarts at deploy) (`REQ-004`; `scripts/agent/bg_task_monitor.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Static) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/bg_task_monitor.py` | Static contract | `rg "clear_first_failure\|reset_consecutive_failures" scripts/ tests/` | No matches |
| `scripts/agent/bg_task_monitor.py` | Unit characterization | `uv run pytest tests/agent/test_orchestrator_bg_failure_threshold.py tests/agent/test_orchestrator.py -q` | All pass unchanged; pause/resume pins green |
| Whole Plan | Fast gates | `uv run python tools/run_validation_gates.py` | All mapped gates Pass |

## Risks
- **Risk**: deleting the setter breaks a test that assigns the whole property → **Mitigation**: Step 2 `rg` shows only dict-item mutation through the getter (`bg_pause_state["x"] = True`), which keeps working; the characterization run confirms.
- **Risk**: a future operator-facing reset need resurfaces → **Mitigation**: the docstring names the automatic resume point, and the Issue's decision (delete) is recorded here and in the commit message.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Delete the dead surface (`scripts/agent/bg_task_monitor.py`) | Completed | — | 20261222-215812 |  |
| 2 | Phase 2: Fix the docstring (`scripts/agent/bg_task_monitor.py`) | Completed | — | 20261222-215812 |  |
| 3 | Phase 3: Verification and deployment hand-off | Completed | — | 20261222-215812 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-174732_1_scripts_agent_bg_task_monitor.py.md | 1,2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-020101_flowrev005_dead-bg-monitor-api.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-223259
- **Evidence revision**: e0364488b8d63ccc706b2a30aa35f0f5034f724b
- **Related target files**: `scripts/agent/bg_task_monitor.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Summary and Required Changes; zero call sites verified by `rg` in Step 2 | `scripts/agent/bg_task_monitor.py` | 1 | AC-1 | Validation plan row 1 (rg) | Explicit in issue |
| REQ-002 | Issue Required Changes (docstring names internal resume); live contract at `bg_task_monitor.py:184` and doc `agent_03_01:94` | `scripts/agent/bg_task_monitor.py` | 2 | AC-2 | Doc row consistency gate in fast gates | Confirmed by repository evidence |
| REQ-003 | Issue Constraints (on_task_done/pause semantics unchanged) | `scripts/agent/bg_task_monitor.py` | 1 | AC-3 | `tests/agent/test_orchestrator_bg_failure_threshold.py` pins | Explicit in issue |
| REQ-004 | Issue Acceptance Criteria (bg-failure-threshold tests pass) | `scripts/agent/bg_task_monitor.py` | 3 | AC-3 | `uv run pytest tests/agent/test_orchestrator_bg_failure_threshold.py -q` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-174732 -->
