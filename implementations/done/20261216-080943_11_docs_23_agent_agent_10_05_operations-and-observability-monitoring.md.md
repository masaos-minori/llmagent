## Goal

- Add one sentence in the shutdown neighborhood (the diagnostics-logging bullet at docs/23_agent/agent_10_05_operations-and-observability-monitoring.md:125) stating that session-finalization warnings go to the active output sink and fall back to the log (REQ-007).

## Scope

**Release unit**: docs and index

## Assumptions

- Verified at HEAD 146f02001: the anchor is the bullet "A failure to persist diagnostics is logged at DEBUG level and never blocks conversation continuation or session shutdown." at :125 (the census's ":126").
- Sequencing: the sessrev005 and sessrev007 procedures add monitoring sentences in the same neighborhood; this Plan adds one sentence adjacent to them without rewriting their rows (Step 8b).
- Commit order is the Plan's Release units: commit 1 (phases 1-3) is the atomic behavior change - the failing-first tests, the new `LogWarningSink`, the deleted `_LogWarningSink`, the `for_context` keyword, the threading rows, and the two pinned-assertion updates; intermediate states would either break the pinned call-shape assertions or leave a second sink in place (AC-1/AC-2). Commit 2 (phases 4-5) is the docs rewrite plus the manifest/index regeneration, closed by the gates.
- Verified at HEAD 146f02001 during revalidation (the Plan's census was taken at `e18fd3440`): `WarningSink` protocol at scripts/agent/session_persister.py:59-64 with the module logger at :49 and the five `self._view.write_warning` sites at :159/:336/:437/:458/:464; `_LogWarningSink` at scripts/agent/services/session_transition.py:47-52 with `for_context` at :95-100 (hard-coded sink at :100) and the `agent.session_persister` import at :32; `_finalize_old_session` at :147-178. The replrev009/010 dependencies are recorded Completed in their Plans' Work Items and landed (commits 71f21c3b6, 79a1db1f1): scripts/agent/cli_view.py is now 159 lines with `CLIView` at :23 and its `write_warning` delegation at :137-139, and CliOutputPort.write_warning sits at scripts/agent/commands/output_port.py:200. Collections re-measured: 161 (104 / 19 / 38) for the three named suites.

## Design decisions

- State the rule where shutdown logging is described - the monitoring chapter is where an operator looks for where a warning went (Issue Documentation Impact).

## Alternatives considered

- Put the sentence only in `agent_07_07` (rejected - the Issue's Documentation Impact names the shutdown neighborhood, and the headless case is an observability fact).

## Implementation

### Target file
`docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`

### Procedure

1. In the docs commit (Plan phase 4): add one sentence adjacent to the :125 bullet; the bullet itself and the neighbouring sessrev005/007 sentences stay byte-identical.
2. Run `uv run python tools/check_docs_quality.py` with the sibling docs rows.

### Method

- One sentence added.

### Details

- The sentence names the fallback logger without prescribing its level (the text is WARNING today; the Plan makes no log-level choice - log level/format choices elsewhere are Out-of-Scope).

## Compatibility considerations

- Doc-only.

## Security considerations

- Documentation only.

## Rollback considerations

- The docs commit reverts alone (Release unit 2).

## Validation plan

- `agent_10_05` states the sink-selection sentence (AC-5).
- `check_docs_quality.py` green (AC-5).

## Completion criteria

- The monitoring chapter states where finalization warnings land on both paths (REQ-007; AC-5).

## Out of Scope

- the slash-commands sentence (sibling procedure 10) and the generated index (sibling procedures 12-13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the sink-selection sentence near :125 | Completed | — | 2026-12-17 | REQ-007; commit 2; Plan step 4 |
| 2 | Run the docs gates with the sibling docs rows | Completed | — | 2026-12-17 | AC-5 |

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
- **Source issue**: issues/done/20261214-112930_sessrev012_declare-warning-sink-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-194515_sessrev012_declare-warning-sink-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-080943
- **Related target files**: `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 31e86c8d5: the anchor bullet "A failure to persist diagnostics is logged at DEBUG level and never blocks conversation continuation or session shutdown." was found at :127 (the procedure verified it at :125 at HEAD 146f02001 - shifted two lines by the neighbouring sessrev005/007 sentences, which stayed byte-identical as the step 8b non-conflict judgment required).
- Executed in commit c9e1cf103: one bullet added adjacent to it - "Session-finalization warnings go to the active output sink when the transition entry point supplies one (`CLIView` for `/clear new` and `/session load`), and fall back to the `agent.session_persister` logger otherwise." - naming the fallback logger without prescribing its log level (the text is WARNING today; level/format choices stay Out-of-Scope); the anchor bullet and the sessrev005/007 neighbours are byte-identical in the diff (REQ-007). Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): session_persister.py 466 -> 506 lines (protocol :59-64 -> :72-76, five `self._view.write_warning` sites :159/:336/:437/:458/:464 -> :172/:371/:477/:498/:504, drive site census :458 -> :498); session_transition.py 223 -> 221 (`for_context` :95-100 -> :93-98, hard-coded sink :100 -> :98; the :47-52 and :32 pins were exact); cmd_session.py call :539 -> :525-527; test_session_transition.py 387 -> 439 (caplog pin :165-178 -> :195-208); test_agent_cmd_session.py 1729 -> 1827 (assertion :400 -> :404); test_conversation_service.py patch :92-94 -> :96-99, assertion :96 -> :101; manifest `WarningSink` entry :1727-1728 -> :1723-1726; agent_10_05 bullet :125 -> :127.
- Gates in the commit: `check_docs_quality.py` and `check_docs_consistency.py --domain agent` report no issues with the sibling docs rows (AC-5). Full gates Pass at base 31e86c8d5f795553e67f274b3ba9359abf511796 (tests/agent 5789 = the 5787 baseline + the 2 new tests, as the Plan predicted; lint-imports 10 kept / 0 broken; check_test_taxonomy green after the separate debt-fix commit b1402e489 that classified tests/agent/test_session_store_repo.py - pre-existing sessrev003-era gate debt unrelated to this Plan; ruff/mypy/pre-commit/reference-drift green).
