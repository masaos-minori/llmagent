#!/usr/bin/env python3
"""tools/_docs_size_exceptions.py — Per-file docs size ceilings above `MAX_SIZE`.

Split fallout (2026-11-29, adrr002 execution): `tools/check_docs_structure.py` grew past
its recorded `tools/` module-size baseline, so the `SIZE_EXCEPTIONS` table moved here
following the `tools/_adr_matrix_core.py` precedent. `check_docs_structure.py` imports the
name unchanged, and so do `tests/tools/test_check_docs_structure.py` and
`tests/tools/test_generate_reference_table.py`.

Keyed by doc basename. Each ceiling equals the file's accepted size, so any further growth
fails; a new ceiling is recorded with a dated comment naming the procedure that accepted it.
`MAX_SIZE` (the default limit) stays in `tools/check_docs_structure.py`.
"""

# Per-file ceilings above MAX_SIZE, keyed by basename. Each ceiling equals the file's
# accepted size, so any further growth fails.
SIZE_EXCEPTIONS: dict[str, int] = {
    # Re-accepted 2026-11-12 (adrrev011, procedure 20261111-231122_05): the Decision 9
    # pointer to ADR-017, the Out of Scope pointer, and the completed Decision Change
    # Approval Record grew the file 24646 -> 25606. The ceiling equals the accepted size.
    # ADR-004 grew by the audit Owner assignment and the spawn-failure Exceptions
    # section (2026-10-13), the security-posture Decision and Automated Tests rows
    # (2026-10-17), and the by-phase failure-class verification evidence (2026-10-17);
    # the ceiling equals the size reached.
    # Re-recorded after the grouped rename: 32305.
    # Re-accepted at 32448 (2026-11-01): mcpgate001 added the component-mandatoriness
    # classification note; the ceiling equals the accepted size.
    # Re-accepted at 32586 (2026-11-11): closes a pre-existing gap — ADR-004 had grown to
    # 32586 by cad5e91ea (adrrev004) without the ceiling being re-recorded (it stayed at
    # 32448). Not part of adrrev007 scope (the plan treats ADR-004 as an unmodified reference
    # target); recorded here only to keep check_docs_structure.py green. The ceiling equals
    # the accepted size, so further growth fails.
    # Re-accepted at 34555 (2026-11-12): adrrev015 doc 06 added the INV-14 test citations
    # and one pending approval line.
    # Re-accepted at 35498 (2026-11-20): adrchk015 Phase 3 added the ADR-006/ADR-008 front
    # matter entries and Related ADRs bullets; the ceiling equals the accepted size.
    # Re-accepted at 36267 (2026-11-20): adrchk013 renamed the Automated Tests `Status`
    # column to `Implementation`, added the row test citations and the INV-14 row; the
    # ceiling equals the accepted size.
    # Re-accepted at 36992 (2026-11-24, adrren001 procedure 20261124-113849_15): the longer
    # ADR-008 file name in the Known Deviations citation grew the ADR 36986 -> 36992; the
    # ceiling equals the accepted size.
    "adr_02_01_004_platform-environment-failure-handling-policy.md": 36992,
    # Accepted at 33418 (2026-12-02, routedocs001 procedure 20261202-153418_03): the
    # rewritten Summary, the reworded Decision Detail #18, and the new
    # `### State and Effect` subsection grew the ADR 31804 -> 33418, past the default
    # limit; the ceiling equals the accepted size.
    "adr_02_02_003_agent-runtime-tool-registry-routing-authority.md": 33418,
    # Re-accepted 2026-11-12, closing a second pre-existing gap: the file had grown 32586
    # -> 33944 by 83879685e (adrrev008) without the ceiling being re-recorded. Recorded
    # only to keep check_docs_structure.py green.
    # ADR-007 reached 24596 after the grouped rename (default limit 24576).
    # adr_02_05_008 sat at 33647 until dbmig001 recorded the workflow/eventbus
    # forward-only migration contract in Context > Constraints plus an Amendment
    # subsection and a realized Revisit Trigger (2026-10-30); the ceiling is
    # re-recorded to the accepted size.
    # Re-accepted at 44006: the six-database scope, the per-database schema-mismatch and
    # retention rules, the memory canonical store, and the table inventory.
    # Re-accepted at 46907 (2026-11-24, adrdoc001 procedure 20261124-094801_02): the
    # six-store title, the lifecycle matrix rows, Repository Context and Episodic Memory
    # (Decision Details 23 to 25), INV-19 to INV-22, and the two Known Issue citations
    # grew the ADR 44006 -> 46907; the ceiling equals the accepted size.
    # Re-accepted at 47600 (2026-11-24): the maintainer's approval of the six-store scope,
    # the schema-mismatch rule, the memory model, and the memory lifecycle decisions was
    # recorded in the Approval Record (replacing three pending bullets); 46907 -> 47600.
    # Re-accepted at 49132 (2026-11-24): Decision Details 26 and 27, the Episodic
    # taxonomy, retention, search, and Repository Context safety clauses, and the
    # capacity rows grew the ADR 47600 -> 49132; the ceiling equals the accepted size.
    # Re-accepted at 54865 (memo-issue.md); 51665 -> 54865.
    # Re-accepted at 55003 (2026-11-29, adrr004 procedure 20261129-075743_35): the
    # `retention_participants` and `retention_state` table names in Decision Detail 4 and the
    # store inventory grew the ADR 54845 -> 55003; the ceiling equals the accepted size.
    # Re-accepted at 55499 (2026-11-29, adrr005 procedure 20261129-132519_09): the INV-22
    # Automated Tests row and the rewritten INV-20 to INV-23 verification bullet grew the
    # ADR 55003 -> 55499; the ceiling equals the accepted size.
    # Re-accepted at 55792 (2026-11-30, adrr009 procedure 20261130-091329_03): the six-store
    # `### Automated Tests` claim for INV-19 and the rewritten INV-19 `### Manual Review` clause
    # grew the ADR 55499 -> 55792; the ceiling equals the accepted size.
    # Re-accepted at 55820 (2026-12-01, adrr012 procedure 20261201-114516_03): the citation
    # rewrite to the attributed form `ADR-008 DD-NN` added `N. DD-NN:` identifiers to the 27
    # decision items, which outweighed the shorter citations and grew the ADR 55792 -> 55820;
    # the ceiling equals the accepted size.
    # Re-accepted at 56396 (2026-12-02, adrdocs003 procedure 20261201-211212_01): the Recovery
    # Policy Matrix Capacity and Verification cells for `eventbus.sqlite`, the Negative
    # Consequences line, and the Alternative C reconsideration condition grew the ADR
    # 55820 -> 56396; the ceiling equals the accepted size.
    # Re-accepted at 59859 (2026-12-02, auditsql001 procedure 20261202-213851_01): the
    # seven-store title, Summary, and taxonomy wording, the `audit.sqlite` Recovery Policy
    # Matrix column, and ADR-008 DD-28 grew the ADR 56396 -> 59859; the ceiling equals the
    # accepted size.
    "adr_02_05_008_db-six-sqlite-store-separation.md": 59859,
    # Accepted at 39575 (2026-11-24, adrdoc001 procedure 20261124-094801_01): the
    # single-source-of-truth, state-aware retention, replay-floor, and capacity decisions
    # (Decision Details 15 to 20), INV-17 to INV-22, the Known Deviations, and the two
    # pending approval bullets grew the ADR past the default limit; the ceiling equals the
    # accepted size.
    # Re-accepted at 40950 (2026-11-24, adrren001 procedure 20261124-113849_15): the longer
    # ADR-008 file name in the related entry grew the ADR 40944 -> 40950; the ceiling equals
    # the accepted size.
    # Re-accepted at 42729 (2026-11-29, adrr004 procedure 20261129-075743_17): the INV-19 to
    # INV-22 Automated Tests rows, the INV-19 to INV-22 verification evidence sentence, the
    # capacity-signal verification row, the recorded AAL-042 approval bullet, and the removed
    # EVENTBUS-002 Known Deviation bullet grew the ADR 40950 -> 42729; the ceiling equals the
    # accepted size.
    # Re-accepted at 43033 (2026-11-29, adrr005 procedure 20261129-132519_07): the INV-18
    # Automated Tests row, the INV-18 verified-evidence sentence, and the removed
    # EVENTBUS-001 Known Deviation bullet grew the ADR 42729 -> 43033; the ceiling equals the
    # accepted size.
    # Tightened to 43021 (2026-12-01, adrr012 procedure 20261201-114516_04): the attributed
    # citation form `ADR-008 DD-22` at decision item 9 and the `INV-07` line shrank the ADR
    # 43033 -> 43021; the ceiling equals the accepted size.
    # Re-accepted at 43591 (2026-12-02, adrdocs002 procedure 20261201-210404_01): the AAL-042
    # approved-contract wording in Decision Detail 18, the future-change Review Trigger line, and
    # the Known Deviations statement grew the ADR 43021 -> 43591; the ceiling equals the accepted
    # size.
    "adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md": 43591,
    # Re-accepted at 34153 (2026-11-29, adrr001 procedure 20261128-173757_04): the one
    # sentence appended to Decision Detail 12 (a body without `consumer_authorization` is
    # rejected with HTTP 422) grew the ADR 33889 -> 34153. Re-accepted again at 34188
    # (2026-11-29, adrr002 procedure 20261128-173946_08): `publish_generation_if_current()`
    # was added to the `scripts/eventbus/auth.py` Implementation References bullet, growing
    # the ADR 34153 -> 34188. Re-accepted again at 35612 (2026-11-29, adrr003 procedure
    # 20261128-174125_01): the two one-generation rows were relabeled to Decision Details
    # #9 and three Automated Tests evidence rows (route registry, TTL precedence,
    # compare-and-swap publication) were added, growing the ADR 34188 -> 35612. Re-accepted
    # again at 35602 (2026-11-29, adrr003 procedure 20261128-174125_02): the stale
    # `TestFailClosedConsumerAuthorization` class in the INV-05 row became
    # `TestAuditRecordValidation`, the class that actually defines that test, shrinking the
    # ADR 35612 -> 35602; the ceiling equals the accepted size.
    # Re-accepted at 35654 (2026-11-29, adrr004 procedure 20261129-075743_34): the Admin
    # route enumeration gained `POST /admin/consumers/{consumer_id}/decommission`, growing
    # the ADR 35602 -> 35654; the ceiling equals the accepted size.
    # Re-accepted at 36193 (2026-12-02, adrdocs005 procedure 20261201-212033_01): the `Data
    # Ownership and Persistence` paragraph was rewritten to separate the absence of a persistent
    # authorization database from ownership of in-memory runtime state, and the `Ongoing Risks`
    # consumer-identity bullet was replaced with the token-to-principal wording, growing the ADR
    # 35654 -> 36193; the ceiling equals the accepted size.
    "adr_02_04_013_eventbus-authentication-authorization.md": 36193,
    # Re-accepted at 36609 (2026-11-20, adrchk013 procedure 20261120-111659_03): the
    # ADR-016/ADR-017 matrix rows, the split-out ADR-012 INV-04 row, the ADR-003 INV-03
    # Partial rewrite, the dropped migration-window wording and the Pipeline Mapping
    # Summary update; the ceiling equals the accepted size.
    # Re-accepted at 37826 (2026-11-23, gov006 procedure 20261123-165833_11): the matrix
    # rows added for ADR-001 INV-02, ADR-002 INV-03, ADR-003 INV-04 and INV-07 grew the
    # index 36609 -> 37826; the ceiling equals the accepted size.
    # Re-accepted at 41389 (2026-11-24, adrdoc001 procedure 20261124-094801_03): the
    # ADR-006 INV-17 to INV-22 and ADR-008 INV-19 to INV-22 matrix rows and the regenerated
    # guarded blocks grew the index 37826 -> 41389; the ceiling equals the accepted size.
    # Re-accepted at 41640 (2026-11-24): the ADR-008 INV-20 and INV-21 matrix rows gained
    # the secret-rejection, state-aware retention, and required-FTS evidence; 41389 -> 41640.
    # Re-accepted at 42344 (2026-11-24): INV-19 Partial and INV-23 rows.
    # Re-accepted at 42356 (2026-11-24, adrren001 procedure 20261124-113849_15): the longer
    # ADR-008 file name in two references grew the index 42344 -> 42356. Re-accepted again
    # at 45685 (2026-11-29, adrr003 procedure 20261128-174125_02): the five ADR-013
    # invariant rows (INV-01, INV-03, INV-04, INV-05, INV-06) and the Pipeline Mapping
    # Summary entries grew the index 42356 -> 45685 (final size after correcting the stale
    # TestAuditRecordValidation node id); the ceiling equals the accepted size.
    # Re-accepted at 46268 (2026-11-29, adrr004 procedure 20261129-075743_18): the four
    # ADR-006 INV-19 to INV-22 coverage-status cells became Confirmed with the retention,
    # replay-floor, and health test node ids, growing the index 45685 -> 46268; the ceiling
    # equals the accepted size.
    # Re-accepted at 46567 (2026-11-29, adrr005 procedure 20261129-132519_08): the ADR-006
    # INV-18 row became Confirmed with the three no-JSONL test node ids and the ADR-008
    # INV-22 row became Partial with the scan-test node id, growing the index
    # 46268 -> 46567; the ceiling equals the accepted size.
    # Re-accepted at 47164 (2026-11-29, adrr007 procedure 20261129-154534_03): the
    # ADR-002 INV-04 row and the Pipeline Mapping Summary update grew the index
    # 46567 -> 47164; the ceiling equals the accepted size.
    # Re-accepted at 47753 (2026-11-29, adrr013 procedure 20261129-193507_01): the ADR-002
    # INV-04 row became Blocking / Partial with the three boundary-test node ids and the
    # Pipeline Mapping Summary entry moved to CI (pull request), Partial, growing the index
    # 47164 -> 47753; the ceiling equals the accepted size.
    # Re-accepted at 50216 (2026-11-30, adrr008 procedure 20261130-075437_05): the four ADR-009
    # INV-05, INV-06, INV-08 and INV-11 rows became Non-Blocking / Partial with the new
    # chunk-splitter, ingester, and fts-sync node ids, and the Pipeline Mapping Summary Partial
    # row named them, growing the index 47753 -> 50216; the ceiling equals the accepted size.
    # Re-accepted at 50862 (2026-11-30, adrr009 procedure 20261130-091329_04): the ADR-008 INV-19
    # row gained five MDQ fixture citations and the `Unverified scope:` clause was rewritten,
    # growing the index 50216 -> 50862; the ceiling equals the accepted size.
    # Re-accepted at 51420 (2026-12-01, adrr018 procedure 20261130-210826_07): the ADR-012
    # INV-01, INV-02, INV-03 row states the protected-branch rule on the branch the operation
    # changes and gains three HEAD-destination citations, growing the index 50862 -> 51420;
    # the ceiling equals the accepted size.
    # Re-accepted at 51470 (2026-12-02, adrdocs004 procedure 20261201-211650_01): the three
    # hand-written Pipeline Mapping Summary lines were rewritten to project the statuses their own
    # matrix rows record, which expanded the ADR-006 confirmed group to individual IDs and moved
    # ADR-008 INV-22 to the Partial line, growing the index 51420 -> 51470; the ceiling equals the
    # accepted size.
    # Re-accepted at 51608 (2026-12-02, auditsql001 procedure 20261202-213851_02): the ADR-018
    # ADR List row and the ADR-008 Title cell that follows row 1's title change grew the index
    # 51470 -> 51608; the ceiling equals the accepted size.
    # Re-accepted at 51851 (2026-12-03, amem004 procedure 20261202-223503_12): the
    # ADR-006 INV-19 citation list gained the three test node ids recorded by procedure
    # 11, growing the index 51608 -> 51851; the ceiling equals the accepted size.
    "adr_01_index.md": 51851,
    # Re-accepted at 33915 (2026-11-20, adrchk021 procedure 20261120-174933_01): the
    # MCP-005 Known Issue entry (git_add/git_commit protected-branch gap registration)
    # grew the ledger 31908 -> 33915; the ceiling equals the accepted size.
    # Re-accepted at 34313 (2026-11-20, adrchk021 procedure 20261120-174933_04): the
    # AAL-038 ledger entry (ADR-015 pending amendment, release unit with procedure 03)
    # grew the ledger 33915 -> 34313; the ceiling equals the accepted size.
    # Re-accepted at 36248 (2026-11-20, adrchk023 procedure 20261120-213832_01): the
    # AGENT-001 Known Issue entry (unused agent-side EventBus client modules) grew the
    # ledger 34313 -> 36248; the ceiling equals the accepted size.
    # Re-accepted at 36807 (2026-11-24, adrdoc001 procedure 20261124-094801_06): the
    # AAL-039 to AAL-041 entries and the EVENTBUS-001, EVENTBUS-002, SHARED-003, and
    # SHARED-004 Known Issues, net of the removed AAL-026, AAL-027, and SHARED-002,
    # grew the ledger 36248 -> 36807; the ceiling equals the accepted size.
    # Re-accepted at 39898 (2026-11-24): SHARED-004 split into SHARED-004 to SHARED-007.
    # Re-accepted at 40884 (2026-11-27, mcpai012 procedure 20261126-212443_13 fallout): the
    # SHARED-008 Known Issue entry (the `config/tool_catalog.toml` read outside `ConfigLoader`,
    # registered so the ADR-002 Known Deviations bullet cites a ledger ID) grew the ledger
    # 39898 -> 40884; the ceiling equals the accepted size.
    # Re-accepted at 41548 (2026-11-29, plans/20261128-182251_adrr004 pre-implementation
    # approval record): recording the AAL-042 registry-model approval and the AAL-007
    # approver/date backfill grew the ledger 40884 -> 41548; the ceiling equals the
    # accepted size.
    # Re-accepted at 42172 (2026-11-30, plans/20261128-223708_adrr010_agent-memory-schema.md
    # procedure 20261130-103056_03): recording the four removal layers, the three age-deletion
    # sites, and the Decision Detail #27 gate inside SHARED-003 grew the ledger 38712 -> 42172,
    # past the 41548 ceiling accepted at :170-173; the ceiling equals the accepted size.
    "governance_03_issue-and-uncertainty-management.md": 42172,
    # Re-accepted at 33078 (2026-11-25): closes a pre-existing gap — the generated
    # subpackage index grew past MAX_SIZE through cliplc003's agent subpackage
    # additions without the ceiling being recorded. The ceiling equals the accepted
    # size, so further growth must be re-accepted.
    # Re-accepted at 33392 (2026-11-25, mcpai004 procedure 20261125-112546_25): the
    # subpackage index grew 33078 -> 33392 with TurnControl,
    # reconstruct_replay_directives, and the changed record_tool_call signature. The
    # ceiling equals the accepted size.
    # Re-accepted at 35212 (2026-11-25, cliplc005 row 4): the 16 validators the field
    # registry gained for entries that had none (REQ-010) are public functions in
    # scripts/agent/services/config_validators.py, so the regenerated agent_subpackages
    # index grew 33078 -> 35212. The ceiling equals the accepted size.
    # Re-accepted at 35530 (2026-11-25, cliplc005 row 9): the typed candidate classifiers,
    # PendingChange, and the agent_config_payload renderer added by the shared candidate
    # build are public symbols, so the index grew 35212 -> 35530. The ceiling equals the
    # accepted size.
    # Re-accepted at 36384 (2026-11-25, cliplc005 rows 7/11/12/16/17/18): the staged
    # transaction adds public symbols in scripts/shared/config_undo.py,
    # scripts/agent/services/config_reload_transaction.py, and
    # scripts/agent/services/exceptions.py, plus the snapshot and restore pairs on the
    # live services, so the index grew 35530 -> 36384. The ceiling equals the accepted size.
    # Re-accepted at 36973 (2026-11-25, cliplc005 rows 8/21/22/23/24): the pending-restart
    # view adds public symbols in scripts/agent/services/config_pending_state.py
    # (PendingConfigState, PendingMcpRecord, pending_state_for),
    # scripts/agent/services/mcp_status.py (McpPendingRow, McpStatusService.pending_rows),
    # and the AppServices.pending_config attribute, so the index grew 36384 -> 36973. The
    # ceiling equals the accepted size.
    # Re-accepted at 37198 (2026-11-25, cliplc005 rebased onto mcpai004): the merged
    # index carries both plans' symbols, so the regenerated file is 37198. The ceiling
    # equals the accepted size.
    # Re-accepted at 37507 (2026-11-26, cliplc008 row 6): the capability classification adds
    # public symbols in scripts/agent/services/mcp_health.py (CapabilityFinding,
    # classify_capabilities), so the regenerated index grew 37198 -> 37507. The ceiling
    # equals the accepted size.
    # Re-accepted at 37795 (2026-11-27, cliplc011 row 1): the adaptive-fence helpers add public
    # symbols in scripts/agent/services/export_formatter.py (fence_for, escape_md), so the
    # regenerated index grew 37507 -> 37795. The ceiling equals the accepted size.
    # Re-accepted at 40691 (2026-12-01, amem002 rows 8-14): the new agent/repository_context/
    # package adds public symbols in framing.py (frame), loader.py (RepositoryContextError,
    # build_candidate, swap), models.py (SnapshotSourceEntry, SnapshotSection,
    # RepositoryContextSnapshot, SelectionResult), and selector.py (rank_sections, fill_budget,
    # select), plus the row 2 validators and context_view.format_repository_context_status, so the
    # regenerated index grew 37795 -> 40691. The ceiling equals the accepted size.
    # Re-accepted at 40860 (2026-12-02, amem003 procedure 20261201-222749_07): the validator
    # `validate_memory_max_events_per_session` added to
    # scripts/agent/services/config_validators.py for the new memory key is a public function, so
    # the regenerated index grew 40691 -> 40860. The ceiling equals the accepted size.
    "agent_14_reference-api-subpackages-generated.md": 40860,
}
