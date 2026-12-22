## Goal
Document the new key in the agent-config inventory with its reload class (`REQ-003`; `REQ-008`).

## Scope
**Release unit**: mdq-vocabulary-and-override

## Assumptions
- Depends on seq 01, seq 04 and seq 06.
- Reload class definition: `[RESTART]` means the key is not a registry entry, `/reload` reports nothing, and the running object keeps the build-time value (`:104-112`).

## Design decisions
- Add one row in the existing table shape; add one bullet beside the `pending_timeout_minutes` rule bullet (`:118`) naming the accepted values.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-01 to UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

### Procedure
- After the `pending_timeout_minutes` row (`:154`) add `| \`mdq_rag_mode\` | mode_classification.classify_and_inject_mode | string (\`auto\`, \`mdq\`, \`rag\`) | n/a | \`auto\` | [RESTART] |`.
- After the bullet at `:118` add a bullet: `mdq_rag_mode` accepts `auto`, `mdq`, or `rag`; any other value is rejected at config load by the production config validator, naming the key.

### Method
- Edit those two places only; keep the page's wording style and the no-deployed-values rule.

### Details


## Compatibility considerations
N/A: the only behavior changes are the ones recorded in the Plan (classifier-only terms keep the MDQ hint; an explicit override is honored; an invalid override value is rejected at load).

## Security considerations
N/A: no input, path, or trust boundary changes; the new value is checked against a closed set at load.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain agent`; `uv run python tools/check_docs_quality.py`; `uv run python tools/check_docs_content_policy.py --strict`.

## Completion criteria
- The key inventory lists the key with `[RESTART]` and its accepted values.

## Out of Scope
- Other pages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the row and the rule bullet | Completed | — | 20261222-175155 | Files: docs/23_agent/agent_08_01_configuration-loading-agent-config.md. Row added after the pending_timeout_minutes row; rule bullet added after the pending_timeout_minutes bullet. |
| 2 | Run the documentation checkers | Completed | — | 20261222-175155 | check_docs_consistency --domain agent reports only the known agent_13_reference-api-generated.md:116 warning (seq 15 regenerates); check_docs_quality Pass; check_docs_content_policy --strict Pass. |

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
- **Requirement ID**: `REQ-003`, `REQ-008`
- **Source issue**: issues/20261221-010543_replrev006_mdq-keyword-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-102614_replrev006_mdq-keyword-vocabulary-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-105643
- **Related target files**: `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`
