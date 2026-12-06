## Goal

Make the caller the measurement owner for the Repository Context selection stage: measure each candidate section once with the exact tokenizer and hand `select()` a read-only lookup, so a production turn decides instead of failing closed (REQ-001, the caller-owned supply path).

## Scope
**Release unit**: caller supply path and its fixtures

Phase 2 of Plan `plans/20261206-134710_amem012_selector-exact-count-supply.md`. Change Responsibility (frozen row 3): Modify: implement the supply path in the turn step and state the per-turn cost in the module docstring.

## Assumptions

- Confirmed in Step 3a: `select(snapshot, line, budget)` is called with no callback at `scripts/agent/conversation_state_manager.py:171` inside `_inject_repository_reference()` (`:145`); `get_exact_token_count()` at `scripts/shared/token_counter.py:196` is async, needs `tokenize_url`, an `httpx.AsyncClient`, a timeout and a caller-supplied reason, and raises `TokenizerUnavailableError`; `select()` is synchronous.
- `agent → shared` is permitted and no import-linter contract names `agent.repository_context`, so the caller may read `ctx.services_required.http` and `ctx.cfg.llm.tokenize_url` (`scripts/agent/llm_turn_runner.py:280` already does) and use `REASON_TOKENIZER_FAILURE` from `scripts/agent/context_budget.py:108`.
- The default `3.0` s timeout is kept, as `scripts/agent/llm_turn_runner.py` already does, so no configuration key is added (`config/agent.toml:113` `tokenize_url = ""`, and `repository_context_max_files = 0` at `config/agent.toml:153`).
- `content_hash` is the SHA-256 hex digest the loader records (`scripts/agent/repository_context/loader.py:151`), stable within a turn, and is the lookup key (REQ-001).
- Confirmed by the owner (2026-12-06): the callback receives `section.content`, not the section, so the lookup must resolve the content to the hash the caller measured. `loader._content_hash` is private and a consumer may not import an internal package module (`tests/agent/repository_context/test_loader.py:461`), so this procedure resolves content through the measured candidate list captured at measurement time instead of recomputing the hash. The Plan's REQ-001 wording (keyed by `content_hash`) is unchanged; the resolution route is this document's choice and is the approved one.
- Ranking is deterministic for the same snapshot and query, so the caller's candidate set equals the set `select()` ranks again; the duplicate ranking costs CPU only, not tokenizer requests.
- The existing failure boundary at `scripts/agent/conversation_state_manager.py:186` (`except Exception`) keeps no-injection-only behavior; `/debug verbose` surfacing stays out of scope with the display rows.

## Design decisions

- The stage stays decision-only: `scripts/agent/repository_context/selector.py` and the pinned import list in `tests/agent/repository_context/test_selector.py` are not modification targets, so the measurement lives in the caller.
- The fail-closed branch stays inside the turn step: when `tokenize_url` is empty, the shared HTTP client is unavailable, or the endpoint raises `TokenizerUnavailableError`, the caller reaches `select()` with no callback so the stage names itself `exact-count-unavailable` (REQ-004) and the three existing assertions at `tests/agent/test_conversation_state_manager.py:100,120,184` stay valid characterization guards.
- `radon cc` puts `_inject_repository_reference()` at grade B (7); the per-candidate loop is extracted into a private helper `def _measure_candidate_counts(self, candidates) -> dict[str, int]` (new) so the turn step keeps its current grade (Plan Historical analysis).
- The lookup is read-only and performs no measurement: it returns only counts already measured, and a candidate that was not measured receives no count.

## Alternatives considered

- Batched per-category measurement through the enforcement point: rejected, `scripts/shared/token_counter.py:115-134` posts one serialized payload per request, so a category group cannot yield per-section counts.
- Measuring every snapshot section instead of the candidates: rejected, it costs more requests per turn than the accepted model.
- Making `select()` async or adding a prepared count map parameter: rejected, a public-API shape change that would require the generated reference domain and the pinned test to change.

## Implementation
### Target file
`scripts/agent/conversation_state_manager.py`
### Procedure
Add the exact-count supply path to the turn step, keep the no-callback fail-closed path, and state the per-turn cost in the module docstring (REQ-001, REQ-004, REQ-006).
### Method
- Read the candidate set through the package public API: `rank_sections(snapshot, line)` (exported by procedure `implementations/20261206-142500_01_scripts_agent_repository_context___init__.py.md`), after the existing first-turn build.
- When `ctx.cfg.llm.tokenize_url` and `ctx.services_required.http` are available, request one exact count per candidate with `get_exact_token_count(section.content, tokenize_url, http, timeout=3.0, reason=REASON_TOKENIZER_FAILURE)` and store it in a dict keyed by `section.content_hash`.
- Pass that dict through a synchronous read-only lookup to `select(snapshot, line, budget, exact_count=lookup)`; the lookup performs no request of its own.
- When `tokenize_url` is empty, `http` is `None`, or `TokenizerUnavailableError` is raised, call `select(snapshot, line, budget)` with no callback, so the stage records `exact-count-unavailable` and nothing is appended.
- Module docstring: state one tokenizer request per candidate section per turn, the retained `3.0` s default timeout, and that an unconfigured or unreachable tokenizer keeps the stage fail closed with no injection.
### Details
- New imports at the module top: `from agent.context_budget import REASON_TOKENIZER_FAILURE` (new) and `from shared.token_counter import TokenizerUnavailableError, get_exact_token_count` (new); both are inside the permitted `agent → shared` direction. The existing `from agent.repository_context import ...` line gains `rank_sections` through the package, not an internal module.
- Keep the existing `if not repo_cfg.repository_context_enabled` and `if not budget: return` gates before any measurement, so no request is attempted for a disabled section or an unconfigured budget.
- The per-turn counters continue to be recorded on the copy `select()` returns (`Decision D3`); the lookup does not touch the held snapshot.

## Compatibility considerations

- `tests/agent/test_conversation_state_manager.py` keeps its three fail-closed assertions only if the unavailable-tokenizer path still reaches `select()` with no callback; the caller-path cases are the companion work of frozen row 4, executed by `implementations/20261206-142500_04_tests_agent_test_conversation_state_manager.py.md`.
- The module is 10,450 B against the 32,768 B gate, so growth needs no split row (`rules/toolchain.md`).
- `deploy.sh` rsyncs `scripts/` wholesale and copies no `docs/`, so no `cp` line changes; deployment is the user's decision.

## Security considerations

- One request per candidate is an unbounded per-turn cost when `config/agent.toml` `repository_context_max_files = 0`; the operator bounds the candidate set through the configured source list (Unknowns UNK-02), and no measurement is attempted when the tokenizer is unavailable.
- Exclusion reasons stay `stage:count` pairs and no content excerpt reaches a diagnostic path (AC-7); the measurement adds no logging of section content.
- `bandit` reports no finding in this target file at HEAD (the restricted run reports 2 low findings); the change must not add a new finding.

## Rollback considerations

N/A: revert the commit; no persisted state and no configuration key are involved.

## Validation plan

- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy` on the changed file.
- `uv run pytest tests/agent/test_conversation_state_manager.py -q`: one request per candidate, the block appended when counts exist, nothing appended when the tokenizer is unavailable, `exact-count-unavailable` still recorded.
- `uv run bandit -r scripts/agent/conversation_state_manager.py -c pyproject.toml`: no new finding.
- `uv run lint-imports` (10 kept, 0 broken) and `radon cc` on the file: `_inject_repository_reference()` stays at grade B.

## Completion criteria

- On a turn with the section enabled, a configured budget, and an available tokenizer, the stage receives exact counts for every candidate and the caller appends the framed block (AC-1).
- Without exact counts the stage still records `exact-count-unavailable` and nothing is appended (AC-4).
- The module docstring states the per-turn cost (AC-6).

## Out of Scope

- `scripts/agent/repository_context/selector.py` (decision-only contract, reference row).
- The display rows (`scripts/agent/services/models.py`, `scripts/agent/services/context_view.py`, `scripts/agent/diagnostic_store.py`, the three commands) and `/debug verbose` surfacing (UNK-03).
- The memory stage's supply path, configuration changes, framing, persistence, ranking, top-k cutoff and score floor.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-155305 | 20261206-155305 | Approved route recorded in Assumptions: content resolved through the measured candidate list. Changed file: `scripts/agent/conversation_state_manager.py` (module docstring, `httpx` and `shared.token_counter` imports, `_exact_count_lookup()`, `_measure_candidate_counts()`, turn step branch on `lookup is None`). |
| 2 | Run the caller-path cases owned by frozen row 4 (`tests/agent/test_conversation_state_manager.py`) | Completed | 20261206-155305 | 20261206-155305 | 13 passed (6 existing + 7 new); the three existing fail-closed assertions still pass. Release unit with Phase 3. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-155305 | 20261206-155305 | ruff format/check, mypy, bandit (no new finding in the target file), `lint-imports` (10 kept, 0 broken), radon `_inject_repository_reference()` stays B (8), vulture no new finding pass; end-of-batch run: 1 failed (baselined `tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_memory_commands_in_registry`), 17609 passed, 4 skipped; 2 flaky failures in `tests/agent/test_agent_session.py::TestSessionIdConcurrency` pass in 3 isolated re-runs and are not baselined; diff-cover 100% on the 30 changed lines (threshold 90). |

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
- **Requirement ID**: `REQ-001` (caller-owned measurement), `REQ-004` (fail-closed path), `REQ-006` (per-turn cost in module documentation)
- **Source issue**: `issues/done/20261204-154038_amem012_selector-exact-count-supply.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-134710_amem012_selector-exact-count-supply.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-142500
- **Related target files**: `scripts/agent/conversation_state_manager.py`
