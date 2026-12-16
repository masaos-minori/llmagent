## Goal

- State the producer-side rule in one sentence in "Role of `session_diagnostics`": a section named in a stored `session_summary`'s `partial_sections` is absent rather than zero, whether the read group was skipped by the deadline or its read failed (REQ-007).

## Scope

**Release unit**: docs and gates

## Assumptions

- Verified at HEAD 146f02001 (98 lines): the section is :63-79 (role bullets :65-67, Design judgment :69, Storage posture block :71-76, residual-risk paragraph :78); the sentence joins that section without re-editing predecessor prose. The file is unchanged in content since e18fd3440, but it already carries prose landed by sessrev002 (message-accounting sentences), sessrev003 (repository-layer sentence), and the pending sessrev004 (DTO-boundary sentence) in its Session Message Persistence section (:31-37) - a different section from the one 005 edits (Plan Assumptions overlap judgment, verified at HEAD).
- No generated rows: the file is ungoverned prose; `tools/generate_reference_table.py --check` is expected to be a no-op because the helpers are private methods (REQ-007, AC-7).
- Commit order is the Plan's Release units: commit 1 combines phases 1-2 (the four failing-first tests plus the fixture swap and the helper semantics) because the new tests are red against the unmodified helpers and the fixture swap is required for the existing suite to stay green under the new semantics; commit 2 (phase 3) is the two doc sentences. Phase 4 is the gate run.
- Verified at HEAD 146f02001: both code/test target files are unchanged since evidence revision e18fd3440 (git log shows no commits touching them), but 65 plan citation anchors were off at HEAD and were fixed during revalidation - the `_rag_summary()` body ends at :273 (not :278), its branches are :269-270 (inner payload) and :271-272 (outer read), the count line is :264, the gates are :209-210 and :257-258; in the test file the db fixture is :73-80 (StateStore patch :78), _mock_store is :238-244, the ErrorText class starts :176, test_close_failure_log_is_masked is :220, and the gate test starts :551.

## Design decisions

- One sentence, no per-exception table (Issue Documentation Impact as corrected by verification); the reader-side half belongs to agent_10_05 (sibling procedure 04).

## Alternatives considered

- Adding a producer/consumer field table: rejected - the Issue states the rule, not a table.
- Rewording the agent_10_05 fallback bullet (:125) instead of adding a sentence: rejected - the bullet stays true (fallback values are still zero) once the section is labeled, and REQ-007 asks for one additive reader-side sentence in agent_10_05 instead.

## Implementation

### Target file
`docs/23_agent/agent_09_01_data-layer-session-db.md`

### Procedure

1. In commit 2 (Plan phase 3): append the rule sentence to the `:63-79` section after the existing storage-posture material, without touching predecessor sentences.
2. Run `uv run python tools/check_docs_quality.py` and `uv run python tools/generate_reference_table.py --check` (regenerate only on drift; expected no-op, recorded).

### Method

- One prose sentence; no structural doc changes.

### Details

- The sentence names `partial_sections` and the absent-versus-zero rule; it does not name exception types.

## Compatibility considerations

- The sessrev002/sessrev003 (and pending sessrev004) prose in the same file stays byte-identical - different section (AC-7 diff check).

## Security considerations

- Documentation only.

## Rollback considerations

- Commit 2 reverts alone (Release unit 2).

## Validation plan

- agent_09_01 contains the rule sentence and no table (AC-7).
- `uv run python tools/check_docs_quality.py`: green; `generate_reference_table.py --check` result recorded (AC-7).

## Completion criteria

- The data-layer doc states that a labeled section is absent, not zero, for both skip reasons (REQ-007; AC-7).

## Out of Scope

- agent_10_05 (sibling procedure 04), the storage-posture bullets, and table schemas.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the absent-versus-zero sentence to "Role of `session_diagnostics`" | Completed | — | 2026-12-17 | REQ-007; commit 2; Plan step 3; Gated: plans/done/20261215-184155_sessrev002_single-owner-message-writes.md phase 4, plans/done/20261215-185245_sessrev003_extract-sessions-table-sql.md phase 6, and plans/20261215-190403_sessrev004_type-list-sessions-rows.md phase 4 - all land prose in this same file (different section) first |
| 2 | Run the docs gates; record the expected no-op regeneration result | Completed | — | 2026-12-17 | AC-7 |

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
- **Source issue**: issues/20261214-111829_sessrev005_report-summary-read-failures.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-191157_sessrev005_report-summary-read-failures.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-070058
- **Related target files**: `docs/23_agent/agent_09_01_data-layer-session-db.md`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 7998a0097: the file is 100 lines (98 at verification-time 146f02001 - sessrev002/003/004 prose landed after the 63-79 anchor range was measured), so the Role section sits :65-81 (heading :65, Design judgment :69, Storage posture :73-80, Residual risk :81); it stays a different section from the Session Message Persistence prose the predecessor plans edited.
- Executed in commit 94ffa88e9: one sentence at the section end after the Residual risk paragraph - a section named in a stored `session_summary` row's `partial_sections` is absent rather than zero, deadline skip or read failure alike. One sentence, no per-exception table (AC-7); no exception types named; predecessor sentences untouched (the diff is a single added paragraph).
- Gates in the commit: `check_docs_quality.py` and `check_docs_consistency.py --domain agent` green; `generate_reference_table.py --check` "No drift found" - no regeneration (private helpers, expected no-op recorded). Full gates Pass at base 7998a0097942ae1a4422d54a75b451fdf928771b (tests/agent 5783 = 5779 + 4 new tests; ruff/mypy/pre-commit/reference-drift green).
