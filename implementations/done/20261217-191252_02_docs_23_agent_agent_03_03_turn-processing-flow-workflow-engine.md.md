## Goal
- Make the stage table row for `verify` and the ownership section say that the stage is a required hook with no work of its own today (`REQ-001`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `verify` row of the stage table and the opening sentence of the "Turn-End and Teardown Ownership" section. The `Mandatory` cell, the retry sentence and the ADR stay.

## Assumptions
- Execution order across this Plan's procedures: 01 (comment), 02, 03, 04 (documents), in any order; all four land in one commit so the docs and the comment agree. Overlap judgments (Step 2): the flowrev002 and flowrev010 Plans also edit `agent_03_03` (other sections: lease and recovery wording), and the flowrev009 and flowrev011 Plans also edit the adapter (other regions: dead fields, injection typing); compatible, locate by content, not line number. The Plan's Step 3a was re-run at HEAD: `verify_fn` still returns `None` with the stale `workflow_loader.py:49` comment; the `verify` row, the step 6 annotation and the `plan_fn`/`verify_fn` sentence are unchanged; `agent_03_03` changed since the evidence revision only outside these lines.
- A-1 of the Plan: neutral wording, no promise of a future verification step.

- Memo3 adversarial revalidation at HEAD `2e05acd4e` (2026-12-17): the `verify` row is `:110`
  (`| verify | LLM verifies execution results | Yes |`); the ownership section opens at `:119` with
  "The engine's `verify` stage runs because the engine signature requires it."; the retry sentence
  at `:129` keeps `plan` and `verify` default-non-retryable; the turn-entry blockquote `:112-117`
  stays out of scope. No corrections needed.
## Design decisions
- Phrase as behavior: the adapter supplies an empty callback; the stage exists because the definition validator requires all three stage ids; no verification work runs there today.
- Keep symbol names exact (`verify_fn`, `_execute_turn`) per the docs policy checkers.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`

### Procedure
1. Reword the table row. 2. Align the ownership section opening. 3. Run the docs gates.

### Method
- Replace `LLM verifies execution results` in the `verify` row by a behavior statement; keep `Yes` in the Mandatory cell.
- Make the first sentence of the ownership section consistent with the row (it already says the stage runs because the engine requires it).

### Details
- `rg "LLM verifies execution results" docs` returns nothing; the retry sentence still says `plan` and `verify` are not retryable.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run python tools/check_docs_quality.py`; `uv run python tools/check_docs_content_policy.py`; `uv run python tools/check_docs_consistency.py --domain agent`; `uv run python tools/check_docs_japanese.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The row and the section state one rule; no LLM claim remains (`REQ-001`, `REQ-005`).

## Out of Scope
- The retry-semantics sentence; the ADR; the `plan` row (UNK-02, a separate follow-up).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the verify row and align the ownership section | Completed | 20261217-220852 | 20261217-220852 | implemented 2026-12-17: revalidated at 2e05acd4e; adapter comment and three docs reworded; workflow tests 244 green; docs checkers green |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261217-220852 | 20261217-220852 | implemented 2026-12-17: revalidated at 2e05acd4e; adapter comment and three docs reworded; workflow tests 244 green; docs checkers green |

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
- **Requirement ID**: `REQ-001`, `REQ-005`
- **Source issue**: issues/20261214-135115_flowrev015_correct-verify-stage-docs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-200545_flowrev015_correct-verify-stage-docs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191252
- **Related target files**: `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`
