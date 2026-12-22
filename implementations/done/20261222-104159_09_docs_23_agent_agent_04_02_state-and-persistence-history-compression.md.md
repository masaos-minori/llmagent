## Goal
Make the compression page state the shared write path and the `/compact` failure behavior (`REQ-008`: documentation matches shipped behavior).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Depends on `seq` 06 and `seq` 07: the statement describes behavior those procedures ship.
- Docs content policy (`skills/DESIGN.md`): state the contract, not per-method plumbing.

## Design decisions
- Reword `:96` so both compression entry points write the compressed snapshot through the persistence boundary, with the repository's `replace_messages` underneath, instead of naming `AgentSession.replace_messages()`.
- Add one short paragraph to `### Compression Persistence Model`: a failed commit restores the stored rows, `sessions.undo_floor_message_id`, and the in-memory history on both paths and reports the failure; a failed restore marks the session degraded; `/compact` refuses a degraded session.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-03, UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`docs/23_agent/agent_04_02_state-and-persistence-history-compression.md`

### Procedure
- Edit `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md:96` and add the paragraph in the section at `:94-107`.

### Method
- Keep the page's language and evidence-label style; add no new section.

### Details
- The statements at `:101` and `:106` (filtering and undo boundary) stay unchanged.

## Compatibility considerations
N/A: no behavior of a successful turn or a successful `/compact` changes; only `/compact` failure handling and its in-memory swap change, as recorded in the Plan.

## Security considerations
N/A: no input, path, or trust boundary changes; compensation and audit behavior of the boundary stay unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_japanese.py`.

## Completion criteria
- `:96` no longer names `AgentSession.replace_messages()` as the write path and the failure behavior is stated once.

## Out of Scope
- Other pages; the repository-level descriptions in `agent_09_01` and `agent_04_01`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the sentence and add the failure paragraph | Completed | 20261222-165425 | 20261222-165425 |  |
| 2 | Run the documentation checkers | Completed | 20261222-165425 | 20261222-165425 | gates pass; mypy clean; lint-imports 10 kept; tests/agent 5969 passed; diff-cover 100% on changed scripts |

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
- **Requirement ID**: `REQ-008` (documentation matches shipped behavior)
- **Source issue**: issues/20261221-010542_replrev005_compressed-history-owner-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101918_replrev005_compressed-history-owner-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-104159
- **Related target files**: `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md`
