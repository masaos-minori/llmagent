## Goal
Step 3c runs the traceability check on each generated procedure (REQ-003: generation-time check).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `skills/plan-to-implementation-procedure/workflow.md`.
- Out of scope: `quickref.md` (row 6) and the tools.

## Assumptions
- `workflow.md` is at its size ceiling (31110 B), so the edit replaces text and must not add bytes (`uv run python tools/check_skill_size.py`).
- Overlap judgment (Step 8b of the Plan): `tools/TOOL_DESCRIPTIONS.md` is shared with the wf002 and wf004 Plans; compatible (different rows), and the three are implemented one after another.

## Design decisions
- Replace the existing sentence of the post-write bullet with a shorter equivalent plus the new command.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/workflow.md`

### Procedure
In the Step 3c bullet that starts `After writing it, run`, add `uv run python tools/check_workitem_traceability.py --file {document_path}` after the `detect_stale_references.py` command and shorten wording elsewhere in the bullet to keep the byte count at or below the current 31110.

### Method
`Edit` of instruction text.

### Details
- Keep the two cross-references (`finalize_procedures.py` and the `workflow-edge.md` section).
- Candidate shortening: the parenthetical `(the check code-implementation runs before executing a procedure)`.
- Run `uv run python tools/check_skill_size.py` afterwards.

## Compatibility considerations
N/A: instruction text only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py`: no growth of `workflow.md`.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-3` (part): Step 3c names the traceability check in `workflow.md`.

## Out of Scope
- `quickref.md` (row 6) and the tools.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-101340 | 20261223-101340 | Implemented; gates pass |
| 2 | Run the documentation gates (`tools/run_validation_gates.py`) | Completed | 20261223-101340 | 20261223-101340 | Implemented; gates pass |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261223-092803_wf001_traceability-citation-exact-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-100107_wf001_traceability-citation-exact-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-100921
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`
