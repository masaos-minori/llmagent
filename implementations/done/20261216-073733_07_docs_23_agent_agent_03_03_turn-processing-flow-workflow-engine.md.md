## Goal

- After the 'Turn State Mutation Reference' table (docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md:210-217), add a short scope-policy paragraph stating that all `RuntimeStats` fields are per-session and reset at every transition, naming the five process-lifetime `LLMClient`/`HistoryManager` counters that survive transitions (REQ-007).

## Scope

**Release unit**: message and documentation

## Assumptions

- Verified at HEAD 146f02001 (226 lines): the table spans :210-217; the `ctx.stats.stat_partial_completions` row is :216 and its 'Resets on session restart' claim - false against pre-change code - becomes code-true with commit 1 and stays (Background docs correction; the `ctx.stats.stat_turns` row is :215).
- Policy prose only, no new per-field table (Issue Documentation Impact); the paragraph names the declaration site (`RuntimeStats.reset_session()`) and the five survivor keys matching the `counter_scopes` (new) constant exactly (sibling procedure 03).
- Commit order is the Plan's Release units: commit 1 combines phases 2-3 (the two failing-first transition regressions, the fresh-summary regression, the reset declaration, the delegation, the typed reads, `counter_scopes` (new), and the EXPECTED_KEYS update are one atomic commit - any split leaves a suite red, e.g. 21-key roundtrip vs 20-key assembly); commit 2 is phases 4-5 (the `/clear` message wording and the three docs edits) closed by the gates.
- Verified at HEAD 146f02001 during revalidation: the replrev012 procedure `_02` landed in commit d7cf7d742 (no _safe remains; `_int_safe` reads at scripts/agent/commands/cmd_config_stats.py:75-84, direct reads at :72-74, :95-98), so the Plan's earlier 'pending procedure' assumption was corrected; the five `getattr` counter reads this Plan replaces sit at scripts/agent/session_persister.py:415-417 and :420-423 behind the collaborator `None` extractions at :386-388; `capture_snapshot()` is at :165-185 (not :387); `RuntimeStats` fields are at scripts/agent/context.py:281-292; test_agent_cmd_config.py seeds sit at :47-48, :86-92, :113, :139, :160-162 after the commands test-dedup commit 6fde27d82; 21 plan citations were corrected.

## Design decisions

- The paragraph closes the documentation half of the bug: the table's reset claims and the code agree, and the per-session vs process-lifetime split becomes explicit in the workflow-engine doc the table lives in (REQ-007).

## Alternatives considered

- Add a per-field table for the nine fields (rejected - the Issue pins 'no new per-field table').
- Edit the :216 row instead of adding the paragraph (rejected - the row claim becomes true; only the scope distinction needs stating).

## Implementation

### Target file
`docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`

### Procedure

1. In the docs commit (Plan phase 4): insert the scope-policy paragraph directly after the table's last row (:217); run `uv run python tools/check_docs_quality.py` with the sibling docs edits.

### Method

- One prose paragraph; zero table edits.

### Details

- The paragraph must not contradict agent_04_01/agent_10_05 (sibling procedures 08-09) - the three docs use the same five-key survivor list.

## Compatibility considerations

- Doc-only; generated pipeline untouched for this file.

## Security considerations

- Documentation only.

## Rollback considerations

- The docs commit reverts alone (Release unit 2).

## Validation plan

- The paragraph names all-nine per-session and the five survivors; `check_docs_quality.py` green (AC-5).

## Completion criteria

- The workflow-engine doc states the per-session/process-lifetime policy the code now implements (REQ-007; AC-5).

## Out of Scope

- the table rows, the declaration sentence (sibling procedure 08), and the summary reader doc (sibling procedure 09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the scope-policy paragraph after the mutation table | Completed | — | 2026-12-17 | REQ-007; commit 2; Plan step 4 |
| 2 | Run the docs gates with the sibling docs edits | Completed | — | 2026-12-17 | AC-5 |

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
- **Source issue**: issues/done/20261214-111831_sessrev007_reset-all-session-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-193200_sessrev007_reset-all-session-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-073733
- **Related target files**: `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 097088026: no drift - the file is unchanged since 146f02001 (226 lines); the table spans :210-217 with the `ctx.stats.stat_turns` row at :215 and the `ctx.stats.stat_partial_completions` row at :216 carrying the false-against-old-code "Resets on session restart" claim, verified exactly as recorded.
- Executed in commit fc80fceb2: one scope-policy paragraph inserted directly after the table's last row (zero table edits): all `RuntimeStats` fields are per-session and reset at every transition by `RuntimeStats.reset_session()` (declaration site named), the five `LLMClient`/`HistoryManager` survivors are named with the same five-key list as the `PROCESS_LIFETIME_COUNTER_KEYS` constant and `agent_10_05`, and the :216 row claim stays now code-true (REQ-007; AC-5).
- Gates in the commit: `check_docs_quality.py` and `check_docs_consistency.py --domain agent` green with the sibling docs edits. Full gates Pass at base 097088026652b707282c0ea2166f7566d49a9792 (tests/agent 5787 = 5783 + 4 as the Plan predicted; lint-imports 10 kept / 0 broken; ruff/mypy/pre-commit/reference-drift green).
