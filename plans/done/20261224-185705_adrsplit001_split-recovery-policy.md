## Goal
- Move ADR-008's recovery and schema-mismatch decisions into a new ADR-020 without changing their meaning, so that ADR-008 regains room under the 65536-byte structure limit and each ADR covers one subject.

## Priority
Low

## Scope
- **In-Scope**: create ADR-020; remove the moved content from ADR-008; update the authority model, the ADR index and guide; repoint every citation of the moved content in `docs/`, `scripts/`, and test comments.
- **Out-of-Scope**: any change to a recovery or schema-mismatch decision; capacity (DD-26, INV-23), retention, and Agent memory content of ADR-008; code behavior; schema changes; archived work items under `done/` directories.
- **Dependencies**: N/A: none

## Background
ADR-008 is 64663 bytes against the 65536-byte limit of `tools/check_docs_structure.py`. On 2026-12-24 it exceeded its former per-file ceiling; the Approval Record was condensed, the per-file exception removed, and three operational Matrix rows moved to `db_07` section 9.7.

## Problem
873 bytes of headroom remain. The amendments of one day added about 1.6 KB, so the next substantial amendment will fail the governance structure check again.

## Reason for Change
ADR-008 holds two subjects that change independently: store separation and lifecycle, and recovery of a damaged or mismatched store.

## Implementation Intent
A relocation, not a redesign: copy the recovery text into ADR-020 with renumbered identifiers, delete it from ADR-008, declare the retired identifiers unused, then repoint citations. The owner's approval of the split is obtained before any ADR file is edited.

## Requirements
- `REQ-001`: ADR-020 holds Decision Details DD-14 to DD-22 as DD-01 to DD-09 and Invariants INV-13 to INV-18 as INV-01 to INV-06, with unchanged meaning.
- `REQ-002`: ADR-020 holds the nine recovery rows of the matrix, the Recovery Category Glossary, and the recovery parts of Rationale, Alternatives, Consequences, Failure Policy, Data Ownership, Verification, and Review Triggers.
- `REQ-003`: ADR-008 no longer holds the moved content, declares DD-14 to DD-22 and INV-13 to INV-18 unused, keeps every other identifier unchanged, and renames its remaining table to "Store Lifecycle Matrix".
- `REQ-004`: The authority model, the ADR index, and the ADR guide register ADR-020 and assign recovery ownership to it.
- `REQ-005`: Every current citation of the moved content points to ADR-020 and its new identifier.
- `REQ-006`: The ADR, documentation, and cited-test checkers pass after the change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md` | Create ADR-020 with every required ADR heading. | Receives the recovery decisions. | `REQ-001`, `REQ-002` | `ls docs/10_adr` shows no ADR numbered 020; `tools/check_adr_structure.py` `_REQUIRED_HEADINGS` (checked in Step 3) | `tests/test_run_cited_adr_tests.py` | Verified |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Remove the moved content, declare retired identifiers, rename the matrix heading, add ADR-020 to related and Related ADRs. | Source of the move. | `REQ-003` | 64663 bytes; DD-14 to DD-22, INV-13 to INV-18, `### Recovery Policy Matrix` (checked in Step 3) | `tests/test_run_cited_adr_tests.py` | Verified |
| `config/adr_authority.toml` | Set the recovery target's primary ADR to ADR-020, add a store-separation target for ADR-008, add the ADR-008/ADR-020 edges, and narrow the ADR-008 limit texts and notes that name recovery. | The model is the source of authority. | `REQ-004` | `decision_target = "db.recovery-separation"` with `primary_adr = "ADR-008"`; lines 74, 129, 385 (checked in Step 3) | `tests/tools/test_adr_authority.py` | Verified |
| `docs/10_adr/adr_01_index.md` | Add the ADR-020 index entry and regenerate the generated blocks. | Index lists every ADR. | `REQ-004` | ADR-008 row near line 56; `db.recovery-separation` row near line 131; guarded `generate_adr_authority.py` blocks (checked in Step 3) | N/A: documentation only | Verified |
| `docs/10_adr/adr_00_document-guide.md` | Add the ADR-020 row. | Guide lists ADR files. | `REQ-004` | ADR-008 row at line 37 (checked in Step 3) | N/A: documentation only | Verified |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Repoint the schema-mismatch rule and DD-22 citations. | Cites moved content as ADR-008. | `REQ-005` | `schema-mismatch rule (ADR-008 DD-22)` at lines 76 and 204; lines 40, 122, 166, 318, 363 to 365 (checked in Step 3) | N/A: documentation only | Verified |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Repoint recovery ownership and the matrix name. | Cites moved content as ADR-008. | `REQ-005` | `Recovery Policy Matrix` at line 56; `recovery policy` at lines 68 and 368; `recovery classification` at line 294 (checked in Step 3) | N/A: documentation only | Verified |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Repoint the Decision Detail 22 citation. | Cites moved content as ADR-008. | `REQ-005` | line 61 `ADR-008 Decision Detail #22` (checked in Step 3) | N/A: documentation only | Verified |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Repoint the INV-18 citation. | Cites moved content as ADR-008. | `REQ-005` | line 105 `INV-18` (checked in Step 3) | N/A: documentation only | Verified |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | Update the matrix name in the dedup-store citation. | Cites moved content as ADR-008. | `REQ-005` | line 32 `Recovery Policy Matrix` (checked in Step 3) | N/A: documentation only | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Repoint the Decision Detail 22 citation only; Decision Detail 24 stays. | Cites moved content as ADR-008. | `REQ-005` | line 131 `#22`; line 26 `#24` (checked in Step 3) | N/A: documentation only | Verified |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Repoint the three Decision Detail 22 citations. | Cites moved content as ADR-008. | `REQ-005` | lines 38, 42, 72 (checked in Step 3) | N/A: documentation only | Verified |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Repoint the INV-18 citation. | Cites moved content as ADR-008. | `REQ-005` | line 66 `INV-18` (checked in Step 3) | N/A: documentation only | Verified |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Repoint the physical-recovery, audit-column, and schema-mismatch citations. | Cites moved content as ADR-008. | `REQ-005` | lines 71, 72, 85, 88 to 91, 137; `Decision Details #20` (checked in Step 3) | N/A: documentation only | Verified |
| `docs/41_db/db_08_active_databases.md` | Repoint the INV-14, INV-18, and recovery-classification citations. | Cites moved content as ADR-008. | `REQ-005` | lines 82 and 101 (checked in Step 3) | N/A: documentation only | Verified |
| `docs/41_db/db_10_audit_store.md` | Repoint the recovery-policy comparison. | Cites moved content as ADR-008. | `REQ-005` | line 41 `Recovery Policy Matrix` (checked in Step 3) | N/A: documentation only | Verified |
| `docs/90_deployment/deployment_01_deployment.md` | Repoint the two Decision Detail 22 citations; line 327 (separation) stays. | Cites moved content as ADR-008. | `REQ-005` | lines 351 and 360 (checked in Step 3) | N/A: documentation only | Verified |
| `docs/24_eventbus/eventbus_00_document-guide.md` | Add ADR-020 as the recovery owner. | Cites moved content as ADR-008. | `REQ-005` | lines 61 and 75 (checked in Step 3) | N/A: documentation only | Verified |
| `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` | Repoint recovery ownership and the recovery contract. | Cites moved content as ADR-008. | `REQ-005` | lines 25 and 87 (checked in Step 3) | N/A: documentation only | Verified |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Repoint recovery ownership and update the matrix name of the checkpoint citation. | Cites moved content as ADR-008. | `REQ-005` | lines 48, 195, 209 (checked in Step 3) | N/A: documentation only | Verified |
| `docs/40_shared/shared_00_document-guide.md` | Repoint the recovery policy link. | Cites moved content as ADR-008. | `REQ-005` | line 69 `ADR-008 Recovery Policy Matrix` (checked in Step 3) | N/A: documentation only | Verified |
| `scripts/db/schema_sql.py` | Repoint the ADR citation in comments or docstrings only. | Cites moved content as ADR-008. | `REQ-005` | line 90 `ADR-008 Decision Detail #22` (checked in Step 3) | `tests/db/test_create_schema.py` | Verified |
| `scripts/shared/schema_fingerprint.py` | Repoint the ADR citation in comments or docstrings only. | Cites moved content as ADR-008. | `REQ-005` | line 62 `ADR-008: the operator archives` (checked in Step 3) | `tests/db/test_session_vector_mode.py` | Verified |
| `scripts/mcp_servers/mdq/db_schema.py` | Repoint the ADR citation in comments or docstrings only. | Cites moved content as ADR-008. | `REQ-005` | lines 8 and 55, schema-mismatch refusal (checked in Step 3) | `tests/db/test_create_schema.py` | Verified |
| `scripts/shared/mcp_dedup.py` | Repoint the ADR citation in comments or docstrings only. | Cites moved content as ADR-008. | `REQ-005` | lines 437 and 486 `ADR-008 Decision 22`; lines 17 and 171 reviewed per line (checked in Step 3) | `tests/shared/test_mcp_dedup.py` | Verified |
| `scripts/db/recovery.py` | Repoint the ADR citation in comments or docstrings only. | Cites moved content as ADR-008. | `REQ-005` | line 559 `ADR-008 recovery policy` (checked in Step 3) | `tests/db/test_db_recovery.py` | Verified |
| `scripts/db/recovery_restore.py` | Repoint the ADR citation in comments or docstrings only. | Cites moved content as ADR-008. | `REQ-005` | line 11 `ADR-008 recovery policy` (checked in Step 3) | `tests/db/test_db_recovery.py` | Verified |
| `scripts/db/artifact_retention.py` | Repoint the ADR citation in comments or docstrings only. | Cites moved content as ADR-008. | `REQ-005` | line 11 `ADR-008 recovery policy` (checked in Step 3) | `tests/db/test_db_recovery.py` | Verified |
| `tests/db/test_db_recovery.py` | Repoint the ADR citation in comments or docstrings only. | Cites moved content as ADR-008. | `REQ-005` | line 391 `ADR-008 domain-policy bypass`; line 2576 (DD-09, DD-24) stays (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_01_documentation-policy.md` | ADR identifier, status, and approval rules | ADR-020, `REQ-003` |
| `tools/check_adr_structure.py` | Required headings and identifier checks | ADR-020 |
| `tools/check_docs_structure.py` | Size limit `MAX_SIZE` | ADR-008 |
| `tools/generate_adr_authority.py` | Regenerates the index blocks | `REQ-004` |
| `tools/check_adr_preservation.py` | Reports content lost by a move | `REQ-001` |
| `tests/test_run_cited_adr_tests.py` | Pinned count of cited test ids (143); a move must not change it | `REQ-006` |
| `tools/check_db_separation.py` | Cites ADR-008 INV-01 to INV-05 and INV-08, which stay | `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): ADR-020 contains DD-01 to DD-09 and INV-01 to INV-06 whose text equals the former items apart from identifiers.
- `AC-2` (`REQ-002`): ADR-020 contains the nine moved matrix rows with the seven store columns and cell text unchanged apart from identifiers.
- `AC-3` (`REQ-003`): `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` is below 56000 bytes and contains no DD-14 to DD-22 or INV-13 to INV-18 item.
- `AC-4` (`REQ-004`): `tools/check_adr_authority.py` reports no finding with ADR-020 as the recovery owner.
- `AC-5` (`REQ-005`): A search for the moved identifiers attributed to ADR-008 in `docs/`, `scripts/`, and `tests/` returns only the unused-identifier declarations.
- `AC-6` (`REQ-006`): All commands of the Validation plan pass and the cited-test count stays 143.

## Tests
- `REQ-006`: run the existing cited-test count test; no new test is needed because no code behavior changes.
- `REQ-001`, `REQ-002`: compare the moved text against the previous revision of ADR-008 with `tools/check_adr_preservation.py` and a normalized line diff.

## Documentation Impact
Required: the change is documentation (ADR-008, ADR-020, the index and guide, and the citing documents listed in `Implementation Target Files`). Drives: `REQ-001` to `REQ-005`.

## Assumptions
- Overlap with the eventbus001 SSE generator coverage plan on the EventBus configuration document is compatible: it edits line 60, this Plan edits lines 48, 195, and 209.
- Implementation also updated `tools/check_config_comment_length.py`, which is not a target row: it records the line number of a comment block in `config/adr_authority.toml` that the new entries moved from 132 to 138.
- Implementation also added Reference edges between ADR-018 and ADR-020, which the front matter cross-check requires.
- The number 020 stays free until implementation; re-check `docs/10_adr/` first.
- Changing only an ADR identifier or link in another Accepted ADR is an evidence edit that needs no new approval (governance_01).
- ADR-020 is written as `Accepted` in the same change, with the owner's approval recorded, because a `Proposed` ADR is not a current decision authority (governance_01).
- The `ADR-008` citations that concern separation, checkpoint-before-backup, vector schema mode, capacity, and store inventory stay.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Resolved: the owner approved moving these decisions into ADR-020 on 2026-12-24. | None. | Record this approval in the Approval Record of ADR-008 and ADR-020 during implementation. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md` | Create | High | N/A (new) | N/A (new) | not applicable (rsynced) |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify | High | 8 | High (100% single author) | not applicable (rsynced) |
| `config/adr_authority.toml` | Modify | High | 3 | High (100% single author) | not applicable (deploy.sh does not copy this file) |
| `docs/10_adr/adr_01_index.md` | Modify | Low | 34 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_00_document-guide.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify | Low | 16 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | Modify | Low | 15 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low | 13 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify | Low | 19 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_08_active_databases.md` | Modify | Low | 22 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_10_audit_store.md` | Modify | Low | 18 | High (100% single author) | not applicable (rsynced) |
| `docs/90_deployment/deployment_01_deployment.md` | Modify | Low | 15 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_00_document-guide.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_00_document-guide.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/schema_sql.py` | Modify | Low | 7 | High (97% single author) | not applicable (rsynced) |
| `scripts/shared/schema_fingerprint.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/db_schema.py` | Modify | Low | 2 | High (92% single author) | not applicable (rsynced) |
| `scripts/shared/mcp_dedup.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/recovery.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/recovery_restore.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/artifact_retention.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_db_recovery.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |

## Design
- **Split boundary**: ADR-008 keeps separation, ownership, backup, checkpoint, retention, capacity, Agent memory, and the stores outside the platform domains. ADR-020 owns physical recovery, restore, and the schema-mismatch rule.
- **Identifier map**: DD-14..DD-22 become ADR-020 DD-01..DD-09; INV-13..INV-18 become ADR-020 INV-01..INV-06. ADR-008 keeps the list numbers of its remaining items and adds one `DD-NN is not used.` and `INV-NN is not used.` line per retired identifier in the form `tools/check_adr_structure.py` accepts.
- **Matrices**: ADR-020 owns the "Recovery Policy Matrix" (same seven columns; rows: supported recovery source, automatic restore, manual restore, operator approval requirement, physical integrity verification, rollback condition, restore sidecar handling, data-loss disclosure requirement, schema-mismatch rule). Cells that read "not applicable" are carried as they are. ADR-008's remaining table is renamed "Store Lifecycle Matrix", and its Summary, INV-19, and Deletion Rule name the new table or ADR-020.
- **Related sections**: Alternatives D and E, Rationale 4, the recovery bullets of Failure Policy, and the recovery Verification rows move. A rationale sentence that serves both subjects stays in ADR-008, and ADR-020 states its own.
- **Authority**: the existing `db.recovery-separation` target is split: a recovery target owned by ADR-020 and a store-separation target owned by ADR-008. ADR-006 stays a supplemental ADR of recovery for EventBus retention and DLQ state.
- **Size**: the moved items and rows measure about 12 KB, so ADR-008 is expected near 52 KB before glossary-adjacent prose.
- **Consumer scan**: citations were found with `git grep` for `ADR-008` and `adr_02_05_008` and classified per line; separation-only citations are not affected.
- **Persisted schema**: not affected; `scripts/db/schema_sql.py` changes a comment only.
- **Quality baseline**: `diff-cover` not run at plan time (clean tree, empty diff); the `scripts/` rows change comments only and add no measurable lines.

## Implementation steps
1. **Phase 1: Approve and create ADR-020**
   - [ ] Confirm the owner approval of 2026-12-24 recorded in UNK-01 before editing (`REQ-001`).
   - [ ] Create `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md` from the ADR-008 recovery content (`REQ-001`, `REQ-002`).
2. **Phase 2: Reduce ADR-008**
   - [ ] Remove the moved content from `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, declare the retired identifiers, and rename the matrix (`REQ-003`).
3. **Phase 3: Register ADR-020**
   - [ ] Update `config/adr_authority.toml` (`REQ-004`).
   - [ ] Edit `docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_00_document-guide.md`, including the generated index blocks (`REQ-004`).
4. **Phase 4: Repoint documentation citations**
   - [ ] Replace the citations in `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_10_audit_store.md`, `docs/90_deployment/deployment_01_deployment.md`, `docs/24_eventbus/eventbus_00_document-guide.md`, `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`, `docs/40_shared/shared_00_document-guide.md` (`REQ-005`).
5. **Phase 5: Repoint code and test comments**
   - [ ] Replace the citations in `scripts/db/schema_sql.py`, `scripts/shared/schema_fingerprint.py`, `scripts/mcp_servers/mdq/db_schema.py`, `scripts/shared/mcp_dedup.py`, `scripts/db/recovery.py`, `scripts/db/recovery_restore.py`, `scripts/db/artifact_retention.py`, `tests/db/test_db_recovery.py` (`REQ-005`).
6. **Phase 6: Verify and hand off deployment**
   - [ ] Run every Validation plan command and compare moved text with the previous revision (`REQ-006`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision.

### Release units
**Unit**: adr-split | **Phases**: 1, 2, 3, 4, 5 | **Reason**: citations and authority checks cannot pass while the content exists in neither or both ADRs.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| ADR files | Static | `uv run python tools/check_adr_structure.py` | No issues | Pass |
| Authority model | Static | `uv run python tools/check_adr_authority.py` | No findings | Pass |
| Documentation | Static | `uv run python tools/check_docs_structure.py "docs/**/*.md"` | All checks passed | Pass |
| Invariant matrix | Static | `uv run python tools/check_adr_invariant_matrix.py` | No new finding | Pass |
| Cited tests | Unit | `uv run pytest tests/test_run_cited_adr_tests.py` | Count stays 143 | Pass |
| Recovery comments | Unit | `uv run pytest tests/db/test_db_recovery.py` | Pass | Pass |

## Risks
- **Risk**: a decision, constraint, or rationale is lost or altered in the move → **Mitigation**: move text verbatim and compare normalized lines against the previous revision before committing.
- **Risk**: a citation keeps the old identifier and now points at a retired item → **Mitigation**: run the `AC-5` search; retired identifiers are never reused.
- **Risk**: other sessions edit the same ADR or citing documents meanwhile → **Mitigation**: implement in one release unit on a fresh worktree and re-run the citation search after rebasing.
- **Risk**: a bulk replacement rewrites citations that must stay (separation, DD-09, DD-24) → **Mitigation**: edit per line from the Repository Evidence cells; no global replacement.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Approve and create ADR-020 | Completed | — | 20261224-192537 |  |
| 2 | Reduce ADR-008 | Completed | — | 20261224-192537 |  |
| 3 | Register ADR-020 | Completed | — | 20261224-192537 |  |
| 4 | Repoint documentation citations | Completed | — | 20261224-192537 |  |
| 5 | Repoint code and test comments | Completed | — | 20261224-192537 |  |
| 6 | Verify and hand off deployment | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-190553_01_docs_10_adr_adr_02_05_020_db-sqlite-store-recovery.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-190553_02_docs_10_adr_adr_02_05_008_db-sqlite-store-separation.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-190553_03_config_adr_authority.toml.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-190553_04_docs_10_adr_adr_01_index.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-190553_05_docs_10_adr_adr_00_document-guide.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-190553_06_docs_10_adr_adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_07_docs_10_adr_adr_02_01_018_platform-audit-writer-process-boundary.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_08_docs_23_agent_agent_09_01_data-layer-session-db.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_09_docs_23_agent_agent_10_01_operations-and-observability-startup-and-health.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_10_docs_23_agent_agent_10_05_operations-and-observability-monitoring.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_11_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_12_docs_41_db_db_03_architecture_and_schema-migration-and-scaling.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_13_docs_41_db_db_06_api_and_operations-maintenance-and-rotation.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_14_docs_41_db_db_07_api_and_operations-recovery-and-reference.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_15_docs_41_db_db_08_active_databases.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_16_docs_41_db_db_10_audit_store.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_17_docs_90_deployment_deployment_01_deployment.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_18_docs_24_eventbus_eventbus_00_document-guide.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_19_docs_24_eventbus_eventbus_06_persistence_schema_and_replay.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_20_docs_24_eventbus_eventbus_07_configuration-and-operations.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_21_docs_40_shared_shared_00_document-guide.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-190553_22_scripts_db_schema_sql.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261224-190553_23_scripts_shared_schema_fingerprint.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261224-190553_24_scripts_mcp_servers_mdq_db_schema.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261224-190553_25_scripts_shared_mcp_dedup.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261224-190553_26_scripts_db_recovery.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261224-190553_27_scripts_db_recovery_restore.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261224-190553_28_scripts_db_artifact_retention.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261224-190553_29_tests_db_test_db_recovery.py.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-184931_adrsplit001_split-recovery-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-185705
- **Evidence revision**: 42440436f1ddccb89fbb6efff7f093cfec8ef2a8
- **Related target files**: `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md`, `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, `config/adr_authority.toml`, `docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_00_document-guide.md`, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_10_audit_store.md`, `docs/90_deployment/deployment_01_deployment.md`, `docs/24_eventbus/eventbus_00_document-guide.md`, `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`, `docs/40_shared/shared_00_document-guide.md`, `scripts/db/schema_sql.py`, `scripts/shared/schema_fingerprint.py`, `scripts/mcp_servers/mdq/db_schema.py`, `scripts/shared/mcp_dedup.py`, `scripts/db/recovery.py`, `scripts/db/recovery_restore.py`, `scripts/db/artifact_retention.py`, `tests/db/test_db_recovery.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Proposed change; Required Changes: move DD-14 to DD-22 and INV-13 to INV-18 | `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md` | 1 | AC-1 | `tests/test_run_cited_adr_tests.py` | Explicit in issue |
| REQ-002 | Required Changes: move the recovery rows of the matrix | `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md` | 1 | AC-2 | `tests/test_run_cited_adr_tests.py` | Derived from confirmed evidence |
| REQ-003 | Problem (64663 of 65536 bytes); Required Changes: retired identifiers | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | 2 | AC-3 | `tests/test_run_cited_adr_tests.py` | Explicit in issue |
| REQ-004 | Required Changes: authority model and index | `config/adr_authority.toml` | 3 | AC-4 | `tests/tools/test_adr_authority.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes: authority model and index | `docs/10_adr/adr_01_index.md` | 3 | AC-4 | N/A | Derived from confirmed evidence |
| REQ-004 | Required Changes: authority model and index | `docs/10_adr/adr_00_document-guide.md` | 3 | AC-4 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/41_db/db_08_active_databases.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/41_db/db_10_audit_store.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/90_deployment/deployment_01_deployment.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/24_eventbus/eventbus_00_document-guide.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `docs/40_shared/shared_00_document-guide.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `scripts/db/schema_sql.py` | 5 | AC-5 | `tests/db/test_create_schema.py` | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `scripts/shared/schema_fingerprint.py` | 5 | AC-5 | `tests/db/test_session_vector_mode.py` | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `scripts/mcp_servers/mdq/db_schema.py` | 5 | AC-5 | `tests/db/test_create_schema.py` | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `scripts/shared/mcp_dedup.py` | 5 | AC-5 | `tests/shared/test_mcp_dedup.py` | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `scripts/db/recovery.py` | 5 | AC-5 | `tests/db/test_db_recovery.py` | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `scripts/db/recovery_restore.py` | 5 | AC-5 | `tests/db/test_db_recovery.py` | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `scripts/db/artifact_retention.py` | 5 | AC-5 | `tests/db/test_db_recovery.py` | Derived from confirmed evidence |
| REQ-005 | Required Changes: rewrite citations | `tests/db/test_db_recovery.py` | 5 | AC-5 | `tests/db/test_db_recovery.py` | Derived from confirmed evidence |
| REQ-006 | Acceptance Criteria: checkers pass | N/A: verification only, no file row | 6 | AC-6 | Validation plan commands | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-190553 -->
