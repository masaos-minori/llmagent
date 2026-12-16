## Goal

- At the relocated location scripts/agent/session_lifecycle.py (created by the sessrev006 procedure pass 20261216-071505_01; absent at HEAD), replace `reset_session_stats()`'s four assignments with a delegation to `ctx.stats.reset_session()` and correct its docstring to the declared nine-field set (REQ-002). `refresh_session_correlation()` is untouched.

## Scope

**Release unit**: declaration + reset + summary reads + their test updates

## Assumptions

- Sequenced dependency: the sessrev006 relocation lands first (Plan Depends on row; relocation predecessor pass 20261216-071505). The helper's pre-delegation body is the byte-identical copy of scripts/agent/commands/mixin_base.py:19-27 (four `ctx.stats.*` assignments, verified at HEAD 146f02001); its docstring carries the caller list corrected by sessrev006 REQ-001.
- The corrected docstring text is pinned by REQ-002: 'Reset every per-session counter (all `RuntimeStats` fields) to fresh-session values; token counters become not-measured (`None`)' (Required Changes bullet 4).
- Commit order is the Plan's Release units: commit 1 combines phases 2-3 (the two failing-first transition regressions, the fresh-summary regression, the reset declaration, the delegation, the typed reads, `counter_scopes` (new), and the EXPECTED_KEYS update are one atomic commit - any split leaves a suite red, e.g. 21-key roundtrip vs 20-key assembly); commit 2 is phases 4-5 (the `/clear` message wording and the three docs edits) closed by the gates.
- Verified at HEAD 146f02001 during revalidation: the replrev012 procedure `_02` landed in commit d7cf7d742 (no _safe remains; `_int_safe` reads at scripts/agent/commands/cmd_config_stats.py:75-84, direct reads at :72-74, :95-98), so the Plan's earlier 'pending procedure' assumption was corrected; the five `getattr` counter reads this Plan replaces sit at scripts/agent/session_persister.py:415-417 and :420-423 behind the collaborator `None` extractions at :386-388; `capture_snapshot()` is at :165-185 (not :387); `RuntimeStats` fields are at scripts/agent/context.py:281-292; test_agent_cmd_config.py seeds sit at :47-48, :86-92, :113, :139, :160-162 after the commands test-dedup commit 6fde27d82; 21 plan citations were corrected.

## Design decisions

- Delegation, not re-enumeration (Plan Design decision 1): the helper keeps its name and signature so the three call sites (scripts/agent/services/session_transition.py:187, :195; scripts/agent/services/conversation_service.py:48) and the three test patch targets stay valid byte-identically - only the body delegates (AC-7, sessrev006 AC-5 carry-over).

## Alternatives considered

- Inline `ctx.stats.reset_session()` at each call site and delete the helper (rejected - the helper is the named seam the patch targets and the startup flows depend on; sessrev006 froze it as the module's public operation).

## Implementation

### Target file
`scripts/agent/session_lifecycle.py` (new)

### Procedure

1. In commit 1 (Plan phase 3): in scripts/agent/session_lifecycle.py, replace the four assignment lines of `reset_session_stats()` with `ctx.stats.reset_session()` and rewrite the docstring first line to the REQ-002 text; leave `refresh_session_correlation()` and the module imports untouched (the TYPE_CHECKING AgentContext import already exists from sessrev006).
2. Run `uv run pytest tests/agent/test_session_correlation_refresh.py tests/agent/services/test_session_transition.py -q` with the siblings: 23 collected (paired baseline, re-captured), transition suite at 21 after sibling 05.

### Method

- One body swap (four lines to one) plus the docstring line.

### Details

- The old four assignments (`stat_turns`/`stat_tool_calls`/`stat_tool_errors` to 0 and `stat_latency` to {}) are exactly the subset the AC-2 uniqueness grep must lose here.

## Compatibility considerations

- Call-site behavior only widens (five more fields reset); no signature, import, or control-flow change (REQ-007 of sessrev006 unaffected).

## Security considerations

- Pure state mutation.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- AC-2 grep sees no counter assignments left in this file (the only `stat_turns = 0` is reset_session()).
- `git diff`: only reset_session_stats()'s body/docstring changed (AC-5).

## Completion criteria

- The relocated helper resets the declared nine-field set via delegation, making its 'all per-session counters' claim literally true (REQ-002; AC-5).

## Out of Scope

- the declaration method (sibling procedure 01), the call sites, and the summary side.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delegate the helper body to ctx.stats.reset_session() with the corrected docstring | Completed | — | 2026-12-17 | REQ-002; commit 1; Plan step 3 |
| 2 | Run the paired suites with the siblings landed | Completed | — | 2026-12-17 | AC-4, AC-6 |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/done/20261214-111831_sessrev007_reset-all-session-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-193200_sessrev007_reset-all-session-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-073733
- **Related target files**: `scripts/agent/session_lifecycle.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 097088026: the sequenced dependency held - the sessrev006 relocation landed in commit 7502e0c71, so the helper was read at its new location (35-line `scripts/agent/session_lifecycle.py`) with the four-assignment body and the sessrev006-corrected caller docstring exactly as the procedure's Assumptions pinned; `refresh_session_correlation()` intact.
- Executed in commit 1b777ae00: the four assignments became `ctx.stats.reset_session()` and the docstring now carries the REQ-002 text ("Reset every per-session counter (all ``RuntimeStats`` fields) to fresh values ... token counters become not-measured (`None`)") with the caller list kept; `refresh_session_correlation()` is untouched (AC-5).
- Drift (scope, recorded): the delegation made five existing MagicMock-fixture tests fail at the suite run - the four `TestClearConversation` reset tests in `tests/agent/services/test_conversation_service.py` and `test_clear_resets_stats` in `tests/agent/commands/test_agent_cmd_context.py` seeded their counters on a `MagicMock` stats attribute, which a delegated `reset_session()` call silently no-ops on; the minimal fix gave those two `_make_ctx` fixtures a real `RuntimeStats` with the identical seeded values - the assertion bodies, the AC-7 patch targets, and every other test in both files stayed byte-identical, and UNK-03 held (`test_agent_cmd_config.py` has no stale post-reset assertion).
- Gates in the commit: `ruff`/`mypy scripts/agent` green with the siblings; the pinned patch targets (`agent.services.session_transition.reset_session_stats`, `agent.services.conversation_service.reset_session_stats`) stay valid - the imported name keeps its module and only its body delegates (AC-7); 561 passed over the five affected suites (21 + 44 + 17 + 9 + 470). Full gates Pass at base 097088026652b707282c0ea2166f7566d49a9792 (tests/agent 5787 = 5783 + 4 as the Plan predicted; lint-imports 10 kept / 0 broken; ruff/mypy/pre-commit/reference-drift green).
