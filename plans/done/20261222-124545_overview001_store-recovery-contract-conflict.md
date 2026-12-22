## Goal
- Make ADR-008, `docs/41_db/db_08_active_databases.md`, and `docs/01_overview/overview_02_files.md` agree with the inspected `mcp_dedup.sqlite` open behavior (operator-resolved refusal, not automatic empty recreation) and with the implemented Audit Writer, without touching the pending AAL-044 text.

## Priority
High

## Scope
- **In-Scope**: the `mcp_dedup.sqlite` recovery sentences in ADR-008 "Stores Outside the Platform Domains" and "Data Ownership and Persistence"; the three "Audit Writer ... not yet implemented" status phrases in ADR-008; the persistence-role sentence in db_08; the seven-store classification sentence in `overview_02_files.md`.
- **Out-of-Scope**: approving or implementing AAL-044; any change to dedup store code or the Audit Writer; the ADR-008 Recovery Policy Matrix cells and DD-22 shorthand (approved decision text, listed as a maintainer proposal in `UNK-01`); process topology and EventBus wording of the Overview; Known Issue ledger edits (the overview002 plan); `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` and `docs/41_db/db_10_audit_store.md` (verified consistent, evidence only).
- **Dependencies**: this Plan runs first. It blocks the overview003 Plan (store ownership wording first) and shares ADR-008 with the overview002 Plan, so the two ADR-008 edits are applied one at a time. No open Plan or Issue is a prerequisite.

## Background
Verified at current source (Step 2):
- Code: `scripts/shared/mcp_dedup.py` `_classify_or_create` (`:180`) classifies every open. `first_initialization` and `healthy` open; `lost`, `replaced`, `legacy_or_unverified`, and `schema_mismatch` raise `DedupStoreError` and nothing is recreated until `resolve_store` (`:433`) archives the file as `<path>.corrupt-<ts>`, rolls the generation, and refreshes the marker. `resolve_store` refuses a healthy store (checked in Step 2).
- Tests: `tests/shared/test_mcp_dedup_identity.py` `test_db_only_deletion_classifies_lost` (`:147`), `test_resolution_archives_the_old_file` (`:274`), `test_resolution_refused_for_healthy_store` (`:287`) (checked in Step 2).
- db_09 (`:89-123` start-state table, `:225` state table, `:417-429` Recovery) and db_08 ("Operator resolution runbook (mcp_dedup)") already describe the refusal and the operator archive-and-recreate; they agree with the code, so the Issue's "conflicting db_09" is the ADR side only (adversarial correction: db_08 and db_09 need no change except one db_08 sentence).
- ADR-008 sentences that assert automatic recreation: "Stores Outside the Platform Domains" `mcp_dedup.sqlite` bullet ("recreated empty on loss, corruption, or shape mismatch"), the Recovery Source bullet ("`mcp_dedup.sqlite` is recreated empty"). The Recovery Policy Matrix cells ("none (recreated empty)", "required to resolve lost/recreated state before non-retryable replay", "recreated empty; non-retryable tools are rejected until an operator resolves the state") and DD-22 ("`mcp_dedup.sqlite` is recreated empty", listed among operator preconditions) are consistent with an operator step when read as the end state, and are approved decision text (checked in Step 2).
- db_08 sets the persistence-role axis as "disposable cache for a store recreated empty on loss", which reads as automatic (checked in Step 2).
- Audit Writer: `scripts/audit_store/writer_main.py` (188 lines, `main` at `:158`) and `tests/audit_store/test_writer_main.py`, `test_writer_server.py`, `test_socket_writer.py` exist; ADR-018 states the process is implemented in `scripts/audit_store/`. ADR-008 still says "not yet implemented" in the Target components (`:155`), Target processes (`:156`), and Ownership (`:318`) lines; the 2026-12-06 amendment record (`:431`) is history and stays (checked in Step 2).
- `overview_02_files.md:120` lists four platform databases plus `mdq.sqlite`, omitting `mcp_dedup.sqlite` and `audit.sqlite` (checked in Step 2).
- AAL-044 is pending: `docs/00_governance/governance_03_issue-and-uncertainty-management.md:458` and the ADR-008 "Current Decision Approval (pending)" line (`:414`); Approver and Date not recorded (checked in Step 2).
- Predictable fallout: ADR-008 is 68248 B against the owner-approved ceiling 68254 B (`tools/_docs_size_exceptions.py`), so the ADR edits must not grow the file by more than 6 B (checked in Step 3).

## Problem
ADR-008 tells an operator that a lost dedup file is "recreated empty", while the code refuses the open and requires `resolve_store`; a reader can expect an automatic recreation that never happens, or take a manual destructive action. ADR-008 also calls the implemented Audit Writer "not yet implemented", and the Overview file page omits two of the seven stores.

## Reason for Change
The mismatch can lead to a wrong recovery action for a non-retryable tool ledger. It should be fixed before further Overview edits that cite recovery behavior.

## Implementation Intent
Keep ADR-008's disposable-ledger classification and the fail-closed rule. Reword only the two ADR-008 sentences that assert automatic recreation so they state: an identity or shape refusal stops the open, the operator archives and recreates through `resolve_store`, and non-retryable tools fail closed until then; point to db_09 for the state detail. Replace the three stale status phrases with the verified status. Align the db_08 axis definition. Let Overview classify the seven stores and link to db_08 without recovery commands.

## Requirements
- `REQ-001`: The observed `mcp_dedup.sqlite` open behavior per start state is recorded with code and test citations (Design table).
- `REQ-002`: The ADR-008 `mcp_dedup.sqlite` recovery sentences state operator-resolved refusal and fail-closed non-retryable tools, keeping the disposable-ledger classification; applied only within the approval limit of `UNK-01`.
- `REQ-003`: ADR-008 no longer says the Audit Writer is not implemented in the Target components, Target processes, and Ownership lines.
- `REQ-004`: The db_08 persistence-role sentence for a disposable cache no longer implies automatic recreation.
- `REQ-005`: `overview_02_files.md` names the seven stores by classification (four platform databases, the audit store, two non-domain stores) and links to db_08 without repeating recovery commands.
- `REQ-006`: The four AAL-044 cells, the pending approval line, and the governance AAL-044 record stay unchanged and visible; no approval or test result is fabricated.
- `REQ-007`: The changed docs pass `uv run python tools/run_validation_gates.py` with no new finding, ADR-008 stays within its 68254 B ceiling, and `tests/shared/test_mcp_dedup.py` passes as evidence.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Modify: reword the `mcp_dedup.sqlite` bullet of "Stores Outside the Platform Domains" and the Recovery Source line, and replace the three "not yet implemented" phrases | The two recovery sentences assert automatic recreation the code refuses; the status phrases are stale | REQ-002; REQ-003; REQ-006; REQ-007; AC-1; AC-2; AC-4; AC-5 | `scripts/shared/mcp_dedup.py` `_classify_or_create` `:180`, `resolve_store` `:433`; ADR-008 `:150`, `:321`, `:155`, `:156`, `:318`; `scripts/audit_store/writer_main.py` `main` `:158` (checked in Step 2) | `tests/shared/test_mcp_dedup_identity.py`; `tests/audit_store/test_writer_main.py` | Verified |
| `docs/41_db/db_08_active_databases.md` | Modify: reword the disposable-cache clause of the persistence-role axis sentence | The clause "recreated empty on loss" implies automatic recreation | REQ-004; AC-3 | `docs/41_db/db_08_active_databases.md` `:33`; runbook `:137-160` `resolve_store` (checked in Step 2) | `tests/shared/test_mcp_dedup_identity.py` | Verified |
| `docs/01_overview/overview_02_files.md` | Modify: rewrite the "Database Domains (db/)" paragraph to the seven-store classification with a db_08 link | The paragraph lists four platform databases plus `mdq.sqlite` and omits `mcp_dedup.sqlite` and `audit.sqlite` | REQ-005; AC-3 | `docs/01_overview/overview_02_files.md` `:120`; ADR-008 `:41` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_dedup.py` | Behavior source of truth for the start states and `resolve_store`; not modified | REQ-001; REQ-002 |
| `scripts/shared/mcp_dedup_schema.py` | Canonical shape and fingerprint behind `schema_mismatch`; not modified | REQ-001 |
| `scripts/mcp_servers/dispatch.py` | The dispatcher that opens the store and rejects non-retryable tools; not modified | REQ-002 |
| `tests/shared/test_mcp_dedup.py` | Evidence run named by the Issue; not modified | REQ-007 |
| `tests/shared/test_mcp_dedup_identity.py` | Pins the classification and resolution cited in the Design table; not modified | REQ-001 |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Owner of the state detail the ADR links to; verified consistent; not modified | REQ-002 |
| `docs/41_db/db_10_audit_store.md` | Owner of the Audit Writer store detail; verified consistent; not modified | REQ-003 |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | States the Writer is implemented in `scripts/audit_store/`; not modified | REQ-003 |
| `scripts/audit_store/writer_main.py` | Evidence the Writer entry point exists; not modified | REQ-003 |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Holds the AAL-044 record that must stay unchanged; not modified | REQ-006 |
| `tools/_docs_size_exceptions.py` | Holds the ADR-008 size ceiling 68254 B; not modified | REQ-007 |

## Acceptance Criteria
- AC-1 (REQ-002): ADR-008, db_08, and db_09 give one recovery description for each dedup start state: first initialization and healthy open; lost, replaced, legacy, and schema mismatch refuse the open until the operator resolves; non-retryable tools fail closed.
- AC-2 (REQ-003): No ADR-008 status line says the Audit Writer is not implemented; the 2026-12-06 amendment history line is unchanged.
- AC-3 (REQ-004; REQ-005): db_08's axis sentence implies no automatic recreation, and `overview_02_files.md` names all seven stores or links to db_08, which does.
- AC-4 (REQ-006): `git diff` shows no change to the AAL-044 cells, the pending approval line, or the governance record.
- AC-5 (REQ-007): `uv run python tools/run_validation_gates.py` reports no new finding and ADR-008 is at most 68254 B.

## Tests
- No new pytest: documentation-only (the Issue's Testing Expectations).
- REQ-007 evidence: `uv run pytest tests/shared/test_mcp_dedup.py -q`.
- REQ-007 gates: DB/ADR consistency, `tools/check_known_deviation_sync.py`, and docs structure checks through `uv run python tools/run_validation_gates.py`.
- Diff-cover baseline: `N/A: no scripts/ Python target`.

## Documentation Impact
This is the documentation change: the ADR-008 recovery and status text, db_08's axis definition, and the Overview file page (`docs/00_index.md` task mapping for DB and Overview). Responsibility split stays: db_08 and db_09 own operator detail, ADR-008 states the policy, Overview classifies and links. Any text that cannot be settled without the maintainer stays marked `Needs Confirmation` (`UNK-01`).

## Assumptions
- Reading the Recovery Policy Matrix "recreated empty" cells and DD-22 as the end state of an operator step is a judgment; the Plan leaves those approved cells unchanged and proposes their clarification to the maintainer instead.
- Implementation-status wording is not decision text: the 2026-12-06 amendment record says the same correction was made "without changing any decision text".
- Docs content policy applies (`skills/DESIGN.md` "Avoid implementation-reference duplication", "Docs content policy - remove"): contract statements and links, no repeated runbook commands.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether rewording the two ADR-008 recovery sentences (Data Ownership class) needs a maintainer approval record, and whether the matrix cells and DD-22 shorthand should be clarified too | No approval record for these sentences; the 2026-12-04 amendment lists Data Ownership entries as approved decision text | Resolved by recommendation (plan-to-implementation-procedure Step 3a, owner delegated the choice): apply REQ-002 as an alignment with approved DD-22 ("A refused file is archived and recreated by the operator"), which changes no decision (the disposable-ledger class and the fail-closed rule stay); add no approval record and no pending bullet (a pending bullet would exceed the 6 B ADR-008 size headroom and approval is never inferred); leave the matrix cells and DD-22 shorthand unchanged and report them as a maintainer proposal marked `Needs Confirmation`. The owner may veto after the commit by reverting the two sentences | False |
| UNK-02 | Whether the maintainer approves AAL-044 | Approver and Date "Not recorded" | Maintainer decision outside this Plan; the four cells stay pending | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Modify | Medium: accepted ADR with a size ceiling, indexed and checked by the ADR and DB consistency gates | 10 | N/A | not applicable (rsynced) |
| `docs/41_db/db_08_active_databases.md` | Modify | Low: one definition sentence | 19 | N/A | not applicable (rsynced) |
| `docs/01_overview/overview_02_files.md` | Modify | Low: one paragraph; not under the size gate | 0 | N/A | not applicable (rsynced) |

## Design
- Path A: three docs rows, no code, interface, or schema change. No consumer scan: no code symbol is removed or renamed; the code and tests are reference rows.
- Observed `mcp_dedup.sqlite` behavior (REQ-001; `scripts/shared/mcp_dedup.py`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`):

| Start state | Open result | Recovery | Evidence |
|---|---|---|---|
| `first_initialization` | opens, writes the identity stamp | none | `_first_initialization`; `test_creation_writes_identity_stamp_and_marker_atomically` |
| `healthy` | opens | none | `test_reopen_of_healthy_store_classifies_healthy` |
| `lost` | refused, `DedupStoreError` | operator `resolve_store` | `_classify_or_create` `:180`; `test_db_only_deletion_classifies_lost` `:147` |
| `replaced`, `legacy_or_unverified`, `schema_mismatch` | refused, `DedupStoreError` | operator `resolve_store` | `test_replaced_foreign_store_uuid_classifies_replaced`; `test_legacy_db_without_identity_classifies_legacy_or_unverified`; `test_drifted_ledger_shape_raises_typed_store_error` |

- Predictable fallout (Step 3): module size gate not affected (no `scripts/` or `tools/` file); skill size not affected (no covered instruction file); pinned counts: `tools/check_db_separation.py` and `tools/check_adr_preservation.py` hold no assertion on the changed phrases (`rg` returned none); tool inventory not affected; generated blocks not affected (no guarded block is edited). ADR-008 size: 68248 B against the 68254 B ceiling, so the edits must be size-neutral or shrinking; removing the three status phrases frees bytes and the reworded recovery sentences must stay within that budget.
- ADR-008 recovery wording is edited only in the two sentences that assert automatic behavior; approved matrix cells and DD-22 are not edited (`UNK-01`).

## Implementation steps
1. **Phase 1: ADR-008 wording**
   - [ ] Replace the three "not yet implemented" phrases with the verified status (REQ-003; `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`).
   - [ ] After `UNK-01` is answered, reword the `mcp_dedup.sqlite` bullet and the Recovery Source line to operator-resolved refusal with fail-closed non-retryable tools; leave the AAL-044 cells and pending line untouched (REQ-002; REQ-006; same file).
2. **Phase 2: db_08 definition**
   - [ ] Reword the disposable-cache clause so it matches Phase 1 (REQ-004; `docs/41_db/db_08_active_databases.md`).
3. **Phase 3: Overview classification**
   - [ ] Rewrite the "Database Domains (db/)" paragraph to the seven-store classification with a db_08 link and no recovery commands (REQ-005; `docs/01_overview/overview_02_files.md`).
4. **Phase 4: Verification**
   - [ ] Run `uv run pytest tests/shared/test_mcp_dedup.py -q`, confirm ADR-008 size is at most 68254 B, and run `uv run python tools/run_validation_gates.py` after `git add -N` of any new file; no deploy step (no `scripts/` or `config/` change) (REQ-007; `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`; `docs/41_db/db_08_active_databases.md`; `docs/01_overview/overview_02_files.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Sentence check against the Design table and `wc -c` against the ceiling | `wc -c docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | At most 68254 B; recovery and status sentences match the code |
| `docs/41_db/db_08_active_databases.md`; `docs/01_overview/overview_02_files.md` | Docs review against ADR-008 and db_09 | sentence check | One recovery description per start state; seven stores named or linked |
| Dedup store | Unit evidence | `uv run pytest tests/shared/test_mcp_dedup.py -q` | Pass |
| Changed files | Static checks | `uv run python tools/run_validation_gates.py` | No new finding |

## Risks
- **Risk**: the reworded ADR-008 sentences exceed the 6 B size headroom and trip the docs size gate → **Mitigation**: the three removed status phrases free bytes first; measure with `wc -c` before committing; a ceiling raise needs owner approval and is not part of this Plan.
- **Risk**: the Data Ownership reword is read as a decision-text change made without maintainer approval → **Mitigation**: `UNK-01` gates REQ-002; matrix cells and DD-22 stay unchanged; the fallback applies REQ-003 only.
- **Risk**: the overview002 Plan edits ADR-008 in the same window and the two edits conflict → **Mitigation**: apply the two ADR-008 edits one at a time, this Plan first; re-read the file before each edit.
- **Risk**: Overview repeats recovery detail that drifts later → **Mitigation**: the Overview paragraph only classifies and links to db_08 (`skills/DESIGN.md` "Avoid implementation-reference duplication").

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | ADR-008 status and recovery wording | Completed | — | 20261222-145258 |  |
| 2 | db_08 persistence-role sentence | Completed | — | 20261222-145258 |  |
| 3 | Overview seven-store classification | Completed | — | 20261222-145258 |  |
| 4 | Dedup test evidence, size check, validation gates | Completed | — | 20261222-145258 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-143822_01_docs_10_adr_adr_02_05_008_db-seven-sqlite-store-separation.md.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261222-143822_02_docs_41_db_db_08_active_databases.md.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261222-143822_03_docs_01_overview_overview_02_files.md.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-113436_overview001_store-recovery-contract-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-124545
- **Evidence revision**: 4a4f3f3773d83731205abb726dd9044d7bb67100
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/41_db/db_08_active_databases.md`, `docs/01_overview/overview_02_files.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; behavior at `scripts/shared/mcp_dedup.py:180` `:433`, pins in `tests/shared/test_mcp_dedup_identity.py:147` `:274` `:287` | N/A: recorded in the Design table, no file row | Phase 1 | AC-1 | Design table; `tests/shared/test_mcp_dedup_identity.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; ADR-008 `:150` `:321` versus db_09 `:89-123` `:417-429` | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Phase 1 | AC-1 | Validation plan rows 1-2 | Confirmed by repository evidence |
| REQ-003 | Required Changes; ADR-008 `:155` `:156` `:318`, `scripts/audit_store/writer_main.py:158` | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Phase 1 | AC-2 | Validation plan row 1; `tests/audit_store/test_writer_main.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; db_08 `:33` | `docs/41_db/db_08_active_databases.md` | Phase 2 | AC-3 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-005 | Required Changes; `docs/01_overview/overview_02_files.md:120` | `docs/01_overview/overview_02_files.md` | Phase 3 | AC-3 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-006 | Constraints; AAL-044 at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:458` | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Phase 1 | AC-4 | `git diff` check in Phase 4 | Explicit in issue |
| REQ-007 | Testing Expectations; ceiling in `tools/_docs_size_exceptions.py` | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Phase 4 | AC-5 | Validation plan rows 1, 3, 4; `tests/shared/test_mcp_dedup.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-143822 -->
