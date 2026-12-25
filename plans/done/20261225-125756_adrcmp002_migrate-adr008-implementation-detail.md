## Goal
- Classify the `## Decision` content of ADR-008 into the owner's classes A to D, replace the class B text that a `docs/41_db/` or `docs/23_agent/` page already states with the decision plus a reference, record what cannot move (held), and measure the size change, so that the owner can decide whether to extend the method to the other ADRs.

## Priority
Medium

## Scope
- **In-Scope**: the `### Decision Details` items and the remaining `### Store Lifecycle Matrix` cells of `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`: a classification table, reference-ization of class B text whose content an existing design page already owns, a held list, and a size report.
- **Out-of-Scope**: any edit of a design page (the pages are read only here; a class B item whose owner page lacks the content stays in the ADR and is held); the other 19 ADRs; ADR-010 history; ADR-011; Verification consolidation (owner work 05) and any checker change (Option C); `## Approval`, `## Known Deviations`, Invariants, Related ADRs, Implementation References, and test citations; application code, tests, schema, configuration values; `memo-issue.md`.
- **Dependencies**: N/A: none. The measured first step is the archived ADR-008 pilot plan (adrcmp001), which is complete; no open plan targets the ADR-008 file (`uv run python tools/check_plan_target_overlaps.py` lists none).

## Background
- The owner's prompt (`memo-issue.md`, ignored by git via `.gitignore:2`, user-owned) sets a 30-40% size goal as an effort target and ranks decision integrity above it. It lists ADR-008 as the pilot (its section 8 Step 2).
- The duplication-removal pilots measured 497 B (1.1%, `47b603145`) and 80 B (0.2%, `698e741e6`) on ADR-008; the owner chose Option B (migration, as a separate Plan) after that measurement.
- Current ADR-008 size is 45734 B (`wc -c`); section sizes: Decision 16791 (Store Lifecycle Matrix 6880, Decision Details 6822, Stores Outside the Platform Domains 1736), Verification 8630, Approval 4653, Invariants 3133.
- Protections that bound any method (`tools/check_adr_preservation.py`): ERROR for a change in `## Approval`, `## Known Deviations`, an Invariant text, Related ADRs, Implementation References, and any added or removed `path.py::test` citation; `## Decision` is WARNING only and needs a sentence-level mapping (`--expect-change` with `--reason` records a justified change).
- `tools/check_adr_invariant_matrix.py` treats the ADR Verification section as the canonical evidence record, so the owner prompt's work 05 (Verification lists to references) conflicts with it and is excluded here.
- The `docs/41_db/` pages exist: `db_01` to `db_10` (`ls docs/41_db/`); `db_08` already holds per-store `Capacity policy`, `Capacity behavior`, `Capacity recovery`.

## Problem
The `## Decision` section is 37% of ADR-008, and its `### Decision Details` (6822 B) and matrix cells mix decisions with implementation detail that the DB design documents may already own. Without a per-item classification, no one can tell which text can leave the ADR without losing a decision, so the size cannot be reduced safely.

## Reason for Change
The owner asked for the migration method after the pilots showed that duplication removal reaches about 1%. A bounded first step on ADR-008 gives a measured result before the method is applied to the other 19 ADRs.

## Implementation Intent
Classify first, edit second. For each `### Decision Details` item (DD-01 to DD-13, DD-23 to DD-28) decide A (decision or invariant, keep), B (implementation detail), C (verification evidence), or D (common management information). Replace only class B text whose content a design page already states, keeping every normative condition, prohibition, and `ADR-008 DD-NN` attribution in the ADR and adding a link. A class B item without an owner page, or with an unclear owner, is held and stays. No design page is edited, so no design content is added or duplicated.

## Requirements
- `REQ-001`: A classification table (item, class, owner page and section, action keep/reference/hold, reason) covers every Decision Details item of ADR-008 and the remaining matrix cells.
- `REQ-002`: Each class B item whose owner page already states the content is shortened to its normative condition plus a reference; the decision meaning, Decision IDs, and `(ADR-008 DD-NN)` attributions are unchanged, and no design page changes.
- `REQ-003`: The size before and after (bytes, percent) and the `check_adr_preservation` result are reported, with the held items, so that the owner can decide the next step.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify: reference-ize class B text in `### Decision Details` (DD-09 first) and the remaining matrix cells where an existing design page already owns the content. | `## Decision` is 16791 B of 45734 B; DD-09 restates the vector schema modes that `db_08` states (`episodic_events_vec` exists only while `session_vector_enabled` is true; a database of the other mode is refused by the schema fingerprint). | `REQ-001`, `REQ-002`, `REQ-003`, `AC-1`, `AC-2`, `AC-3`, `AC-4` | `### Decision Details` has DD-01 to DD-13 and DD-23 to DD-28; `rg -n "session_vector_enabled" docs/41_db/` finds `db_01` and `db_08`; `_WARNING_SECTIONS` includes `Decision` (`tools/check_adr_preservation.py`) (checked in Step 3). | `tests/tools/test_check_adr_preservation.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/41_db/db_08_active_databases.md` | Owner of per-store schema modes and capacity policy; the reference target for DD-09 and DD-26. | `REQ-001`, `REQ-002` |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | States `session_vector_enabled` and the sqlite-vec load rule. | `REQ-001`, `REQ-002` |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Backup, rotation, and schema fingerprint detail for DD-10. | `REQ-001` |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Recovery detail, `retention_participants`, `dlq_outbox` for DD-04. | `REQ-001` |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Owner of the memory specification that DD-24 delegates to. | `REQ-001` |
| `config/adr_authority.toml`, `config/documentation_canonical_sources.toml` | Ownership of each kind of information. | `REQ-001` |
| `tools/check_adr_preservation.py` | ERROR and WARNING rules; `--expect-change` with `--reason`. | `REQ-002`, `REQ-003` |
| `docs/00_governance/governance_01_documentation-policy.md` | ADR Change Protocol and the rule that cleanup does not delete Approval text. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The report holds a classification row for each of DD-01 to DD-13 and DD-23 to DD-28 and for each remaining matrix row.
- `AC-2` (`REQ-002`): `git diff` shows only `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` changed, inside `## Decision`; every `ADR-008 DD-NN` token present before is still present (`rg -o "ADR-008 DD-[0-9]+"` counts equal), and `check_adr_preservation --base <rev>` reports no ERROR.
- `AC-3` (`REQ-002`): `check_adr_structure`, `check_adr_reference`, `check_adr_invariant_matrix`, `check_adr_authority`, `generate_adr_authority --check`, `check_known_deviation_sync`, `check_docs_consistency --domain db`, `check_docs_quality`, `check_docs_content_policy --strict`, `check_docs_structure`, and `run_validation_gates` pass.
- `AC-4` (`REQ-003`): The report states ADR-008 size before and after in bytes and percent, and lists each held item with its reason.

## Tests
- `REQ-002`: the checkers of `AC-3`; `uv run pytest tests/tools/test_check_adr_preservation.py -q` stays green.
- `REQ-003`: `uv run python tools/check_adr_preservation.py --base <rev> docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` size table.
- No new test: documentation-only change; no branch is added.

## Documentation Impact
The ADR-008 `## Decision` section is the only changed document (`REQ-002`). Design pages are expected to need no edit; where one lacks the content, the item is held and reported, and a follow-up Plan may add the content to that page first.

## Assumptions
- The ADR Verification section stays the canonical evidence record (`tools/check_adr_invariant_matrix.py`), so no test list moves (the owner prompt's work 05 is excluded).
- A reference to a design page replaces ADR text only when the page already states the content; this keeps the rule "no ADR text is removed before the destination is confirmed" of the owner prompt.
- Narrowing the Issue: the Issue allowed adding missing content to an existing design page; this Plan does not, because a conditional edit cannot be a frozen target row. A held item is the input for a later Plan (`tools/amend_plan.py` or a new Issue).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which Decision Details items have an owner page that already states the content, and how many bytes they free. | The per-item classification (Phase 1). | Phase 1 classifies each item with `rg` on the owner page; an item without a match is held. The gain is measured, not assumed. | False |
| UNK-02 | Whether the owner wants the method extended to the other 19 ADRs, or wants design pages extended first for held items. | The owner's statement after the size report. | Phase 2 reports the result; any extension is a separate Issue. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify | Low: `## Decision` text only; Decision IDs, anchors, and links are unchanged | N/A | N/A | not applicable (rsynced) |

## Design
Path A: one target file, no interface or schema change. The `## Decision` section is WARNING-only in `check_adr_preservation`, so a bounded reference-ization is permitted when each normative clause is kept and the attribution of each citation is unchanged; if the checker reports a changed `Decision` text it needs a sentence-level mapping, recorded in the report (or `--expect-change` with `--reason`). Item order follows risk: DD-09 first (owner page confirmed), then DD-10, DD-04, DD-24, DD-26, and the matrix cells, one commit-sized edit each, checking after every edit and reverting an edit that yields an ERROR. Items DD-05 to DD-08, DD-11 to DD-13, DD-25, and DD-27 are decisions (class A) and stay.

## Implementation steps
1. **Phase 1: Classify**
   - [ ] Classify each Decision Details item and remaining matrix row, and find its owner section with `rg` (`REQ-001`; `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`).
2. **Phase 2: Reference-ize and measure**
   - [ ] Edit one class B item at a time, run `check_adr_preservation --base <rev>` after each, and revert on an ERROR (`REQ-002`; `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`).
   - [ ] Run the `AC-3` checkers and record the sizes and held items in the report (`REQ-003`; `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Static checks | `check_adr_structure`, `check_adr_reference`, `check_adr_invariant_matrix`, `check_adr_authority`, `generate_adr_authority --check`, `check_known_deviation_sync`, `check_docs_consistency --domain db`, `check_docs_quality`, `check_docs_content_policy --strict`, `check_docs_structure` (each `uv run python tools/<name>.py`) | no findings | all report no findings at HEAD `5aa7818f3` (run at plan time) |
| the same file | Preservation | `uv run python tools/check_adr_preservation.py --base <rev> docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | no ERROR; `Decision` WARNING explained | not run (no change yet); size 45734 B |
| `tests/tools/test_check_adr_preservation.py` | Unit | `uv run pytest tests/tools/test_check_adr_preservation.py -q` | green | 48 passed (run at plan time) |

## Risks
- **Risk**: a reference replaces a normative clause → **Mitigation**: keep every normative condition and `ADR-008 DD-NN` token (`AC-2`); revert an edit on an ERROR.
- **Risk**: the gain is under 2% and is read as failure → **Mitigation**: report it as a measurement for the owner's decision (`AC-4`), as in adrcmp001.
- **Risk**: another session has uncommitted ADR edits → **Mitigation**: commit only the target file and check `git diff` before staging.
- **Risk**: a design page changes later and the reference points to removed content → **Mitigation**: references name the page and section, and `check_adr_reference` and `check_docs_consistency --domain db` run after the edit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Classify Decision Details items and matrix rows (`docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`) | Completed | — | 20261225-141320 |  |
| 2 | Reference-ize class B items, verify, and report sizes (`docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`) | Completed | — | 20261225-141320 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-141028_1_docs_10_adr_adr_02_05_008_db-sqlite-store-separation.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-125714_adrcmp002_migrate-adr008-implementation-detail.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-125756
- **Evidence revision**: 5aa7818f3538ba8dc5fcae69832ed51293e658cc
- **Related target files**: `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (classify) and Acceptance Criteria | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_check_adr_preservation.py` |Explicit in issue |
| REQ-002 | Issue Implementation Intent and Constraints; ADR-008 Decision Details (checked in Step 3) | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_check_adr_preservation.py` |Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (size report) and Acceptance Criteria | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_check_adr_preservation.py` |Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-141028 -->
