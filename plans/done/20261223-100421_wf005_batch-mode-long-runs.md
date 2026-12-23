## Goal
- `rules/toolchain.md` points to the plan batch exception of the per-step validation sequence and tells the reader to start a full run that can exceed the caller's foreground timeout in the background.

## Priority
Low

## Scope
- **In-Scope**: Two additions to `rules/toolchain.md`: a pointer sentence after the first sentence of `## Standard validation sequence` and a background-run note in `### 6. Tests (pytest)`.
- **Out-of-Scope**: A new batch mode, an Execution Status mode field, or a template change; changes to `skills/code-implementation/`; gate selection, `diff-cover` thresholds, coverage behavior, and automating background execution in the gate tool; rewriting archived Execution Status tables of batch `20261222-200149`.
- **Dependencies**: N/A: none

## Background
In batch `20261222-200149` a foreground `uv run python tools/run_validation_gates.py --full` exceeded a 600-second foreground timeout and was terminated (exit 143); the background re-run passed. The batch ran targeted tests per procedure and one full run plus `diff-cover` at the end. Verification on 2026-12-23: that cadence is already documented, in `skills/code-implementation/workflow-edge.md` "Batch mode (plan batch)" (targeted tests per member, one full suite and diff-cover at the end, row 3 kept `In Progress` until that run passes, Resume), and `workflow.md` "Multi-file processing" calls it a stated exception; it applies whenever one run holds two or more procedures of one Plan, so it is not an opt-in option. `rules/toolchain.md` says "Run in this order after each implementation step" without mentioning the exception, and has no background-run note (`rg -n "foreground|background" rules/toolchain.md` has no hit); the "about 260 s" figure named in the issue is not in the document.

## Problem
A reader of `rules/toolchain.md` alone does not learn that a plan batch runs the full suite once at its end, and a full run that exceeds the foreground timeout is killed and rerun.

## Reason for Change
The policy document should describe the cadence that is actually used, and the background rerun cost was already paid once.

## Implementation Intent
Plan only the remaining difference, as decided on 2026-12-23: one pointer sentence to the existing plan batch exception and one background-run note, in `rules/toolchain.md`.

## Requirements
- `REQ-001`: `## Standard validation sequence` of `rules/toolchain.md` states that a plan batch runs the full suite and `diff-cover` once at its end, and points to "Batch mode (plan batch)" in `skills/code-implementation/workflow-edge.md`; the per-step sequence stays the default.
- `REQ-002`: `### 6. Tests (pytest)` states that a full run that can exceed the caller's foreground timeout is started in the background from the start, without a timing figure that is not measured.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify `## Standard validation sequence` and `### 6. Tests (pytest)` by adding the pointer sentence and the background-run note | The rule text omits the plan batch exception and the background-run case | `REQ-001`, `REQ-002` | the first sentence of `## Standard validation sequence` reads "Run in this order after each implementation step"; section 6 holds the `-n logical` full-suite paragraph; no `foreground` or `background` hit (checked in Step 3) | N/A: instruction text | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/code-implementation/workflow-edge.md` | Holds "Batch mode (plan batch)", the section the pointer names. | `REQ-001` |
| `skills/code-implementation/workflow.md` | Step 4 states the once-per-run-unit full suite. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rules/toolchain.md` names the plan batch exception and its location, and keeps the per-step sequence as the default.
- `AC-2` (`REQ-002`): The background-run note exists and matches the observed behavior (a foreground run killed at the timeout, a background rerun finished).

## Tests
- `REQ-001`: `run_validation_gates.py` passes; the sentence is read against `workflow-edge.md`.
- `REQ-002`: `run_validation_gates.py` passes; the note is read against the Background facts.

## Documentation Impact
N/A: no `docs/*.md` change; the change is confined to the file in Implementation Target Files.

## Assumptions
- `rules/toolchain.md` has headroom for about 600 B (17945 B now); `uv run python tools/check_skill_size.py` and the gates confirm it at implementation.
- The foreground limit belongs to the tool that starts the command, not to the repository, so the note names the case and no number.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify | Medium | 14 | High | not applicable |

## Design
- Add the pointer as a second sentence of the paragraph that starts `Run in this order after each implementation step`, so the default stays first.
- Put the background-run note after the `-n logical` paragraph of section 6, where the full-suite command is described.
- Alternative rejected: a new opt-in batch mode and an Execution Status mode field; the plan batch rule already exists and is conditional on the run content.
- Path A: direct verification of the target; `rg -n "Batch mode (plan batch)" skills rules` lists the existing sections only.

## Implementation steps
1. **Phase 1: Rule text**
   - [ ] Add the pointer sentence to `## Standard validation sequence` in `rules/toolchain.md` (REQ-001).
   - [ ] Add the background-run note to `### 6. Tests (pytest)` in `rules/toolchain.md` (REQ-002).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| rules/toolchain.md | Gate | `uv run python tools/run_validation_gates.py` | no Fail | N/A: no baseline needed |

## Risks
- **Risk**: The pointer contradicts `workflow-edge.md` → **Mitigation**: copy the cadence from that section (targeted per member, one full suite and diff-cover at the end) and name it as the source.
- **Risk**: The note implies a gate-tool behavior → **Mitigation**: it describes how to start the command only; the gate tool is not changed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rule text | Completed | — | 20261223-102652 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-102620_1_rules_toolchain.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-093153_wf005_batch-mode-long-runs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-100421
- **Evidence revision**: 4b6b9f6f6ad32e06c86e8b582e1c0e5c25490128
- **Related target files**: `rules/toolchain.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: batch mode clause | `rules/toolchain.md` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes: background-run note | `rules/toolchain.md` | 1 | AC-2 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-102620 -->
