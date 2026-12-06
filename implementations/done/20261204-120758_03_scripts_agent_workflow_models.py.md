## Goal

Record the state decision as a comment: a refused dispatch reuses `failed`, no member is added.

## Scope
**Release unit**: B state vocabulary and intent gate

Phase 2 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 03): Comment only: record that a refused dispatch ends in the existing terminal state `failed`; `TOOL_CALL_STATES` is unchanged, no new member.

## Assumptions

- UNK-03 closed on 2026-12-04: `aborted` is not added and no persisted CHECK member is added, so `rules/persisted-schema-change.md` does not apply.
- Baseline (2026-12-04): `TOOL_CALL_STATES` lines 24-34 lists nine states and notes `reconciliation_required` is vocabulary-only until a writer exists.

## Design decisions

- A comment records the decision at the definition without changing the vocabulary.

## Alternatives considered

N/A: adding a member is the option the recorded decision closed.

## Implementation
### Target file
`scripts/agent/workflow/models.py`

### Procedure
Add the comment stating that a refused dispatch ends in the existing terminal state `failed`.

### Method
Edit only the comment block above `TOOL_CALL_STATES`; no vocabulary change.

### Details
Lightweight row: comment only, no public-contract, persistence, or security impact.



## Compatibility considerations

The vocabulary is read by the state ops, the engine, and the audit path; the comment does not change what any reader sees.

## Security considerations

N/A: comment.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/workflow/test_workflow_status_vocabulary.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The comment states the decision and the vocabulary is unchanged.

## Out of Scope

The refused-dispatch behavior itself, which `scripts/agent/workflow/tool_call_state_ops.py` and `scripts/agent/tool_runner.py` rows implement.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-121010 | 20261206-122343 | comment added above TOOL_CALL_STATES |
| 2 | Run the tests named by Related Tests per Validation plan | Completed | 20261206-122344 | 20261206-122344 | test_workflow_status_vocabulary.py 12 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-123157 | 20261206-123157 | pre-commit gates pass for models.py; full suite deferred to the release-unit B boundary (row 07) |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 7 rows of the Plan |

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
- **Requirement ID**: REQ-004, REQ-007; AC-3, AC-6
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/workflow/models.py`
