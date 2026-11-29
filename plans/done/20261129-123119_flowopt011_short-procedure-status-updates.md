## Goal
- Let `code-implementation` write the Execution Status of a short documentation-only procedure twice (a start write that records the files, and a completion write) instead of at every step transition, and keep the per-transition writes for every other procedure.

## Priority
Low

## Scope
- **In-Scope**: one paragraph in "Progress recording during Steps 3-6" and one clause in Step 3d of `skills/code-implementation/workflow.md`.
- **Out-of-Scope**: the Execution Status structure and the Row mapping; the tools (`set_execution_status.py`, `manage_workitem_stage.py`); procedures outside the condition.
- **Dependencies**: N/A: none.

## Background
- The policy is the owner's: the Issue forbids deciding it without them. Owner decision 2026-11-29 (asked with the materials below): the reduced cadence is accepted, with the start write recording the target files in Notes.
- Verified (Step 2): `skills/code-implementation/workflow.md` "Progress recording during Steps 3-6" requires an Execution Status write at every Step transition (`:106-130`); `tools/set_execution_status.py` marks rows `--step N,M` or `--all` with `--note STEP:TEXT`, and `tools/manage_workitem_stage.py set-step-status` takes `--started`, `--completed`, and `--notes`.
- Materials the owner saw (Step 2): a two-row documentation procedure takes 5 to 7 calls under the current rule; the recent cycles already wrote only a completion `--all`, which deviates from the rule; and fewer writes weaken interruption recovery, because Step 3d treats an uncommitted change not from this cycle as `Blocked: {path} has uncommitted changes not from this cycle` and the only thing that exempts an earlier cycle's edits is a file list in the Notes of the same Plan's row 3 (`:330-340`); a documentation rerun itself is cheap and idempotent (stale check and Step 3a re-verification).
- The Issue's size figure is stale: the ceiling is 42112 B (baseline), not 42118 B, and the file is 40181 B, headroom 1931 B (checked in Step 3).

## Problem
Short documentation procedures pay the same per-transition call cost as long code procedures.

## Reason for Change
Tool calls and tokens per procedure, without losing the recovery record.

## Implementation Intent
Define the condition by reference to Step 4's documentation-only case, give the two writes (the start write carries a `Files:` note), make Step 3d read that note as the earlier cycle's edits, and state that other procedures are unchanged.

## Requirements
- `REQ-001`: "Progress recording during Steps 3-6" states the condition (the procedure's table has at most two rows and the cycle is the documentation-only case of Step 4) and the cadence: at the start of Step 3d one `set-step-status` call marks row 1 `In Progress` with `--started` and a `Files:` note listing every file the procedure changes; after Step 6 passes one `set_execution_status.py --all` call completes all rows with a `--note` for the outcome.
- `REQ-002`: the paragraph states that every other procedure keeps the per-transition writes.
- `REQ-003`: Step 3d counts a path listed in the `Files:` note of this procedure's row 1 as changed by an earlier cycle, so a resumed run is not `Blocked` by its own earlier edits.
- `REQ-004`: the file stays at or below 42112 B and the three skill checkers pass.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/code-implementation/workflow.md` | Modify: add the reduced-cadence paragraph to "Progress recording during Steps 3-6" and a clause to Step 3d | The rule has one cadence for every procedure and Step 3d only exempts Notes of row 3 | `REQ-001` to `REQ-004`; AC-1 to AC-4 | "Execution Status file write" paragraph at `:117-130`; Step 3d at `:330-340`; 40181 B, ceiling 42112 B, headroom 1931 B (checked in Step 3) | `N/A: skills file, checked by the skill checkers` | Verified |

Rules: one row per file, paths in backticks, rows in implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/set_execution_status.py` | `--all`, `--step`, `--note` semantics | `REQ-001` |
| `tools/manage_workitem_stage.py` | `set-step-status` options | `REQ-001` |
| `skills/code-implementation/workflow-edge.md` | Batch mode Resume wording to stay consistent with | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): the condition and the two writes (start with `Files:`, completion with `--all`) are stated.
- AC-2 (`REQ-002`): the paragraph says every other procedure keeps the per-transition writes, and no existing sentence of the per-transition rule is changed.
- AC-3 (`REQ-003`): Step 3d names the `Files:` note of row 1 next to the existing row 3 rule.
- AC-4 (`REQ-004`): `tools/check_skill_size.py`, `tools/check_skills_references.py`, and `tools/check_skills_heading_cycles.py` pass; the file is at most 42112 B.

## Tests
- `REQ-001` to `REQ-004`: the three skill checkers and a diff review.

## Documentation Impact
Yes. The Progress recording section and Step 3d (`REQ-001`, `REQ-003`); `docs/*.md` is not affected.

## Assumptions
- A documentation-only procedure with at most two rows has its edits listed in the start note, so an interrupted run can tell its own edits from another session's.
- The paragraph is about 660 B and the Step 3d clause about 150 B, within the 1931 B headroom, so no edge file is used.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner accepts the lower recovery granularity | Owner decision | Decided 2026-11-29: accepted with the `Files:` note (the Issue's `不明` is answered) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/code-implementation/workflow.md` | Modify | Medium: every implementation cycle reads it | 22 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path A (1 target row, no interface or schema change). Direct verification: the new paragraph follows the "Execution Status file write" paragraph; the Step 3d clause extends the sentence "A path listed in the Notes of a member of the same Plan whose row 3 is `In Progress` counts as changed by an earlier cycle".
- Predictable fallout check: skill size: about 810 B against 1931 B headroom; module size, pinned counts, tool inventory, and generated blocks not affected.
- Validation baseline: `N/A: no Python target under scripts/ or tools/`.

## Implementation steps
1. **Phase 1: Reduced cadence (`REQ-001` to `REQ-003`)**
   - [ ] Add the paragraph and the Step 3d clause to `skills/code-implementation/workflow.md` (`REQ-001`, `REQ-002`, `REQ-003`).
2. **Phase 2: Validation (`REQ-004`)**
   - [ ] Run the three skill checkers and review the diff; no deploy step, since no `scripts/` or `config/` file changes (`REQ-004`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `skills/code-implementation/workflow.md` | Checkers | `uv run python tools/check_skill_size.py`; `check_skills_references.py`; `check_skills_heading_cycles.py` | exit 0; at most 42112 B |

## Risks
- **Risk**: an interrupted reduced-cadence run leaves rows `Pending` with no record of progress → **Mitigation**: the start write marks row 1 `In Progress` and lists the files, which is what a resumed run needs; a documentation rerun is idempotent.
- **Risk**: the condition is read loosely and applied to a code procedure → **Mitigation**: it is defined by Step 4's documentation-only case and a two-row table.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reduced cadence | Completed | — | 20261129-135620 |  |
| 2 | Validation | Completed | — | 20261129-140600 | skill checkers pass; diff reviewed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-134649_01_skills_code-implementation_workflow.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261127-120109_flowopt011_short-procedure-status-updates.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-123119
- **Evidence revision**: afb0a5a7f28b6cd6883028ba333e97a5d155aa26
- **Related target files**: `skills/code-implementation/workflow.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1; owner decision | `skills/code-implementation/workflow.md` | 1 | AC-1 | skill checkers | Explicit in issue |
| REQ-002 | Required Changes 2 | `skills/code-implementation/workflow.md` | 1 | AC-2 | diff review | Explicit in issue |
| REQ-003 | Constraints (recovery granularity); owner decision | `skills/code-implementation/workflow.md` | 1 | AC-3 | diff review | Derived from confirmed evidence |
| REQ-004 | Constraints (ceiling); Acceptance Criteria; Testing Expectations | `skills/code-implementation/workflow.md` | 2 | AC-4 | skill checkers | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-134649 -->