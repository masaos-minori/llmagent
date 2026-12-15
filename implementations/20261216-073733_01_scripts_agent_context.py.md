## Goal

- Add `RuntimeStats.reset_session()` to scripts/agent/context.py: the single declaration that resets all nine per-session fields of `RuntimeStats` (scripts/agent/context.py:281-292) to fresh-session values, with the declaration rule in its docstring (REQ-001, REQ-003).

## Scope

**Release unit**: declaration + reset + summary reads + their test updates

## Assumptions

- Verified at HEAD 146f02001 (485 lines): `RuntimeStats` is the dataclass at :277-292 with exactly nine fields at :281-292 (`stat_turns`, `stat_tool_calls`, `stat_tool_errors` int 0; `stat_latency` dict via default_factory; `stat_input_tokens`/`stat_output_tokens` `int | None` default None; `stat_serialization_events` list default_factory; `stat_serialization_total_overhead_ms` float 0.0; `stat_partial_completions` int 0); `rg stat_memory scripts/` is empty - no memory fields exist to reserve (Plan Assumptions). The new method body mirrors those defaults exactly.
- Fresh values (REQ-001, Constraint bullet 1): turns/tool_calls/tool_errors/partial = 0, latency = {}, input_tokens/output_tokens = None (not-measured stays distinguishable from a measured 0), serialization_events = [], total_overhead_ms = 0.0. The serialization-field reset is the adopted owner-recommendation (b), flagged as UNK-01: if the owner rejects it, remove those two assignments plus the matching assertions in the transition regressions (sibling procedures 05) in a follow-up.
- Commit order is the Plan's Release units: commit 1 combines phases 2-3 (the two failing-first transition regressions, the fresh-summary regression, the reset declaration, the delegation, the typed reads, `counter_scopes` (new), and the EXPECTED_KEYS update are one atomic commit - any split leaves a suite red, e.g. 21-key roundtrip vs 20-key assembly); commit 2 is phases 4-5 (the `/clear` message wording and the three docs edits) closed by the gates.
- Verified at HEAD 146f02001 during revalidation: the replrev012 procedure `_02` landed in commit d7cf7d742 (no _safe remains; `_int_safe` reads at scripts/agent/commands/cmd_config_stats.py:75-84, direct reads at :72-74, :95-98), so the Plan's earlier 'pending procedure' assumption was corrected; the five `getattr` counter reads this Plan replaces sit at scripts/agent/session_persister.py:415-417 and :420-423 behind the collaborator `None` extractions at :386-388; `capture_snapshot()` is at :165-185 (not :387); `RuntimeStats` fields are at scripts/agent/context.py:281-292; test_agent_cmd_config.py seeds sit at :47-48, :86-92, :113, :139, :160-162 after the commands test-dedup commit 6fde27d82; 21 plan citations were corrected.

## Design decisions

- Declaration on the dataclass itself (Plan Design decision 1): `capture_snapshot()` (scripts/agent/session_persister.py:165-185) deep-copies the whole object and the `_rollback()` loop (scripts/agent/services/session_transition.py:204-205) already restores every `dataclasses.fields` entry, so a method here is the one list reset and rollback agree with (AC-2).
- Rejected alternatives (Plan Design decision 1): keeping the enumeration in `reset_session_stats()` (the hand-enumerated list is the bug), a module-level FROZEN field-name set (mypy cannot cross-check it), and declaring on `SessionStatsSnapshot` (seven-field summary subset - would re-create the rollback disagreement).

## Alternatives considered

- Reset the five foreign counters too (rejected - Plan Design decision 2: they are process-lifetime owners in `shared`/history, labeled via `counter_scopes` (new) instead).

## Implementation

### Target file
`scripts/agent/context.py`

### Procedure

1. In commit 1 (Plan phase 3): add `reset_session(self) -> None` as a method of `RuntimeStats` with the nine assignments and a docstring stating the declaration rule (every field of this dataclass is per-session and is covered here); no other change to context.py.
2. Run `uv run ruff check scripts/agent` and `uv run mypy scripts/agent` with the sibling edits landed; the docstring test suite (tests/agent/test_docstrings.py) sees the new documented method (no baseline removals).

### Method

- One new documented method (~12 lines); zero edits to the existing field declarations.

### Details

- AC-2 grep gate: `rg -n "stat_turns = 0" scripts/` hits exactly one place - `reset_session()` - once the sibling delegation removes the four old assignments from the relocated helper (sibling procedure 02).
- AC-2 also pins a test assertion that every `SessionStatsSnapshot` field name maps to a `RuntimeStats` field covered by `reset_session()` (subset check, delivered in sibling procedure 06).

## Compatibility considerations

- No signature or field changes; existing construction defaults stay byte-identical (AC-6 mypy green).

## Security considerations

- Pure state mutation; no I/O.

## Rollback considerations

- Commit 1 reverts as one unit (with the sibling delegation, reads, tests).

## Validation plan

- `rg -n "stat_turns = 0" scripts/`: exactly one hit in reset_session() (AC-2).
- `uv run mypy scripts/agent` green; the nine fresh values asserted by the sibling transition regressions (AC-1).

## Completion criteria

- The per-session counter set is declared once on `RuntimeStats` and reset covers all nine fields (REQ-001, REQ-003; AC-1, AC-2).

## Out of Scope

- the helper delegation (sibling procedure 02), the summary reads and `counter_scopes` (new) (sibling procedure 03), and the tests (sibling procedures 05-06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add reset_session() with the nine fresh-value assignments and the declaration-rule docstring | Pending | — | — | REQ-001, REQ-003; commit 1; Plan step 3 |
| 2 | Run ruff/mypy with the sibling edits landed | Pending | — | — | AC-2, AC-6 |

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
- **Requirement ID**: REQ-001, REQ-003
- **Source issue**: issues/done/20261214-111831_sessrev007_reset-all-session-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-193200_sessrev007_reset-all-session-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-073733
- **Related target files**: `scripts/agent/context.py`
