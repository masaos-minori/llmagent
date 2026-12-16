## Goal

- Add one ownership sentence under 'Key Constraints / Separation of State Scopes' (docs/23_agent/agent_04_01_state-and-persistence-state-model.md:166-168): session-lifecycle state operations (counter reset, correlation refresh) live in the state layer (`agent.session_lifecycle`) and are called by services; the command layer only formats (REQ-006).

## Scope

**Release unit**: generated index and ownership docs

## Assumptions

- Verified at HEAD 146f02001: '## Key Constraints' at :166, '### Separation of State Scopes' at :168; the sentence joins that subsection without re-editing predecessor prose.
- Gated predecessor prose in this file: sessrev010 (pass 20261216-053236_03) and sessrev011 (pass 20261216-054719_05) landed their title-truncation/target-ownership sentences in a different section (archived plans plans/done/20261215-182134_sessrev010_name-title-truncation-caps.md and plans/done/20261215-182641_sessrev011_own-title-target-once.md); the Plan's step 8b judgment verified them non-conflicting (sequencing, different section).
- Commit order is the Plan's Release units: commit 1 combines phases 1-2 (the new module, the deletions, and all four import repoints are one atomic commit - the Issue's AI Implementation Instruction pins 'Update every import site and every test patch target in the same commit'); commit 2 is phase 3 (index regeneration plus the agent_04_01 sentence); phase 4 is the gate run.
- Verified at HEAD 146f02001 during revalidation: the agent_14 helper rows are :51-52 (not :50-51), the MixinBase class body is :41-50 (not :42-51), the repl_input_loop SchemaMissingError import is :27 (not :26), and replrev008's three procedures landed in commit 64c51e0b8 - the helper import sits at scripts/agent/repl_input_loop.py:17 with the startup call at :122, and the refresh_session_correlation docstring is the post-`_02` text at scripts/agent/commands/mixin_base.py:30-38; 21 plan citations were corrected.

## Design decisions

- One additive sentence, no `.importlinter` decision text: the direction-contract question (Issue Unresolved Question 1) stays deliberately open and recording it in skills/DESIGN.md or rules/env.md is out of this Plan (REQ-006, Documentation Impact).

## Alternatives considered

- Recording a direction-contract decision here (rejected - the Issue defers it; AC-7 checks its absence).
- A new subsection for the ownership rule (rejected - one sentence under the existing subsection is the Issue's Documentation Impact wording).

## Implementation

### Target file
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

### Procedure

1. In commit 2 (Plan phase 3): append the ownership sentence to the 'Separation of State Scopes' subsection.
2. Run `uv run python tools/check_docs_quality.py` with the sibling regeneration in the same commit.

### Method

- One prose sentence; no structural doc changes.

### Details

- The sentence names the state-layer module and the command-formatting boundary; it does not claim an enforced contract.

## Compatibility considerations

- sessrev010/011 prose in this file stays byte-identical - different section (AC-7 diff check).

## Security considerations

- Documentation only.

## Rollback considerations

- Commit 2 reverts alone (Release unit 2).

## Validation plan

- agent_04_01 contains the ownership sentence and no contract-decision text (AC-7).
- `uv run python tools/check_docs_quality.py` green (AC-7).

## Completion criteria

- The state-model doc states the ownership rule the relocation implements (REQ-006; AC-7).

## Out of Scope

- skills/DESIGN.md, rules/env.md, the contract decision (deferred), and the generated index (sibling procedure 07).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the ownership sentence to 'Separation of State Scopes' | Completed | — | 2026-12-17 | REQ-006; commit 2; Plan step 3; Gated: plans/done/20261215-182134_sessrev010_name-title-truncation-caps.md and plans/done/20261215-182641_sessrev011_own-title-target-once.md landed prose in this file (different section) first |
| 2 | Run the docs gates with the sibling regeneration | Completed | — | 2026-12-17 | AC-7 |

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
- **Source issue**: issues/done/20261214-111830_sessrev006_move-session-stat-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-191808_sessrev006_move-session-stat-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-071505
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD fda419eb4: `## Key Constraints` at :166 and `### Separation of State Scopes` at :168 held exactly even after the sessrev010/011 prose commits (637b602be, f0aa7943c) - those landed in different sections, the step 8b non-conflict judgment re-confirmed at HEAD.
- Executed in commit 6cb05fbf9: one ownership sentence appended to the `Separation of State Scopes` paragraph - lifecycle state operations (counter reset, correlation refresh) live in the state layer (`agent.session_lifecycle`) and are called by services; the command layer only formats. No `.importlinter` contract-decision text anywhere in the diff (AC-7, Issue Q1 stays deliberately open); the sessrev010/011 sentences are byte-identical.
- Gates in the commit: `check_docs_quality.py` and `check_docs_consistency.py --domain agent` green with the sibling regeneration. Full gates Pass at base fda419eb4045fbca9f3d587f46f0a8f60519e0e5 (tests/agent 5783, zero delta from the pre-batch baseline; lint-imports 10 kept / 0 broken with .importlinter absent from the diff; ruff/mypy/pre-commit/reference-drift green).
