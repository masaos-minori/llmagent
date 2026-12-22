## Goal
State the shipped override decision in the turn-flow overview (`REQ-003`; `REQ-007`).

## Scope
**Release unit**: mdq-vocabulary-and-override

## Assumptions
- Depends on seq 06 and seq 07.

## Design decisions
- Reword one bullet.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-01 to UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`docs/23_agent/agent_03_01_turn-processing-flow-overview.md`

### Procedure
- `:108`: replace the sentence with: `If \`ctx.cfg.mdq_rag_mode\` is \`"mdq"\` or \`"rag"\` (default \`"auto"\`, read at startup from \`agent.toml\`; an agent restart applies a change), that setting is used as is and is not second-guessed by the keyword validation; otherwise keyword heuristics decide MDQ vs RAG.`

### Method
- Edit that one bullet only.

### Details
- Keep the following availability-fallback bullet unchanged.

## Compatibility considerations
N/A: the only behavior changes are the ones recorded in the Plan (classifier-only terms keep the MDQ hint; an explicit override is honored; an invalid override value is rejected at load).

## Security considerations
N/A: no input, path, or trust boundary changes; the new value is checked against a closed set at load.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain agent`; `uv run python tools/check_docs_quality.py`; `uv run python tools/check_docs_content_policy.py --strict`.

## Completion criteria
- The sentence describes the real, now-readable key.

## Out of Scope
- Other pages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the bullet | Completed | — | 20261222-175048 | Files: docs/23_agent/agent_03_01_turn-processing-flow-overview.md. Bullet reworded with the procedure sentence. |
| 2 | Run the documentation checkers | Completed | — | 20261222-175048 | check_docs_quality Pass; check_docs_content_policy --strict Pass; check_docs_consistency --domain agent reports one warning: agent_13_reference-api-generated.md:116 still cites the deleted module, which seq 15 regenerates. |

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
- **Requirement ID**: `REQ-003`, `REQ-007`
- **Source issue**: issues/20261221-010543_replrev006_mdq-keyword-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-102614_replrev006_mdq-keyword-vocabulary-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-105643
- **Related target files**: `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`
