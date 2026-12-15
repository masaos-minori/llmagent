## Goal

- Regenerate the generated API index so the helper rows move from the `mixin_base.py` row pair (docs/23_agent/agent_14_reference-api-subpackages-generated.md:51-52 at HEAD) to a `scripts/agent/session_lifecycle.py` row pair reflecting the relocated definitions (REQ-005).

## Scope

**Release unit**: generated index and ownership docs

## Assumptions

- Verified at HEAD 146f02001: `:51-52` are the two helper rows attributed to `scripts/agent/commands/mixin_base.py` (formerly cited as `:50-51`; drift fixed during revalidation). Top-level public functions are manifest entries, so both helpers appear in the new module's rows once commit 1 lands (REQ-005).
- Tool-owned file: edited only by `uv run python tools/generate_reference_table.py --manifests`; never hand-edited.
- Commit order is the Plan's Release units: commit 1 combines phases 1-2 (the new module, the deletions, and all four import repoints are one atomic commit - the Issue's AI Implementation Instruction pins 'Update every import site and every test patch target in the same commit'); commit 2 is phase 3 (index regeneration plus the agent_04_01 sentence); phase 4 is the gate run.
- Verified at HEAD 146f02001 during revalidation: the agent_14 helper rows are :51-52 (not :50-51), the MixinBase class body is :41-50 (not :42-51), the repl_input_loop SchemaMissingError import is :27 (not :26), and replrev008's three procedures landed in commit 64c51e0b8 - the helper import sits at scripts/agent/repl_input_loop.py:17 with the startup call at :122, and the refresh_session_correlation docstring is the post-`_02` text at scripts/agent/commands/mixin_base.py:30-38; 21 plan citations were corrected.

## Design decisions

- Regeneration must run after commit 1 lands (Plan Release unit 2: 'regeneration reflects the code commit'); the same guarded pipeline regenerates `agent_13`, expected no-change (no helper rows at HEAD - census recorded), and `agent_12` has no helper rows.

## Alternatives considered

- Manual row edit (rejected - generated files are tool-owned).

## Implementation

### Target file
`docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Procedure

1. In commit 2 (Plan phase 3): run `uv run python tools/generate_reference_table.py --manifests`; review the diff row-by-row (UNK-02): the expected change is the two helper rows relocating to the session_lifecycle row pair; any unrelated manifest churn is reported, not hidden.
2. Run `uv run python tools/generate_reference_table.py --check` and `uv run python tools/check_docs_quality.py` in the same commit (with the sibling agent_04_01 sentence).

### Method

- Tool regeneration; zero hand edits.

### Details

- The mixin_base row pair at :51-52 disappears (helpers gone); the new row pair lists `reset_session_stats` and `refresh_session_correlation` against session_lifecycle.py with the corrected docstring first lines (AC-6).

## Compatibility considerations

- Generated file only; the regeneration diff touches the generated docs and the manifest (AC-6).

## Security considerations

- Documentation regeneration only.

## Rollback considerations

- Commit 2 reverts alone (Release unit 2).

## Validation plan

- `git diff -- docs/23_agent/agent_14_reference-api-subpackages-generated.md`: helper rows relocated, no unrelated churn or reported churn (AC-6, UNK-02).
- `generate_reference_table.py --check` and `check_docs_quality.py` green (AC-6, AC-7).

## Completion criteria

- The generated index attributes both helpers to the state-layer module (REQ-005; AC-6).

## Out of Scope

- agent_13/agent_12 content (checked, expected unchanged) and the prose sentence (sibling procedure 08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the index after commit 1 and review the diff row-by-row | Pending | — | — | REQ-005; commit 2; Plan step 3; UNK-02 review recorded |
| 2 | Run the docs gates with the sibling sentence in the same commit | Pending | — | — | AC-6, AC-7 |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/done/20261214-111830_sessrev006_move-session-stat-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-191808_sessrev006_move-session-stat-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-071505
- **Related target files**: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
