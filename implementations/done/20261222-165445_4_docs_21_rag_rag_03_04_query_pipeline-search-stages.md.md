## Goal
Rewrite the `use_mqe=True` bullet of `### 5.1 MqeStage` so it says the history context is passed to the expansion, instead of that it is not a direct parameter (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the one `use_mqe=True` bullet of `### 5.1 MqeStage`. Not in scope: the KNN bullet edited by the vec0 Plan, other bullets, code.

## Assumptions
- The documented behavior is that of the code change in the previous procedure of this Plan; this edit follows it so the text matches the code.
- Overlap judgment (Plan Step 8b): the vec0 Plan edited the KNN bullet of `### 5.2 SearchStage` (already landed); this edit touches a different bullet. Re-read the file before editing.

## Design decisions
- State intent and behavior, not code: what is passed, when, and what an empty history does.
- Keep the fallback sentence (`mqe_exception`) as it is.

## Alternatives considered
N/A: a single-bullet documentation edit.

## Implementation
### Target file
`docs/21_rag/rag_03_04_query_pipeline-search-stages.md`

### Procedure
1. In `### 5.1 MqeStage`, rewrite the `use_mqe=True` bullet: it calls `RagLLM.expand_queries(query, context=history)` where the history is `PipelineContext.history_context` (the caller's conversation context for search), stores the results in `ctx.queries`, and a non-empty history is prepended to the MQE prompt as a `Context:` prefix; an empty history leaves the prompt unchanged.
2. Remove the parenthetical that says the context is applied via prompt templates and not as a direct parameter.

### Method
Keep the rest of the bullet (the `RagExpansionError` fallback and the recorded reason `mqe_exception`) word for word.

### Details
Do not quote prompt text or code; refer to `RagLLM.expand_queries` and `PipelineContext.history_context` by name only.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain rag` exits 0.
- `uv run python tools/run_validation_gates.py` reports no Fail.

## Completion criteria
- The `use_mqe=True` bullet states that the history context is forwarded and that an empty history changes nothing, and no longer says the context is not a direct parameter.
- The documentation checker reports no finding.

## Out of Scope
- Any other bullet of `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the `use_mqe=True` bullet of `### 5.1 MqeStage` | Completed | 20261222-165742 | 20261222-170830 | Files: docs/21_rag/rag_03_04_query_pipeline-search-stages.md |
| 2 | Run `uv run python tools/check_docs_consistency.py --domain rag` and the validation gates | Completed | 20261222-170830 | 20261222-170830 | check_docs_consistency --domain rag: No issues found; run_validation_gates: no Fail |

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
- **Requirement ID**: `REQ-004` (document that the history context reaches MQE)
- **Source issue**: `issues/20261221-041235_ragrev001_mqe-history-context-unused.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-153143_ragrev001_mqe-history-context-unused.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-165445
- **Related target files**: `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`
