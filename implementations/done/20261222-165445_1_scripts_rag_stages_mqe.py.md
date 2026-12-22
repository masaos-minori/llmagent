## Goal
Pass the request's history context from `PipelineContext` to `RagLLM.expand_queries`, which already builds a `Context:` prompt prefix but currently never receives a context (REQ-001), without changing runs that carry no history (REQ-002), with tests (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: `_run_mqe` and `MqeStage.run` in `scripts/rag/stages/mqe.py`, and the two companion test files. Not in scope: `expand_queries`, `_mqe_prompt`, truncation of the context, the documentation (the next procedure of this Plan).

## Assumptions
- Verified in Plan Step 2: `MqeStage.run` calls `_run_mqe(ctx.query, cfg, llm)`, which calls `llm.expand_queries(query)` and drops `ctx.history_context`; the `Context:` branch of `_mqe_prompt` is therefore uncovered and unreachable in production.
- `history_context` reaches the pipeline as a newline-joined string from the MCP service (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`); only the calling LLM fills it (Plan UNK-02, informational).
- The context can reach about 10,000 characters; whether the MQE LLM window holds it is Plan UNK-01 (non-blocking; truncate in a follow-up only if needed).
- Overlap judgment (Plan Step 8b): `tests/rag/test_rag_stages.py` is also edited by the min-score Plan (a different test class, already landed) and the docs file by the vec0 Plan (a different bullet, already landed); this Plan edits neither in the same region.

## Design decisions
- Add `context: str = ""` as the last parameter of `_run_mqe`, so the existing positional callers and `TestRunMqe` calls stay valid.
- Forward it as the keyword `context=` so the call is self-describing and the pinned assertion becomes `assert_called_once_with("hello", context="")`.
- `MqeStage.run` passes `ctx.history_context`; an empty history produces the same prompt as before because `_mqe_prompt` adds the prefix only for a non-empty context.

## Alternatives considered
N/A: the wiring route was chosen in the Plan; a separate prompt path or reading `ctx` inside `_run_mqe` would duplicate the stage boundary.

## Implementation
### Target file
`scripts/rag/stages/mqe.py`

### Procedure
1. In `_run_mqe`, add the `context: str = ""` parameter and call `llm.expand_queries(query, context=context)`.
2. In `MqeStage.run`, call `_run_mqe(ctx.query, self._cfg, self._llm, ctx.history_context)`.
3. Update the docstring of `_run_mqe` to say the context is forwarded to the expansion prompt.

### Method
Disabled MQE still returns `[query]` before any LLM call, so the context is not used and not sent when `use_mqe` is false.

### Details
A `RagExpansionError` still propagates out of `_run_mqe` and is caught in `MqeStage.run`, which falls back to `[ctx.query]`; the failure path is unchanged.

### Companion test files
- `tests/rag/test_rag_stages.py`
  - Procedure: in `TestMqeStage` add `test_run_with_history_sends_context_prefix` (new) using a real `RagLLM` with `_call_llm` patched (the pattern of `test_expand_queries_caps_and_dedups_with_config`): a `PipelineContext` with `history_context="earlier question"`; assert the prompt message passed to `_call_llm` starts with `Context: earlier question`. Add `test_run_without_history_leaves_prompt_unchanged` (new): empty history, assert the prompt does not contain `Context:`. In `TestRunMqe` add `test_mqe_forwards_context_keyword` (new): `_run_mqe(\"q\", cfg, mock_llm, \"ctx\")` calls `expand_queries` with `\"q\", context=\"ctx\"`.
  - Validation: `uv run pytest tests/rag/test_rag_stages.py -v` passes; the first test fails when the production change is reverted (verified once).
- `tests/rag/test_rag_pipeline_stage.py`
  - Procedure: change `test_mqe_enabled_calls_llm_expand` to `assert_called_once_with(\"hello\", context=\"\")` and add `test_mqe_forwards_history_context` (new): `PipelineContext(query=\"hello\", history_context=\"earlier\")`, assert `assert_called_once_with(\"hello\", context=\"earlier\")`.
  - Validation: `uv run pytest tests/rag/test_rag_pipeline_stage.py -v` passes.

## Compatibility considerations
- Public stage behavior changes only for runs that carry a history context (the MQE prompt gains a `Context:` prefix); runs without history are byte-identical.
- `_run_mqe` gains a defaulted parameter, so its other callers (the `TestRunMqe` tests) stay valid.

## Security considerations
- The context is user-supplied text placed in an LLM prompt used only for search-query expansion; `_mqe_prompt` documents it as search-only and never sent to the answer prompt. No new trust boundary is crossed beyond what the calling LLM already controls.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_rag_stages.py tests/rag/test_rag_pipeline_stage.py -v` passes.
- `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q` passes.
- `uv run ruff format --check` and `uv run ruff check` on the changed files; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports`.
- `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7 for the changed lines of `scripts/rag/stages/mqe.py`.

## Completion criteria
- `_run_mqe` forwards the context keyword and `MqeStage.run` passes `ctx.history_context`.
- The real-client test proves the `Context:` prefix reaches `_call_llm`, and the empty-history test proves no prefix; both pass, and the first fails on the old code (verified once).
- The pinned call in `tests/rag/test_rag_pipeline_stage.py` is updated.
- Lint, types, import contracts, tests, gates, and diff-cover pass.

## Out of Scope
- Truncation or length handling of the context (Plan UNK-01).
- `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` (next procedure of this Plan).
- Deployment.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `context` parameter, forward it, and pass `ctx.history_context` from `MqeStage.run` | Completed | 20261222-165549 | 20261222-170830 | Files: scripts/rag/stages/mqe.py, tests/rag/test_rag_stages.py, tests/rag/test_rag_pipeline_stage.py |
| 2 | Add and update the tests of the two companion files; verify the new real-client test fails on the old code | Completed | 20261222-170830 | 20261222-170830 | 117 targeted passed; 4 new or updated tests fail on the old mqe.py; rag suites 1507 passed; full suite passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-170830 | 20261222-170830 | ruff, mypy, lint-imports, bandit, fast gates pass (one transient check_metadata_field_policy Fail while another session edited docs, passes on rerun); diff-cover for mqe.py 100% from a private coverage run (the shared coverage.xml of the full run was overwritten by a concurrent session) |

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
- **Requirement ID**: `REQ-001` (forward the history context), `REQ-002` (empty history leaves behavior unchanged), `REQ-003` (tests)
- **Source issue**: `issues/20261221-041235_ragrev001_mqe-history-context-unused.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-153143_ragrev001_mqe-history-context-unused.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-165445
- **Related target files**: `scripts/rag/stages/mqe.py`, `tests/rag/test_rag_stages.py`, `tests/rag/test_rag_pipeline_stage.py`
