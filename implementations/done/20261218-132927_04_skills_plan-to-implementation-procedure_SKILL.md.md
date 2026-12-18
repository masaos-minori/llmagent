## Goal
- `REQ-001`: make the Step 2 row of the Phase overview consistent with the orientation read (added by the Plan's fallout amendment).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the Step 2 row of the Phase overview table (line 38). The pointer line 42 and the Core Execution Rules are not touched (the wfimp011 Plan edits the pointer).

## Assumptions
- Step 3a (2026-12-18): `tools/check_evidence_freshness.py check` reports nothing cited changed since the recorded revision; the line citations of the Plan carry no symbol, so `check_plan_citations.py --drift` reports them `unchecked` and they were read by hand.

- Overlap judgment (Step 2, `check_plan_target_overlaps.py`): the Plans for wfimp011, wfimp012, wfimp013, and wfimp014 also target `skills/plan-to-implementation-procedure/workflow.md`, `skills/plan-to-implementation-procedure/SKILL.md`, `tools/TOOL_DESCRIPTIONS.md`, or `tools/check_skill_size_baseline.txt`; they edit other lines or rows, so they are compatible. A later cycle re-reads the baseline row before recording.

## Design decisions
- Change only the tail of the row: `then read the Plan in full.` becomes `then read the Plan's orientation sections (not the whole file).`

## Alternatives considered
N/A: the Plan's Design records the alternatives (a `--preset` option, column cuts, offset reads) and why they were not chosen.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/SKILL.md`

### Procedure
1. In `skills/plan-to-implementation-procedure/SKILL.md`, in the row `| 2 | Read the target plan file | Check structure and `Froze...`, replace `then read the Plan in full.` with `then read the Plan's orientation sections, not the whole file.`
2. Run `uv run python tools/check_skills_references.py`.

### Method
Row after the change: `| 2 | Read the target plan file | Check structure and `Frozen`, check the Plan-level start conditions, revalidate the frozen inventory, then read the Plan's orientation sections, not the whole file. |`

### Details
- `SKILL.md` is 4844 B, so the 40 B change stays far below the 20480 B limit; it is not baselined.
- No test pins the row text (`rg` over `tests/` finds none).

## Compatibility considerations
N/A: documentation text only; no tool, test, or CLI changes.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skills_references.py` and `tools/check_skill_size.py` exit 0.
- `rg -n "in full" skills/plan-to-implementation-procedure/SKILL.md` finds no Plan read-in-full statement.

## Completion criteria
- The row names the orientation read; the checks pass.

## Out of Scope
- Every file other than the target; the other Plans that edit the same files (see Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the Step 2 row | Completed | 20261218-141557 | 20261218-141557 | Files: skills/plan-to-implementation-procedure/SKILL.md; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Run the reference and size checks and the gates | Completed | 20261218-141557 | 20261218-141557 | Validation: run_validation_gates.py 0 Fail; check_skills_references, check_tool_descriptions_sync, check_skill_size ok; Step 4: N/A no Python change, full suite 20042 passed 1 skipped; Step 5: N/A no docs/00_index.md mapping other than the changed file itself |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261217-195120_wfimp009_plan-section-read.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-130644_wfimp009_plan-section-read.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-132927
- **Related target files**: `skills/plan-to-implementation-procedure/SKILL.md`
