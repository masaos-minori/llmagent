## Goal

- State the ownership boundary in prose: agent.session_store_repo owns the sessions-table statements (create, set-title, list, delete) and the facade holds session-identity state and delegates - no new tables and no SQL listings (REQ-007).

## Scope

**Release unit**: owner-level tests, docs, gates

## Assumptions

- Verified at HEAD 146f02001: the session-table behavior prose region is `:27-96`; the two sentences join it without a per-method table (Issue Documentation Impact); the file is unguarded prose (no generated rows).
- sessrev002's accounting sentences already landed in the same region (its phase 4) - add the ownership sentences after them without re-editing them.
- Commit order is the Plan's Release units: commit 1 combines phases 2-4 (new owner module, facade delegation, production import repoints, and all 26 test patch-target repoints) because an un-repointed site is an immediate AttributeError at patch time; commit 2 (phase 5) adds the owner-level test file; commit 3 (phase 6) is the docs pair. Phase 1 is baseline capture plus the patch census, phase 7 the gate run.
- Verified at HEAD 146f02001: grep reports 28 mentions (25 patch lines across 14 files, the 2 sites in the tests/agent/test_regression_diagnostic_persist.py tests that sessrev001 deletes, and the docstring mention at tests/agent/test_orchestrator.py:3985); after sessrev001 the census is the 26 sites the Plan lists; the drifted anchors were fixed during revalidation - scripts/agent/repl_input_loop.py import at :27 and catch at :106 (replrev drift commits 64c51e0b8 and 564b1f228), the test_repl.py SchemaMissingError import at :1244, TestSetTitleContract at :1712-1729, and the SchemaMissingError row of agent_13 at :153; the session.py anchors (:10, :15, :31-36, :52-56, :278-313, :335-359, :361-383, :400-417) match HEAD unchanged.

## Design decisions

- Prose-only insertion describing the state commit 1 creates; the generated-index half of REQ-007 lives in the agent_13 sibling procedure.

## Alternatives considered

- List the moved SQL statements in the doc: rejected - Issue Documentation Impact forbids SQL listings.

## Implementation

### Target file
`docs/23_agent/agent_09_01_data-layer-session-db.md`

### Procedure

1. In commit 3 (Plan phase 6): add the ownership sentences to the `:27-96` prose region.
2. Run `uv run python tools/check_docs_quality.py` in the phase-6 gate pass.

### Method

- Two to three prose sentences; no structural doc changes.

### Details

- The sentences name the module (agent.session_store_repo) and the identity-state rule; the store repo's name also reaches registry/manifests/agent_api.yaml via the sibling procedure's regeneration.

## Compatibility considerations

- The `session_diagnostics` and messages sections stay byte-identical; the sessrev002 sentences already present stay untouched (AC-5).

## Security considerations

- Documentation only.

## Rollback considerations

- Commit 3 reverts alone (Release unit 2).

## Validation plan

- `agent_09_01` names the owner module and the identity-state rule in prose without SQL listings (AC-7).
- `uv run python tools/check_docs_quality.py`: green (AC-7).

## Completion criteria

- The data-layer doc records the single statement owner and the facade's delegated role (REQ-007; AC-7).

## Out of Scope

- generated indexes (sibling procedure), table schemas, and SQL listings.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the ownership prose in commit 3 | Completed | — | 2026-12-17 | REQ-007; commit 3; Plan step 6; Gated: plans/done/20261215-184155_sessrev002_single-owner-message-writes.md phase 4 - its accounting sentences share this prose region |
| 2 | Run the docs quality check | Completed | — | 2026-12-17 | AC-7 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-007
- **Source issue**: issues/20261214-111827_sessrev003_extract-sessions-table-sql.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-185245_sessrev003_extract-sessions-table-sql.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-063444
- **Related target files**: `docs/23_agent/agent_09_01_data-layer-session-db.md`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 3aafab2ae: the prose region and the sessrev002 accounting sentences landed as the Assumptions expected; the ownership sentences join after the Design judgment line, before the Session Message Persistence heading, without re-editing the sessrev002 sentences.
- Executed in commit 205c44643: two sentences added - `SessionStoreRepository` owns the sessions-table create/set-title/list/delete statements plus `SchemaMissingError` and the title storage cap, and the `AgentSession` facade holds session-identity state only (`session_id`, generation, degraded flag, title-pending set, `is_current` injection) and delegates. Prose only, no SQL listings and no per-method table (AC-7).
- Gates in the commit: `check_docs_quality.py` "No issues found", `check_docs_consistency.py --domain agent` "No issues found". Full gates Pass at base 580f9ceaea4affbd22a08ecaebafec0724216df6 (bandit/pytest/diff-cover/pre-commit/reference-drift/cited-adr-tests/diff-review); tests/agent 5779 = baseline 5771 + 8 new owner tests (AC-8).
