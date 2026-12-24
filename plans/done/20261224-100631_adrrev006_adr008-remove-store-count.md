## Goal
- Remove the numeric and ordinal store counts from ADR-008 and every active document that repeats them, defining the scope as "the stores listed in the Recovery Policy Matrix", and record the change in ADR-008 as a pending amendment.

## Priority
Medium

## Scope
- **In-Scope**: count wording in the ADR-008 title, H1, Summary, DD-25, DD-26, INV-19, and the verification table; the same wording in the ADR index, the ADR guide, ADR-004, ADR-006, ADR-018, `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `docs/01_overview/overview_02_files.md`, and the docstring of `tools/check_db_separation.py`; one pending bullet and ledger entry.
- **Out-of-Scope**: which stores exist; Approval Record history (lines recording the 2026-11-24, 2026-12-03 and 2026-12-04 approvals keep their wording); archived `plans/done`, `issues/done`, `implementations/done`; the enumerated "four platform databases" wording (UNK-01).
- **Dependencies**: runs after the plan that resolves the ADR-008 pending approvals and backup wording (same file); see the `Depends on` bullet.
  - **Depends on**: plans/20261224-100244_adrrev003_owner-approval-aal-backup.md | phase all | both Plans edit `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` and the ledger; this one starts after the approvals and the backup wording are settled.

## Background
- The file was renamed to `adr_02_05_008_db-sqlite-store-separation.md` so the name no longer carries a count; the title still says "Seven SQLite Stores".
- Occurrences found with `rg -n -i "\bseven\b|fifth|seventh|sixth|\bsix\b" docs` and `rg -n -i "seven|six-store" tools`: ADR-008 (title, H1, Summary, DD-25, DD-26, INV-19, verification table "the six configured store paths"), `adr_01_index.md` (ADR list row, INV-19 row), `adr_00_document-guide.md`, ADR-004 (Related ADRs line), ADR-006 (constraint line and Related ADRs line), ADR-018 ("a seventh SQLite store"), `db_08` (link text), `db_09`, `overview_02_files.md`, and `tools/check_db_separation.py` docstring ("six-store").
- The ordinal claim of the issue is refuted: ADR-008 says audit is "the fifth platform domain" (a domain count) and ADR-018 says "a seventh SQLite store" (a store count); they count different things.
- No test pins the count (`rg -n -i "seven|six-store" tests/db tests/tools` finds no store-count assertion); no tool compares the ADR title with the index text.
- The 2026-12-03 and 2026-12-04 approvals cover the seven-store scope including the title, so the count is approved decision text.

## Problem
Every store addition or removal makes the title and decisions inconsistent again, which is why the file name was changed.

## Reason for Change
Same reason as the rename; the remaining occurrences keep the maintenance hazard alive.

## Implementation Intent
Define the scope as the stores listed in the Recovery Policy Matrix and delete every count and ordinal that totals them. Record the change in ADR-008 as a pending amendment (title and decision wording are approved text), keep Approval Record history unchanged, and align the non-ADR documents in the same change. The code change is a docstring only.

## Requirements
- `REQ-001`: ADR-008 contains no total store count or ordinal in the title, H1, Summary, DD-25, DD-26, INV-19, or the verification table, outside Approval Record history, and carries a pending bullet with a ledger entry.
- `REQ-002`: The ADR index, the ADR guide, ADR-004, ADR-006, and ADR-018 use the count-free wording.
- `REQ-003`: `db_08`, `db_09`, `overview_02_files.md`, and the `check_db_separation.py` docstring use the count-free wording.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify the count wording and add the pending bullet. | The count is the maintenance hazard and approved text. | `REQ-001`, `AC-1` | Lines near 2, 26, 41, 142, 143, 284, 331 carry the count (checked in Step 3) | N/A: documentation | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify the ledger by adding one entry (next free `AAL-NNN`). | A pending bullet must cite a ledger entry (Part 5). | `REQ-001`, `AC-1` | Part 5 Rules; `AAL-044` shows the layout (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_01_index.md` | Modify the ADR-008 list row title and the ADR-008 INV-19 row. | Index repeats the title and the count. | `REQ-002`, `AC-2` | Line 56 row title "Seven SQLite Stores"; line 230 "The seven stores never share" (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_00_document-guide.md` | Modify the ADR-008 guide entry label. | Guide repeats the title. | `REQ-002`, `AC-2` | Line 37 "Seven SQLite Stores: Separation and Lifecycle" (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Modify the Related ADRs line for ADR-008. | Repeats the title. | `REQ-002`, `AC-2` | Line 375 "ADR-008: Seven SQLite Stores: Separation and Lifecycle"; the 2026-12-04 bullet near 362 is history and stays (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify the constraint line and the Related ADRs line. | Repeats the count and title. | `REQ-002`, `AC-2` | Line 58 "among the seven SQLite stores"; line 374 related entry; the amendment bullet near 362 stays (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Modify the sentence "a seventh SQLite store". | Pins an ordinal. | `REQ-002`, `AC-2` | Line 56 "(a seventh SQLite store)" (checked in Step 3) | N/A: documentation | Verified |
| `docs/41_db/db_08_active_databases.md` | Modify the ADR-008 link text. | Repeats the title. | `REQ-003`, `AC-3` | Line 181 link text "Seven SQLite Stores" (checked in Step 3) | N/A: documentation | Verified |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify the sentence "one of the seven SQLite stores". | Pins the count. | `REQ-003`, `AC-3` | Line 41 (checked in Step 3) | N/A: documentation | Verified |
| `docs/01_overview/overview_02_files.md` | Modify the leading "Seven isolated SQLite stores". | Pins the count. | `REQ-003`, `AC-3` | Line 120 (checked in Step 3) | N/A: documentation | Verified |
| `tools/check_db_separation.py` | Modify the module docstring "six-store". | Pins a stale count. | `REQ-003`, `AC-3` | Line 2 of the docstring; the checker logic has no count assertion (checked in Step 3) | `tests/tools/test_check_db_separation.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_adr_preservation.py` | Reports changes to approval text; the Approval Record history must not change. | `REQ-001` |
| `tools/check_adr_structure.py` | Validates ADR structure and pending bullets. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n -i "seven (SQLite|stores)|the seven|six configured" docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` matches only Approval Record lines; a pending bullet cites an existing ledger entry.
- `AC-2` (`REQ-002`): `rg -n -i "seven (SQLite|stores)|seventh" docs/10_adr` matches only Approval Record history.
- `AC-3` (`REQ-003`): `rg -n -i "seven (isolated )?(SQLite|stores)|six-store" docs/41_db docs/01_overview tools` returns no match.
- `AC-4` (`REQ-001`, `REQ-002`, `REQ-003`): `uv run python tools/check_adr_structure.py`, `check_adr_authority.py`, `generate_adr_authority.py --check`, `check_db_separation.py`, `check_docs_structure.py "docs/**/*.md"`, and `run_validation_gates.py` pass.

## Tests
- Documentation and docstring change only. Run `uv run pytest tests/tools/test_check_db_separation.py -q` (checker behavior unchanged) and the checkers above.

## Documentation Impact
- All files in the target table; ADR-008's Approval Record gains a pending bullet only. Active documents must not carry history or dated measurements.

## Assumptions
- A title wording change is decision text and therefore uses the pending form (the 2026-12-03 approval names the title).
- Compatible overlap on `docs/00_governance/governance_03_issue-and-uncertainty-management.md` and `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` with the other documentation Plans: each edits different entries or lines and takes the next free `AAL-NNN` at implementation time.
- Compatible overlaps judged from the post-freeze report: the ADR index with the approvals Plan (different rows: ADR-003 INV-04 versus the ADR-008 rows), the ADR-006 file with the EventBus zero-participant Plan (different lines: Decision Detail 19 and Review Triggers versus the constraint and Related ADRs lines), and `db_09` with the dedup `edit_file` Plan (different sentences: the replay-safety criterion versus the store-count sentence).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the enumerated "four platform databases" wording in `db_01`, `db_03`, and ADR-008 should also lose its count. | No owner statement. | Owner decision at review; a follow-up issue if yes. | False |
| UNK-02 | Whether `check_adr_preservation.py` flags the title change. | Not run. | Run during implementation; use its expected-change option only as the owner approves. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify | Medium | N/A | N/A | none |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_01_index.md` | Modify | Medium | N/A | N/A | none |
| `docs/10_adr/adr_00_document-guide.md` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Modify | Low | N/A | N/A | none |
| `docs/41_db/db_08_active_databases.md` | Modify | Low | N/A | N/A | none |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify | Low | N/A | N/A | none |
| `docs/01_overview/overview_02_files.md` | Modify | Low | N/A | N/A | none |
| `tools/check_db_separation.py` | Modify | Low | N/A | N/A | none |

## Design
- Decision: define the scope by the Recovery Policy Matrix and remove counts; keep Approval Record history. Rejected: changing the numbers (recreates the hazard) and renaming the ADR title in code-only form (the title is approved text, so it uses the pending form).
- Consumer scan: the title text is repeated in the ADR index, guide, Related ADRs lines, and db_08 link text, all target rows; no code or test depends on it (`rg` above). Not affected: archived plans and issues keep the old names.
- Predictable fallout: no module size, tool inventory, or generated block is involved beyond `generate_adr_authority.py --check`; the docstring edit shortens a file.
- Persisted schema: not affected.

## Implementation steps
1. **Phase 1: ADR-008 amendment**
   - [ ] Reword the title, H1, Summary, DD-25, DD-26, INV-19, and the verification table and add the pending bullet without approval text (`REQ-001`; `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`).
   - [ ] Add the ledger entry with the next free `AAL-NNN` (`REQ-001`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
2. **Phase 2: Referencing ADR documents**
   - [ ] Update the index rows (`REQ-002`; `docs/10_adr/adr_01_index.md`).
   - [ ] Update the guide entry (`REQ-002`; `docs/10_adr/adr_00_document-guide.md`).
   - [ ] Update the Related ADRs lines and the constraint line (`REQ-002`; `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`).
3. **Phase 3: Other documents and docstring**
   - [ ] Update `db_08`, `db_09`, and the overview (`REQ-003`; `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `docs/01_overview/overview_02_files.md`).
   - [ ] Reword the module docstring (`REQ-003`; `tools/check_db_separation.py`).
4. **Phase 4: Verification**
   - [ ] Run the commands of `AC-1` to `AC-4`; no deploy step (documentation and a docstring only).

### Release units
**Unit**: count-free wording | **Phases**: 1, 2, 3 | **Reason**: the index and guide titles must match the ADR title, and the documents must agree, so a partial landing leaves mixed wording.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| ADR and doc wording | Search | `rg -n -i "seven (SQLite|stores)|seventh|six-store" docs tools` | only Approval Record history remains | Run at plan time: matches exist in 11 target files plus Approval Record history (see Background) |
| ADR structure and authority | Documentation checks | `uv run python tools/check_adr_structure.py` and `uv run python tools/generate_adr_authority.py --check` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |
| `tools/check_db_separation.py` | Unit and checker | `uv run python tools/check_db_separation.py` and `uv run pytest tests/tools -k db_separation -q` | no violations | Not run on host: no change exists at plan time; hand off to code-implementation |
| All docs | Gates | `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: the title edit is flagged by `check_adr_preservation.py` or breaks index/title matching → **Mitigation**: UNK-02; run the checkers and use the expected-change option only as the owner approves.
- **Risk**: a count survives in an unlisted file → **Mitigation**: the `rg` acceptance criteria cover `docs` and `tools` as a whole.
- **Risk**: history lines are changed by search-and-replace → **Mitigation**: the criteria require remaining matches to be Approval Record lines only, and the procedure edits by line.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | ADR-008 amendment and ledger entry | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Referencing ADR documents | Completed | 2026-12-24 | 2026-12-24 |  |
| 3 | Other documents and docstring | Completed | 2026-12-24 | 2026-12-24 |  |
| 4 | Verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-103134_01_docs_10_adr_adr_02_05_008_db-sqlite-store-separation.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-103134_02_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-103134_03_docs_10_adr_adr_01_index.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-103134_04_docs_10_adr_adr_00_document-guide.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-103134_05_docs_10_adr_adr_02_01_004_platform-environment-failure-handling-policy.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-103134_06_docs_10_adr_adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-103134_07_docs_10_adr_adr_02_01_018_platform-audit-writer-process-boundary.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-103134_08_docs_41_db_db_08_active_databases.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-103134_09_docs_41_db_db_09_mcp_dedup_and_execution_snapshot.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-103134_10_docs_01_overview_overview_02_files.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-103134_11_tools_check_db_separation.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-095254_adrrev006_adr008-remove-store-count.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-100631
- **Evidence revision**: 89741823f58c0e5b20ce0c93aadfa747bdd0e957
- **Related target files**: `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_00_document-guide.md`, `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `docs/01_overview/overview_02_files.md`, `tools/check_db_separation.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Summary, Required Changes | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | 1 | AC-1 | N/A: documentation only | Confirmed by repository evidence |
| REQ-001 | Issue Summary, Required Changes | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1 | AC-1 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Target Files, Required Changes | `docs/10_adr/adr_01_index.md` | 2 | AC-2 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Target Files, Required Changes | `docs/10_adr/adr_00_document-guide.md` | 2 | AC-2 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Target Files, Required Changes | `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | 2 | AC-2 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Target Files, Required Changes | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | 2 | AC-2 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Target Files, Required Changes | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 2 | AC-2 | N/A: documentation only | Confirmed by repository evidence |
| REQ-003 | Issue Target Files (verification result) | `docs/41_db/db_08_active_databases.md` | 3 | AC-3 | N/A: documentation only | Confirmed by repository evidence |
| REQ-003 | Issue Target Files (verification result) | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 3 | AC-3 | N/A: documentation only | Confirmed by repository evidence |
| REQ-003 | Issue Target Files (verification result) | `docs/01_overview/overview_02_files.md` | 3 | AC-3 | N/A: documentation only | Confirmed by repository evidence |
| REQ-003 | Issue Target Files (verification result) | `tools/check_db_separation.py` | 3 | AC-3 | `tests/tools/test_check_db_separation.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-103134 -->
