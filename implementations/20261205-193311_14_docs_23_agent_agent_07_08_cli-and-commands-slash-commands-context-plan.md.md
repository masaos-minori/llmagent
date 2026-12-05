## Goal

Reword the context-budget sentence so it does not cite a closed governance item as open.

## Scope
**Release unit**: documentation symbol references

Plan step 6 (Phase 6) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 14): Modify — replace the stale `SHARED-007` citation in the context-budget description.

## Assumptions

- `SHARED-007` is closed by commit `510951768` and the failure contract is implemented in
  `scripts/agent/context_budget.py` (`FAIL_CLOSED_REASONS`, `REASON_IRREDUCIBLE_OVERFLOW`) (Plan A2).
- The reduction-order part of the sentence is correct and stays.

## Design decisions

- The citation is replaced by the implemented behavior, not by another governance item, because nothing is open for
  the context-overflow contract (Plan `Design`).

## Alternatives considered

- Keeping the citation and adding a resolved note in the same file: rejected, because governance Part 1 lists only
  open items and the checker compares inline markers against the inventory.

## Implementation
### Target file
`docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md`

### Procedure

Reword `:43` so the failure behavior when mandatory input exceeds the context budget is stated as implemented, and
remove the `SHARED-007` citation.

### Method

Name the implementing module for the claim so the statement is verifiable from `scripts/`, and keep the reduction
order unchanged.

### Details

Line to correct: `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md:43`. The same claim is
in `docs/23_agent/agent_11_01_memory-overview-and-modes.md:61` (row 3); the two must read consistently.

## Compatibility considerations

Read by `tools/check_docs_consistency.py --domain agent`; cited by 10 files in `docs/`. The citation change does not
affect the governance inventory, since the item is already closed.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain agent`: 0 errors and 0 warnings.
- `uv run python tools/check_needs_confirmation_inventory.py`: 0 findings, no citation to a closed item.
- `uv run pytest tests/tools/test_check_agent_docs_consistency.py -q`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

No documentation in this file cites a closed governance item as open and the sentence matches
`scripts/agent/context_budget.py` at HEAD (AC-001, AC-003).

## Out of Scope

`docs/23_agent/agent_11_01_memory-overview-and-modes.md` (row 3); the ADR index invariant evidence rows owned by
`issues/20261127-085938_amem010_final-validation-gate.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword `:43` per Procedure/Method/Details | Pending | — | — | Plan step 6, frozen row 14; release unit "documentation symbol references" |
| 2 | Run the documentation checkers (`check_docs_consistency.py --domain agent`, `check_needs_confirmation_inventory.py`, `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`) and `uv run python tools/run_validation_gates.py` | Pending | — | — | `rules/tool-gates.md` docs rows |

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
- **Requirement ID**: `REQ-001` (no documentation cites a closed governance item as open); `AC-001`, `AC-003`, `AC-007`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261205-193311
- **Related target files**: `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md`
