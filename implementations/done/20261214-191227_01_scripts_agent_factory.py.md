## Goal
`REQ-001`..`REQ-004`: remove `_logger`, `import logging` and `HistoryManagerResult`, return `HistoryManager` directly, type `init_tracer`, and document why the factory keeps its own LLM URL derivation.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Overlap judgment (Plan Assumptions): compatible overlap with the startuprev007 Plan, which lands after this one.
- `ComponentInitializer._initialize` calls `build_agent_context(...)` before it assigns `ctx.conv.llm_url`, so the factory cannot consume that value; the derivation stays (Plan Step 2/3 evidence). Cite statements, not line numbers.
- `dataclass` stays imported: other result dataclasses in the file use it.

## Design decisions
- Keep `build_llm_url(ctx.cfg.llm.llm_url)` in `_build_history_manager` and add a comment with the reason.
- Import `TracerProtocol` beside `build_tracer`; the module is already imported at runtime.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives for the URL item (consume `ctx.conv.llm_url`, move the assignment, a derived property).

## Implementation
### Target file
`scripts/agent/factory.py`

### Procedure
Edit `scripts/agent/factory.py`: imports, the module logger, `HistoryManagerResult`, `_build_history_manager`, `init_tracer` and the `build_agent_context` call site.

### Method
1. Run `rg "_logger|HistoryManagerResult" scripts tests` and confirm the only users are in this file (and the generated reference/manifest, handled by procedures 03 and 04).
2. Delete `_logger = logging.getLogger(__name__)` and `import logging` (confirm no other `logging.` use in the file first).
3. Delete the `HistoryManagerResult` dataclass and its docstring.
4. Change `_build_history_manager` to `-> HistoryManager` and `return HistoryManager(http, llm_url=..., ...)` with the same arguments (drop the wrapping `HistoryManagerResult(history_manager=...)`).
5. In `build_agent_context`, replace `hist_result = _build_history_manager(...)` with `hist_mgr = _build_history_manager(...)` and pass `hist_mgr=hist_mgr` to `AppServices`.
6. Change `from shared.otel_tracer import build_tracer` to `from shared.otel_tracer import TracerProtocol, build_tracer` and annotate `init_tracer(ctx: AgentContext) -> TracerProtocol`.
7. Add above the `llm_url=build_llm_url(ctx.cfg.llm.llm_url)` argument the comment: `# Derived here: ctx.conv.llm_url is assigned by ComponentInitializer only after build_agent_context returns.`

### Details
Do not change the `HistoryManager` constructor arguments, the derived URL string, `on_client_created`, or tracer behavior. If `mypy` reports a mismatch between `TracerProtocol` and the consumer `scripts/agent/startup_component_init.py` (`tracer = init_tracer(...)`), report it as a typing defect instead of widening the annotation.

## Compatibility considerations
No runtime change; `HistoryManagerResult` and `_logger` have no importers (Plan scan). `tests/agent/test_orchestrator.py` patches `agent.startup_component_init.init_tracer` and is unaffected.

## Security considerations
N/A: no input, credential or permission handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run ruff check scripts/agent/factory.py && uv run mypy --no-namespace-packages && uv run bandit -r scripts/agent/factory.py -c pyproject.toml`; `uv run pytest tests/agent/test_agent_factory.py tests/agent/test_startup_component_init.py tests/agent/test_orchestrator.py`; `rg "_logger|HistoryManagerResult" scripts/agent/factory.py` matches nothing.

## Completion criteria
- No `_logger`, `import logging` or `HistoryManagerResult` in the file; `init_tracer` is annotated `-> TracerProtocol`; the factory URL derivation carries its reason comment.
- mypy and the three test files pass unchanged.

## Out of Scope
Making the factory or `session_title.py` consume `ctx.conv.llm_url`, moving its assignment, the `on_client_created` hook, `scripts/rag` consumers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit `scripts/agent/factory.py` (Method 1-7) | Completed | 20261215-084123 | 20261215-084123 | REQ-001..004 Method 1 as written cannot confirm the claim: the pattern also matches unrelated names, Logger._logger in scripts/shared/logger.py, module-level _logger in scripts/agent/lifecycle_router.py, and test helper names such as _capture_logger; the name-bounded scan found only the factory definition for both names plus the generated docs and manifest rows, so the delete proceeded; dataclass stays used by the two remaining result dataclasses; no comment above the deleted lines described only them |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-084123 | 20261215-084123 | ruff, mypy, bandit, pytest ruff format/check, mypy, bandit, check_mock_patch_targets, check_docstrings, run_validation_gates pass; scans match nothing; tests/agent/test_agent_factory.py, test_startup_component_init.py and test_orchestrator.py 205 passed unchanged; the consumer at scripts/agent/startup_component_init.py:118 is clean because Orchestrator takes tracer as Any, so no typing defect to report; the generator run that procedures 03 and 04 own had to be part of this cycle because the pre-commit hook and the reference gate compare scripts/agent/ against the committed manifest, so docs/23_agent/agent_13_reference-api-generated.md and registry/manifests/agent_api.yaml are committed here with the expected diff only, the HistoryManagerResult row or entry removed and the init_tracer signature updated |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261214-092814_startuprev008_tighten-factory-builder-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-175114_startuprev008_tighten-factory-builder-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191227
- **Related target files**: `scripts/agent/factory.py`
