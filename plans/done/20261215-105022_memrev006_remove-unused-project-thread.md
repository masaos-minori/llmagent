## Goal
- Remove the `project` argument that is threaded through the memory layer's constructors, retrieval, scoring, and extraction and discarded at the end, in the order that keeps every phase importable, and regenerate the manifest and reference table.

## Priority
Medium

## Scope
- **In-Scope**: drop `project` from `MemoryInjectionService.__init__`, `MemoryIngestionService.__init__`, `extract_memories`, `score`, `FtsRetriever.search`/`_fetch_hits`, and `HybridRetriever.search`, with their forwarding lines; update the positional and keyword test callers; regenerate `registry/manifests/memory_api.yaml` and the generated reference table.
- **Out-of-Scope**: adding a `project` column or filter (the alternative the Issue does not recommend), the repository and branch scoping, the config keys, and the module merges.
- **Dependencies**: Sequencing-only: per the owner's decision to wire the layer (`memrev001`, Option A, 2026-12-15) this lands before the construction site ships, so no constructor call is wired with an argument that is then deleted; it also lands before the module-merge Issue (`memrev009`) moves `scoring.py` or `extract.py`. The manifest and generated table are shared with the dedup (`memrev003`) and vocabulary (`memrev010`) Issues, so regenerate once per commit. No blocking dependency.

## Background
A `project: str = ""` parameter is forwarded from two service constructors through retrieval into `score()`, and from the ingestion constructor into `extract_memories()`, then ignored: the episodic event model has no `project` field, `episodic_events` has no such column, the search SQL never binds it, and `score()`'s docstring says it is compared against nothing.

## Problem
The parameter lives in two public constructors, two public functions, one manifest entry pair, and the generated table with no effect. Verification against the tree found corrections to the Issue's call-site list: (1) `score()` has many positional callers, so removing its third parameter shifts every positional call: `tests/agent/memory/test_memory_retriever.py` has 15 `_score(...)` calls, most positional (`_score(0.0, hit, "", "llmagent", 7.0, "master", "")`), and `tests/integration/test_agent_integration.py:76,112` also pass `project`, a file the Issue does not list; (2) `HybridRetriever.search` forwards positionally (`self._fts.search(query, limit, project, repo, branch, session_id)`), so both signatures and that call change together; (3) no test constructs either service with `project=` and the `extract_memories` tests use keyword arguments only, so those need no edit.

## Reason for Change
Removes a misleading, dead parameter from the public surface before the layer's first production constructor call is written.

## Implementation Intent
Remove, do not stub. Order the work so each phase imports and tests green: first stop forwarding (`injection.py`, `ingestion.py`), then remove the leaf parameter of `extract_memories`, then change the scoring chain (`score`, `FtsRetriever`, `HybridRetriever`) together with its tests, then regenerate the manifest.

## Requirements
- `REQ-001`: Remove `project` from `MemoryInjectionService.__init__` and stop passing it to `HybridRetriever.search`.
- `REQ-002`: Remove `project` from `MemoryIngestionService.__init__` and from the `extract_memories(...)` call.
- `REQ-003`: Remove `project` from `extract_memories`.
- `REQ-004`: Remove `project` from `score`, `FtsRetriever.search`, `FtsRetriever._fetch_hits`, and `HybridRetriever.search`, including the positional forwarding and the docstring sentence about `project`.
- `REQ-005`: Update every caller of the removed parameter, positional or keyword: the 15 `_score` calls and the keyword test in `test_memory_retriever.py` (the dedicated `test_project_contributes_no_canonical_context` is deleted) and the two calls in `tests/integration/test_agent_integration.py`.
- `REQ-006`: Regenerate `registry/manifests/memory_api.yaml` and the generated reference table with `uv run python tools/generate_reference_table.py --manifests --type memory`; only the `extract_memories` and `score` signatures change.
- `REQ-007`: No behavior change: scores, retrieval order, and extracted events are identical for the same inputs.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/injection.py` | Modify | Remove the constructor parameter and its forwarding | REQ-001, REQ-007; AC-1, AC-3 | `scripts/agent/memory/injection.py:114,122,201` (checked in Step 3) | `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_layer.py` | Verified |
| `scripts/agent/memory/ingestion.py` | Modify | Remove the constructor parameter and its forwarding | REQ-002, REQ-007; AC-1, AC-3 | `scripts/agent/memory/ingestion.py:61,76,98`; `tests/agent/memory/test_memory_layer.py:98` builds the service without `project` (checked in Step 3) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `scripts/agent/memory/extract.py` | Modify | Remove the leaf parameter | REQ-003, REQ-007; AC-1, AC-3 | `scripts/agent/memory/extract.py:286`; `tests/agent/memory/test_memory_extract.py` calls use keywords and never pass `project` (checked in Step 3) | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/memory/scoring.py` | Modify | Remove the parameter and the docstring sentence | REQ-004, REQ-007; AC-1, AC-3 | `scripts/agent/memory/scoring.py:49-56,67-70`; the only production caller is `retriever.py:173` (checked in Step 3) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/retriever.py` | Modify | Remove the parameter from the two search methods, `_fetch_hits`, and the forwarding | REQ-004, REQ-007; AC-1, AC-3 | `scripts/agent/memory/retriever.py:115,126,157,173,284,295` (checked in Step 3) | `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_regression_memory_branch.py` | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Delete the `project` argument from the 15 `_score` calls and delete the dedicated keyword test | REQ-005, REQ-007; AC-2 | `tests/agent/memory/test_memory_retriever.py:329-407` hold the `_score` calls and `test_project_contributes_no_canonical_context` at `:384-387` (checked in Step 2) | itself | Verified |
| `tests/integration/test_agent_integration.py` | Modify | Drop `project` from the two `score` calls | REQ-005; AC-2 | `tests/integration/test_agent_integration.py:76,112` pass `project` (checked in Step 2) | itself | Verified |
| `registry/manifests/memory_api.yaml` | Modify | Regenerate with the manifest generator | REQ-006; AC-4 | `registry/manifests/memory_api.yaml:90,177` carry the signatures (checked in Step 3) | N/A: generated file | Verified |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Regenerate the guarded block | REQ-006; AC-4 | `docs/23_agent/agent_11_04_memory-module-reference-generated.md:58,75` mirror the signatures (checked in Step 3) | N/A: generated file | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/models.py` | `EpisodicEvent` has no `project` field | REQ-004 |
| `scripts/db/schema_sql.py` | `episodic_events` DDL has no `project` column | REQ-004 |
| `tests/agent/memory/test_memory_layer.py` | Constructs both services without `project` | REQ-001 |
| `tools/generate_reference_table.py` | Generates the manifest and the guarded block | REQ-006 |

## Acceptance Criteria
- AC-1: `rg -n "project" scripts/agent/memory --glob '*.py'` returns no match (REQ-001, REQ-002, REQ-003, REQ-004).
- AC-2: `rg -n "project" tests/agent/memory tests/integration/test_agent_integration.py` shows no use as an argument of the changed callables (REQ-005).
- AC-3: `uv run pytest tests/agent/memory tests/integration/test_agent_integration.py -q`, `uv run ruff check scripts tests`, and `uv run mypy scripts` pass with no behavior change (REQ-007).
- AC-4: after `uv run python tools/generate_reference_table.py --manifests --type memory`, only the `extract_memories` and `score` signature lines change, and `--check` reports no drift (REQ-006).

## Tests
- Characterization first: run `tests/agent/memory` green before the edit (REQ-007).
- `test_project_contributes_no_canonical_context` is deleted (the argument no longer exists); the remaining `_score` tests keep their numeric assertions with the positional `project` removed (REQ-005).
- Run the integration tests that call `score` (`tests/integration/test_agent_integration.py`) (REQ-005).

## Documentation Impact
Generated only: `docs/23_agent/agent_11_04_memory-module-reference-generated.md` and `registry/manifests/memory_api.yaml` are regenerated (REQ-006); no prose document mentions `project` for these callables (`rg` over `docs/23_agent/agent_11_*` and `agent_12`).

## Assumptions
- The Issue's removal option is taken (preferred); adding a project column is a product decision the Issue does not recommend, and the 2026-12-15 production decision only notes it may later become one.
- Argument order of the remaining parameters is unchanged, so keyword callers need no edit.
- Overlap: none with another Frozen Plan on these files at planning time.
- Overlap on `registry/manifests/memory_api.yaml` and the generated memory reference table with the other memory Plan that regenerates them (project parameter removal and unused vocabulary removal) was judged compatible in Step 8b: they change different manifest rows (signatures of `extract_memories` and `score` versus the `SourceType` and `ExtractionDecision` entries); land one at a time and regenerate once per commit.
- Overlap with the dedup threshold Plan on `scripts/agent/memory/ingestion.py` was judged compatible in Step 8b: this Plan edits the constructor and the `extract_memories` call, that Plan edits the threshold method and its imports; the constructor's `dedup_policy` parameter is untouched by both.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `project` was a deliberate reservation for multi-project scoping | No ADR, document, or done Issue names a project-scoping requirement | Plan removes it; a future product need would add a real column and filter in a schema Issue | False |
| UNK-02 | Whether an external caller constructs these services with `project=` | The scan finds no caller in `scripts/` or `tests/` | Confirmed by `rg` at implementation time (AC-1, AC-2) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/injection.py` | Modify | Low | 3 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/memory/ingestion.py` | Modify | Low | 5 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/memory/extract.py` | Modify | Low | 2 | High (89% single author) | not applicable (rsynced) |
| `scripts/agent/memory/scoring.py` | Modify | Medium | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/retriever.py` | Modify | Medium | 4 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_agent_integration.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/memory_api.yaml` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: nine modification targets, a public signature change of two functions and two constructors.

Architecture: no import changes; `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept, 0 broken. Dependency graph: `rg` over `scripts` and `tests` shows `score` is called only by `retriever.py:173` and by tests; `extract_memories` only by `ingestion.py:94` and tests; the constructors are built only by tests (`test_memory_layer.py:80,98`, `test_injection.py`). Consumer scan (removal of a public parameter): all callers found are target rows; `registry` and generated docs are regenerated.

Predictable fallout check: generated blocks - only two signature lines change; module size - all files far under 32768 B; skill size, tool inventory: not affected; pinned counts: none.

Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: no port, database, lock, or dependency change, so `ss` and `pip-audit` do not apply. Persisted schema check: no DDL change (the alternative, a `project` column, is out of scope).

Validation quality baseline (HEAD `24eb0ee2f`, 2026-12-15): `radon cc -s` `score` B (10), `HybridRetriever.search` B (6), `extract_memories` B (8), constructors A (1) and A (3); `vulture --min-confidence 80` over `scripts/agent/memory` exit 0. diff-cover: changed lines are signature and call edits covered by the retriever, ingestion, injection, and extract tests; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Stop forwarding `project`**
   - [ ] Remove the constructor parameter and the `project=` forward in the injection and ingestion services (REQ-001, REQ-002, REQ-007; `scripts/agent/memory/injection.py`, `scripts/agent/memory/ingestion.py`)
2. **Phase 2: Remove the leaf parameter**
   - [ ] Remove `project` from `extract_memories` once no caller passes it (REQ-003, REQ-007; `scripts/agent/memory/extract.py`)
3. **Phase 3: Change the scoring chain and its callers together**
   - [ ] Remove `project` from `score`, the two search methods, and `_fetch_hits`, and update all positional and keyword callers in the same step (REQ-004, REQ-005, REQ-007; `scripts/agent/memory/scoring.py`, `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/integration/test_agent_integration.py`)
4. **Phase 4: Regenerate the manifest and reference table**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests --type memory` and confirm only two signature lines changed (REQ-006; `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`)
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the validation plan; the changes are rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-007; all target rows)

### Release units
**Unit**: scoring chain signature | **Phases**: 3 | **Reason**: N/A: a single phase; `score` is called positionally by `retriever.py` and by tests, so those edits land together in phase 3 and no phase breaks callers while another is pending.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/` | Unit | `uv run pytest tests/agent/memory -q` | Pass at every phase |
| `scripts/agent/memory/`, integration | Integration | `uv run pytest tests/integration/test_agent_integration.py` | Pass |
| `scripts/` | Static | `uv run ruff check scripts tests`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports` | Clean; 10 kept, 0 broken |
| manifest and reference | Generator | `uv run python tools/generate_reference_table.py --manifests --type memory`; `uv run python tools/generate_reference_table.py --check` | Only two signature lines change; no drift |
| `scripts/agent/memory/` | Claim sweep and coverage | `rg -n "project" scripts/agent/memory --glob '*.py'`; `rules/toolchain.md` section 7 sequence | No match; at or above 90% |

## Risks
- **Risk**: a positional `_score` call is missed and silently passes the repo as the `project`-shifted argument → **Mitigation**: edit all 15 calls, then run the retriever tests and `rg "_score("`; mypy does not type-check tests, so the claim sweep and test run are the proof.
- **Risk**: removing the retriever parameter before the services stop passing it raises `TypeError` → **Mitigation**: the phase order stops forwarding first.
- **Risk**: the generator rewrites more than two lines → **Mitigation**: inspect the diff and stop if other rows change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: stop forwarding `project` (rows 1-2) | Completed | — | 20261215-130524 |  |
| 2 | Phase 2: remove the leaf parameter (row 3) | Completed | — | 20261215-130524 |  |
| 3 | Phase 3: change the scoring chain and callers (rows 4-7) | Completed | — | 20261215-130524 | land together |
| 4 | Phase 4: regenerate manifest and reference (rows 8-9) | Completed | — | 20261215-130524 |  |
| 5 | Phase 5: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-112104_01_scripts_agent_memory_injection.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-112104_02_scripts_agent_memory_ingestion.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-112104_03_scripts_agent_memory_extract.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112104_04_scripts_agent_memory_scoring.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-112104_05_scripts_agent_memory_retriever.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-112104_06_tests_agent_memory_test_memory_retriever.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-112104_07_tests_integration_test_agent_integration.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-112104_08_registry_manifests_memory_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261215-112104_09_docs_23_agent_agent_11_04_memory-module-reference-generated.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-192206_memrev006_remove-unused-project-thread.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-105022
- **Evidence revision**: 24eb0ee2fb90f9d7fd0da9dc815989fc9815bf6c
- **Related target files**: `scripts/agent/memory/injection.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/scoring.py`, `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/integration/test_agent_integration.py`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent; `injection.py:114,122,201` | `scripts/agent/memory/injection.py` | 1 | AC-1, AC-3 | `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-007 | Issue Constraints | `scripts/agent/memory/injection.py` | 1 | AC-1, AC-3 | `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-002 | Issue Implementation Intent; `ingestion.py:61,76,98` | `scripts/agent/memory/ingestion.py` | 1 | AC-1, AC-3 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-007 | Issue Constraints | `scripts/agent/memory/ingestion.py` | 1 | AC-1, AC-3 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-003 | Issue Implementation Intent; `extract.py:286` | `scripts/agent/memory/extract.py` | 2 | AC-1, AC-3 | `tests/agent/memory/test_memory_extract.py` | Confirmed by repository evidence |
| REQ-007 | Issue Constraints | `scripts/agent/memory/extract.py` | 2 | AC-1, AC-3 | `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-004 | Issue Implementation Intent; `scoring.py:52,67-70`, `retriever.py:115,126,157,173,284,295` | `scripts/agent/memory/scoring.py` | 3 | AC-1, AC-3 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-007 | Issue Constraints | `scripts/agent/memory/scoring.py` | 3 | AC-1, AC-3 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-004 | Issue Implementation Intent; `scoring.py:52,67-70`, `retriever.py:115,126,157,173,284,295` | `scripts/agent/memory/retriever.py` | 3 | AC-1, AC-3 | `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_regression_memory_branch.py` | Confirmed by repository evidence |
| REQ-007 | Issue Constraints | `scripts/agent/memory/retriever.py` | 3 | AC-1, AC-3 | `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_regression_memory_branch.py` | Explicit in issue |
| REQ-005 | Step 2 found positional callers and an unlisted integration file | `tests/agent/memory/test_memory_retriever.py` | 3 | AC-2 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-007 | Issue Constraints | `tests/agent/memory/test_memory_retriever.py` | 3 | AC-2 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-005 | Step 2 found positional callers and an unlisted integration file | `tests/integration/test_agent_integration.py` | 3 | AC-2 | `tests/integration/test_agent_integration.py` | Confirmed by repository evidence |
| REQ-006 | Issue Documentation Impact; manifest lines `:90,177` | `registry/manifests/memory_api.yaml` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-006 | Issue Documentation Impact; manifest lines `:90,177` | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-112104 -->
