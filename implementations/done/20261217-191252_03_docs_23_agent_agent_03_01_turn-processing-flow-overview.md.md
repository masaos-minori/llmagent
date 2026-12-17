## Goal
- Attribute turn end to the `_execute_turn` bracket and correct the `plan_fn`/`verify_fn` sentence (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the step 6 annotation and the sentence that says `plan_fn` and `verify_fn` cover turn start and end.

## Assumptions
- Execution order across this Plan's procedures: 01 (comment), 02, 03, 04 (documents), in any order; all four land in one commit so the docs and the comment agree. Overlap judgments (Step 2): the flowrev002 and flowrev010 Plans also edit `agent_03_03` (other sections: lease and recovery wording), and the flowrev009 and flowrev011 Plans also edit the adapter (other regions: dead fields, injection typing); compatible, locate by content, not line number. The Plan's Step 3a was re-run at HEAD: `verify_fn` still returns `None` with the stale `workflow_loader.py:49` comment; the `verify` row, the step 6 annotation and the `plan_fn`/`verify_fn` sentence are unchanged; `agent_03_03` changed since the evidence revision only outside these lines.
- A-2 of the Plan: `plan_fn` is also a placeholder (`return None`, and the page already says `plan_fn does nothing`); the Issue's wording that it performs bookkeeping is wrong and must not be written.

- Memo3 adversarial revalidation at HEAD `2e05acd4e` (2026-12-17): the step 6 label
  `[Within WorkflowEngine's verify stage]` is `:77`, the `same _execute_turn bracket` line `:78`, the
  `plan_fn does nothing` annotation `:45`; the `plan_fn`/`verify_fn` sentence is in the `:84`
  paragraph ending with the agent_03_03 link. No corrections needed.
## Design decisions
- The corrected sentence: the once-per-turn entry steps run before the engine; `plan_fn` and `verify_fn` are placeholder callbacks that do no work; turn-end work belongs to the `_execute_turn` bracket.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`docs/23_agent/agent_03_01_turn-processing-flow-overview.md`

### Procedure
1. Replace the step 6 bracket label. 2. Replace the sentence. 3. Run the docs gates.

### Method
- Change `[Within WorkflowEngine's verify stage]` to a label naming the `_execute_turn` bracket (the following line already says `same _execute_turn bracket`).
- Replace the ending of the sentence `plan_fn and verify_fn cover turn start and end` as above; keep the link to agent_03_03.

### Details
- `rg "Within WorkflowEngine's verify stage" docs` returns nothing.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run python tools/check_docs_quality.py`; `uv run python tools/check_docs_content_policy.py`; `uv run python tools/check_docs_consistency.py --domain agent`; `uv run python tools/check_docs_japanese.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Step 6 is attributed to the bracket and the callbacks are described as placeholders (`REQ-002`).

## Out of Scope
- Other sections of the page.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Fix the step 6 label and the callback sentence | Completed | 20261217-220852 | 20261217-220852 | implemented 2026-12-17: revalidated at 2e05acd4e; adapter comment and three docs reworded; workflow tests 244 green; docs checkers green |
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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261214-135115_flowrev015_correct-verify-stage-docs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-200545_flowrev015_correct-verify-stage-docs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191252
- **Related target files**: `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`
