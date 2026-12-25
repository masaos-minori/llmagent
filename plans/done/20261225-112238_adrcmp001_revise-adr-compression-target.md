## Goal
- Replace the unreachable 30-40% ADR size target with a measured, checker-compliant approach: pilot the migration method of the new prompt on one bounded part of ADR-008, report the size result, and defer Phase 2 and any checker change until that result is known.

## Priority
Medium

## Scope
- **In-Scope**: reference-ize the implementation-detail clauses of the `Capacity monitoring` row of the Store Lifecycle Matrix in `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` to the per-store capacity sections of `docs/41_db/db_08_active_databases.md`; record the measured size change and the owner decisions below.
- **Out-of-Scope**: Phase 2 for other ADRs; any edit to `tools/check_adr_preservation.py` or `tools/check_adr_invariant_matrix.py`; the Verification consolidation of work 05 of the new prompt; `## Approval`, `## Known Deviations`, Invariants, test citations, Related ADRs, and Implementation References of any ADR; `memo-issue.md` (owner-owned and ignored); ADR-010 history handling.
- **Dependencies**: N/A: none. The pilot overlaps in subject with the owner's new prompt (its ADR-008 pilot); this Plan is the bounded measurement step and does not replace that prompt. Plans for the open ltm006, mcp003, and mcp004 issues touch other files.

## Background
The first prompt version (`memo-issue.md` at the repository root) required compression without changing Status, Decisions, Invariants, Approval evidence, or Known Deviations, and set Phase 1 (ADR-008 only) as a validation step before Phase 2. Phase 1 was done and committed as `47b603145` (pushed). Measured evidence (Explicit in code):

- Baseline: 20 ADR files, 485623 bytes in total; the largest are ADR-008 (46343), ADR-006 (42668), and ADR-004 (36713). Command: a per-file byte count over `docs/10_adr/adr_02_*.md`.
- ADR-008 section sizes before the change: Decision 17137 (37%), Verification 8775 (19%), Approval 4653, Invariants 3133, Known Deviations 861, Implementation References 1327.
- `tools/check_adr_preservation.py`: `_ERROR_SECTIONS = ("Known Deviations", "Approval")`, `_WARNING_SECTIONS = ("Decision", "Failure Policy", "Data Ownership and Persistence", "Invariants")`; an Invariant text change, a Related ADRs or Implementation References item change, and any added or removed `path.py::test` citation are ERRORs; the attribution of each decision-item citation (`ADR-008 DD-26`) is compared per occurrence.
- `tools/check_adr_invariant_matrix.py` requires the ADR body to record test evidence for each Invariant (an `### Automated Tests` row or equivalent).
- Reductions made in Phase 1: identical Store Lifecycle Matrix cells replaced by `same`, two duplicated test citations in Manual Review replaced by a table reference, one rejection reason pointed at DD-24. One further replacement (a cell holding `(ADR-008 DD-26)`) was reverted because the preservation checker reported an ERROR.
- Final checks on the committed state: structure, reference, invariant matrix, authority, authority generation, known-deviation sync, docs quality, content policy, docs structure, and the validation gates passed; `check_adr_preservation` reported one WARNING (Decision text changed) and no ERROR.

Verification update (issue-to-plan Step 2, adversarial check on 20261225):

- `memo-issue.md` is not an untracked repository file but an ignored one (`.gitignore:2` matches `memo*.md`; `git ls-files memo-issue.md` is empty). It is user-owned and not a repository artifact.
- The owner replaced it after this issue was filed (file time 11:18, 679 lines). The new version keeps the 30-40% target as an effort goal, but changes the method: it classifies ADR content (A: decisions and invariants, B: implementation detail, C: verification evidence, D: common management information) and migrates B to existing design documents under `docs/23_agent/`, `docs/41_db/`, and the EventBus documents, leaving references in the ADR. The Phase 1 pilot measured only duplication removal, so its 1.1% does not bound the migration method. (Explicit in code: `memo-issue.md` sections 1, 2.1, and 4.)
- The checker limits that remain valid for any method: `tools/check_adr_preservation.py` reports ERROR for a change in `## Approval`, `## Known Deviations`, an Invariant text, Related ADRs and Implementation References items, and any added or removed `path.py::test` citation; the `## Decision` section is WARNING only (a sentence-level mapping is required). `tools/check_adr_invariant_matrix.py` states that the ADR body Verification section is the canonical evidence record and the index matrix mirrors it, which conflicts with the new prompt's work 05 (turn ADR test lists into references to the matrix).
- Per-store capacity policy, owner, role, and backup-rotation detail already exist in `docs/41_db/db_08_active_databases.md` and `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`; the `Fail-Fast` rows and the WAL-before-backup rule of the ADR-008 matrix have no counterpart there (checked with `rg` on `docs/41_db/`).

Verification update (plan-to-implementation-procedure Step 3a, 20261225): Step 1 was already done by commit `698e741e6` (`docs(adr): point the ADR-008 Capacity monitoring row to db_08`, 20261225 11:42); the later commit `26b0e1d65` (Implementation Notes referenced to db_01 and db_08) is outside this Plan's scope. No implementation procedure is needed. Measurement (REQ-003, AC-4; `git show <rev>:<file> | wc -c`):

| Point | Bytes | Change |
|---|---|---|
| Before Phase 1 (`47b603145~1`) | 46343 | baseline |
| After Phase 1 (`47b603145`) | 45846 | -497 (-1.1%) |
| After this pilot (`698e741e6`) | 45766 | -80 (-0.2% of 45846) |
| HEAD (includes `26b0e1d65`) | 45734 | -609 in total (-1.3%) |

`check_adr_preservation.py --base 6165de1b1` reports no ERROR and one WARNING (`Decision` text changed, the expected sentence-level mapping notice). Every `(ADR-008 DD-26)` token of the row is kept (AC-2). The AC-3 checkers pass: structure, reference, invariant matrix, authority, `generate_adr_authority --check`, known-deviation sync, docs quality, `check_docs_content_policy --strict`, docs structure. Conclusion for the owner decision (REQ-001): duplication removal yields about 0.2% per row-level pilot, so the 30-40% target is not reachable by it; recommendation is to stop Phase 2 as duplication removal and not to relax a checker (Option C), and to treat Option B only as the new prompt's migration of class-B content to `docs/41_db/`, `docs/23_agent/`, and the EventBus documents, as a separate Plan whose size is measured per ADR. The choice among B, C, or stop remains the owner's (AC-1); this Plan performs no Phase 2 work. (Explicit in code)

## Problem
The 30-40% target cannot be met by duplication removal alone under the current rules, and the new migration method is untested and partly blocked by the Verification and Approval protections. Most of an ADR's bytes sit in sections that the checkers and `governance_01` (an ADR cleanup does not delete Approval text) protect, so the achievable reduction is only the literal duplication left between them, which was a few percent at most in the pilot. Running Phase 2 against an unreachable target would either produce a similar small gain or push implementers to weaken protected content.

## Reason for Change
Not time-sensitive, but the prompt remains in the repository root and states a target that no compliant change can reach. A decision is needed before anyone proceeds to Phase 2 or relaxes a checker to chase the number.

## Implementation Intent
Keep every normative statement and every decision-item citation (`ADR-008 DD-26`, `ADR-008 DD-10`) in the matrix cells. Remove only the clause that restates where a store's thresholds are configured, because `db_08` already owns it per store, and point to `db_08` instead. Measure the result with the repository's own checker, then let the owner decide Phase 2 (Option B) or a checker review (Option C) from the number.

## Requirements
- `REQ-001`: Record the owner decision for the target as Option D (pilot first, then decide). The owner delegated it by instructing to proceed with the recommended proposal (`memo1.md`, 20261225); the owner may still choose B, C, or stop at the Phase 2 gate.
- `REQ-002`: In the `Capacity monitoring` row of the ADR-008 Store Lifecycle Matrix, reference-ize the clauses that `db_08` already owns, without changing the capacity-policy principles of `ADR-008 DD-26`.
- `REQ-003`: Report the byte size before and after, and the result of `check_adr_preservation`, so that the owner can judge Option B or C.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify: shorten the clauses of the `Capacity monitoring` matrix row that restate per-store configuration ownership and point to `docs/41_db/db_08_active_databases.md`. | `db_08` sections `rag.sqlite`, `session.sqlite` and the other stores already carry `Capacity policy`, `Capacity behavior` and `Capacity recovery`, so the matrix row repeats them. | `REQ-002`, `REQ-003`, `AC-2`, `AC-3`, `AC-4` | Matrix row `| Capacity monitoring |` at line 83 of the ADR; `rg -n "Capacity policy" docs/41_db/db_08_active_databases.md` reports 8 hits; `_WARNING_SECTIONS` includes `Decision` in `tools/check_adr_preservation.py:107` (checked in Step 2, Step 3) | `tests/tools/test_check_adr_preservation.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/41_db/db_08_active_databases.md` | Owner of the per-store capacity policy that the ADR row will point to. | `REQ-002` |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Owner of the backup-rotation detail (not changed in this pilot). | `REQ-002` |
| `tools/check_adr_preservation.py` | Defines which ADR changes are ERROR or WARNING. | `REQ-002`, `REQ-003` |
| `tools/check_adr_invariant_matrix.py` | Defines the ADR body as the canonical evidence record. | `REQ-003` |
| `docs/00_governance/governance_01_documentation-policy.md` | ADR Change Protocol and the rule that cleanup does not delete Approval text. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The decision (Option D by delegation) is recorded in this Plan, and the owner's choice among B, C, or stop is obtained before any Phase 2 work.
- `AC-2` (`REQ-002`): Every `(ADR-008 DD-26)` token and every normative statement of the row (mandatory monitoring, configuration-managed thresholds, readiness impact) is still present; `check_adr_preservation` reports no ERROR.
- `AC-3` (`REQ-002`): `check_adr_structure`, `check_adr_reference`, `check_adr_invariant_matrix`, `check_adr_authority`, `generate_adr_authority --check`, `check_known_deviation_sync`, `check_docs_quality`, `check_docs_content_policy --strict`, and `check_docs_structure` pass.
- `AC-4` (`REQ-003`): The report states the ADR-008 size before and after in bytes and the percentage.

## Tests
- `REQ-002`: the checkers listed in `AC-3`, plus `uv run python tools/run_validation_gates.py`.
- `REQ-003`: `uv run python tools/check_adr_preservation.py` size table.
- No new test: the change is documentation-only and adds no branch.

## Documentation Impact
The ADR-008 matrix row is the only documentation change (`REQ-002`). `docs/41_db/db_08_active_databases.md` is expected to need no edit; if a clause cannot be pointed to because `db_08` lacks it, keep the clause in the ADR (no new content is added to `db_08` in this pilot).

## Assumptions
- The ADR body Verification section remains the canonical evidence record (`tools/check_adr_invariant_matrix.py`), so no test list moves in this pilot.
- `memo-issue.md` is ignored by git (`.gitignore:2`); the owner's new prompt is guidance, not a repository artifact.
- The 1.1% of the first pilot measured duplication removal only and does not bound the migration method (checked in Step 2).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner confirms Option D after seeing the pilot result, or chooses B, C, or stop. | The owner's statement after the measurement. | Step 2 of the Implementation steps asks the owner; Phase 2 is outside this Plan. | False |
| UNK-02 | Whether the new prompt's work 05 (Verification lists to references) is meant to override the ADR-body-is-canonical rule of `tools/check_adr_invariant_matrix.py`. | The owner's statement and `governance_01`. | Separate policy issue after the pilot; excluded here. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify | Low: one matrix row; links and anchors are unchanged | N/A | N/A | not applicable (rsynced) |

## Design
Path A: one target file. The row sits in the `## Decision` section, which `check_adr_preservation` treats as WARNING only (sentence-level mapping needed), so a bounded reference-ization is allowed; citation attributions are compared per occurrence, so each `(ADR-008 DD-26)` token stays. The pilot candidate row was chosen because `db_08` already owns the same per-store content, and rows without a counterpart in `db_*` (`Failure mode`, WAL-before-backup) stay in the ADR. The pilot's expected gain is small and is measured, not assumed.

## Implementation steps
1. **Phase 1: Pilot edit**
   - [ ] Reword the `Capacity monitoring` matrix row so that clauses owned by `db_08` become references, keeping the `DD-26` tokens (`REQ-002`; `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`).
2. **Phase 2: Measure and verify**
   - [ ] Run the checkers of `AC-3` and `check_adr_preservation`, and record the byte sizes before and after (`REQ-003`; `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`).
   - [ ] Present the result and ask the owner to choose Option B, C, or stop (`REQ-001`; `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Static checks | `uv run python tools/check_adr_structure.py`; `uv run python tools/check_adr_invariant_matrix.py`; `uv run python tools/check_adr_reference.py`; `uv run python tools/check_adr_preservation.py` | No findings; `check_adr_preservation` no ERROR | `check_adr_structure`, `check_adr_invariant_matrix`, `check_adr_reference` report `No issues found.` at HEAD `6165de1b1` (run at plan time); `check_adr_preservation` not run (no changed ADR) |

## Risks
- **Risk**: the reference-ization drops a normative clause → **Mitigation**: keep every normative statement and `DD-26` token (`AC-2`); revert the edit if `check_adr_preservation` reports an ERROR.
- **Risk**: the gain is under 2% and the owner reads it as failure → **Mitigation**: the Plan states the gain as a measurement for the Option B or C decision (`AC-4`), not a target.
- **Risk**: other sessions have uncommitted ADR edits → **Mitigation**: commit only the target file and verify the diff with `git diff` before staging.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pilot edit of the `Capacity monitoring` row (`docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`) | Completed | 2026-12-25 | 2026-12-25 | Done by 698e741e6 |
| 2 | Measure, verify, and ask the owner (`docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`) | Completed | 2026-12-25 | 2026-12-25 | Measured: -80 B (0.2%) for the pilot, no ERROR; owner choice B/C/stop pending, reported |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-110911_adrcmp001_revise-adr-compression-target.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-112238
- **Evidence revision**: 6165de1b1ed76a4019f3533da340061665315efe
- **Related target files**: `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Implementation Intent; ADR-008 matrix row at line 83 | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | 1, 2 | AC-2, AC-3, AC-4 | N/A | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria and Testing Expectations | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | 1, 2 | AC-2, AC-3, AC-4 | N/A | Derived from confirmed evidence |
| REQ-001 | Issue Required Changes and Unresolved Questions | N/A: verification only, no file row | 2 | AC-1 | Owner instruction in `memo1.md`, then the owner's answer at Step 2 | Explicit in issue |
