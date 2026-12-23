## Goal
- Remove memory retrieval, injection, and dedup inputs that are ignored or exist only for tests, without changing SQL or dedup results.

## Priority
Low

## Scope
- **In-Scope**: Replace `_build_filters` with two constants; remove `HybridRetriever._recency_days` and `InjectionPolicy.format_prefix_episodic`; make the dedup index required; remove the exclusion argument and `_canonical_dedup_threshold`; update tests and documentation citations.
- **Out-of-Scope**: `last_retrieval_mode`, `FtsRetriever._recency_days` (live), SQL text and parameter order, dedup results.
- **Dependencies**: Runs after the ingestion vector-disabled Plan (memref001), which edits the same retriever, and after the trimming-stage Plan (memref002), which edits the same injection module and test.
  - **Depends on**: plans/20261223-012712_memref001_ingestion-vector-disabled-abort.md | phase all | same retriever module and ingestion path
  - **Depends on**: plans/20261223-014956_memref002_dormant-snippet-trimming-stage.md | phase all | the Issue states that it goes first; same injection module and memory layer test

## Background
Verification on 2026-12-23 confirmed each item. `FtsRetriever._recency_days` is read by scoring and stays.

## Problem
`_build_filters` ignores both arguments, `HybridRetriever._recency_days` and `InjectionPolicy.format_prefix_episodic` are never read in production, the index-less path of `_find_exact_hash_duplicate` with `_build_dedup_index(exclude_event_id=...)` is used by tests only, and `_canonical_dedup_threshold` only returns a policy field.

## Reason for Change
The signatures imply filtering and formatting options that do not exist.

## Implementation Intent
Delete the ignored inputs, require the index on both dedup methods, and read the policy threshold directly.

## Requirements
- `REQ-001`: The two filter clauses are module constants; the SQL text and the parameter order are unchanged.
- `REQ-002`: `HybridRetriever` stores no `_recency_days`, and `InjectionPolicy` has no `format_prefix_episodic` field.
- `REQ-003`: `_persist_event_with_dedup` and `_find_exact_hash_duplicate` require the dedup index, `_build_dedup_index` has no `exclude_event_id`, and `_canonical_dedup_threshold` is gone; dedup results are unchanged.
- `REQ-004`: No document cites `_canonical_dedup_threshold`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Replace `_build_filters` with two module constants used by `_build_query_params`, and delete the `_recency_days` assignment of `HybridRetriever`. | The arguments are ignored and the attribute is never read. | `REQ-001`, `REQ-002` / `AC-1`, `AC-2` | `scripts/agent/memory/retriever.py` `def _build_filters(repo: str, branch: str)`, `self._recency_days = recency_days` in `HybridRetriever.__init__` (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/injection.py` | Modify: delete the `format_prefix_episodic` field of `InjectionPolicy`. | It is never applied. | `REQ-002` / `AC-1` | `scripts/agent/memory/injection.py` `format_prefix_episodic: str` (checked in Step 2) | `tests/agent/memory/test_memory_injection_security.py` | Verified |
| `scripts/agent/memory/ingestion.py` | Require the index on the two dedup methods, delete the fallback and `exclude_event_id`, and inline the policy threshold in `_canonical_neighbor_ids`. | Production always passes an index; the wrapper adds nothing. | `REQ-003` / `AC-1`, `AC-3` | `scripts/agent/memory/ingestion.py` `if index is None:`, `def _canonical_dedup_threshold` (checked in Step 2) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `tests/agent/memory/test_memory_layer.py` | Modify the calls that omit the index to pass one, and drop the self-match entry and name from the first-match case, which tested the removed exclusion. | It calls the removed form. | `REQ-003` / `AC-3` | `tests/agent/memory/test_memory_layer.py` `found = svc._find_exact_hash_duplicate(event)`, `await svc._persist_event_with_dedup(_make_event())` (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Modify the filter-clause case to assert the constants and drop the `HybridRetriever._recency_days` assertions in favor of `_fts._recency_days`. | They target the removed names. | `REQ-001`, `REQ-002` / `AC-2` | `tests/agent/memory/test_memory_retriever.py` `_build_filters("", "")`, `assert r._recency_days == 7.0` (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_memory_injection_security.py` | Modify: delete the two `format_prefix_episodic` cases; the label equality case already fixes the snippet text. | They read the removed field. | `REQ-002` / `AC-2` | `tests/agent/memory/test_memory_injection_security.py` `test_injection_policy_format_prefix_matches_constant`, `test_canonical_path_does_not_reuse_the_policy_prefix` (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Rewrite the `memory_dedup_threshold` row to name `_canonical_neighbor_ids()`. | It cites the removed method. | `REQ-004` / `AC-4` | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` `applied by `_canonical_dedup_threshold()`` (checked in Step 2) | N/A: documentation | Verified |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Rewrite the deduplication-threshold sentence to name `_canonical_neighbor_ids`. | It cites the removed method. | `REQ-004` / `AC-4` | `docs/23_agent/agent_08_03_configuration-tools-memory.md` `applied by `_canonical_dedup_threshold`` (checked in Step 3) | N/A: documentation | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Rewrite the duplicate-link sentence to name `_canonical_neighbor_ids`. | It cites the removed method. | `REQ-004` / `AC-4` | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` `applied by `_canonical_dedup_threshold`` (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/scoring.py` | `score` reads the recency window passed by `FtsRetriever`. | `REQ-002` |
| `tests/agent/test_agent_factory.py` | Asserts `fts._recency_days`, which stays. | `REQ-002` |
| `scripts/agent/memory/enums.py` | `DedupPolicy.threshold`, read directly after the change. | `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`, `REQ-003`): `rg -n "_build_filters|format_prefix_episodic|exclude_event_id|_canonical_dedup_threshold" scripts tests` prints nothing.
- `AC-2` (`REQ-001`, `REQ-002`): The retriever and injection security tests pass.
- `AC-3` (`REQ-003`): The memory layer dedup cases pass.
- `AC-4` (`REQ-004`): `rg -n "_canonical_dedup_threshold" docs` prints nothing and the doc gates pass.

## Tests
- `REQ-001`, `REQ-002`, `REQ-003`: Existing retriever, ingestion, and injection tests with the adjustments above; no new behavior to test.

## Documentation Impact
Required: `agent_08_01`, `agent_08_03`, and `agent_11_01` citations (`REQ-004`). The generated memory reference lists public names only, so no regeneration is needed; confirm with the reference check.

## Assumptions
- The injection stage test module edited by the trimming-stage Plan does not use any name removed here.
- In the dedup test, the event is persisted after the lookup in production, so it can never be its own stored candidate; the exclusion argument protected only the index-less test path.
- Overlap judgment: the overlaps with the trimming-stage and vector-disabled Plans are sequencing dependencies (recorded in Scope). The overlap with the tool-config key Plan (startref001) on `agent_08_03` is compatible: this Plan changes only the deduplication-threshold sentence.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Modify | Low | 7 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/memory/injection.py` | Modify | Low | 7 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/memory/ingestion.py` | Modify | Low | 9 | High (93% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low | 15 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low | 13 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: more than three files.
- Filter builder: constants chosen over a zero-argument function (the Issue allows either); `_build_query_params` keeps its signature and return shape.
- Consumer scan by `rg` over `scripts`, `tests`, `docs`, `registry`: `FtsRetriever._recency_days` and `tests/agent/test_agent_factory.py` are not affected.
- `_persist_event_with_dedup` loses its `None` default too; its only caller is `on_session_stop`, which passes the index.
- Fallout: files shrink; no list or count changes.

## Implementation steps
1. **Phase 1: Retrieval and injection**
   - [ ] Replace the builder and delete the attribute and field (`REQ-001`, `REQ-002`; `scripts/agent/memory/retriever.py`, `scripts/agent/memory/injection.py`)
2. **Phase 2: Dedup**
   - [ ] Change the dedup methods (`REQ-003`; `scripts/agent/memory/ingestion.py`)
3. **Phase 3: Tests**
   - [ ] Update the cases (`REQ-001`, `REQ-002`, `REQ-003`; `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_injection_security.py`)
4. **Phase 4: Documents**
   - [ ] Rewrite the three citations (`REQ-004`; `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`)
5. **Phase 5: Verification**
   - [ ] Run the validation plan; the changes are rsynced by `deploy.sh`, and deploying is the user's decision after commit and push (`REQ-001`; `scripts/agent/memory/retriever.py`)

### Release units
**Unit**: cleanup | **Phases**: 1, 2, 3 | **Reason**: the existing tests use the removed names

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/memory/` | Unit | `uv run pytest tests/agent/memory` | All pass | 370 passed |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A constant changes the SQL text. → **Mitigation**: Copy the two literals exactly; retriever tests compare the clauses.
- **Risk**: Removing the exclusion argument changes a dedup result. → **Mitigation**: Production never takes that path; dedup cases run unchanged in assertions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the retrieval and injection inputs | Completed | — | 20261223-153810 |  |
| 2 | Require the dedup index | Completed | — | 20261223-153810 |  |
| 3 | Update the three test modules | Completed | — | 20261223-153810 |  |
| 4 | Update the citations | Completed | — | 20261223-153810 |  |
| 5 | Run validation and deployment check | Completed | — | 20261223-153810 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-152821_1_scripts_agent_memory_retriever.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261223-152821_2_scripts_agent_memory_injection.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-152821_3_scripts_agent_memory_ingestion.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-152821_7_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-152821_8_docs_23_agent_agent_08_03_configuration-tools-memory.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-152821_9_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003119_memref005_memory-unused-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-015045
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/memory/retriever.py`, `scripts/agent/memory/injection.py`, `scripts/agent/memory/ingestion.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_injection_security.py`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (filters) | `scripts/agent/memory/retriever.py` | 1, 5 | AC-1, AC-2 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (fields) | `scripts/agent/memory/retriever.py` | 1, 5 | AC-1, AC-2 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (fields) | `scripts/agent/memory/injection.py` | 1 | AC-1 | `tests/agent/memory/test_memory_injection_security.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (index, threshold) | `scripts/agent/memory/ingestion.py` | 2 | AC-1, AC-3 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-003 | Issue Required Changes (index, threshold) | `tests/agent/memory/test_memory_layer.py` | 3 | AC-3 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-001 | Issue Required Changes (filters) | `tests/agent/memory/test_memory_retriever.py` | 3 | AC-2 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (fields) | `tests/agent/memory/test_memory_retriever.py` | 3 | AC-2 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (fields) | `tests/agent/memory/test_memory_injection_security.py` | 3 | AC-2 | `tests/agent/memory/test_memory_injection_security.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (citation) | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 4 | AC-4 | doc gates | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (citation) | `docs/23_agent/agent_08_03_configuration-tools-memory.md` | 4 | AC-4 | doc gates | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (citation) | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 4 | AC-4 | doc gates | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-152821 -->
