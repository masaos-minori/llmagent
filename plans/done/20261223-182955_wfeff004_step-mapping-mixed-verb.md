## Goal
- A check step is `mixed` only when a modify verb begins a later clause.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: The verb lists, the Plan template, other verdict rules.
- **Dependencies**: N/A: none.

## Background
`_item_kind` scans every remaining word after a check verb.

## Problem
Any later word in `MODIFY_VERBS`, such as the noun in `after the change is committed`, makes a check step `uncertain`.

## Reason for Change
Each false `uncertain` costs a rewording cycle for a rule no instruction file states.

## Implementation Intent
Split the item into clauses and test only the first word of each later clause.

## Requirements
- `REQ-001`: Clauses start after `and`, `then`, `to`, a comma, a semicolon, or a sentence end; a leading `also` or `then` is skipped.
- `REQ-002`: Every classification covered by the existing tests is unchanged.
- `REQ-003`: The tool inventory states the clause rule.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/propose_step_mapping.py` | Modify `_item_kind`. | It reads any later word as an instruction. | REQ-001, REQ-002; AC-1, AC-2 | `tools/propose_step_mapping.py` `_item_kind`, `MODIFY_VERBS` (checked in Step 3) | `tests/tools/test_propose_step_mapping.py` | Verified |
| `tests/tools/test_propose_step_mapping.py` | Modify by adding clause cases. | The new rule needs tests. | REQ-001, REQ-002; AC-1, AC-2 | `tests/tools/test_propose_step_mapping.py` `test_verb_and_tokenizer_decisions` (checked in Step 3) | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify the `propose_step_mapping.py` row. | The row says a check item that also edits is uncertain. | REQ-003; AC-3 | `tools/TOOL_DESCRIPTIONS.md` `propose_step_mapping.py` row (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-174403_wfeff004_step-mapping-mixed-verb.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `Run X after the change is committed and pushed` is `check`; `Run X and update Y` is `mixed`.
- `AC-2` (`REQ-002`): All existing tests of the tool pass, including the `to drop` case.
- `AC-3` (`REQ-003`): `uv run python tools/check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-001`: one case per boundary (`and`, `then`, `to`, comma, semicolon, sentence end), the participle case, and a hand-off case.
- `REQ-002`: the existing file.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Timings are from this host on 2026-12-23 and serve as comparison values, not limits for other hosts.
- Overlap judged compatible: the wfeff005, wfeff006 and wfeff008 Plans edit other rows or paragraphs of `tools/TOOL_DESCRIPTIONS.md`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/propose_step_mapping.py` | Modify | Low | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_propose_step_mapping.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 141 | High (100% single author) | not applicable (not rsynced) |

## Design
`to` is required: a prototype without it failed the existing `Run the generator to drop ...` case; with it all 31 tests passed. Backticked names and parenthetical citations are removed before splitting, as `_words` does. A list such as `names, state and paths` can still read as `mixed`; that errs toward asking.

## Implementation steps
1. **Phase 1: Change the clause detection**
   - [ ] Change the clause detection (REQ-001, REQ-002; `tools/propose_step_mapping.py`)
2. **Phase 2: Add the cases and update the row**
   - [ ] Add the cases and update the row (REQ-001, REQ-002, REQ-003; `tests/tools/test_propose_step_mapping.py`, `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/propose_step_mapping.py` | Unit | `uv run pytest tests/tools/test_propose_step_mapping.py -q` | pass | 31 tests passed |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: A real edit introduced by another connector (for example `before`) is missed. → **Mitigation**: the tool only proposes; the target-row gap report still flags an unmapped row.
- **Risk**: A period inside a plain path splits a clause. → **Mitigation**: require whitespace after the period.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change the clause detection | Completed | — | 20261223-190413 |  |
| 2 | Add the cases and update the row | Completed | — | 20261223-190413 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-185613_01_tools_propose_step_mapping.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-185613_03_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-174403_wfeff004_step-mapping-mixed-verb.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-182955
- **Evidence revision**: a76b9a9883723d84d634c8e42a3e492f8d0a9ada
- **Related target files**: `tools/propose_step_mapping.py`, `tests/tools/test_propose_step_mapping.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent | `tools/propose_step_mapping.py` | 1 | AC-1, AC-2 | `tests/tools/test_propose_step_mapping.py` | Confirmed by repository evidence |
| REQ-002 | Constraints | `tools/propose_step_mapping.py` | 1 | AC-1, AC-2 | `tests/tools/test_propose_step_mapping.py` | Explicit in issue |
| REQ-001 | Implementation Intent | `tests/tools/test_propose_step_mapping.py` | 2 | AC-1, AC-2 | `tests/tools/test_propose_step_mapping.py` | Confirmed by repository evidence |
| REQ-002 | Constraints | `tests/tools/test_propose_step_mapping.py` | 2 | AC-1, AC-2 | `tests/tools/test_propose_step_mapping.py` | Explicit in issue |
| REQ-003 | Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-3 | tool description sync check | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-185613 -->
