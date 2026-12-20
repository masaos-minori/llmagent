## Goal

Remove the persisted latency surface: the `SessionStatsSnapshot.latency` field, its build, the _latency_summary helper, and the latency_summary entry in `session_summary` (REQ-002, REQ-008; recommended branch recorded 2026-12-20, UNK-01 open with the owner).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 4 of `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`. One file is modified: this module, the field `:103`, the build `:207-208`, the helper `:126-131`, and the summary entry `:425`.

## Assumptions

- Re-verified 2026-12-20 at HEAD `7dd780828`: class `:94`, field `:103`, helper `:126-131`, build `:207-208`, entry `:425`, module 18625 B, graph fan-in 3 fan-out 10 matching the plan's scan revision `bc8a76223`.
- `rules/persisted-schema-change.md` is not applicable (plan Assumptions): no DDL, no schema version, no migration; existing `session_summary` rows keep latency_summary and no code reads it (the only access is the whole-document reader at `tests/agent/test_session_persister.py:338-341`).
- The pins this moves are covered by row 10's document (`EXPECTED_KEYS` `:314-334`, round-trip `:368-384`, empty-summary `:876`, fixture `:98`) and by row 11 (TestLatencySummarySensitivity `:150`) plus the helper-patch case at `tests/agent/test_session_persister.py:212` found during re-verification.
- No row in `tools/check_module_size_baseline.txt`; the module shrinks.

## Design decisions

- The change belongs in the builder because the persisted field set is defined by the builder in code (REQ-008), not by the documentation's list.

## Alternatives considered

- Keep the helper and field while empty: rejected on the recorded branch; the documentation would still present an always-empty counter (see row 6, row 7).

## Implementation
### Target file
`scripts/agent/session_persister.py`

### Procedure

Remove the `latency` field at `:103`, the build block at `:207-208`, the helper `:126-131`, and the `"latency_summary"` entry at `:425`. Check that no import (`Mapping`, `MappingProxyType`) becomes unused after the removal; drop imports only if they are no longer used by the remaining code. No other summary entry changes.

### Method

Field, helper, and entry deletion in the builder; newly written rows lose the key, existing rows are untouched.

### Details

- The write-failure containment the security test pins must survive after retargeting (row 11); this document does not remove that behavior.

## Compatibility considerations

- The snapshot build at `scripts/agent/commands/cmd_config_stats.py:98` goes in the same pass (row 3); no remaining consumer passes the field.

## Security considerations

- N/A: persistence entry removal; the write-failure path stays covered by row 11's retargeted case.

## Rollback considerations

- N/A: revert the commit; the whole latency surface lands in one pass.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Moved pins | `uv run pytest tests/agent/test_session_persister.py tests/agent/test_diagnostic_store_security.py` | Pass after the pins move in the same change (rows 10, 11) |
| Gates | `uv run python tools/run_validation_gates.py` | Pass; no new lint findings, no unused import |

## Completion criteria

- The persisted field, its build, the helper, and the summary entry no longer exist (AC-002).
- No documentation presents latency as a reported persisted counter (row 7, AC-003).

## Out of Scope

- The documentation statements (rows 6, 7); the pins (rows 10, 11); the `debug_mode` field; the `ADR-019` candidate record.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | N/A: the producer decision is recorded at plan level (recommended removal, In Progress, UNK-01 open) | N/A | — | — | N/A: plan-level step |
| 5 | Remove the field, build, helper, and summary entry per Procedure (REQ-002) | Completed | 2026-12-20 | 2026-12-21 | Landed at the pass commit as pinned at HEAD `7dd780828`: `SessionStatsSnapshot.latency` `:103`, build `:207-208`, helper _latency_summary `:126-131`, summary entry `:425`. The procedure's import check applied: `Mapping` and `MappingProxyType` became unused by the remaining code and were dropped; a stray blank line left by the removal was removed by `ruff format`. Module 18625 B at HEAD, 17780 B at landing, shrinking, no baseline row |
| 9 | Run the validation sequence including this document's gates (REQ-004, REQ-008) | Completed | 2026-12-21 | 2026-12-21 | Newly written `session_summary` rows no longer carry latency_summary; no DDL, schema version, or migration, and the checklist is recorded as not applicable. `uv run pytest tests/agent/test_session_persister.py tests/agent/test_diagnostic_store_security.py` green after the row 10 pins moved in the same pass, including the read-only-mapping assertion in `test_snapshot_is_frozen` (`:415`) that the removed field made false and the helper-patch case retargeted from `agent.session_persister._latency_summary` `:219` to `agent.session_persister._deadline_spent` so the write-failure point still runs |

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
- **Requirement ID**: `REQ-002`, `REQ-008`
- **Source issue**: `issues/20261220-115805_cmdrev011_latency-stats-no-producer.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-213855
- **Related target files**: `scripts/agent/session_persister.py`
