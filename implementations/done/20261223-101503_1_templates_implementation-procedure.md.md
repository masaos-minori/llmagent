## Goal
An import-shape claim in a procedure is verified before it is written as fact, or is written as a conditional branch (REQ-001: import-claim rule).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `templates/implementation-procedure.md`.
- Out of scope: `tools/detect_stale_references.py` and any other file.

## Assumptions
- `workflow.md` Step 3c already sends the writer to this checklist, so no other file needs the rule.
- `rg -n "^from|^import" <target>` is the verification command for a source target.

## Design decisions
- One bullet in `### Names a procedure creates or cites`, after `Line citations`; outside the fenced skeleton.

## Alternatives considered
Rejected: tool-side enforcement (a prose claim has no parseable shape).

## Implementation
### Target file
`templates/implementation-procedure.md`

### Procedure
Add a bullet `Import-shape claims` to the checklist.

### Method
`Edit` of the template text.

### Details
- The bullet says: a claim that an import line exists, can be extended, or must be created is checked against the target file first (`rg -n "^from|^import" {target}`); when unverified it is written as two branches naming both edits.
- It cites the regression case: batch `20261222-200149`, a procedure for `scripts/rag/ingestion/crawler.py` called a `rag.utils` import extendable although it was a new line.

## Compatibility considerations
N/A: instruction text; the generator skeleton is unchanged.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: the bullet states the rule, the conditional-branch alternative, and the batch example.

## Out of Scope
- `tools/detect_stale_references.py` and any other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-101541 | 20261223-101541 | Implemented; gates pass |
| 2 | Run the documentation gates (`tools/run_validation_gates.py`) | Completed | 20261223-101541 | 20261223-101541 | Implemented; gates pass |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261223-092937_wf003_generation-import-claim-check.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-100148_wf003_generation-import-claim-check.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-101503
- **Related target files**: `templates/implementation-procedure.md`
