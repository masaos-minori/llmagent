## Goal
- Make the ADR-008 Known Deviations bullets for SHARED-005 and SHARED-006 and the security overview's Audit store sentence agree with the code, the configuration, and the inventory, and remove the citation of SHARED-009, which has no inventory entry, without writing an approval or settling a pending decision.

## Priority
Medium

## Scope
- **In-Scope**: rewrite the SHARED-005 and SHARED-006 bullets of ADR-008 `## Known Deviations`; remove the SHARED-009 citation from ADR-008 and the security overview; correct the security overview's Audit store sentence (Writer implemented, retention statement); report why the Known Deviation sync check did not flag the dangling ID.
- **Out-of-Scope**: ADR-001, ADR-012, and ADR-018 status text (the adrstat001 Plan); the ADR Index INV-20/21/22 cells; the comments in test files that cite SHARED-009 (follow-up once the ID is resolved); the ADR-008 size ceiling decision (the ci004 Plan, closed); deciding NC-013, NC-014, or any capacity threshold; changing `tools/check_known_deviation_sync.py`; editing the inventory (SHARED-005 already states the current state and SHARED-006 is scoped to the five non-EventBus stores).
- **Dependencies**: Coordination only, no required order: the adrstat001 Plan also states that the Audit Writer is implemented, so the wording is kept identical and the passages are different; the ci004 Plan that corrected the ADR-008 ceiling is closed.

## Background
- ADR-008 `## Known Deviations` (lines 378-379) says for SHARED-005 that "Episodic retention configuration (periods per event type) is not defined", and for SHARED-006 that `audit.sqlite` has no capacity policy "because no process opens it (SHARED-009)".
- The inventory entry SHARED-005 says the periods and defaults are approved and the keys exist, with only NC-013 (recurrence step) and NC-014 (cadence) open (`governance_03` lines 194-212); `config/agent.toml` lines 144-149 define `memory_episodic_retention_periods`, the batch size, the per-cycle bound, the importance threshold, and the recurrence step. The entry SHARED-006 is titled for the five non-EventBus stores (lines 214-232).
- The Audit Writer opens `audit.sqlite` and carries its own capacity classification (`scripts/audit_store/capacity.py`, `writer_server.py`; `docs/41_db/db_10_audit_store.md` documents it); `config/audit_writer.toml` supplies its warning and critical levels.
- SHARED-009 has no entry (Part 1 holds SHARED-003 to SHARED-006). It is cited in ADR-008 line 379, in `security_01` line 125, and in comments of six test files; the test comments describe it as the record that the Audit Writer and `audit.sqlite` are not implemented. The Writer is now implemented, so the ID names a resolved item, and the Current-Specification-Only Policy keeps no resolved items in active documents.
- `security_01` line 125 also says nothing deletes audit rows; `scripts/audit_store/retention.py` and the `purge` maintenance command exist.
- `uv run python -m tools.check_known_deviation_sync` exits 0 although SHARED-009 is cited: its reference scan is `discover_reference_docs()`, which excludes every document that `discover_canonical_docs()` returns, and that function returns 179 files (the whole corpus, `security_01` included), leaving 2 files scanned (measured in Step 2).
- ADR-008 is 68132 bytes, equal to its per-file ceiling in `tools/_docs_size_exceptions.py` (the Issue cited 66597, a value the ci004 Plan corrected on 2026-12-11). Corrected 20261212: the rewritten bullets carrying the REQ-001 and REQ-002 statements measure 193 and 287 bytes against the 107 and 254 bytes they replace, so the file grows by 119 bytes and byte neutrality is infeasible (measured); the growth is covered by an owner-approved per-file ceiling exception recorded in `tools/_docs_size_exceptions.py` (new target row 3), following the auditops003 and ci004 precedents.

## Problem
A reader of ADR-008 learns that retention periods are undefined and that the audit store cannot have a capacity policy, both untrue, and follows a reference to an inventory entry that does not exist. The checker meant to catch dangling and stale references reports success.

## Reason for Change
The inventory and the ADR Known Deviations drive what an implementer treats as undecided. A wrong "not defined" can send someone to design configuration that exists. Nothing fails, so the priority is Medium.

## Implementation Intent
State the current state in each place: the retention periods are approved and configured with only NC-013 and NC-014 open, the audit store has its own capacity model owned by the Writer, and the Writer is implemented. Treat SHARED-009 as a stale reference to a resolved item: remove the citation rather than invent an inventory entry (recommended). Make the Known Deviations edit only after the owner's approval is recorded in the change report, keep every pending decision pending, and cover the measured 119-byte growth with an owner-approved per-file ceiling exception (corrected 20261212; row 3).

## Requirements
- `REQ-001`: The ADR-008 SHARED-005 bullet MUST state that the retention periods and defaults are approved and configured (`config/agent.toml`) and that only the recurrence step (NC-013) and the execution cadence (NC-014) are open.
- `REQ-002`: The ADR-008 SHARED-006 bullet MUST state that the capacity policy covers the five non-EventBus stores and that `audit.sqlite` has its own capacity classification owned by the Audit Writer (`scripts/audit_store/capacity.py`, db_10), keep the statement that the numeric thresholds of the five stores remain unconfirmed, and cite no ID without an inventory entry.
- `REQ-003`: The `security_01` Audit store sentence MUST state that the Audit Writer is implemented, in wording identical to the adrstat001 Plan's, and MUST NOT cite SHARED-009.
- `REQ-004`: The `security_01` sentence about retention MUST match the code: an audit maintenance surface with a purge path exists, and the statement stays only as far as it holds.
- `REQ-005`: ADR-008 MUST stay at or below its owner-approved per-file ceiling, and the 119-byte growth MUST be recorded as the new ceiling in `tools/_docs_size_exceptions.py` with the dated comment the governance_04 per-file-exceptions rule requires (corrected 20261212: compression under 68132 is infeasible); no approval is written or inferred, no pending item (NC-013, NC-014, AAL-044) changes state, and the `## Approval`, invariants, and decisions are unchanged.
- `REQ-006`: The change report MUST state the cause of the Known Deviation sync check's silence on the dangling ID, without changing the checker.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Rewrite the SHARED-005 and SHARED-006 Known Deviations bullets to the current state, citing only IDs that have an inventory entry; the measured 119-byte growth is accepted through the row 3 ceiling exception | Line 378 says the retention configuration is not defined and line 379 says no process opens `audit.sqlite` and cites SHARED-009, which has no inventory entry | REQ-001, REQ-002, REQ-005; AC-1, AC-2, AC-4 | Lines 378-379 of the ADR; `config/agent.toml` lines 144-149; SHARED-005 and SHARED-006 entries (`governance_03` lines 194-232); `rg "^#### SHARED-"` lists only SHARED-003 to SHARED-006; size is 68132 bytes, equal to its recorded per-file ceiling (`tools/_docs_size_exceptions.py`) (checked in Steps 2 and 3; re-measured 20261212 with the bullet wording cost) | N/A: documentation-only; checkers listed in Validation plan | Verified |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Correct the Audit store sentence: the Writer is implemented, the SHARED-009 citation is removed, and the retention statement matches the audit maintenance surface | Line 125 says the Writer process is not implemented yet (SHARED-009) and that nothing deletes audit rows | REQ-003, REQ-004; AC-1, AC-2, AC-3 | Line 125 of the document; `scripts/audit_store/writer_main.py`, `scripts/audit_store/retention.py`, and the `purge` maintenance reply in `scripts/audit_store/maintenance_cli.py` (checked in Step 2) | N/A: documentation-only; checkers listed in Validation plan | Verified |
| `tools/_docs_size_exceptions.py` | Raise the recorded ADR-008 ceiling from 68132 to the rewritten file's measured size, with a dated comment naming this procedure and the owner-approved per-file exceptions rule of governance_04 (row appended by the 20261212 correction; lands in the same commit as row 1) | The rewritten bullets measure 193 and 287 bytes against 107 and 254, so the file cannot stay at or below 68132 | REQ-005; AC-4 | `wc -c` measures 68132 (20261212); the comment history in `tools/_docs_size_exceptions.py` records the auditops003 (20261208-075108_30) and ci004 (20261210-230250_02) owner-approved ceiling precedents | N/A: value record only; `check_docs_structure.py` and `check_module_size.py` re-run | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks.
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | The inventory: SHARED-005 already states the current retention state and SHARED-006 is titled for the five non-EventBus stores; read to keep the ADR bullets in agreement, never edited | REQ-001, REQ-002 |
| `config/agent.toml` | Defines `memory_episodic_retention_periods` and the batch, per-cycle, threshold, and recurrence keys | REQ-001 |
| `docs/41_db/db_10_audit_store.md` | Canonical source for the audit store's capacity classification and Writer status | REQ-002, REQ-003 |
| `scripts/audit_store/capacity.py` | Confirms the audit store has its own capacity classification | REQ-002 |
| `scripts/audit_store/retention.py` | Confirms an audit retention path exists, so "nothing deletes audit rows" is stale | REQ-004 |
| `tools/check_known_deviation_sync.py` | Read to explain why a dangling ID passes; not edited | REQ-006 |
| `tools/_docs_size_exceptions.py` | Holds the per-file ceiling of the ADR (68132); read to measure, never edited | REQ-005 |

## Acceptance Criteria
- AC-1 (REQ-001 to REQ-004): no document states that the retention periods are undefined or that no process opens `audit.sqlite`; no document states the Writer is not implemented.
- AC-2 (REQ-001 to REQ-003): every active-specification `SHARED-NNN` citation under `docs/` has an inventory entry; `SHARED-009` is cited nowhere under `docs/`. Note (added 20261212): the range `SHARED-003 to SHARED-007` inside the protected 2026-11-24 Design Decision Approval record (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` line 422) names an ID with no inventory entry; the approval record is protected historical text and stays unchanged, so AC-2 scopes to active-specification citations (the Known Deviations bullets and `security_01`).
- AC-3 (REQ-003, REQ-004): the two documents agree with `config/agent.toml`, `scripts/audit_store/`, and the inventory entries.
- AC-4 (REQ-005): `uv run python -m tools.check_known_deviation_sync`, `check_adr_reference.py`, `check_adr_structure.py`, `check_docs_content_policy.py --strict`, and `uv run python tools/run_validation_gates.py` report no new finding; `check_adr_preservation.py` reports only the intended change to `## Known Deviations`; `wc -c` of the ADR is at most the new recorded ceiling in `tools/_docs_size_exceptions.py` (68251 expected; corrected 20261212).
- AC-5 (REQ-006): the change report names the cause of the sync check's silence.

## Tests
- Documentation consistency checks only (no behavior change): the checkers of AC-4, recorded with commands and exit codes (REQ-005).
- Manual comparison of each rewritten statement with `config/agent.toml`, `scripts/audit_store/capacity.py`, and `scripts/audit_store/retention.py` (REQ-001 to REQ-004).
- `rg SHARED-009 docs` returns no match (REQ-003).

## Documentation Impact
The two documents above change, stating current state and the open decisions only (REQ-001 to REQ-004). The target documents are located through `docs/00_index.md`'s "Document References by Task" table. No new inventory of keys or functions is added.

## Assumptions
- SHARED-009 is a resolved item (the Writer is implemented), so the citation is removed instead of adding an inventory entry; the inventory does not need an entry for a resolved item.
- The inventory entry SHARED-005 already states the current state and SHARED-006 is scoped to the five non-EventBus stores, so `governance_03` needs no edit (a read-only reference). The audit store's capacity policy is stated in db_10 and in the rewritten bullet instead of being added to SHARED-006.
- The Known Deviations rewording needs the owner's approval; the instruction to run this pipeline is not an approval record, so the implementation phase records the owner's approval as a statement in its change report and writes none into the ADR.
- `check_adr_preservation.py` reports an ERROR for the changed `## Known Deviations` section; that single finding is intended and accepted. The compatible overlap with the adrstat001 Plan on wording is handled by using identical Writer status wording.
- The sentence of `security_01` about the EventBus audit functions stays unchanged.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner approves the Known Deviations rewording and the removal of SHARED-009 | No owner statement for this change | Resolved 20261212: the owner's standing instruction in `memo2.md` (proceed with the recommended option for owner-confirmation items) records the approval as a statement in the procedure 20261212-202104_01 change report; nothing is written into the ADR | False |
| UNK-02 | Whether the audit store's capacity policy should be its own inventory entry or part of SHARED-006 | No decision found | This Plan keeps it out of the inventory and states it in db_10 and the bullet; a separate Issue if the owner wants an entry. Proceeded with the recommended option 20261212 per the `memo2.md` standing instruction | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Modify | Medium: ADR with protected sections; read by the ADR checkers and the sync check | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A (2 documentation files, no interface, no schema), decided in Step 3. Python quality baseline: `N/A: no Python target`.
- Target statements: SHARED-005 bullet: the retention periods and defaults are approved and configured in `config/agent.toml`; the recurrence step (NC-013) and the execution cadence (NC-014) stay open. SHARED-006 bullet: the capacity policy is implemented for the five non-EventBus stores and `audit.sqlite` has its own capacity classification owned by the Audit Writer; the numeric thresholds of the five stores remain unconfirmed (ADR-008 DD-26, INV-23). Security overview: the Audit Writer is implemented (see `docs/41_db/db_10_audit_store.md`); the store is append-only at the write path; retention and purge go through the Writer's maintenance surface.
- Size (corrected 20261212): ADR-008 is exactly at its ceiling and compression cannot fit the required statements (measured minimum growth 119 bytes: SHARED-005 193 for 107, SHARED-006 287 for 254); the implementation measures `wc -c` before and after and records the new size as the ceiling in `tools/_docs_size_exceptions.py` with the dated comment the governance_04 owner-approved exception rule requires.
- Sync check cause (REQ-006): `discover_reference_docs()` excludes every file in `discover_canonical_docs()`, which returns the whole 179-file corpus, so only 2 files are scanned; `security_01` is therefore never scanned. The checker is not changed here.
- Consumer scan: no symbol or schema changes. Predictable fallout: no tool added or removed, no covered instruction file gains text, no pinned count — not affected.

## Implementation steps
1. **Phase 1: Owner approval gate**
   - [ ] Before editing, record the owner's approval of the Known Deviations rewording as a statement in the change report (not in the ADR `## Approval` section); stop if it is missing (REQ-005; `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`)
2. **Phase 2: ADR-008 Known Deviations**
   - [ ] Rewrite the SHARED-005 and SHARED-006 bullets, measuring `wc -c` before and after, and record the new size as the ADR-008 ceiling in `tools/_docs_size_exceptions.py` with the dated comment the governance_04 exception rule requires (REQ-001, REQ-002, REQ-005; `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `tools/_docs_size_exceptions.py`; corrected 20261212)
3. **Phase 3: Security overview**
   - [ ] Correct the Audit store sentence (REQ-003, REQ-004; `docs/91_security/security_01_architecture-and-trust-boundaries.md`)
4. **Phase 4: Verification and cause report**
   - [ ] Run the checkers, the preservation check, and the validation gates, and report why `check_known_deviation_sync` did not flag the dangling ID (REQ-005, REQ-006; `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/91_security/security_01_architecture-and-trust-boundaries.md`). No file under `scripts/` or `config/` changes, so no deploy step is required.

### Release units
- Unit 1 `adr008-known-deviations`: table rows 1 and 3 (the bullets and the ceiling exception must land together; any other split leaves `check_docs_structure` red between commits).
- Unit 2 `security-audit-store`: table row 2.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Documentation consistency and size | `uv run python -m tools.check_known_deviation_sync`; `uv run python tools/check_adr_preservation.py docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`; `check_adr_reference.py`; `check_adr_structure.py`; `wc -c` | Sync check exit 0; only the intended Known Deviations finding; size at most the new recorded ceiling |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Documentation consistency | `uv run python tools/check_docs_content_policy.py --strict`; `rg SHARED-009 docs` | Exit 0; no match |
| `tools/_docs_size_exceptions.py` | Size gate consistency | `uv run python tools/check_docs_structure.py` on the ADR; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | ADR size within the new recorded ceiling; no new module-size violation |
| Both files | Gate runner | `git add -N` for new files, then `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: the Known Deviations edit is made without the owner's approval → **Mitigation**: Phase 1 is a gate; the implementation stops if the approval is missing and records it only in the change report.
- **Risk**: the rewritten bullets grow ADR-008 past its ceiling → **Mitigation**: measure before and after; compression is infeasible (measured minimum +119 bytes), so the growth lands as an owner-approved ceiling exception in `tools/_docs_size_exceptions.py` (row 3) in the same commit as the bullets.
- **Risk**: removing SHARED-009 leaves test comments that cite it → **Mitigation**: those comments are out of scope and listed for a follow-up Issue.
- **Risk**: the security wording diverges from the adrstat001 wording → **Mitigation**: copy the same Writer status sentence and check both after either lands.
- **Risk**: the preservation checker's ERROR on Known Deviations is read as lost content → **Mitigation**: it is the intended, owner-approved change; the change report maps each old statement to its new one.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Record the owner's approval statement before editing the ADR | Completed | 20261212-202104 | 20261212-202104 | approval recorded in procedure 20261212-202104_01 change report per the memo2 recommended-option standing instruction |
| 2 | Rewrite the SHARED-005 and SHARED-006 bullets in `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Completed | 20261212-203447 | 20261212-203447 | unit 1 landed; bullets 193/287 bytes, measured growth 68132->68254 (+122, 3 bytes over the corrected estimate); ceiling recorded in tools/_docs_size_exceptions.py; preservation reports only the intended Known Deviations finding |
| 3 | Correct the Audit store sentence in `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Completed | 20261212-203941 | 20261212-203941 | unit 2 landed; rg SHARED-009 docs returns no match; content policy, cdq, and all eight check_docs_consistency domains exit 0 |
| 4 | Verification and the sync-check cause report | Completed | 20261212-204431 | 20261212-204431 | REQ-006 cause: check_known_deviation_sync passes on dangling IDs because discover_reference_docs() excludes every file discover_canonical_docs() returns (re-measured 20261212: 177 canonical, 2 reference; security_01 never scanned); checker unchanged per REQ-006. run_validation_gates --full: all Pass except pytest and cited-adr-tests, which fail only on baseline-registered known reds (21 + 2 git_approval_independence) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| WI-ADRDEV-01 | 4 | Follow-up Issue (six test files still cite the removed SHARED-009 in comments) | Open | Repository owner | 20261212 |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261210-095717_adrdev001_adr008-known-deviation-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-101441
- **Evidence revision**: 4d4c0bdf526d7910dfcf1b7c123af983fdfff19c
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/91_security/security_01_architecture-and-trust-boundaries.md`, `tools/_docs_size_exceptions.py` (added by the 20261212 correction)

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes 1; Background (ADR-008 line 378) | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | 1, 2, 4 | AC-1, AC-2, AC-4 | Manual comparison with `config/agent.toml`; sync check | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes 1-2; Background (ADR-008 line 379) | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | 1, 2, 4 | AC-1, AC-2, AC-4 | Manual comparison with `scripts/audit_store/capacity.py`; sync check | Confirmed by repository evidence |
| REQ-005 | Issue Constraints 1-3; corrected 20261212 (ceiling exception) | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `tools/_docs_size_exceptions.py` | 1, 2, 4 | AC-1, AC-2, AC-4 | `check_adr_preservation.py`; `wc -c`; `check_docs_structure.py`; gates | Explicit in issue; corrected by measurement |
| REQ-003 | Issue Required Changes 2-3; Background (security_01 line 125) | `docs/91_security/security_01_architecture-and-trust-boundaries.md` | 3, 4 | AC-1, AC-2, AC-3 | `rg SHARED-009 docs`; policy check | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes 3; Unresolved Questions (retention sentence) | `docs/91_security/security_01_architecture-and-trust-boundaries.md` | 3, 4 | AC-1, AC-2, AC-3 | Manual comparison with `scripts/audit_store/retention.py` | Derived from confirmed evidence |
