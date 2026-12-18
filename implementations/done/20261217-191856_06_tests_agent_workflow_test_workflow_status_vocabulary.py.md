## Goal
- Repoint the import and the stale writer-location comment (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `idempotency_ops` import and the comment `attempts: idempotency_ops INSERT running`.

## Assumptions
- Execution preconditions: the flowrev005 procedures are executed first (`lease_expires_from()` then uses the shared timestamp helper); locate by content and stop and report if `attempt_ops.py` still hand-writes the timestamp literal. Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 first (the moved functions exist in `attempt_ops.py` while `idempotency_ops.py` still exists), then 02 with its companion tests, 03, 06, then 08 with its companion test (repoint, then delete the module), then 09 and 10 (one regeneration), then 11, 12, 13 (docs); code and tests in one commit, docs and regeneration in the same commit.
- Step 3a re-run at HEAD: the three functions, the importers and the doc mentions are as the Plan lists them (the manifest and generated rows are located by content). Overlap judgments (Step 2): flowrev001 edits the same `state_store.py` import block, two of the same test files and the same generated files (compatible; whichever lands second rebases its import lines; regenerate the generated files last); flowrev003, 004, 006, 008, 010, 012, 017, 018 edit other regions of the shared files; `agent_03_03` is also edited by the flowrev010 Plan and the flowrev015 procedures (other sentences).


## Design decisions
- Import repoint only; no assertion changes.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/agent/workflow/test_workflow_status_vocabulary.py`

### Procedure
1. Change the import. 2. Run the file.

### Method
- Merge `begin_stage_if_new` into the existing `attempt_ops` import line; the comment names `attempt_ops`.

### Details
- Keep the vocabulary assertions untouched.
- Executed at HEAD, located by content: the import was at line 22 and the comment at line 31 before the edit, as the Plan records; after the import merge the comment is at line 30 and reads `attempts: attempt_ops INSERT running; recovery UPDATE failed`.
- 12 tests in the file pass; the writer-location comment is the only other change.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow -q`; `uv run ruff check tests/agent/workflow`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- No import of `idempotency_ops` remains in the file and it passes (`REQ-003`).

## Out of Scope
- Assertions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the import | Completed | 20261218-131546 | 20261218-131546 | Import merged; the writer-location comment now names attempt_ops (line 31 before the import merge). |
| 2 | Run the workflow tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-131546 | 20261218-131546 | 12 passed, assertions untouched; full sequence run once for the batch. |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261214-135102_flowrev002_merge-attempt-lease-ops.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202745_flowrev002_merge-attempt-lease-ops.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191856
- **Related target files**: `tests/agent/workflow/test_workflow_status_vocabulary.py`
