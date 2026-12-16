## Goal

- Replace the five `getattr(..., 0)` counter reads at scripts/agent/session_persister.py:415-417 and :420-423 with typed direct reads behind the existing `None` guards, and add the module-level `counter_scopes` (new) constant plus the `counter_scopes` (new) summary key (20 -> 21 keys) labeling the five process-lifetime counters (REQ-004, REQ-005).

## Scope

**Release unit**: declaration + reset + summary reads + their test updates

## Assumptions

- Verified at HEAD 146f02001 (466 lines): the five `getattr(` reads are exactly :415 (llm.stat_parse_errors), :416 (llm.stat_heartbeat_timeouts), :417 (llm.stat_reconnects), :420 (hist_mgr.stat_compress_count), :421-423 (hist_mgr.stat_fallback_truncate_count); the collaborator `None` extractions they rely on are :386 (`llm = ... if self._ctx.services is not None else None`) and :388 (`hist_mgr = services.hist_mgr if services is not None else None`); the summary dict is assembled at :408-431 (typed reads of the snapshot at :411-414, :418-419 stay).
- Pinned `None`-collaborator behavior (Plan Background): tests/agent/test_session_persister.py::_ctx sets `ctx.services = None` (:95) after seeding (:88-94), so the new reads must yield key-present-value-0 exactly like the getattr defaults (`obj.attr if obj is not None else 0`, Design decision 3) or the orjson roundtrip fails.
- Commit order is the Plan's Release units: commit 1 combines phases 2-3 (the two failing-first transition regressions, the fresh-summary regression, the reset declaration, the delegation, the typed reads, `counter_scopes` (new), and the EXPECTED_KEYS update are one atomic commit - any split leaves a suite red, e.g. 21-key roundtrip vs 20-key assembly); commit 2 is phases 4-5 (the `/clear` message wording and the three docs edits) closed by the gates.
- Verified at HEAD 146f02001 during revalidation: the replrev012 procedure `_02` landed in commit d7cf7d742 (no _safe remains; `_int_safe` reads at scripts/agent/commands/cmd_config_stats.py:75-84, direct reads at :72-74, :95-98), so the Plan's earlier 'pending procedure' assumption was corrected; the five `getattr` counter reads this Plan replaces sit at scripts/agent/session_persister.py:415-417 and :420-423 behind the collaborator `None` extractions at :386-388; `capture_snapshot()` is at :165-185 (not :387); `RuntimeStats` fields are at scripts/agent/context.py:281-292; test_agent_cmd_config.py seeds sit at :47-48, :86-92, :113, :139, :160-162 after the commands test-dedup commit 6fde27d82; 21 plan citations were corrected.

## Design decisions

- Typed reads, no helpers (Plan Design decision 3): reuse of `agent.services.context_view._int_safe` is rejected (couples the persistence layer to a stats helper); getattr-without-default is rejected (breaks the pinned None fixture). Renamed counter attributes become mypy errors instead of persisted zeros (AC-6 scratch-rename check).
- `counter_scopes` (new) is a module-level constant list `['parse_errors', 'heartbeat_timeouts', 'reconnects', 'compress_count', 'fallback_truncate_count']` (REQ-004; Assumptions: a constant, not a per-row computation) added to the summary as one key; additive JSON key only, no schema change (Persisted schema check).

## Alternatives considered

- Reset the foreign counters in this file (rejected - Plan Design decision 2: label, do not reset; llm_client.py/history.py stay byte-identical, AC-4 diff check).

## Implementation

### Target file
`scripts/agent/session_persister.py`

### Procedure

1. In commit 1 (Plan phase 3): rewrite the five reads as `llm.stat_parse_errors if llm is not None else 0` etc. behind the :386/:388 extractions; add the module-level constant and the `counter_scopes` (new) entry to the summary dict; touch nothing else (gates :209-210/:257-258, the close path, the except tuples, and the partial_sections logic are sessrev005-owned rows this Plan keeps).
2. Run `uv run pytest tests/agent/test_session_persister.py -q` with the siblings: 44 collected (42 post-sessrev005 + 2 from sibling 06, re-captured), all green; `uv run mypy scripts/agent` green - any collaborator-protocol gap is fixed at the protocol definition, never by re-introducing getattr (Risks row 4).

### Method

- Five read-site rewrites, one module constant, one summary key; zero other edits.

### Details

- AC-3 grep gate: `rg -n "getattr\(" scripts/agent/session_persister.py` reports no match after the change (all five HEAD matches are the counter reads).
- The summary contract becomes seven per-session keys + five process-lifetime keys + `counter_scopes` (new) (Architecture analysis); existing `session_diagnostics` rows keep their old JSON (no migration).

## Compatibility considerations

- Observable values identical for every reachable state (attributes always initialized at construction; None collaborators keep 0) - only the type-checking guarantee changes (Design decision 3).

## Security considerations

- Logging/persistence unchanged; no new I/O.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `rg -n "getattr\(" scripts/agent/session_persister.py`: no match (AC-3).
- `git diff -- scripts/shared/llm_client.py scripts/agent/history.py`: empty (AC-4).
- New-counter test with `ctx.services = None` yields the five keys with value 0 and `counter_scopes` (new) present (AC-3, AC-4).

## Completion criteria

- Silent getattr zeros are gone from the summary writer and the process-lifetime counters are labeled in the persisted summary (REQ-004, REQ-005; AC-3, AC-4).

## Out of Scope

- the owner objects' reset methods (out of Plan scope), the sessrev005-owned read-failure rows, and the roundtrip-test expectations (sibling procedure 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the five reads typed, add the counter_scopes constant and summary key | Completed | — | 2026-12-17 | REQ-004, REQ-005; commit 1; Plan step 3 |
| 2 | Run the persister suite at 44 collected and mypy with the siblings landed | Completed | — | 2026-12-17 | AC-3, AC-4, AC-6 |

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
- **Requirement ID**: REQ-004, REQ-005
- **Source issue**: issues/done/20261214-111831_sessrev007_reset-all-session-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-193200_sessrev007_reset-all-session-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-073733
- **Related target files**: `scripts/agent/session_persister.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 097088026: the file had grown 466 -> 490 lines since the procedure's census - the sessrev005 Plan (declared predecessor, commit ef15c648d) landed as expected, shifting the five `getattr` reads from :415-417/:420-423 to :439-441/:444-447 and the `None` extractions from :386/:388 to :410/:412; the `partial_sections` logic the procedure names as sessrev005-owned rows was present and left untouched.
- Executed in commit 1b777ae00: the five reads became `obj.attr if obj is not None else 0` typed reads behind the same extractions; the module-level `PROCESS_LIFETIME_COUNTER_KEYS` constant (the five summary keys) was added under `SESSION_STORE_KEY` and the `counter_scopes` entry joined the summary dict after `rag_stage_outcomes` (20 -> 21 keys, AC-4); no helper was introduced (replrev012's decision inherited). Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): session_persister.py grew 466 -> 490 lines in sessrev005 commit ef15c648d (getattr reads :415-417/:420-423 -> :439-441/:444-447, None extractions :386/:388 -> :410/:412); test_session_transition.py 387 -> 390 (pin :349 -> :352, patch targets :257/:361 -> :260/:364); test_session_persister.py 749 -> 863 (_ctx :85-97, EXPECTED_KEYS :306-327); agent_10_05 143 -> 144 (sessrev005 docs commit 94ffa88e9).
- Gates in the commit: `rg -n "getattr\(" scripts/agent/session_persister.py` reports no match (AC-3); `git diff -- scripts/shared/llm_client.py scripts/agent/history.py scripts/agent/commands/cmd_config_stats.py` is empty (AC-4); `mypy scripts/agent` green with no protocol fix needed, and the scratch-rename check proved a renamed counter now fails statically instead of persisting a silent zero (AC-6). Full gates Pass at base 097088026652b707282c0ea2166f7566d49a9792 (tests/agent 5787 = 5783 + 4 as the Plan predicted; lint-imports 10 kept / 0 broken; ruff/mypy/pre-commit/reference-drift green).
