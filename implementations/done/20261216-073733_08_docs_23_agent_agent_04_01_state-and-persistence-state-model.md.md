## Goal

- Add one sentence under 'Key Constraints / Separation of State Scopes' (docs/23_agent/agent_04_01_state-and-persistence-state-model.md:166-168) stating that the per-session counter set is declared by `RuntimeStats.reset_session()` in scripts/agent/context.py (REQ-007).

## Scope

**Release unit**: message and documentation

## Assumptions

- Verified at HEAD 146f02001: '## Key Constraints' at :166, '### Separation of State Scopes' at :168. The sentence lands adjacent to the ownership sentence the sessrev006 procedure (pass 20261216-071505_08) adds to the same subsection - sequenced edits under the declared order, judged non-conflicting at freeze (Plan Assumptions step 8b); sessrev010/011 prose lives in other sections (already landed, untouched).
- Commit order is the Plan's Release units: commit 1 combines phases 2-3 (the two failing-first transition regressions, the fresh-summary regression, the reset declaration, the delegation, the typed reads, `counter_scopes` (new), and the EXPECTED_KEYS update are one atomic commit - any split leaves a suite red, e.g. 21-key roundtrip vs 20-key assembly); commit 2 is phases 4-5 (the `/clear` message wording and the three docs edits) closed by the gates.
- Verified at HEAD 146f02001 during revalidation: the replrev012 procedure `_02` landed in commit d7cf7d742 (no _safe remains; `_int_safe` reads at scripts/agent/commands/cmd_config_stats.py:75-84, direct reads at :72-74, :95-98), so the Plan's earlier 'pending procedure' assumption was corrected; the five `getattr` counter reads this Plan replaces sit at scripts/agent/session_persister.py:415-417 and :420-423 behind the collaborator `None` extractions at :386-388; `capture_snapshot()` is at :165-185 (not :387); `RuntimeStats` fields are at scripts/agent/context.py:281-292; test_agent_cmd_config.py seeds sit at :47-48, :86-92, :113, :139, :160-162 after the commands test-dedup commit 6fde27d82; 21 plan citations were corrected.

## Design decisions

- One sentence naming the declaration site - where the next added counter must be reset - kept separate from the ownership sentence (who calls) so the subsection reads ownership first, declaration second (REQ-007, Documentation Impact).

## Alternatives considered

- A new subsection (rejected - Issue Documentation Impact pins one sentence).
- Repeating the survivor list here (rejected - the per-scope lists live in agent_03_03/agent_10_05; duplication invites drift).

## Implementation

### Target file
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

### Procedure

1. In the docs commit (Plan phase 4): append the declaration sentence to the 'Separation of State Scopes' subsection; run `uv run python tools/check_docs_quality.py` with the sibling docs edits.

### Method

- One prose sentence.

### Details

- No line-number coupling to the sessrev006 sentence: insert after it lands (commit order is 006 -> 007 at procedure-execution time).

## Compatibility considerations

- Doc-only; predecessor sentences in other sections stay byte-identical.

## Security considerations

- Documentation only.

## Rollback considerations

- The docs commit reverts alone (Release unit 2).

## Validation plan

- agent_04_01 names `RuntimeStats.reset_session()` as the declaration site; `check_docs_quality.py` green (AC-5).

## Completion criteria

- The state-model doc points to the single declaration of the per-session set (REQ-007; AC-5).

## Out of Scope

- the scope-policy paragraph (sibling procedure 07) and the summary reader doc (sibling procedure 09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the declaration-site sentence to the subsection | Completed | — | 2026-12-17 | REQ-007; commit 2; Plan step 4 |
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
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 097088026: `## Key Constraints` at :166 and `### Separation of State Scopes` at :168 held; the sessrev006 ownership sentence had landed in the same paragraph (declared order 006 -> 007), and the step 8b non-conflict judgment was re-confirmed at HEAD - this Plan adds a separate sentence.
- Executed in commit fc80fceb2: the declaration sentence joined the paragraph after the ownership sentence - the per-session counter set is declared once by `RuntimeStats.reset_session()` in `scripts/agent/context.py` and a new per-session counter field must be reset there; ownership first, declaration second as the Design decisions pinned; no survivor list repeated (drift-duplication rejected as designed); all other sections byte-identical (AC-5).
- Gates in the commit: `check_docs_quality.py` and `check_docs_consistency.py --domain agent` green with the sibling docs edits. Full gates Pass at base 097088026652b707282c0ea2166f7566d49a9792 (tests/agent 5787 = 5783 + 4 as the Plan predicted; lint-imports 10 kept / 0 broken; ruff/mypy/pre-commit/reference-drift green).
