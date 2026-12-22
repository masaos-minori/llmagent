## Goal
Confirm that the declared-order guarantee stays asserted in `tests/agent/test_tool_round_completion.py` once the runner stops ordering (REQ-004); no edit under the recommended route.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- UNK-01 proceeds with the Plan's recommendation: rely on the existing pins in `TestMergeInDeclaredOrder` (`tests/agent/test_tool_round_completion.py:43-82`, including the out-of-order input `[c, a, b]` that must yield `[a, b, c]`); the add-one-pin override is not chosen.
- Document 1 (earlier `seq`) removes the runner-side ordering assertions, so this module is the only place that proves the order.

## Design decisions
- No new test: the pins exercise `_merge_in_declared_order`, the function `complete_round` uses to merge `collected` and the preparation failures.

## Alternatives considered
- An end-to-end `complete_round` ordering pin (UNK-01 override): not chosen; it would duplicate the merge-level pins.

## Implementation
### Target file
`tests/agent/test_tool_round_completion.py`

### Procedure
- Run the module and confirm `test_valid_unique_id_batches_follow_declared_order` and its siblings pass; make no edit.

### Method
- If a pin is found missing or failing, stop and report a Plan Gap instead of adding coverage silently.

### Details
- The row exists because it is a Plan target (`Keep and confirm`); the document records the confirmation so the Plan's one-document-per-row check holds.

## Compatibility considerations
N/A: no change.

## Security considerations
N/A: no change.

## Rollback considerations
N/A: no change to revert.

## Validation plan
- `uv run pytest tests/agent/test_tool_round_completion.py -q` (unchanged, must pass).

## Completion criteria
- The module passes unchanged and still asserts declared order for out-of-order input (AC-2, AC-4).

## Out of Scope
- Any edit to the module, the merge algorithm, and the runner changes (document 1).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm the existing declared-order pins still pass and cover the out-of-order input case; make no edit | Completed | 20261222-201030 | 20261222-201030 | No edit: tests/agent/test_tool_round_completion.py passes unchanged (12 tests), declared-order pins confirmed |
| 2 | Run the targeted pytest and the fast gates (`rules/toolchain.md`) | Completed | 20261222-201030 | 20261222-201030 |  |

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
- **Requirement ID**: `REQ-004` (declared-order coverage stays in the round-completion module)
- **Source issue**: issues/20261221-025651_mcpcallrev003_discarded-dag-order.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-111017_mcpcallrev003_discarded-dag-order.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171501
- **Related target files**: `tests/agent/test_tool_round_completion.py`
