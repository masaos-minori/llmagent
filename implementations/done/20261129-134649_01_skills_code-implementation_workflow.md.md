## Goal
- Add the reduced-cadence paragraph to "Progress recording during Steps 3-6" and one clause to Step 3d of `skills/code-implementation/workflow.md` (`REQ-001` to `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `skills/code-implementation/workflow.md` only.

## Assumptions
- Owner decision 2026-11-29: the reduced cadence is accepted with the start write recording the files in Notes.
- Size (checked in Step 3a): 40181 B, ceiling 42112 B, headroom 1931 B; the paragraph is 656 B and the clause about 120 B.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 7 unchanged, 0 changed); the cited lines were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan only adds two rows, a compatible overlap.

## Design decisions
- Define the condition by reference to the documentation-only case of Step 4, so no new path list is introduced.
- Keep every existing sentence of the per-transition rule unchanged.

## Alternatives considered
Put the paragraph in `workflow-edge.md`, rejected: it applies to many cycles (every short docs procedure) and fits the headroom.

## Implementation
### Target file
`skills/code-implementation/workflow.md`

### Procedure
Two Edit calls on `skills/code-implementation/workflow.md`.

### Method
Use Edit with old text copied exactly (the lines wrap as shown in the file).

### Details
1. After the "Execution Status file write" paragraph, which ends `source that Step 3a's Adversarial Verification would need to re-check on a later` / `cycle.`, and before `**Row mapping.**`, insert a blank line and this paragraph:
**Reduced cadence (short documentation-only procedure).** When the procedure's own table has at most two rows and the cycle is the documentation-only case of Step 4, write the Execution Status twice instead of at every transition: at the start of Step 3d, `set-step-status ... --step 1 "In Progress" --started {timestamp} --notes "Files: {every file the procedure changes}"`, and after Step 6 passes, `uv run python tools/set_execution_status.py {path} --all --date {timestamp}` with a `--note` for the outcome. The Notes file list is what a resumed run reads as this cycle's earlier edits (Step 3d). Every other procedure keeps the per-transition writes.
2. In Step 3d, the sentence that ends `(Multi-file processing > Batch mode (plan batch), Resume).` gains this text right after it: ` A path in the `Files:` note of this procedure's own row 1 (Progress recording, reduced cadence) counts the same way.`

## Compatibility considerations
N/A: instruction text; every procedure outside the condition behaves as before.

## Security considerations
N/A: instruction text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/code-implementation/workflow.md` (at most 42112 B), `check_skills_references.py`, `check_skills_heading_cycles.py`.
- Review the diff: the paragraph and the clause are the only changes.

## Completion criteria
The paragraph states the condition, the two writes, and that other procedures are unchanged; Step 3d names the `Files:` note; the checks pass and the file is at most 42112 B.

## Out of Scope
- The Execution Status structure and the Row mapping; the tools.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the paragraph and the Step 3d clause | Completed | 20261129-140500 | 20261129-140500 | Added the reduced-cadence paragraph and the Step 3d clause to skills/code-implementation/workflow.md (+774 B, file 40955 B, headroom 1157 B) |
| 2 | Run the three skill checkers and review the diff | Completed | 20261129-140500 | 20261129-140500 | skill checkers pass; at most 42112 B; diff review: only the paragraph and the clause |
| 3 | N/A: no test | Completed | 20261129-140500 | 20261129-140500 | N/A: no test; full suite 16583 passed; 3 failed and 25 errors in tests/eventbus/test_eventbus_auth.py (schema fixture: missing table retention_participants), reproduced on origin/master e0acbdd3e without this change, so unrelated |
| 4 | N/A: no documentation | Completed | 20261129-140500 | 20261129-140500 | N/A: no documentation |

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
- **Requirement ID**: `REQ-001` and `REQ-002` (the reduced-cadence paragraph), `REQ-003` (Step 3d), `REQ-004` (size)
- **Source issue**: issues/20261127-120109_flowopt011_short-procedure-status-updates.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-123119_flowopt011_short-procedure-status-updates.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-134649
- **Related target files**: `skills/code-implementation/workflow.md`
