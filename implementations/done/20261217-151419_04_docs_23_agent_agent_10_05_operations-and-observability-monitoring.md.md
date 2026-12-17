## Goal
- Make the agent observability doc agree with the code after the `rag_query` read side is removed: no `rag_query` row and no `rag_query_count` / `rag_stage_outcomes` fields (`REQ-004`), with the removal decision recorded (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the table row and two `session_summary` sentences of `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`. This procedure follows the `scripts/agent/session_persister.py` procedure of the same Plan, so the doc describes the code as it stands after that change.

## Assumptions
- Locate the three sites by content, not line number: the table row starting with `` | `rag_query` | RAG Export Command ``, the sentence listing "RAG query aggregates (`rag_query_count`, `rag_stage_outcomes`)", and the `partial_sections` bullet that mentions an unparseable `rag_query` payload (Plan Problem measured them at lines 119, 123 and 126).
- `docs/23_agent/agent_09_01_data-layer-session-db.md` and `docs/91_security/security_01_architecture-and-trust-boundaries.md` stay accurate (generic `partial_sections` text; store-level redaction) and are not edited.

## Design decisions
- Describe only what the code produces: after the change `partial_sections` names `workflow_counts` only, and the summary has no RAG aggregates.

## Alternatives considered
- N/A: documentation-only edit.

## Implementation
### Target file
`docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`

### Procedure
1. Delete the `rag_query` table row.
2. In the `session_summary` field sentence, remove "and RAG query aggregates (`rag_query_count`, `rag_stage_outcomes`)" and keep the rest of the list intact (fix the conjunction so the sentence still reads correctly).
3. Reword the `partial_sections` bullet to: it names the sections the summary does not assert (the workflow fields); drop the clause about an unparseable `rag_query` payload.

### Method
- Edit those three places with targeted replacements; do not rewrite other rows of the table or other paragraphs.
- Docs are written in English (`rules/skill-runtime.md` Output language).

### Details
- After the edit `rg -n "rag_query|rag_stage_outcomes" docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` returns nothing.
- Confirm by `rg` that the other `docs/23_agent` pages do not describe the removed fields (the consumer scan found only this page).

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (maps the edited doc to its checkers per `rules/tool-gates.md`).
- Manual: Markdown table still well formed, the edited sentence reads correctly, no other row changed.

## Completion criteria
- The doc lists no `rag_query` row and no RAG aggregate field, states no structurally-zero counter (`REQ-004`).
- The Plan and the commit body record the history check and the removal decision (`REQ-005`).

## Out of Scope
- Code and tests (the other procedure of this Plan); the store redaction text in the security doc.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the `rag_query` row and the RAG aggregate wording from the doc | Completed | 20261217-153229 | 20261217-153248 | Files: docs/23_agent/agent_10_05_operations-and-observability-monitoring.md removed the rag_query row and the RAG aggregate wording; rg for rag_query or rag_stage_outcomes in the doc is empty |
| 2 | Run the documentation checkers (`tools/run_validation_gates.py`) per `rules/tool-gates.md` | Completed | 20261217-153300 | 20261217-153300 | run_validation_gates.py: no Fail |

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
- **Requirement ID**: `REQ-004` (doc agrees with code), `REQ-005` (decision recorded)
- **Source issue**: issues/20261216-195218_agentobs001_rag-query-diagnostics-writer.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-144121_agentobs001_rag-query-diagnostics-writer.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-151419
- **Related target files**: `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`
