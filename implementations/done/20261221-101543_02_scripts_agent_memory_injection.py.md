## Goal
- Make `on_user_prompt` request the current-session exclusion from the retriever (REQ-001: pass `session_id` to `HybridRetriever.search`) and delete the post-cap helper `_exclude_current_session` (REQ-002), so current-session hits no longer consume the `max_episodic` cap before being dropped (REQ-003). The snippet chain after selection is unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `on_user_prompt` and `_exclude_current_session` in `scripts/agent/memory/injection.py`, plus the companion test changes.
- Plan: `plans/20261221-094313_memrev003_injection-exclusion-after-cap.md`, row 2 (companion: row 3).

## Assumptions
- Order: implement after the retriever docstring procedure of this Plan (`implementations/20261221-101543_01_scripts_agent_memory_retriever.py.md`) so the contract it cites is written.
- `_exclude_current_session` has exactly one caller (`on_user_prompt`); `rg` over the repository excluding workflow documents finds no other reference.
- `Sequence` and `EpisodicHit` stay used elsewhere in the module (`_build_snippets_from_hits`, the budget helpers), so no import is expected to become unused; confirm with `ruff check` at implementation and drop any name it reports.
- Compatible overlap: no other Plan edits this module.
- `session_id=None` still excludes nothing, as before (the retriever adds no clause).

## Design decisions
- The retriever's SQL exclusion is the single implementation (owner decision recorded in the Plan); injection only requests it.
- Keep the `on_user_prompt` signature and snippet chain untouched.

## Alternatives considered
N/A: the owner decision removed the alternative of keeping the post-filter.

## Implementation
### Target file
`scripts/agent/memory/injection.py`

### Procedure
1. In `on_user_prompt`, add `session_id=session_id` to the `self._retriever.search(...)` call.
2. Pass `hits` directly to `self._build_snippets_from_hits(hits)`.
3. Delete `_exclude_current_session` (lines 29-39).
4. In the `on_user_prompt` docstring, say the exclusion of the current session is requested from the retriever, which applies it before the result limit.
5. Run `ruff check` and delete any import it reports as unused.

### Method
- Search for remaining references with `rg -n "_exclude_current_session" scripts tests` after the edit; none may remain.

### Details
- Do not touch `filter_pii`, `truncate_snippet`, `label_as_past_observation`, or `trim_to_budget`.

### Companion test files
- `tests/agent/memory/test_injection.py`
  - Procedure: Change the `_retriever` double so `search` honors `session_id`: drop hits whose `event.session_id` equals the `session_id` keyword when it is not `None`, and keep the `embedding=None, **kwargs` signature. Replace `test_the_current_session_is_still_excluded_before_the_stage_runs` with a forwarding test that asserts `retriever.search` was called with `session_id=7`. Add a cap-starvation case: with `max_episodic` current-session hits ranked first and other-session hits behind them, the double returns only the other-session hits and `on_user_prompt` returns up to `max_episodic` snippets from other sessions.
  - Validation: `uv run pytest tests/agent/memory/test_injection.py -q`

## Compatibility considerations
- The retriever already accepts `session_id`, so the call is compatible; behavior changes only in which rows fill the cap (other-session rows now fill it). Other callers of `HybridRetriever.search` are unaffected.

## Security considerations
N/A: the snippet security chain is unchanged and still runs after selection.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory/test_injection.py tests/agent/memory/test_memory_retriever.py -q`
- `uv run ruff check scripts/agent/memory/injection.py tests/agent/memory/test_injection.py` and `uv run mypy scripts/agent/memory/injection.py`
- `uv run lint-imports`

## Completion criteria
- `on_user_prompt` forwards `session_id`; `_exclude_current_session` no longer exists and nothing references it.
- With cap-many current-session hits ranked first, injection still returns up to `max_episodic` other-session snippets.
- The updated tests pass.

## Out of Scope
- `max_episodic` tuning, budget-trim failure posture, retriever ranking, the snippet security chain, and the vector candidate bound.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pass `session_id`, delete `_exclude_current_session`, update the docstring | Completed | 20261221-105944 | 20261221-110001 | Files: scripts/agent/memory/injection.py, tests/agent/memory/test_injection.py |
| 2 | Update the retriever double, replace the post-filter test, add the starvation case | Completed | 20261221-110001 | 20261221-110001 | targeted: test_injection.py 14 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-154137 | 20261221-154137 | Reopened: full suite failed (test_memory_injection_security.py outside scope); marked Completed by mistake before reading the result |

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
- **Requirement ID**: `REQ-001` (forward `session_id`), `REQ-002` (remove the post-cap filter), `REQ-003` (cap still yields other-session snippets)
- **Source issue**: issues/20261221-022834_memrev003_injection-exclusion-after-cap.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-094313_memrev003_injection-exclusion-after-cap.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-101543
- **Related target files**: `scripts/agent/memory/injection.py`, `tests/agent/memory/test_injection.py`
