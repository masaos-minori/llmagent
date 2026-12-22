## Goal
- Bring the governance Known Issue ledger, ADR-008, and the ADR index in line with the verified state of the embedding-dimension startup check and the `session` `vec0` enablement switch: remove AGENT-001, narrow SHARED-003 and SHARED-004 to the unverified INV-21 memory-model scope.

## Priority
Medium

## Scope
- **In-Scope**: the AGENT-001, SHARED-003, and SHARED-004 entries of `docs/00_governance/governance_03_issue-and-uncertainty-management.md`; the stale `session` enablement wording in the ADR-008 INV-08 verification row and the ADR index INV-22 row; the one pinned ledger line number in `tests/tools/test_check_docs_consistency_checks.py` that the ledger edit shifts.
- **Out-of-Scope**: production code and other tests; NC-013, NC-014, and AAL-044 (stay open and unchanged); deployment to `/opt/llm/`; verifying INV-21 itself (the memory-model scope stays open); the ADR-008 Known Deviation bullets for SHARED-003 and SHARED-004 (already state the verified status, no change); the operations document (already records `embedding_dimensions`, evidence only).
- **Dependencies**: the overview001 Plan also edits ADR-008 and shares its 6 B size headroom, so the two ADR-008 edits are applied one at a time with overview001 first.
  - **Depends on**: plans/20261222-124545_overview001_store-recovery-contract-conflict.md | phase 1 | ADR-008 is edited by one change at a time and its size headroom is shared.

## Background
Verified at current source (Step 2):
- AGENT-001: `scripts/agent/startup_validation.py` defines `_check_embedding_dimensions` (`:149`), records `embedding_dimensions` (`:163` `:166`), and runs it in the runtime stage (`:241`); `config/agent.toml:138` has `memory_embed_dim`; `tests/agent/test_startup_memory_failures.py` has no skip marker and passes. The plan `plans/done/20261209-201423_test002_embedding-dimension-pins.md` is archived. The operations document line 62 already names `embedding_dimensions` in the runtime stage and its FATAL behavior (checked in Step 2).
- Deployment (the Resolution Target's last condition): `/opt/llm/scripts/agent/startup_validation.py` contains `_check_embedding_dimensions` and `/opt/llm/config/agent.toml:138` has `memory_embed_dim`; `/opt/llm/DEPLOYED_REV` is commit `5b07c77d4` (deployed 2026-12-21, not dirty). The deployed file differs from HEAD by a 4-line change, which does not remove the check (checked in Step 2; read-only inspection, nothing deployed).
- SHARED-003: `DbConfig.session_vector_enabled` (`scripts/db/config.py:57`, parsed `:256`), the branch in `scripts/db/helper.py:167`, and the vector-mode schema in `scripts/db/schema_sql.py`; `tests/db/test_session_vector_mode.py` passes. The ADR-008 Known Deviation bullet for SHARED-003 (`:376`) and `agent_11_01_memory-overview-and-modes.md:130` already say the enablement is implemented. The ledger entry still says it is unimplemented, and the ADR-008 INV-08 verification row (`:332`) and the ADR index INV-22 row (`:233`) still say it is not implemented or open (checked in Step 2).
- INV-21 memory-model scope (Episodic tables only in `session.sqlite`, recovery only from a verified backup) is recorded as open in the ADR-008 Manual Review record; no repository evidence verifies it, so SHARED-003 and SHARED-004 stay open for that scope only (checked in Step 2).
- The three evidence test files pass (23 tests) (checked in Step 2).
- Adversarial correction (plan-to-implementation-procedure Step 3a): the SHARED-003 `Observed Implementation` field also carries a stale claim, "`scripts/db/helper.py:137` sets the default `vec0` load for `rag` and `session` unconditionally", which `scripts/db/helper.py:167` (`session_vector_enabled` branch) contradicts, so that field is rewritten too. The rewrite MUST keep the `Recommended Action` sentence that names `tests/tools/test_legacy_memory_surface_inventory.py` on the same line: the pinned `_PROTECTED_DOCS_LINES` entry checks that line as historical record. The AGENT-001 block spans 20 lines (`:94` to `:113`), so the pin returns from 171 to 151 when no other line count changes.
- Adversarial correction to the Issue: it lists the ADR Known Deviations and the operations document as edit targets, but they already agree with the code; the stale text is in the ADR-008 INV-08 row and the ADR index INV-22 row. `tests/tools/test_check_docs_consistency_checks.py:233-235` pins the ledger line `171` (the SHARED-003 Recommended Action line), so any ledger edit above it shifts the pin (checked in Step 3).

## Problem
The ledger lists a resolved check and a resolved enablement switch as open, which misdirects later audits, and two ADR-side texts repeat the stale enablement claim.

## Reason for Change
The pinning tests pass today, so the ledger is stale now; later audits would start from false gaps. Not time-critical beyond that.

## Implementation Intent
Remove AGENT-001 because every resolution condition is evidenced (check, key, un-skipped pins, deployed). Rewrite SHARED-003's Title, Summary, Impact, Recommended Action, and Resolution Target to the remaining INV-21 scope, and narrow SHARED-004's dependency text. Correct the ADR-008 INV-08 row and the ADR index INV-22 row. Update the pinned line number. Keep NC-013, NC-014, and AAL-044 untouched.

## Requirements
- `REQ-001`: AGENT-001 is removed from the ledger with the evidence of every resolution condition recorded in this Plan (Design table).
- `REQ-002`: SHARED-003 states only the remaining open scope (the INV-21 memory-model scope) and no longer says the `session` `vec0` enablement switch is unimplemented.
- `REQ-003`: SHARED-004 names the INV-21 memory-model scope as its only open part without depending on the resolved enablement switch.
- `REQ-004`: The ADR-008 INV-08 verification row and the ADR index INV-22 row no longer say the `session` enablement condition is unimplemented or open, and ADR-008 does not grow beyond its 68254 B ceiling.
- `REQ-005`: The pinned ledger line number in `tests/tools/test_check_docs_consistency_checks.py` points at the SHARED-003 line after the ledger edit.
- `REQ-006`: NC-013, NC-014, and AAL-044 are unchanged, and `tools/check_issue_inventory_conformance.py`, `tools/check_known_deviation_sync.py`, and `tools/run_validation_gates.py` report no new finding.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: delete the AGENT-001 entry and narrow the SHARED-003 and SHARED-004 entries | The entries describe gaps the code no longer has | REQ-001; REQ-002; REQ-003; REQ-006; AC-1; AC-2; AC-3; AC-6 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` `#### AGENT-001` `:94`, `#### SHARED-003` `:154`, `#### SHARED-004` `:174`; `scripts/agent/startup_validation.py` `_check_embedding_dimensions`; `scripts/db/helper.py:167` (checked in Step 2) | `tests/agent/test_startup_memory_failures.py`; `tests/db/test_session_vector_mode.py` | Verified |
| `tests/tools/test_check_docs_consistency_checks.py` | Modify: update the recorded line number in `_PROTECTED_DOCS_LINES` for the governance document | Removing the AGENT-001 entry shifts the pinned SHARED-003 line | REQ-005; AC-5 | `tests/tools/test_check_docs_consistency_checks.py` `_PROTECTED_DOCS_LINES` `:233-235` (checked in Step 3) | itself | Verified |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Modify: correct the INV-08 verification row's `session` enablement wording | The row says the enablement condition is not implemented, contradicting the Known Deviation bullet | REQ-004; AC-4; AC-6 | ADR-008 `:332` (INV-08 row) versus `:376` (SHARED-003 bullet); `scripts/db/config.py:57` (checked in Step 2) | `tests/db/test_session_vector_mode.py` | Verified |
| `docs/10_adr/adr_01_index.md` | Modify: correct the INV-22 row sentence that keeps SHARED-003 open for the `vec0` enablement condition | The row repeats the stale enablement claim | REQ-004; AC-4; AC-6 | `docs/10_adr/adr_01_index.md:233` (checked in Step 2) | `tests/db/test_session_vector_mode.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/startup_validation.py` | Evidence of the embedding-dimension check; not modified | REQ-001 |
| `config/agent.toml` | Evidence of `memory_embed_dim`; not modified | REQ-001 |
| `tests/agent/test_startup_memory_failures.py` | The un-skipped pins; not modified | REQ-001 |
| `plans/done/20261209-201423_test002_embedding-dimension-pins.md` | The archived plan AGENT-001 cites; not modified | REQ-001 |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Already records the `embedding_dimensions` runtime stage; not modified | REQ-001 |
| `scripts/db/config.py` | `session_vector_enabled` definition; not modified | REQ-002 |
| `scripts/db/helper.py` | The enablement branch; not modified | REQ-002 |
| `scripts/db/schema_sql.py` | The vector-mode schema builder; not modified | REQ-002 |
| `tests/db/test_session_vector_mode.py` | Pins the enablement behavior; not modified | REQ-002 |
| `tests/tools/test_removed_memory_surface_scan.py` | Surviving evidence for the retired memory names; not modified | REQ-003 |
| `tools/_docs_size_exceptions.py` | Holds the ADR-008 ceiling 68254 B; not modified | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001): The AGENT-001 entry is absent from the ledger and the Design table records each resolution condition with its evidence.
- AC-2 (REQ-002): SHARED-003 names only the INV-21 memory-model scope as open and cites `session_vector_enabled` as implemented.
- AC-3 (REQ-003): SHARED-004 names only the INV-21 memory-model scope as open.
- AC-4 (REQ-004): ADR-008 INV-08 row and ADR index INV-22 row agree with the ledger, and ADR-008 is at most 68254 B.
- AC-5 (REQ-005): `uv run pytest tests/tools/test_check_docs_consistency_checks.py -q` passes after the ledger edit.
- AC-6 (REQ-006): NC-013, NC-014, and AAL-044 are byte-identical in `git diff`, and the gates report no new finding.

## Tests
- REQ-001, REQ-002: evidence run `uv run pytest tests/agent/test_startup_memory_failures.py tests/db/test_session_vector_mode.py tests/tools/test_removed_memory_surface_scan.py -q`.
- REQ-005: `uv run pytest tests/tools/test_check_docs_consistency_checks.py -q`.
- REQ-006: `uv run python tools/check_issue_inventory_conformance.py`, `uv run python tools/check_known_deviation_sync.py`, and `uv run python tools/run_validation_gates.py`.
- Diff-cover baseline: `N/A: no scripts/ Python target`.

## Documentation Impact
The documentation change is the ledger, the ADR-008 verification row, and the ADR index row (`docs/00_index.md` task mapping for governance and ADR). The operations document needs no change; the ADR-008 Known Deviation bullets already state the verified status.

## Assumptions
- Removing an entry is permitted by the ledger Resolution Rules only when every resolution condition is evidenced; the Design table records them for AGENT-001.
- "Deployed" for AGENT-001 is judged from the read-only presence of the check and the key under `/opt/llm/`, which is the deployment state a repository-side read can establish.
- Overlap judgment (Step 8b): ADR-008 is also a target of the overview001 Plan; the designs do not contradict (that Plan edits the dedup recovery and Audit Writer status lines, this Plan edits the INV-08 row), so the overlap is a sequencing dependency recorded in `Scope`, applied overview001 first because the two edits share the ADR-008 size headroom.
- A change that edits only the shifted line number of a protected-line list is a fallout row, not a behavior change.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the repository owner accepts the read-only `/opt/llm/` presence check as deployment evidence for AGENT-001 | The Resolution Target says "deployed"; no deploy record names the check explicitly | If the owner declines, narrow AGENT-001 to deployment verification instead of removing it | False |
| UNK-02 | Whether the INV-21 memory-model scope is verified | No test or record verifies it; the ADR-008 Manual Review records it as open | Repository owner verification; SHARED-003 and SHARED-004 stay open for it | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Medium: read by the inventory conformance, Known Deviation sync, and Needs Confirmation checks; line pins in one test | 57 | N/A | not applicable (rsynced) |
| `tests/tools/test_check_docs_consistency_checks.py` | Modify | Low: one pinned number | 6 | N/A | not applicable (rsynced) |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Modify | Medium: accepted ADR with a size ceiling | 10 | N/A | not applicable (rsynced) |
| `docs/10_adr/adr_01_index.md` | Modify | Low: one sentence in a table row | 30 | N/A | not applicable (rsynced) |

## Design
- Path B by row count (four rows); no code, interface, or schema change. Architecture, dependency, and operational analyses are `N/A: no scripts/ or config/ target changes, so no import, caller, or lock exposure`; historical analysis is the Churn column above (`git log --since=30.days`).
- AGENT-001 resolution conditions (REQ-001):

| Condition | Evidence |
|---|---|
| Memory-side key | `config/agent.toml:138` `memory_embed_dim` |
| `embedding_dimensions` startup check | `scripts/agent/startup_validation.py:149` `_check_embedding_dimensions`, recorded `:163` `:166`, run `:241` |
| Pins un-skipped | `tests/agent/test_startup_memory_failures.py`, no skip marker, passes |
| Runtime-stage exception recorded | operations document line 62 |
| Deployed under `/opt/llm/` | `/opt/llm/scripts/agent/startup_validation.py` contains `_check_embedding_dimensions`; `/opt/llm/config/agent.toml:138` (read-only, `UNK-01`) |

- Predictable fallout (Step 3): pinned ledger line `171` in `tests/tools/test_check_docs_consistency_checks.py` is a target row; ADR-008 size 68248 B against the 68254 B ceiling, so the INV-08 edit must shrink or keep size (drop the first parenthetical rather than add text); other tests that read the governance document use temporary copies (no pin); generated blocks and tool inventory not affected; skill size not applicable (no covered instruction file).
- Consumer scan: no symbol is removed in code; the `AGENT-001` identifier is referenced only in the ledger and in one test comment (`rg` in Step 3), so deleting the entry leaves no dangling reference.

## Implementation steps
1. **Phase 1: Ledger**
   - [ ] Delete the AGENT-001 entry; rewrite SHARED-003 (Title, Summary, Observed Implementation, Impact, Recommended Action, Resolution Target) and SHARED-004 to the remaining INV-21 scope; keep NC-013, NC-014, and AAL-044 untouched (REQ-001; REQ-002; REQ-003; REQ-006; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
2. **Phase 2: Pinned line**
   - [ ] Set the governance entry in `_PROTECTED_DOCS_LINES` to the new SHARED-003 line number and refresh the comment (REQ-005; `tests/tools/test_check_docs_consistency_checks.py`).
3. **Phase 3: ADR-008**
   - [ ] Correct the INV-08 row's `session` enablement wording without growing the file; apply after the overview001 ADR-008 edit (REQ-004; `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`).
4. **Phase 4: ADR index**
   - [ ] Correct the INV-22 row sentence (REQ-004; `docs/10_adr/adr_01_index.md`).
5. **Phase 5: Verification**
   - [ ] Run the three evidence test files, `tests/tools/test_check_docs_consistency_checks.py`, `tools/check_issue_inventory_conformance.py`, `tools/check_known_deviation_sync.py`, and `tools/run_validation_gates.py`; no deploy step (no `scripts/` or `config/` change) (REQ-006; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`; `tests/tools/test_check_docs_consistency_checks.py`; `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`; `docs/10_adr/adr_01_index.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Evidence tests and conformance checks | `uv run pytest tests/agent/test_startup_memory_failures.py tests/db/test_session_vector_mode.py tests/tools/test_removed_memory_surface_scan.py -q`; `uv run python tools/check_issue_inventory_conformance.py` | Pass; no new finding |
| `tests/tools/test_check_docs_consistency_checks.py` | Unit | `uv run pytest tests/tools/test_check_docs_consistency_checks.py -q` | Pass |
| ADR-008 and ADR index | Size and sync checks | `wc -c docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`; `uv run python tools/check_known_deviation_sync.py` | At most 68254 B; no new finding |
| Changed files | Static checks | `uv run python tools/run_validation_gates.py` | No new finding |

## Risks
- **Risk**: deleting the AGENT-001 entry shifts line pins other than the one found → **Mitigation**: run `tests/tools/test_check_docs_consistency_checks.py` and the gates after the edit; a failing pin becomes a Fallout amendment reported afterward.
- **Risk**: the INV-08 edit exceeds the ADR-008 size headroom, which overview001 also uses → **Mitigation**: apply after overview001; measure `wc -c`; remove the stale parenthetical instead of adding text.
- **Risk**: the `/opt/llm/` presence check overstates deployment (the deployed file differs from HEAD) → **Mitigation**: `UNK-01`; the fallback narrows AGENT-001 instead of removing it.
- **Risk**: a partly verified item is closed silently → **Mitigation**: SHARED-003 and SHARED-004 stay open for the unverified INV-21 scope, named exactly (`UNK-02`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Ledger: remove AGENT-001, narrow SHARED-003 and SHARED-004 | Completed | — | 20261222-151859 |  |
| 2 | Update the pinned ledger line number | Completed | — | 20261222-151859 |  |
| 3 | ADR-008 INV-08 row wording | Completed | — | 20261222-151859 |  |
| 4 | ADR index INV-22 row wording | Completed | — | 20261222-151859 |  |
| 5 | Evidence tests, conformance checks, validation gates | Completed | — | 20261222-151859 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-144200_01_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261222-144200_02_tests_tools_test_check_docs_consistency_checks.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261222-144200_03_docs_10_adr_adr_02_05_008_db-seven-sqlite-store-separation.md.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261222-144200_04_docs_10_adr_adr_01_index.md.md | 4,5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-113437_overview002_stale-memory-known-issues.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-125548
- **Evidence revision**: 4a4f3f3773d83731205abb726dd9044d7bb67100
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `tests/tools/test_check_docs_consistency_checks.py`, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/10_adr/adr_01_index.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; AGENT-001 at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:94`, check at `scripts/agent/startup_validation.py:149` | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Phase 1 | AC-1 | Design table; `tests/agent/test_startup_memory_failures.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; SHARED-003 at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:154`, switch at `scripts/db/helper.py:167` | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Phase 1 | AC-2 | `tests/db/test_session_vector_mode.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; SHARED-004 at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:174` | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Phase 1 | AC-3 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-004 | Required Changes; ADR-008 `:332` and ADR index `:233` versus `:376` | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/10_adr/adr_01_index.md` | Phase 3, Phase 4 | AC-4 | Validation plan row 3 | Confirmed by repository evidence |
| REQ-005 | Adversarial finding; pin at `tests/tools/test_check_docs_consistency_checks.py:233-235` | `tests/tools/test_check_docs_consistency_checks.py` | Phase 2 | AC-5 | `tests/tools/test_check_docs_consistency_checks.py` | Confirmed by repository evidence |
| REQ-006 | Constraints and Acceptance Criteria; NC-013, NC-014, AAL-044 untouched | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Phase 5 | AC-6 | Validation plan rows 1, 3, 4 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-144200 -->
