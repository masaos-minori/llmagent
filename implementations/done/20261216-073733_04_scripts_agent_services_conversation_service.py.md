## Goal

- Tighten the plain `/clear` result message (scripts/agent/services/conversation_service.py:53) and the log line (:49) to name the declared set ('per-session counters reset'), so both match the corrected reset semantics (REQ-006).

## Scope

**Release unit**: message and documentation

## Assumptions

- Verified at HEAD 146f02001 (57 lines): log line :49 'History cleared; session stats reset', result-message first fragment :53 'In-memory conversation history cleared and session stats reset. '; the reset call is :48 (import repointed by the sessrev006 procedure - disjoint row, Plan Assumptions step 8b).
- Process-lifetime counters keep their values after `/clear`; the wording names the declared per-session set only - the full per-scope breakdown is documented in agent_03_03/agent_10_05, not in the one-line message (REQ-006).
- Commit order is the Plan's Release units: commit 1 combines phases 2-3 (the two failing-first transition regressions, the fresh-summary regression, the reset declaration, the delegation, the typed reads, `counter_scopes` (new), and the EXPECTED_KEYS update are one atomic commit - any split leaves a suite red, e.g. 21-key roundtrip vs 20-key assembly); commit 2 is phases 4-5 (the `/clear` message wording and the three docs edits) closed by the gates.
- Verified at HEAD 146f02001 during revalidation: the replrev012 procedure `_02` landed in commit d7cf7d742 (no _safe remains; `_int_safe` reads at scripts/agent/commands/cmd_config_stats.py:75-84, direct reads at :72-74, :95-98), so the Plan's earlier 'pending procedure' assumption was corrected; the five `getattr` counter reads this Plan replaces sit at scripts/agent/session_persister.py:415-417 and :420-423 behind the collaborator `None` extractions at :386-388; `capture_snapshot()` is at :165-185 (not :387); `RuntimeStats` fields are at scripts/agent/context.py:281-292; test_agent_cmd_config.py seeds sit at :47-48, :86-92, :113, :139, :160-162 after the commands test-dedup commit 6fde27d82; 21 plan citations were corrected.

## Design decisions

- Wording-only change: no control-flow, message-structure, or return-shape edit; the fragments stay single sentences so the existing substring assertions in tests/agent/services/test_conversation_service.py keep working (message assertions re-checked at execution, target-file row).

## Alternatives considered

- Enumerate all nine field names in the user message (rejected - REQ-006 pins naming the declared set, not a field dump).

## Implementation

### Target file
`scripts/agent/services/conversation_service.py`

### Procedure

1. In the docs commit (Plan phase 4): edit only the two wording fragments at :49 and :53 to name 'per-session counters' (Required Changes bullet 4).
2. Run `uv run pytest tests/agent/services/test_conversation_service.py -q` with the siblings: collection unchanged (paired 23 with tests/agent/test_session_correlation_refresh.py at HEAD, re-captured), all green.

### Method

- Two string fragments; zero structural change.

### Details

- The patch target `agent.services.session_transition.reset_session_stats` pinned at tests/agent/services/test_conversation_service.py:214 stays byte-identical (AC-7).

## Compatibility considerations

- User-visible wording change only; any test asserting exact message substrings is re-checked at execution (target-file row) before the docs gate.

## Security considerations

- Documentation-level wording in a result message.

## Rollback considerations

- The docs commit reverts alone (Release unit 2).

## Validation plan

- `git diff`: only the two message fragments changed (AC-5).
- The suite stays green with the message assertions untouched unless the execution re-check finds a stale exact-string pin (recorded if it fires).

## Completion criteria

- The `/clear` message and log claim exactly what the declared reset now does (REQ-006; AC-5).

## Out of Scope

- the clear_conversation flow, the :48 call site, and the docs files (sibling procedures 07-09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the :49 log and :53 message fragments to name the per-session set | Completed | — | 2026-12-17 | REQ-006; commit 2; Plan step 4 |
| 2 | Run the conversation-service suite with the siblings landed | Completed | — | 2026-12-17 | AC-5 |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/done/20261214-111831_sessrev007_reset-all-session-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-193200_sessrev007_reset-all-session-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-073733
- **Related target files**: `scripts/agent/services/conversation_service.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 097088026: the file is 57 lines with the sessrev006 import repoint only - anchors held exactly: reset call :48, log line :49, result-message first fragment :53; the repo grep showed no test pinning the exact strings `session stats reset` or the log line, so the wording change was conflict-free (the message re-check the procedure ordered ran before the edit).
- Executed in commit fc80fceb2: the log line became `History cleared; per-session counters reset` and the message fragment `In-memory conversation history cleared and per-session counters reset. ` - naming the declared set without enumerating fields (REQ-006); flow, return shape and fragment structure untouched, and the :48 call site stays byte-identical.
- Gates in the commit: all message assertions stay green unedited - the `startswith('In-memory conversation history cleared')` pins in `test_conversation_service.py` and the `In-memory conversation history cleared` / `saved messages remain in the database` pins in `test_agent_cmd_context.py` all match the new wording (93 passed over those two files plus `test_session_correlation_refresh.py`); the patch target at `test_conversation_service.py` stays byte-identical (AC-7). Full gates Pass at base 097088026652b707282c0ea2166f7566d49a9792 (tests/agent 5787 = 5783 + 4 as the Plan predicted; lint-imports 10 kept / 0 broken; ruff/mypy/pre-commit/reference-drift green).
