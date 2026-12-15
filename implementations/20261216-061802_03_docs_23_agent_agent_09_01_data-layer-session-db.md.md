## Goal

- State the two repository rules in prose: every entry point accounts for a skipped invalid-role row in `stat_skipped_invalid_role` with a warning, and the default-role rule is confined to the snapshot-replacement path (REQ-007).

## Scope

**Release unit**: doc prose and gates

## Assumptions

- Verified at HEAD 146f02001: the messages/`session_diagnostics` behavior prose region is `:27-96` (the valid-roles sentence for the `messages` table is `:87`); the two new sentences join that prose without a per-method table (Issue Documentation Impact).
- `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` documents the turn-persistence boundary, not repository accounting - no edit there (Documentation Impact); the helper is private, so `tools/generate_reference_table.py --check` is expected to report no drift for `agent_13`/`agent_14`.
- Commit order is the Plan's Dependency graphing: commit 1 (phase 2) adds the failing test (its message records the failure mode - counter flat, no log); commit 2 (phase 3) is the helper extraction plus the four routings plus the save_phase_grouped accounting in one commit so the suite is green again; commit 3 (phase 4) is the doc prose. Phases 2-3 are Release unit 1 and revert together; phase 1 is baseline capture, phase 5 the gates.
- Verified at HEAD 146f02001: no commits between evidence revision e18fd3440 and HEAD touch the three target files; the entry points are `save()` `:74-112`, `save_many()` `:114-166`, `replace_messages()` `:168-216`, `save_phase_grouped()` `:390-427` (`scripts/agent/session_message_repo.py`, 508 lines); `TurnPersistence._validate_phase_group` is `scripts/agent/turn_persistence.py:130-146` and the boundary-side `user` default `:233`.

## Design decisions

- Prose-only insertion in the existing behavior section - no tables, no method catalogs; the sentences describe the behavior commit 2 establishes, so this commit lands last (Release unit 2).

## Alternatives considered

- A per-method skip-accounting table: rejected - the Issue's Documentation Impact explicitly describes the policy in prose.
- Also documenting the silent-skip-era behavior as history: rejected - the completion report (REQ-008) carries that record, not the data-layer doc.

## Implementation

### Target file
`docs/23_agent/agent_09_01_data-layer-session-db.md`

### Procedure

1. In commit 3 (Plan phase 4): add the two prose sentences to the `:27-96` behavior region.
2. Run `uv run python tools/check_docs_quality.py` and `uv run python tools/generate_reference_table.py --check`; regenerate with `--manifests` only if the check reports drift, and report the check outcome either way (AC-5).

### Method

- Two prose sentences; no structural doc changes.

### Details

- The accounting sentence names `stat_skipped_invalid_role` and the warning; the default-role sentence names the snapshot-replacement (`replace_messages()`) path as the only defaulting entry point.

## Compatibility considerations

- `scripts/agent/turn_persistence.py` stays byte-identical (AC-5) and the generated indexes stay out of the diff unless the check reports drift.

## Security considerations

- Documentation only.

## Rollback considerations

- Commit 3 reverts alone (Release unit 2).

## Validation plan

- `agent_09_01` states both rules with no per-method table (AC-5).
- `uv run python tools/check_docs_quality.py`: green (AC-5).

## Completion criteria

- The data-layer doc records the single skipped-row account and the confined default-role rule as repository behavior (REQ-007; AC-5).

## Out of Scope

- `agent_04_01`, `agent_13`/`agent_14` beyond the check outcome, per-method tables, and the `session_diagnostics` table semantics.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the accounting and default-role prose sentences in commit 3 | Pending | — | — | REQ-007; commit 3; Plan step 4 |
| 2 | Run the docs gates and the reference-table check; regenerate only on drift | Pending | — | — | AC-5 |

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
- **Source issue**: issues/20261214-111826_sessrev002_single-owner-message-writes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-184155_sessrev002_single-owner-message-writes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-061802
- **Related target files**: `docs/23_agent/agent_09_01_data-layer-session-db.md`
