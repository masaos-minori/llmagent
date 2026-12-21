## Goal

- Extend `tests/tools/test_propose_step_mapping.py` with the tests that pin the structured Delete-row coverage rule, the verb and tokenizer decisions, the preserved `uncertain` / `unmapped` shapes, and the toolretire001 regression (Plan REQ-001..REQ-004, AC-001..AC-003).

## Scope
**Release unit**: RU-01

## Assumptions

- Verified at HEAD `d4342e9ef`: the companion exists with 16 test definitions; it imports the tool module as `tool` and builds fixture Plan text inline, which the new cases reuse (Plan Tests wording: "constructed Plan text as the companion already does for Plan inputs").
- The fail-first requirement (Plan Tests): the new tests are written first and run once against the pre-change code, where the Delete-row and verb cases must fail; the tool row document step 5 records that run.
- The overlap report for this Plan finds no shared target file (`tools/check_plan_target_overlaps.py` run at Step 2 of this cycle).

## Design decisions

- Fixtures are constructed Plan documents written to `tmp_path` with the file's existing helper idiom, never copied from `plans/done/` (the archived population is measurement input for the tool row document, not test input), except the toolretire001-shape regression which is a constructed three-phase deletion Plan mirroring that shape.
- Each Plan-level decision gets its own test per the Plan Design ("each decision carries its own test"): the three verb additions, the tokenizer fix, the Delete-row verdict mapping, the Delete-row gap suppression, the uncited Delete-row gap, mixed-coverage `uncertain`, and check-only-not-mapped.

## Alternatives considered

- Pin the classification through `_item_kind` calls alone: rejected — the Issue's acceptance shapes are verdict and gap outcomes (`uncertain` gone, gap line gone), which only the `propose`-level fixtures observe end to end; verb-level tests still call the item classifier directly where the companion already does so.

## Implementation
### Target file
`tests/tools/test_propose_step_mapping.py`

### Procedure
1. Verb tests (AC-002): items starting with Retire, Present, Ask, and Re-run classify as modify, check, check, and check respectively; plus a backticked-command item whose remaining text starts with a recognized verb classifies by that verb (Plan AC-002 third clause).
2. Delete-row tests (AC-001): a fixture Plan with a Delete-responsibility target row cited by a step whose items are check-only gives that step a verdict other than `uncertain` and no gap line for the deleted file; a second fixture with the same row cited by no step keeps the gap line.
3. Mixed-coverage test (AC-003): a fixture where the only items naming a Modify-responsibility row are check items stays `uncertain`; a check-only step citing such a row stays `unmapped` and never `mapped`.
4. toolretire001-shape regression (REQ-004): a constructed three-phase deletion Plan (Delete rows for several scripts, Modify rows for a descriptions file and a sync checker) gives `mapped=3 unmapped=0 uncertain=0 gaps=0` and exit 0 through the same code path the CLI uses.
5. Run the new tests once against the pre-change tool code and record the failing set (fail-first evidence, Plan Tests), then after landing the tool row document's changes run the full companion suite plus `tests/tools/test_finish_plan_procedures.py`.

### Method
- Fixture Plan text keeps the minimum sections the parser needs (Implementation Target Files rows with Change Responsibility and Related Tests cells, Implementation steps checklist, Execution Status), matching the file's existing fixture builders.
- Assertions are on `propose` output fields (verdicts, gap paths, summary counts) rather than rendered strings, except where an existing test already asserts rendered lines.

### Details
- The Delete responsibility fixture forms are bare `Delete` and `Delete: ...` compound wording (Plan Assumptions 1 and Risks).
- Keep the 16 existing tests byte-identical (AC-004 consumer half); new tests are additive.

## Compatibility considerations

- New tests must fail on the pre-change code only for the new behaviors (Delete-row, verbs, tokenizer); if an existing test shifts, that is a signal the tool change broke preserved behavior (AC-003) and the tool row document's change is reassessed before landing.

## Security considerations

- N/A: test additions only; fixtures live under `tmp_path`.

## Rollback considerations

- `git revert` of the implementing commit removes the new tests.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tests/tools/test_propose_step_mapping.py` | Unit | `uv run pytest tests/tools/test_propose_step_mapping.py tests/tools/test_finish_plan_procedures.py -m "not integration and not production_paths_allowed"` | 16 existing plus the new tests pass; consumer suite passes unchanged (AC-004) |

## Completion criteria

- All new tests pass against the changed tool, the recorded pre-change failures are reproduced only by the changed behaviors, and both suites pass (Plan AC-001..AC-004 for the test half of RU-01).

## Out of Scope

- The tool changes themselves (the tool row document). The skill sentence (the skill row document). The archived-Plan measurement runs (operational, in the tool row document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — |  |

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
- **Requirement ID**: REQ-001 (Delete-row mapping tests), REQ-002 (verb tests), REQ-003 (preserved uncertain/unmapped), REQ-004 (toolretire001-shape regression)
- **Source issue**: issues/20261220-122354_stepmap001_step-map-deletions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-075451_stepmap001_step-map-deletions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-114656
- **Related target files**: `tests/tools/test_propose_step_mapping.py`
