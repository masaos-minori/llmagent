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
- Add one approval bullet under `### Approval Record` (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:406`) in the existing `**Current Decision Approval (2026-12-02)**` style, naming the four decisions in the same one-clause form as the neighbouring bullets.
- Update the INV-21 coverage statement at `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:361` from `Not verified` to the contract test citation, after that test lands.

### Method
Two additive edits in one change set: one Approval Record bullet, one coverage statement. No Decision Detail, invariant wording, Known Deviations entry, or Recovery Policy Matrix column changes.

### Details

- The existing DD-23 to DD-27 block (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:139-143`) is not rewritten: the new bullet records decisions that the DD text left undecided, and `tools/check_adr_preservation.py` reports ERROR when decision or approval text is reworded without intent.
- The new test citation must name the module plus the test node, which is what `tools/check_adr_invariant_matrix.py` resolves; `docs/10_adr/adr_01_index.md` (Plan row 26) and `registry/manifests/invariant_coverage.yaml` (Plan row 27) carry the same row and must be updated in the same change set.
- If the record needs a ledger entry, `AAL-044` is the next free ID; the task-level form does not require one, so adding it is a choice, not a requirement.
- `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` is at its recorded size ceiling, 59859 B, in `tools/_docs_size_exceptions.py:91`, and the ceiling equals the current file size, so any added text fails `tools/check_docs_structure.py` until the ceiling is re-accepted with a dated comment naming the procedure. `tools/_docs_size_exceptions.py` is not a Plan target row, so re-accepting the ceiling is a `Needs confirmation` item for the maintainer.

## Compatibility considerations

- `tests/agent/test_tool_audit.py::TestAuditApprovalInv11` reads the Approval Record text; the added bullet must keep the entry shape that test parses (`tests/agent/test_safety_tier_single_source.py` is the other ADR-cited test for this row).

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
| 1 | Add the Approval Record bullet for the four retention decisions | Pending | — | — | Gate for Plan Phase 2: no delete-path code before this entry exists (DD-27) |
| 2 | Update the INV-21 coverage statement with the contract test citation | Pending | — | — | Runs after `tests/db/test_episodic_retention.py` (Plan row 21) passes; same change set as Plan rows 26 and 27 |
| 3 | Run the ADR gates and the docs gates | Pending | — | — | `check_adr_structure.py`, `check_adr_preservation.py`, `check_adr_invariant_matrix.py`, `run_cited_adr_tests.py`, docs gates |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker; UNK-001 (recurrence step value) qualifies a configuration value, not this row | — | — |
| 1 | `tools/check_docs_structure.py` fails when this file grows past its recorded ceiling (59859 B, `tools/_docs_size_exceptions.py:91`); the ceiling equals the current size, so the approval bullet requires the ceiling to be re-accepted, and `tools/_docs_size_exceptions.py` is not a Plan target row | No | — |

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
