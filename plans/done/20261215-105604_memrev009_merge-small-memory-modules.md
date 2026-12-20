## Goal
- Merge the two single-consumer retrieval helper modules `fts_query.py` and `rrf.py` into one sibling module `retrieval_helpers.py` (Merge 1 of the Issue), behavior-neutral, and record the vocabulary merge (Merge 2) as deliberately not planned now, with its evidence.

## Priority
Low

## Scope
- **In-Scope**: create `scripts/agent/memory/retrieval_helpers.py` with `build_fts_query`, `_CANONICAL_FTS_COLUMNS`, `RRF_K`, and `rrf_merge`; switch `retriever.py` and the two test importers; delete `fts_query.py` and `rrf.py`; regenerate the manifest and reference table.
- **Out-of-Scope**: Merge 2 (folding `enums.py`, `exceptions.py`, `types.py` into one vocabulary module), inlining the helpers into `retriever.py`, the separate RAG-side `_build_fts_query` and `RagScorer.rrf_merge`, and any behavior change.
- **Dependencies**: Sequencing-only: land after the project-parameter removal Plan (`memrev006`), which edits `retriever.py` and `test_memory_retriever.py` in different hunks; land after the SQL-constants Plan is not required. The manifest and generated table are shared with the other memory Plans, so regenerate once per commit. No blocking dependency.

## Background
`fts_query.py` (857 B: `build_fts_query`, `_CANONICAL_FTS_COLUMNS`, imports only `re`) and `rrf.py` (1139 B: `RRF_K`, `rrf_merge`, imports `agent.memory.models`) each have one production importer, `scripts/agent/memory/retriever.py:24,27`. Tests import them at `tests/agent/memory/test_memory_retriever.py:24,32` and `tests/agent/memory/test_memory_docs_examples.py:22`. The manifest lists `build_fts_query` and `rrf_merge` (`registry/manifests/memory_api.yaml:95,166`).

## Problem
Two helper modules of one class pair sit as separate files and separate manifest owners. Verification against the tree confirmed Merge 1 and corrected the Issue's resolution of its own open questions: the manifest and generated table are built by scanning `scripts/agent/memory/` for top-level public names (`tools/generate_reference_table.py`), so no registry file needs editing and a new module is picked up automatically; the baseline file has no entries for `fts_query.py` or `rrf.py`; the `rrf` word at `agent_11_03:14,110` is a front-matter tag and keyword, not a module reference. For Merge 2, verification found the Issue's consumer list is incomplete: `tests/db/test_db_store_impl.py:19-20`, `tests/db/test_session_vector_mode.py:20`, `tests/integration/test_rag_llm_integration.py:12`, `tests/agent/test_session_memory_boundary.py:20`, `tests/agent/memory/test_memory_store.py:16`, `test_injection.py:17,18,27`, `test_memory_extract.py:8`, `test_mapper.py:12`, `test_snippet_filter.py:5`, and `test_memory_vec_session.py:18` also import the three modules, and a comment at `scripts/db/session_consistency.py:26` names `agent/memory/enums.py`, so Merge 2 would touch about 35 files.

## Reason for Change
Merge 1 removes two single-consumer files at no behavior cost and keeps the existing test seams; Merge 2 is not worth its blast radius now (see Design).

## Implementation Intent
Create `retrieval_helpers.py` with the four names and their section comments verbatim, switch the three importers, delete the two modules, and regenerate. Do not inline into `retriever.py` (the Issue's rejected direction).

## Requirements
- `REQ-001`: Create `scripts/agent/memory/retrieval_helpers.py` containing `build_fts_query`, `_CANONICAL_FTS_COLUMNS`, `RRF_K`, and `rrf_merge` with their bodies and comments unchanged and a docstring first line in the repository's `path — description` form.
- `REQ-002`: `retriever.py` imports the four names from the new module; both test files import `build_fts_query` and `rrf_merge` from it.
- `REQ-003`: Delete `fts_query.py` and `rrf.py`; `rg -n "memory\.(fts_query|rrf)" scripts tests` returns no match.
- `REQ-004`: Regenerate the manifest and reference table so `build_fts_query` and `rrf_merge` list the new file and no other row changes.
- `REQ-005`: No behavior change; Merge 2 is not part of this Plan and is recorded as deferred with its corrected consumer list.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/retrieval_helpers.py` | Create | New module holding the FTS query builder and the RRF merge | REQ-001, REQ-005; AC-1 | New file; `fts_query.py` and `rrf.py` supply the text and `scripts/agent/memory/` exists (checked in Step 3) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/retriever.py` | Modify | Import the four names from the new module | REQ-002, REQ-005; AC-2 | `scripts/agent/memory/retriever.py:24,27` import the two old modules (checked in Step 3) | `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_regression_memory_branch.py` | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Switch the two helper imports | REQ-002; AC-2 | `tests/agent/memory/test_memory_retriever.py:24,32` (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_memory_docs_examples.py` | Modify | Switch the `rrf_merge` import | REQ-002; AC-2 | `tests/agent/memory/test_memory_docs_examples.py:22` (checked in Step 3) | itself | Verified |
| `scripts/agent/memory/fts_query.py` | Delete | Delete the module after its importers moved | REQ-003; AC-3 | `scripts/agent/memory/fts_query.py` (857 B); no importer remains after the previous rows (checked in Step 3) | N/A: deleted file | Verified |
| `scripts/agent/memory/rrf.py` | Delete | Delete the module after its importers moved | REQ-003; AC-3 | `scripts/agent/memory/rrf.py` (1139 B); no importer remains after the previous rows (checked in Step 3) | N/A: deleted file | Verified |
| `registry/manifests/memory_api.yaml` | Modify | Regenerate with the manifest generator | REQ-004; AC-4 | `registry/manifests/memory_api.yaml:95,166` list the old files (checked in Step 3) | N/A: generated file | Verified |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Regenerate the guarded block | REQ-004; AC-4 | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` rows for the two helpers print the owning path (checked in Step 3) | N/A: generated file | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/models.py` | `rrf.py` depends on `EpisodicHit` from it; the new module keeps that import | REQ-001 |
| `tools/generate_reference_table.py` | Builds the manifest by scanning the memory directory | REQ-004 |
| `tools/check_docstrings_baseline.txt` | Has no entry for the two deleted modules, so it needs no edit | REQ-003 |
| `scripts/rag/repository.py` | Holds the unrelated RAG-side `_build_fts_query`; not part of this merge | REQ-005 |

## Acceptance Criteria
- AC-1: `scripts/agent/memory/retrieval_helpers.py` exists with the four names and unchanged bodies (REQ-001).
- AC-2: `rg -n "memory\.(fts_query|rrf)" scripts tests` returns no match and the retriever and both test files import from `agent.memory.retrieval_helpers` (REQ-002, REQ-003).
- AC-3: `scripts/agent/memory/fts_query.py` and `scripts/agent/memory/rrf.py` do not exist (REQ-003).
- AC-4: after `uv run python tools/generate_reference_table.py --manifests --type memory`, only the owning path of `build_fts_query` and `rrf_merge` changes and `--check` reports no drift (REQ-004).
- AC-5: `uv run pytest tests/agent/memory -q`, `uv run ruff check scripts tests`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_docstrings.py`, and `uv run python tools/check_module_size.py` pass (REQ-005).

## Tests
- Existing tests suffice: `test_memory_retriever.py` and `test_memory_docs_examples.py` exercise both helpers directly and keep their assertions; only imports change (REQ-002).
- Run the memory suite green before the first edit to prove the move is a pure relocation (REQ-005).

## Documentation Impact
Generated only: `registry/manifests/memory_api.yaml` and `docs/23_agent/agent_11_04_memory-module-reference-generated.md` are regenerated (REQ-004). `agent_11_03` mentions `rrf` only as a tag and keyword, so no prose edit is needed; confirm with `rg` at implementation time.

## Assumptions
- Merge 2 is deferred on evidence, not dropped: it touches about 35 files (more than the Issue lists), overlaps five open Plans that edit the same names and files, leaves the module name undecided, and the 2026-12-15 production decision makes the `agent.memory.enums`, `exceptions`, and `types` import paths a runtime contract; a follow-up Issue with the corrected consumer list should be filed once the threshold, project-parameter, and vocabulary Plans have landed. The owner may overrule this.
- The manifest generator groups by scanned file, so one new module with several names needs no registry change (Issue's open question resolved from `tools/generate_reference_table.py`).
- Overlap: none with another Frozen Plan on these exact files at planning time except the project-parameter Plan on `retriever.py` and `test_memory_retriever.py`, judged compatible: that Plan edits signatures and `_score` calls, this one edits import lines; whichever lands second re-reads the import block.
- Overlap on `registry/manifests/memory_api.yaml` and the generated memory reference table with the other three memory Plans that regenerate them (project parameter, unused vocabulary, dedup threshold) was judged compatible in Step 8b: they change different manifest rows; land one at a time and regenerate once per commit.
- Ordering note: the configuration plumbing Plan (`memrev002`) edits `retriever.py` and `rrf.py` to read shared constants and lands before this merge, so the merged module carries the constant references instead of the old literals; the merge itself is a pure move.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether Merge 2 should be done at all, and under which module name | Naming convention not recorded; consumer list was incomplete in the Issue; five open Plans edit the same files | Deferred to a follow-up Issue with the corrected consumer list after the related Plans land; the owner decides then | False |
| UNK-02 | Whether `build_fts_query` and `rrf_merge` should stay public manifest entries once private to the retriever | Same public-surface question as the vocabulary Issue | Keep them public as today; revisit with the follow-up Issue | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/retrieval_helpers.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/memory/retriever.py` | Modify | Medium | 4 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_docs_examples.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/fts_query.py` | Delete | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/rrf.py` | Delete | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/memory_api.yaml` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: eight targets, one new module, two deletions.

Architecture: the new module imports `re`, `dataclasses.replace`, and `agent.memory.models.EpisodicHit`, the same dependencies the two old modules had, so the import graph and `lint-imports` (10 kept, 0 broken) are unchanged. Dependency graph: `rg -n "fts_query|memory\.rrf" scripts tests` shows exactly the three importers above. Consumer scan (removal of two modules): all candidates are rows; no document, baseline entry, or tool names them. Module size: the merged module is about 2 KB, far under 32768 B.

Predictable fallout check: generated blocks - two rows change owning path; skill size and tool inventory: not affected; pinned counts: none. Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: no port, database, lock, or dependency change, so `ss` and `pip-audit` do not apply.

Why Merge 2 is not planned: see Assumptions; the evidence is the corrected consumer list and the five open Plans on the same files.

Validation quality baseline (HEAD `24eb0ee2f`, 2026-12-15): `build_fts_query` and `rrf_merge` are single-function helpers with no branching beyond one empty check; `vulture --min-confidence 80` over `scripts/agent/memory` exit 0. diff-cover: moved lines are covered by the retriever tests that already call them; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Add the merged module**
   - [ ] Create `retrieval_helpers.py` by moving the two modules' content verbatim; the old modules still exist, so the package stays green (REQ-001; `scripts/agent/memory/retrieval_helpers.py`)
2. **Phase 2: Switch the importers**
   - [ ] Point `retriever.py` and the two test files at the new module (REQ-002; `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_docs_examples.py`)
3. **Phase 3: Delete the old modules**
   - [ ] Delete `fts_query.py` and `rrf.py` once no importer remains (REQ-003; `scripts/agent/memory/fts_query.py`, `scripts/agent/memory/rrf.py`)
4. **Phase 4: Regenerate the manifest and reference table**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests --type memory` and confirm only two owning paths changed (REQ-004; `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`)
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the validation plan; the changes are rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-005; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/` | Unit | `uv run pytest tests/agent/memory -q` | Pass at every phase |
| `scripts/` | Static and contract | `uv run ruff check scripts tests`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_docstrings.py`; `uv run python tools/check_module_size.py` | Clean; 10 kept, 0 broken; ALL OK |
| manifest and reference | Generator | `uv run python tools/generate_reference_table.py --manifests --type memory`; `uv run python tools/generate_reference_table.py --check` | Only two owning paths change; no drift |
| repository | Claim sweep | `rg -n "memory\.(fts_query|rrf)" scripts tests docs registry` | No match |

## Risks
- **Risk**: a verbatim move drops a comment or constant → **Mitigation**: copy file bodies whole and diff against the old modules before deleting them.
- **Risk**: the project-parameter Plan and this one both edit `retriever.py` imports → **Mitigation**: sequencing note; re-read the import block before editing.
- **Risk**: deleted files linger in the deployed tree → **Mitigation**: nothing imports them afterwards; the deploy hand-off asks the user to check deletion handling.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: create `retrieval_helpers.py` (row 1) | Completed | — | 20261215-151338 |  |
| 2 | Phase 2: switch the three importers (rows 2-4) | Completed | — | 20261215-151338 |  |
| 3 | Phase 3: delete the two old modules (rows 5-6) | Completed | — | 20261215-151338 |  |
| 4 | Phase 4: regenerate manifest and reference (rows 7-8) | Completed | — | 20261215-151338 |  |
| 5 | Phase 5: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-113203_01_scripts_agent_memory_retrieval_helpers.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-113203_02_scripts_agent_memory_retriever.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-113203_03_tests_agent_memory_test_memory_retriever.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-113203_04_tests_agent_memory_test_memory_docs_examples.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-113203_05_scripts_agent_memory_fts_query.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-113203_06_scripts_agent_memory_rrf.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-113203_07_registry_manifests_memory_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261215-113203_08_docs_23_agent_agent_11_04_memory-module-reference-generated.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-192209_memrev009_merge-small-memory-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-105604
- **Evidence revision**: 24eb0ee2fb90f9d7fd0da9dc815989fc9815bf6c
- **Related target files**: `scripts/agent/memory/retrieval_helpers.py`, `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_docs_examples.py`, `scripts/agent/memory/fts_query.py`, `scripts/agent/memory/rrf.py`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent (Merge 1); `fts_query.py`, `rrf.py` | `scripts/agent/memory/retrieval_helpers.py` | 1 | AC-1 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-005 | Issue Implementation Intent and Step 2 findings | `scripts/agent/memory/retrieval_helpers.py` | 1 | AC-1 | `tests/agent/memory/test_memory_retriever.py` | Derived from confirmed evidence |
| REQ-002 | Issue Implementation Intent; `retriever.py:24,27`, tests `:24,32` and `:22` | `scripts/agent/memory/retriever.py` | 2 | AC-2 | `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_regression_memory_branch.py` | Confirmed by repository evidence |
| REQ-005 | Issue Implementation Intent and Step 2 findings | `scripts/agent/memory/retriever.py` | 2 | AC-2 | `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_regression_memory_branch.py` | Derived from confirmed evidence |
| REQ-002 | Issue Implementation Intent; `retriever.py:24,27`, tests `:24,32` and `:22` | `tests/agent/memory/test_memory_retriever.py` | 2 | AC-2 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-002 | Issue Implementation Intent; `retriever.py:24,27`, tests `:24,32` and `:22` | `tests/agent/memory/test_memory_docs_examples.py` | 2 | AC-2 | `tests/agent/memory/test_memory_docs_examples.py` | Confirmed by repository evidence |
| REQ-003 | Issue Implementation Intent | `scripts/agent/memory/fts_query.py` | 3 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Issue Implementation Intent | `scripts/agent/memory/rrf.py` | 3 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact; manifest `:95,166` | `registry/manifests/memory_api.yaml` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact; manifest `:95,166` | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-113203 -->
