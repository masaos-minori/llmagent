## Goal
- Create `tests/rag/test_removed_pipeline_counters.py` as the reintroduction guard for the four deleted cumulative search-failure counters: two `not hasattr` tests against constructed instances and one payload test against the real `RagPipeline.get_diagnostics()` surface (REQ-006).

## Scope
**Release unit**: replacement coverage and ownership record

## Assumptions
- Verified at HEAD 146f02001: the guard file does not exist; `pyproject.toml:149-154` registers the `contract` marker (`:154` "tests whose assertions are traceable to a requirement source and carry that citation"); `tests/agent/test_rag_get_cfg.py:154-165` is the removal-guard section precedent and `tests/audit_store/test_removed_audit_names.py:1-8` the dedicated guard-file precedent; `tests/rag/test_pipeline_refiner_fallback_counters.py:23-59` is the stub-config helper shape (`SimpleNamespace` config plus `MagicMock` http passed to `RagPipeline.__init__`); `tests/rag/test_stage_lifecycle.py:28-57` is the `RagConfigImpl` construction and `:75-80` the lifecycle construction pattern (`cfg`, `llm`, `http_client`, `embed_url`). Matches the Plan's recorded evidence.
- `RagPipeline.get_diagnostics()` (`scripts/rag/pipeline.py:268-282`) returns the payload including `search_diagnostics=self.last_search_diagnostics` before any `run()`, because `last_search_diagnostics` is initialized at `:109` - so the third test needs no run (Plan Repository Evidence, REQ-006).
- The guard is created in commit 2 (unit `replacement coverage and ownership record`), after the fields are already deleted in commit 1 (Plan Assumptions).

## Design decisions
- New module rather than edits to `tests/rag/test_diagnostics.py`: that file's declared scope excludes `RagPipeline` and the guard needs instance-level `hasattr` checks (Plan Assumptions).
- `not hasattr` on the four exact names plus a real-surface payload check, with the guard's known weakness recorded: renaming the fields would satisfy the guard, which is why AC-1's `rg` over `scripts` and the two invariant tests (seq 03, seq 06) also pin the behavior (Plan Assumptions, Risks mitigation).
- The module carries its own stub-config helper rather than importing another test module's helper, keeping test modules independent (REQ-006).

## Alternatives considered
- Assert on `importlib` module absence as in the `tests/agent/test_rag_get_cfg.py` precedent - rejected: the classes remain, only attributes are removed, so the guard must be attribute-level (Plan Reference Files).
- Add the guard tests to `tests/rag/test_diagnostics.py` - rejected: scope violation recorded in Plan Assumptions.

## Implementation
### Target file
`tests/rag/test_removed_pipeline_counters.py` (new)

### Procedure
1. Plan Phase 3 (commit 2): create the module with a docstring naming the guarded names and the requirement source (`REQ-006` of `plans/20261215-101408_piprev008_unread-cross-run-counters.md`), and module-level `pytestmark = pytest.mark.contract` (REQ-006; AC-5).
2. Add a module-private stub-config helper in the shape of `tests/rag/test_pipeline_refiner_fallback_counters.py:23-59` (a `SimpleNamespace` config with the rag keys `RagPipeline.__init__` reads plus `MagicMock()` http) and build the lifecycle case from a real `RagConfigImpl` in the shape of `tests/rag/test_stage_lifecycle.py:28-57` with `MagicMock` llm and http (REQ-006).
3. Add `test_pipeline_has_no_cumulative_search_counters` (new): assert `not hasattr(pipeline, "stat_search_embed_failed")` and `not hasattr(pipeline, "stat_search_fts_errors")` on a constructed `RagPipeline`.
4. Add `test_stage_lifecycle_has_no_cumulative_search_counters` (new): the same two assertions on a `RagPipelineStageLifecycle` built with the real `RagConfigImpl`.
5. Add `test_get_diagnostics_payload_has_no_cumulative_keys` (new): assert both names absent from `RagPipeline.get_diagnostics()` output and from its `search_diagnostics` sub-dict before any `run()` - the real-surface version of the assertion deleted from `tests/rag/test_diagnostics.py` (REQ-006; AC-1).
6. Run `uv run pytest tests/rag/test_removed_pipeline_counters.py -q` (3 collected) and `uv run pytest tests/rag/test_removed_pipeline_counters.py -q -m contract` (3 collected) (AC-5).

### Method
- Each assertion carries the requirement citation in its docstring so the `contract` marker is honest (Plan Repository Evidence, `contract` marker definition); the file is the only place `tests/` may name the removed counters (AC-1).

### Details
- Import only from `rag.*` (`rag.pipeline`, `rag.stage_lifecycle`, `rag.models_config`) to keep the `rag must not import from agent or mcp_servers` contracts intact (REQ-008).
- Two tests use `not hasattr` on constructed instances; the third uses key absence on the payload dict. No test asserts on module absence.

## Compatibility considerations
- The file is new and imported by nothing, so blast radius is zero (Plan Affected areas).
- AC-1's `rg -n "stat_search_embed_failed|stat_search_fts_errors" tests` finding rule depends on this file being the only test tree match, so the guard's docstring must name the counters rather than paraphrase them (Plan Acceptance Criteria AC-1).

## Security considerations
- N/A: test-only module.

## Rollback considerations
- This module is the marker that must be deleted together with any revert that reintroduces the fields (Plan Reversibility).

## Validation plan
- `uv run pytest tests/rag/test_removed_pipeline_counters.py -q` collects and passes 3 tests; `uv run pytest tests/rag/test_removed_pipeline_counters.py -q -m contract` collects the same 3 (Plan Validation plan; AC-5).
- `rg -n "stat_search_embed_failed|stat_search_fts_errors" scripts tests` matches only this file after the deletions land (AC-1).
- `uv run ruff check .` and `uv run mypy scripts` report nothing new (AC-7).

## Completion criteria
- The module exists with `pytestmark = pytest.mark.contract`, the three named tests, and its own stub-config helper; all three pass under both plain and `-m contract` runs (REQ-006; AC-1, AC-5).

## Out of Scope
- The two invariant tests that pin per-run behavior (seq 03, seq 06); any assertion about `SearchDiagnostics` field values (`scripts/rag/models_result.py` - REQ-008); the memory-side counter-reporting issue `issues/20261214-192205_memrev005_address-stats-memory-counters.md`.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the guard module with pytestmark and its three tests in the commit-2 commit (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-006, REQ-005; AC-1, AC-5; guard module created in commit 0fdfcfe25 (commit-2 unit); gates green at Plan Phase 5 |
| 2 | Run the guard file under plain and -m contract selection (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | AC-5; 3 collected and passing under both selections; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-005, REQ-006
- **Source issue**: issues/20261214-204008_piprev008_unread-cross-run-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-101408_piprev008_unread-cross-run-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-000651
- **Related target files**: `tests/rag/test_removed_pipeline_counters.py`

## Adversarial Verification (2026-12-16)
- Confirmed at HEAD 7bf09298c: the guard file does not exist; the `contract` marker is registered at `pyproject.toml:154`; the stub-config helper shape exists in `tests/rag/test_pipeline_refiner_fallback_counters.py` (`_make_pipeline` with a `SimpleNamespace` config including `rrf_k=60` plus `MagicMock` http); the lifecycle construction pattern (`cfg`, `llm`, `http_client`, `embed_url`) is at `tests/rag/test_stage_lifecycle.py:75-80` with a real `RagConfigImpl` at `:28-57`.
- Correction to the Assumptions: `last_search_diagnostics` is now initialized as `SearchDiagnostics()` (not `None`) at `scripts/rag/pipeline.py:106`, so `get_diagnostics()` before any `run()` always carries a `search_diagnostics` sub-dict - the third guard test's key-absence assertions have a guaranteed target.
- Baseline drift recorded: `tests/rag/test_pipeline_refiner_fallback_counters.py` collects 10 (Plan baseline 14) and the file's helper lives at `:23-59`-shaped `dict(...)` defaults after piprev001/piprev003; copy the shape, not the line numbers.
