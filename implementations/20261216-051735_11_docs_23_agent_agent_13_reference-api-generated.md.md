## Goal

- Regenerate the API reference table so the `SessionTarget` row names its new owner module (Documentation Impact; AC-6).

## Scope

**Release unit**: generated docs and gates

## Assumptions

- Verified at HEAD 146f02001: `:154` is the `SessionTarget` row in the `agent.session` section and `:42` is the `current_task_target` signature row (`def current_task_target() -> SessionTarget \| None`), which references the type by name only and is unchanged by the move.
- The regeneration is the only allowed edit: `tools/generate_reference_table.py` output is never hand-edited.
- Commit order is the Plan's REQ-011 / AC-7: commit 1 (phase 2) is the production type move plus the two production repoints, commit 2 (phase 3) the promotion, commit 3 (phase 4) the comment rewrite, commit 4 (the phase-2 commit series) the four test import lines, commit 5 (phase 6) the generated-doc regeneration.
- Verified: after commit 1, `from agent.session import SessionTarget` still resolves at the test sites because the extended `scripts/agent/session.py:20` import binds the name in that module's namespace, so delaying the test repoints to commit 4 breaks nothing in between (this is what makes the REQ-011 order safe).

## Design decisions

- Run the generator after commits 1-4 have landed (Plan Phase 6, commit 5); the regenerated table moves the class row from the `agent.session` section to the `agent.services.models` section automatically.

## Alternatives considered

- Hand-editing the table row: rejected - the file is generated; `--check` would fail and the gate contract forbids it.
- Also editing `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`: rejected - its `:38-40` prose describes the generation/target model without naming `SessionTarget` or its owner; the Plan records a no-edit finding, confirmed by reading (AC-6).

## Implementation

### Target file
`docs/23_agent/agent_13_reference-api-generated.md`

### Procedure

1. In commit 5 (Plan Phase 6): run `uv run python tools/generate_reference_table.py`, then `uv run python tools/generate_reference_table.py --check`.
2. Confirm the diff moves only the `SessionTarget` row and that `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` is absent from the diff.

### Method

- Tool-run regeneration; zero manual edits (Documentation Impact).

### Details

- The `current_task_target` signature row (`:42`) stays byte-identical: the annotation is rendered as the bare type name, not a qualified path.

## Compatibility considerations

- This commit depends on the type move (commits 1-4) being in the tree - the generator reads source signatures (Plan Release unit 3 reason).

## Security considerations

- Documentation regeneration only.

## Rollback considerations

- Commit 5 revert (or re-running the generator on the reverted tree) restores the old section placement (Plan Release unit 3).

## Validation plan

- `uv run python tools/generate_reference_table.py --check`: green (AC-6).
- `git diff` for the file shows only the `SessionTarget` row move (AC-6).
- `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` absent from the diff (AC-6).

## Completion criteria

- The generated index names `agent.services.models` as the `SessionTarget` owner and the check gate is green (Documentation Impact; AC-6).

## Out of Scope

- hand-written prose docs and any new documentation page (the Issue forbids an import diagram).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the reference table and run --check | Pending | — | — | Documentation Impact; commit 5; Plan step 6 |
| 2 | Confirm the single-row diff and the agent_04_01 no-edit finding | Pending | — | — | AC-6 |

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
- **Requirement ID**: Documentation Impact
- **Source issue**: issues/20261214-111833_sessrev009_recheck-stale-lazy-imports.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-181516_sessrev009_recheck-stale-lazy-imports.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-051735
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`
