## Goal

Move the persisted-summary pins that the recommended removal makes false: `EXPECTED_KEYS`, the round-trip assertion, the empty-summary assertion, the fixture, the helper-patch case, and the two per-test state assignments (REQ-006, AC-004; recommended branch recorded 2026-12-20, UNK-01 open with the owner).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 10 of `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`. One file is modified: this test file.

## Assumptions

- Re-verified 2026-12-20 at HEAD `7dd780828`: `EXPECTED_KEYS` `:314-334` with latency_summary at `:328`, round-trip test_latency_summary_floats_survive_round_trip `:368-384` (sets state at `:370`, asserts the parsed summary at `:380`), empty-summary assertion `:876`, fixture `:98`, helper patch `:219` in `test_payload_defect_warning_carries_the_type_name` `:212`, per-test assignment `:390` in `test_capture_copies_state_once` (`TestSessionPersistenceSnapshot` at `:386`), stats construction `:846` in `TestSessionResetSummaryContract` (`:827`); the whole-document reader `:338-341` is unchanged (checked in Step 3).
- The pins move in the same commit as the builder change (row 4); a partial change leaves the suite red.
- The helper-patch case must keep its security point (write failure stays contained): retarget the patch to a helper or builder path that still exists, or fold its assertion into the containment coverage that remains.

## Design decisions

- Deletion for the name-specific pins (`EXPECTED_KEYS` entry, the round-trip case, the empty-summary assertion, the state assignments) and retargeting, not deletion, for the write-failure sensitivity point (Decision D3).

## Alternatives considered

- Keeping the round-trip case against an always-empty mapping: rejected; on the recorded branch there is no producer, so the case would pin a shape that cannot occur.

## Implementation
### Target file
`tests/agent/test_session_persister.py`

### Procedure

Remove `"latency_summary"` from `EXPECTED_KEYS` (`:328`), remove the round-trip test `:368-384`, remove the empty-summary assertion at `:876`, remove the fixture assignment at `:98`, remove the per-test assignments at `:390` and `:846`, and retarget `test_payload_defect_warning_carries_the_type_name` (`:212`) to a helper that still exists so the write-failure containment assertion at `:224-226` still runs.

### Method

Pin moves in the same commit as the source change; no new assertion is invented.

### Details

- The field-set pin is the persisted contract; after the move it names only what the builder writes.

## Compatibility considerations

- `tests/agent/test_diagnostic_store_security.py` does not patch this helper; its TestLatencySummarySensitivity name is a name-level claim handled by row 11 as a rename; this document does not change that file.

## Security considerations

- N/A: test moves; the write-failure containment coverage must survive.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Moved pins | `uv run pytest tests/agent/test_session_persister.py` | Pass after the pins move in the same change as row 4 |
| Gates | `uv run python tools/run_validation_gates.py` | Pass; mock.patch targets reach the code under test |

## Completion criteria

- No pin in this file asserts the removed persisted summary (REQ-006, AC-004).
- The write-failure path stays covered (REQ-006).

## Out of Scope

- The builder change itself (row 4); `tests/agent/test_diagnostic_store_security.py` (row 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | N/A: the producer decision is recorded at plan level (recommended removal, In Progress, UNK-01 open) | N/A | — | — | N/A: plan-level step |
| 8 | Move the pins and retarget the helper-patch case per Procedure (REQ-006) | Completed | 2026-12-20 | 2026-12-21 | Pins verified at HEAD `7dd780828` and moved in the same commit as row 4: `EXPECTED_KEYS` latency_summary `:328` removed, test_latency_summary_floats_survive_round_trip `:368-384` removed, empty-summary assertion `:876` removed (the builder no longer writes the key; the surrounding counter assertions in that case stay), fixture `:98`, per-test assignment `:390`, stats construction `:846`, whole-document reader `:338-341` unchanged. Deviation recorded at execution: the helper patch at `:219` in `test_payload_defect_warning_carries_the_type_name` `:212` is retargeted to `agent.session_persister._deadline_spent`, a surviving helper, so the write-failure point still runs (the patch call lands at `:218`); the read-only-mapping assertion in `test_snapshot_is_frozen` `:415` (`snap.stats.latency["x"] = ()`) was an unlisted pin the procedure did not name and it is removed because row 4 makes it false, so that case lands at `:393` |
| 9 | Run the validation sequence including this document's gates (REQ-006, REQ-008) | Completed | 2026-12-21 | 2026-12-21 | `uv run pytest tests/agent/test_session_persister.py` green; `mock.patch` targets reach the code under test (no patched helper name remains for a removed symbol); no test in this file names the removed persisted summary |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: `issues/20261220-115805_cmdrev011_latency-stats-no-producer.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-213855
- **Related target files**: `tests/agent/test_session_persister.py`
