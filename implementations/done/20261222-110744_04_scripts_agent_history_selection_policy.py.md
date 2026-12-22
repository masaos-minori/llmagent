## Goal
Delete `ordered_reduction_candidates`, its only return type `ReductionCandidate`, and the docstring sentence that promises a caller (`REQ-001`; `REQ-002`).

## Scope
**Release unit**: unowned-surfaces-removal

## Assumptions
- Plan UNK-04 recommendation applies: `ReductionCandidate` is built only inside the deleted member (`scripts/agent/history_selection_policy.py:168`), so it is deleted with it.
- `group_importance`, `_protect_tail_start`, and `_compressible_window` stay: `select_turns_to_compress` and `scripts/agent/history.py` use them.

## Design decisions
- Pure deletions; no behavior of the live selection path changes.

## Alternatives considered
N/A: the Plan records the per-member decisions and the owner-decision recommendations (UNK-01 to UNK-04); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/history_selection_policy.py`

### Procedure
- Re-verify before deleting: run `rg -n "<member>" scripts` and confirm the only hits are the definition itself (and the docstring sentence where the procedure names one); if a production caller appears, stop and report instead of deleting.
- Delete the method `ordered_reduction_candidates` (`scripts/agent/history_selection_policy.py:147-177`).
- Delete the `@dataclass(frozen=True) class ReductionCandidate` (`:31-42`) and its field docstrings, and remove the `dataclass` import only if nothing else in the module uses it.
- Edit the module docstring (`:8-9`): drop the sentence `Importance scores only order the fallback path, and ordered_reduction_candidates() exposes that order to a caller that applies the stage in the model's stage order.` and keep a sentence stating that importance scores only order the fallback path.

### Method
- Leave `SelectionResult` and the policy constructor unchanged.

### Details


### Companion test files
- `tests/agent/test_history_selection_policy.py`
  - Procedure: Delete the section comment and `TestOrderedReductionCandidates` (`tests/agent/test_history_selection_policy.py:395-487`), including `test_candidate_shape_is_counts_and_identity_only`; remove the `ReductionCandidate` import (`:14`) and the `dataclasses` import only if ruff reports them unused.
  - Validation: `uv run pytest tests/agent/test_history_selection_policy.py -q`.

## Compatibility considerations
N/A: no production caller of any deleted member exists (re-verified in each procedure); the public inventory change is regenerated in the same release unit.

## Security considerations
N/A: no enforcement path changes; the ephemeral-key pair is kept and documented, and one persistence-filter test is added.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_history_selection_policy.py tests/agent/test_history_manager.py -q`
- `uv run ruff check scripts/agent/history_selection_policy.py`, mypy, fast gates.

## Completion criteria
- The member, the class, and the docstring promise are gone; the live selection tests stay green.

## Out of Scope
- The manifest and generated page (seq 13, 14).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the member and the class | Completed | 20261222-162744 | 20261222-162744 |  |
| 2 | Fix the module docstring | Completed | 20261222-162744 | 20261222-162744 |  |
| 3 | Delete the sole-subject tests | Completed | 20261222-162744 | 20261222-162744 |  |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-162744 | 20261222-162744 | code landed in ff583880a before this run; tests/agent 5963 passed; check_docs_consistency --domain agent pass |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261221-010544_replrev007_unowned-public-surfaces.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-103831_replrev007_unowned-public-surfaces.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-110744
- **Related target files**: `scripts/agent/history_selection_policy.py`, `tests/agent/test_history_selection_policy.py`
