## Goal

Record the Episodic retention decisions in ADR-008's Approval Record before any delete-path code is written (REQ-014, the Decision Detail 27 gate), and move the INV-21 coverage to the contract test once that test exists.

## Scope
**Release unit**: config contract

## Assumptions

- The four decisions recorded are the Plan's Owner rulings (2026-12-02): unresolved state wins the precedence, importance at or above the configured threshold is protected, an event referenced by an active `episodic_relations` row is protected, and recurrence extends the period from `event_time` for resolved events only.
- The record uses the sanctioned task-level form already used in this ADR (`Approved By: Maintainer; reference: task-level owner instruction, session of 2026-12-02; no name recorded`); no reviewer name or approval date is invented.
- INV-21 coverage changes only after `tests/db/test_episodic_retention.py` (Plan row 21) exists and passes, so this row's second half runs after Phase 4.

## Design decisions

- The Approval Record states decisions only; the numeric periods, batch size, cycle bound, threshold and recurrence step stay out of the ADR because they are configuration values (`skills/DESIGN.md` Docs content policy).
- The ADR keeps its existing DD-23 wording (state-aware, age alone never authorizes deletion); the new entries add the precedence and protection decisions that DD-23 left open.

## Alternatives considered

N/A: documentation only, and the decision set is fixed by the Plan's Owner rulings.

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`

### Procedure
- Add one approval bullet at the end of the `### Approval Record` bullet list (heading at `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:407`, last existing bullet at `:427`) in the existing `**Current Decision Approval (2026-12-03)**` style, naming the four decisions in the same one-clause form as the neighbouring bullets.
- Update the INV-21 coverage statement at `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:362` from `Not verified` to the contract test citation, after that test lands. That line states INV-20, INV-21 and INV-23 together as `Not verified`, so INV-21 has to be split out of it; the INV-20 and INV-23 part stays `Not verified`.

### Method
Three additive edits in one change set: one Approval Record bullet, one coverage statement, and one `### Automated Tests` row. Folded 2026-12-03: the Automated Tests row is not optional — `tools/check_adr_invariant_matrix.py` rule 4 reports an ERROR when `docs/10_adr/adr_01_index.md` (Plan row 26) cites test files for INV-21 while the ADR body records no test evidence for it, so the row naming INV-21 is part of this change set. No Decision Detail, Known Deviations entry, or Recovery Policy Matrix column changes.

### Details

- The existing DD-23 to DD-27 block (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:139-143`) is not rewritten: the new bullet records decisions that the DD text left undecided. Step 3b correction: `tools/check_adr_preservation.py` reports ERROR for any difference in the `## Approval` section, including an added bullet, so this row's run is expected to report `section 'Approval' text changed`; that ERROR is justified in the change report by the recorded approval intent, not treated as a failure.
- The new test citation must name the module plus the test node, which is what `tools/check_adr_invariant_matrix.py` resolves; `docs/10_adr/adr_01_index.md` (Plan row 26) and `registry/manifests/invariant_coverage.yaml` (Plan row 27) carry the same row and must be updated in the same change set.
- If the record needs a ledger entry, `AAL-044` is the next free ID; the task-level form does not require one, so adding it is a choice, not a requirement.
- `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` is 59760 B against its recorded ceiling of 59859 B in `tools/_docs_size_exceptions.py:91`, so a one-clause approval bullet (well over the 99 B of headroom) fails `tools/check_docs_structure.py` until the ceiling is re-accepted with a dated comment naming the procedure. `tools/_docs_size_exceptions.py` is not a Plan target row, so re-accepting the ceiling is a `Needs confirmation` item for the maintainer.

## Compatibility considerations

- Step 3b correction: the two ADR-cited tests for this row (`tests/agent/test_tool_audit.py::TestAuditApprovalInv11` and `tests/agent/test_safety_tier_single_source.py`) are behavioral tests run by `.github/run_cited_adr_tests.py`; neither parses the Approval Record text, so an added bullet does not change their outcome. The requirement is only that the citation itself still resolves.

## Security considerations

N/A: documentation only; no permission or approval-authority behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| ADR structure and Known Deviations | `uv run python tools/check_adr_structure.py` | No finding |
| Preservation of decision and approval text | `uv run python tools/check_adr_preservation.py` | No ERROR finding |
| Cited tests still resolve | `uv run python tools/check_adr_invariant_matrix.py`, `uv run python .github/run_cited_adr_tests.py` | Pass |
| Docs gates | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_japanese.py` | Pass |

## Completion criteria

The Approval Record holds the four retention decisions with their task-level reference, the INV-21 coverage statement names a passing contract test rather than stating `Not verified`, and the ADR gates report no findings.

## Out of Scope

- The numeric retention values (configuration, not ADR decisions).
- `docs/10_adr/adr_01_index.md` and `registry/manifests/invariant_coverage.yaml`, which are Plan rows 26 and 27.
- Closing SHARED-004 or SHARED-005, which is Plan row 28 and happens only after the Phase 4 tests exist.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the Approval Record bullet for the four retention decisions | Completed | 20261203-122642 | 20261203-123756 | Gate for Plan Phase 2: no delete-path code before this entry exists (DD-27) Step 3b correction: insertion point is the end of the Approval Record bullet list (last existing bullet :427), not :406. Step 1 executed. Changed file: docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md — one approval bullet appended at the end of the Approval Record (now :428) recording the four decisions (state before age, protection order, run bounds with no default interval, fail-closed event type). Ceiling re-accepted at 60290 in tools/_docs_size_exceptions.py:91-94 with a dated comment naming this procedure (maintainer decision 2026-12-03); check_docs_structure passes at the new ceiling. |
| 2 | Update the INV-21 coverage statement with the contract test citation | Completed | 20261203-144755 | 20261203-144755 | Step 2 executed at 2026-12-03. The INV-21 coverage statement is split out of the INV-20/INV-21/INV-23 group and cites three contract test nodes. Finding folded: the statement alone is not enough, because check_adr_invariant_matrix rule 4 requires a body Automated Tests row naming INV-21 once the index row cites test files, so the change set is three edits, not two, and the added row grew the ADR to 61766 against the anticipated 60740. |
| 3 | Run the ADR gates and the docs gates | Completed | 20261203-144755 | 20261203-144755 | Step 3 re-run for the full change set. check_adr_structure and check_adr_invariant_matrix report no issues, run_cited_adr_tests passes all 129 cited tests, docs structure, quality, content policy, and the agent-domain consistency checks pass. Finding recorded: check_adr_preservation reports ERROR for the added citations and the changed Approval text, which is the expected result of an additive change approved by this procedure; the checker has no mode that accepts an added citation, so the ERROR cannot be cleared by the change set itself. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker; UNK-001 (recurrence step value) qualifies a configuration value, not this row | — | — |
| 1 | `tools/check_docs_structure.py` fails when this file grows past its recorded ceiling (59859 B, `tools/_docs_size_exceptions.py:91`); the file is 59760 B, so the approval bullet needs more than the 99 B of headroom and the ceiling must be re-accepted, and `tools/_docs_size_exceptions.py` is not a Plan target row | Yes | 20261203: maintainer decision authorizes re-accepting the ceiling with a dated comment naming this procedure |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-014` (record the retention decisions in the Approval Record before the delete path, and update INV-21 coverage after the test lands)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
