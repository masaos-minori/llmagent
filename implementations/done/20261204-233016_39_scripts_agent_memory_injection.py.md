## Goal

Carry out the frozen row 39 change on `scripts/agent/memory/injection.py` (Modify): Remove the Semantic injection policy fields and the pinned top-retrieval path.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 39): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs). Acceptance criterion: AC-03.

## Assumptions

- Verified at the current source: Step 3: `:102`, `:105` hold `max_semantic` and `format_prefix_semantic`; `:131-142` retrieve pinned semantic entries.
- Corrected this cycle: `:100-105` does not reproduce; the policy fields are at `:102` and `:105`.
- Recorded at this cycle (caller decision): the pinned top-retrieval path is the whole body of the public `on_session_start` hook, so the
  hook is removed here. Its callers are their own rows: `scripts/agent/memory/services.py` (row 46, which the plan describes as keeping
  `on_session_stop` as the only lifecycle method) and `scripts/agent/startup_prompt_setup.py` (row 61, the memory startup path).
- Recorded at this cycle (caller decision applied to rows 39 and 42): the retired `MemoryQuery` has no canonical replacement shape, so the
  retrieval call passes explicit arguments. This row writes the call as `search(query, limit=..., embedding=..., project=..., repo=..., branch=...)`;
  `HybridRetriever.search` and `FtsRetriever.search` take the explicit parameters at row 42, so this call is red until that row runs.
  `session_id` is not passed, because the injection layer's own `_exclude_current_session` is the documented boundary rule and the tests
  assert it still filters.
- Recorded at this cycle: `InjectionPolicy.min_importance` keeps its field and its config key `memory_min_importance`, but its only
  consumer was the semantic top path, so after this row it has no consumer in the module; recorded as a plan gap, not removed.
- Recorded at this cycle: `_build_snippets_from_entries` was removed because it served only the retired DTO; the canonical builder
  `_build_snippets_from_hits` is retained, and the snippet `source` value is now only `episodic`.

## Design decisions

- The canonical shape from amem003 is the only remaining shape; `memory_links` is removed without a rename because `episodic_relations` is the canonical relation table.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/injection.py`

### Procedure
- Remove the Semantic injection policy fields and the pinned top-retrieval path.
- Apply the change at `scripts/agent/memory/injection.py:102`, `scripts/agent/memory/injection.py:105`, `scripts/agent/memory/injection.py:131-142`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `:102`, `:105` hold `max_semantic` and `format_prefix_semantic`; `:131-142` retrieve pinned semantic entries.
- Companion test coverage: `tests/agent/memory/test_memory_injection_security.py`.
- Verified at this cycle: `:102`, `:105` and `:131-142` reproduce. The semantic group in `on_user_prompt` is the retired grouping the
  companion plan row 56 names, so it is removed here together with the policy fields that fed it.

### Companion test files
- `tests/agent/memory/test_memory_injection_security.py`
  - Procedure: Drop the semantic-injection assertions (frozen row 54, Modify).
  - Validation: `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`, plus `uv run pytest tests/agent/memory/test_memory_injection_security.py -q`

## Compatibility considerations

The retained RAG half of `rebuild_fts` and the message-level `pinned` flag are outside this row, so the change must not rename or move them.

## Security considerations

The redaction path in `scripts/agent/memory/snippet_filter.py` is retained unchanged; the absence scan keeps a partial reintroduction failing CI.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `scripts/agent/memory/injection.py` contains no reference to the retired names this row is responsible for, and AC-03 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-112446 | 20261205-112446 | Removed max_semantic and format_prefix_semantic, the on_session_start hook, _build_snippets_from_entries and the semantic group in on_user_prompt; canonical builder and _exclude_current_session retained. Retired MemoryQuery replaced by an explicit-argument call per caller decision. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-112446 | 20261205-112446 | Not closed by this row alone: services.py (row 46) still delegates on_session_start and startup_prompt_setup.py (row 61) still calls it; the call shape is red until row 42 changes the retriever signature. Companion plan row 54 ran in this cycle (5 assertions dropped, 3 rewritten, 7 retired-shape fixtures rewritten to canonical events, 6 canonical-path cases rewritten for the single group). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-112446 | 20261205-112446 | Validation run: 902 passed, 10 collection errors, all owned by later docs; the companion is a collection error through retriever -> mapper.row_to_entry (rows 42, 43). lint-imports: 10 kept, 0 broken. ruff format/check clean on both files; mypy reports the expected call-arg red state until row 42. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-112446 | 20261205-112446 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-003 (Semantic Memory classification and the retired DTOs)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/injection.py`, `tests/agent/memory/test_memory_injection_security.py`
