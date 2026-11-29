## Goal
- Write the owner's decision into `skills/code-implementation/workflow-edge.md`: consecutive plan batches of one session may share one full-suite run under stated conditions, with a stated way to attribute a failure to a Plan.

## Priority
Low

## Scope
- **In-Scope**: one paragraph in "Batch mode (plan batch)" of `skills/code-implementation/workflow-edge.md`.
- **Out-of-Scope**: the release-unit batch mode; the diff-cover threshold; `skills/code-implementation/workflow.md` (it cites the section by its unchanged heading).
- **Dependencies**: N/A: none.

## Background
- The policy is the owner's; the Issue forbids deciding it without them. Owner decision 2026-11-29 (asked with the materials below): sharing across Plans is allowed under conditions.
- Verified (Step 2): "Batch mode (plan batch)" (`skills/code-implementation/workflow-edge.md:9-55`) shares the full suite and the diff-cover gate only among procedures with the same `Source plan`, and states exceptions per `rules/ai-execution.md` Instruction Precedence. The archived Issue `issues/done/20261106-123524_ownerdec001_amendment-policy-and-batch-test-policy.md` decided the single-Plan sharing and listed "same Plan, no `scripts/` change, targeted tests per cycle" as the conditions asked about.
- Materials the owner saw (Step 2): a full run took about 2.5 to 3 minutes (once about 10) per Plan batch on 2026-11-27 and about 3 minutes in the recent runs; the two most recent batches already shared one run across two Plans, beyond the current text; the risk is attributing a failure to a Plan, answered by the Notes changed-file lists and a stop-and-ask rule instead of a guessed rollback.
- Size (checked in Step 3): the file is 15160 B against its 20480 B limit, headroom 5320 B; the paragraph is 794 B.

## Problem
Whether the saving extends across Plans was undecided and practice had already gone beyond the text.

## Reason for Change
Waiting time per Plan, without losing attribution.

## Implementation Intent
One paragraph after the "Explicit exceptions" list stating the four conditions, the attribution rule, and the fallback to per-Plan runs.

## Requirements
- `REQ-001`: the section states that consecutive plan batches of one session may share the full-suite run and the diff-cover gate when (1) no member Plan changes a file under `scripts/` or `config/`, (2) every member's targeted tests passed in its own cycles, (3) each member's changed-file list is in its Notes (Step 3d), and (4) the shared run starts after the last member of the last Plan finished Steps 1-6, Plans in filename order.
- `REQ-002`: the section states how a failure is attributed: by matching the failing test's module and the modules it imports against the Notes lists; a failure that matches no list or more than one Plan is reported as `Blocked` for the shared run and asked about (Question policy), never rolled back on a guess.
- `REQ-003`: the section keeps the single-Plan text as the default: when a condition does not hold, each Plan batch runs its own full suite.
- `REQ-004`: the file stays below 20480 B and the three skill checkers pass.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/code-implementation/workflow-edge.md` | Modify: add the several-Plans paragraph to "Batch mode (plan batch)" | The section shares a run only within one Plan | `REQ-001` to `REQ-004`; AC-1 to AC-4 | `### Batch mode (plan batch)` at `:9-55`; 15160 B, limit 20480 B, headroom 5320 B (checked in Step 3) | `N/A: skills file, checked by the skill checkers` | Verified |

Rules: one row per file, paths in backticks, rows in implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/code-implementation/workflow.md` | Cites the section by its heading; Step 3d and Step 4 wording | `REQ-001` |
| `rules/ai-execution.md` | Instruction Precedence (explicit exceptions) and the Question policy | `REQ-002` |
| `issues/done/20261106-123524_ownerdec001_amendment-policy-and-batch-test-policy.md` | The earlier decision on single-Plan sharing | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): the four conditions are written in the section.
- AC-2 (`REQ-002`): the attribution rule and the stop-and-ask outcome are written, with no automatic rollback.
- AC-3 (`REQ-003`): the existing single-Plan text is unchanged and the fallback to per-Plan runs is stated.
- AC-4 (`REQ-004`): `tools/check_skill_size.py`, `tools/check_skills_references.py`, and `tools/check_skills_heading_cycles.py` pass; the file is below 20480 B.

## Tests
- `REQ-001` to `REQ-004`: the three skill checkers and a diff review.

## Documentation Impact
Yes. The batch mode section (`REQ-001` to `REQ-003`); `docs/*.md` is not affected.

## Assumptions
- Condition (1) keeps the shared run to tools, tests, docs, and skills changes, where a failure is attributable by file; a `scripts/` change keeps its own run.
- The 794 B paragraph needs no further edge file.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner accepts sharing across Plans | Owner decision | Decided 2026-11-29: accepted under the four conditions (the Issue's `不明` is answered) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/code-implementation/workflow-edge.md` | Modify | Medium: every plan batch reads it | 2 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path A (1 target row, no interface or schema change). Direct verification: the paragraph follows the "Explicit exceptions" bullets and precedes "Per member, in `seq` order:"; no existing sentence changes.
- Predictable fallout check: skill size: 794 B against 5320 B headroom, recorded above; module size, pinned counts, tool inventory, and generated blocks not affected.
- Validation baseline: `N/A: no Python target under scripts/ or tools/`.

## Implementation steps
1. **Phase 1: Add the paragraph (`REQ-001` to `REQ-003`)**
   - [ ] Insert the several-Plans paragraph in "Batch mode (plan batch)" of `skills/code-implementation/workflow-edge.md` (`REQ-001`, `REQ-002`, `REQ-003`).
2. **Phase 2: Validation (`REQ-004`)**
   - [ ] Run the three skill checkers and review the diff; no deploy step, since no `scripts/` or `config/` file changes (`REQ-004`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `skills/code-implementation/workflow-edge.md` | Checkers | `uv run python tools/check_skill_size.py`; `check_skills_references.py`; `check_skills_heading_cycles.py` | exit 0; below 20480 B |

## Risks
- **Risk**: a failure cannot be attributed to one Plan → **Mitigation**: the stop-and-ask rule; no rollback on a guess.
- **Risk**: a Plan with a `scripts/` change joins a shared run → **Mitigation**: condition (1) excludes it, and the fallback gives it its own run.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the paragraph | Completed | — | 20261129-135626 |  |
| 2 | Validation | Completed | — | 20261129-140600 | skill checkers pass; diff reviewed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-134649_01_skills_code-implementation_workflow-edge.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261127-120110_flowopt012_cross-plan-suite-run.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-123659
- **Evidence revision**: afb0a5a7f28b6cd6883028ba333e97a5d155aa26
- **Related target files**: `skills/code-implementation/workflow-edge.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1 (conditions); owner decision | `skills/code-implementation/workflow-edge.md` | 1 | AC-1 | skill checkers | Explicit in issue |
| REQ-002 | Constraints (attributable per Plan); Acceptance Criteria 2 | `skills/code-implementation/workflow-edge.md` | 1 | AC-2 | diff review | Explicit in issue |
| REQ-003 | Required Changes 2 (single-Plan text stays the default) | `skills/code-implementation/workflow-edge.md` | 1 | AC-3 | diff review | Explicit in issue |
| REQ-004 | Constraints (size); Testing Expectations | `skills/code-implementation/workflow-edge.md` | 2 | AC-4 | skill checkers | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-134649 -->