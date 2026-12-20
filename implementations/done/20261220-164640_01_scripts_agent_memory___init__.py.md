## Goal

Make `scripts/agent/memory/__init__.py` describe the package as it actually is: remove the unused declared surface and the package-level import block, stop exporting a private name, and rewrite the docstring sub-module list to the 16 modules the directory holds (Plan `REQ-002` no declared surface, `REQ-003` no private export, `REQ-004` accurate sub-module list, `REQ-006` regression lock).

## Scope
**Release unit**: behavior lock and change

- In scope: `scripts/agent/memory/__init__.py` (import block `:18-38`, declared surface `:40-75`, docstring sub-module list `:3-15`) and the new lock test `tests/tools/test_memory_package_surface_scan.py` (companion below).
- Out of this document: the three package-path tests (`tests/db/test_session_vector_mode.py:19`, `tests/agent/memory/test_memory_vec_session.py:17`, `tests/agent/memory/test_memory_layer.py:19`), which stay unchanged as the `REQ-005` control; the post-change graph re-scan (`REQ-007`, a report, not a file change).

## Assumptions

- `UNK-01` (non-blocking): the recorded decision is the Plan's recommended option — the package surface is non-contract, so it is removed. The owner confirms or overrides; an override switches to the contract branch, which needs a named consumer and adds a documentation row (a Plan revision, not this document).
- `UNK-02` (non-blocking): the three package-path tests keep their current `from agent.memory import write_ops` form; verified 2026-12-20 that they are submodule-path imports and resolve unchanged after the import block is deleted.
- Plan correction made in Step 3a of this cycle: the second row's `Repository Evidence` cell was rewritten because its earlier wording made the surface-pin claim read as a claim inside `tests/tools/test_removed_memory_surface_scan.py:1-40`. Verified 2026-12-20: the surface pins are `tests/db/test_db_public_api.py:38-43` and no memory-package equivalent exists; `tools/check_plan_citations.py --drift` now reports 0 `absent`.
- No cross-plan target overlap covers this file (`tools/check_plan_target_overlaps.py` reports none for `scripts/agent/memory/__init__.py`).

## Design decisions

- The package file keeps only its module docstring: verified 2026-12-20 that no code imports a symbol through the package (`rg "from agent\.memory import" scripts/ tests/ tools/` finds only the three submodule-path sites), so the import block and the declared surface are dead edges rather than a used API.
- Responsibility lines come from each module's own module docstring: line 1 for `enums`, `exceptions`, `ingestion`, `injection`, `mapper`, `models`, `scoring`, `snippet_filter`, and line 2 for the shebang-prefixed files (`extract`, `retrieval_helpers`, `retriever`, `store`, `types`, `write_ops`, plus `embedding_client`).

## Alternatives considered

- Keep the declared surface and name a consumer for it (the Plan's contract branch); rejected per `REQ-001`: `agent.memory` has fan-in 0, no checker asserts the surface, and no documentation claims it, so a contract with no consumer is indistinguishable from dead surface. Available only by owner decision.
- Keep the import block and delete only the private entry `_floats_to_blob`; rejected: `REQ-002` removes the whole declared surface, and a partial removal preserves 11 dead package edges that the Plan's graph analysis counts as the reason for the change.

## Implementation
### Target file
`scripts/agent/memory/__init__.py`

### Procedure
1. Delete the package-level import block (`:18-38`), including the private import `from agent.memory.mapper import _floats_to_blob` at `:30`.
2. Delete the `__all__` block (`:40-75`), which ends the private export entry at `:66`.
3. Rewrite the docstring sub-module list (`:3-15`) so it names the 16 sub-modules the directory holds, one responsibility line each (`REQ-004`).
4. Leave the file's first docstring line (`:1`) as the package title line.

### Method
Single-file reduction: after step 1-2 the file contains a module docstring and nothing else, so no symbol, import, or call site outside this file changes. Verified 2026-12-20: `scripts/agent/memory/retriever.py:25` and `scripts/agent/memory/write_ops.py:18` import `_floats_to_blob` from `agent.memory.mapper` directly, and `tests/agent/memory/test_mapper.py:14` does the same, so the re-export is not a dependency of any consumer.

### Details
- The 16 sub-modules to list are `embedding_client`, `enums`, `exceptions`, `extract`, `ingestion`, `injection`, `mapper`, `models`, `retrieval_helpers`, `retriever`, `scoring`, `services`, `snippet_filter`, `store`, `types`, `write_ops` — the directory holds exactly these plus `__init__.py` (verified 2026-12-20: 17 `.py` files).
- Keep the existing two-column style (`  name : responsibility`), with the colon aligned to the longest name, `retrieval_helpers` (17 characters).
- New entries and their responsibility wording, taken from each module's own docstring: `retrieval_helpers` - FTS query builder and rank fusion for retrieval; `scoring` - canonical event scoring functions for FTS5 search results; `snippet_filter` - filtering policies for memory snippets before injection; `write_ops` - canonical event write path.
- Add no `__all__` and no import: the docstring-only shape is what the companion test asserts.

### Companion test files
- `tests/tools/test_memory_package_surface_scan.py` (new)
  - Procedure: write a text-only scan test following `tests/tools/test_removed_memory_surface_scan.py` (`:27-41`: repository-text reads, no imports from `scripts/`), asserting three facts about `scripts/agent/memory/__init__.py`: it declares no surface block, it imports no leading-underscore name at package level, and its docstring sub-module list names exactly the `.py` sub-modules present in the directory (excluding the package file itself).
  - Validation: `uv run pytest tests/tools/test_memory_package_surface_scan.py -q`

## Compatibility considerations

- The three package-path tests stay green unchanged (`REQ-005`, `AC-5`): `from package import submodule` resolves through the submodule whether or not the package file imports it.
- Import-graph counts move and must be reported, not acted on (`REQ-007`, Plan Phase 4): the Plan's recorded expectation is package fan-out 12 to 0 and `agent.memory.types` fan-in 2 to 1, which crosses `ADR-019`'s single-importer threshold. No merge is executed here; the post-change `tools/scan_import_graph.py` output goes in the implementation report for the owner's per-candidate approval.
- Generated artifacts are unaffected: `registry/manifests/memory_api.yaml` has no `__init__.py` row (verified 2026-12-20), and `tools/generate_reference_table.py --check` reports no drift at HEAD.

## Security considerations

- No redaction, injection, or storage rule lives in this file; the snippet-filtering rules stay enforced by the modules that import `scripts/agent/memory/snippet_filter.py` directly, which the package never re-exported.

## Rollback considerations

- Revert the single commit together with the companion test: they form the Plan's `behavior lock and change` unit, and reverting only the code change leaves the new test red.

## Validation plan

1. `uv run pytest tests/tools/test_memory_package_surface_scan.py -q`
2. `uv run pytest tests/agent/memory/ tests/tools/ -q` plus `uv run pytest tests/db/test_session_vector_mode.py tests/agent/memory/test_memory_vec_session.py -q` (`REQ-005` control)
3. `uv run lint-imports` stays 10 contracts KEPT, 0 broken (`REQ-007`)
4. `uv run python tools/generate_reference_table.py --check` reports no drift
5. `uv run python tools/scan_import_graph.py agent.memory agent.memory.types` after the change, with the counts recorded in the implementation report (`REQ-007`)
6. `uv run ruff check scripts/agent/memory/__init__.py` and `uv run mypy scripts/agent/memory/__init__.py`; `uv run python tools/run_validation_gates.py` after staging (`AC-5`)

## Completion criteria

- The package file contains no surface block and no package-level import, and exports no leading-underscore name (`AC-2`); its docstring list equals the 16 directory sub-modules (`AC-3`); the new scan test asserts all three facts and passes (`AC-4`); the package-path tests, `lint-imports`, and the reference-table check stay clean, with the post-change graph counts recorded (`AC-5`).

## Out of Scope

- Any merge of `scripts/agent/memory/types.py`, `enums.py`, or `exceptions.py`, each gated by `ADR-019`'s per-candidate approval; the `types.py` docstring claim, tracked by `plans/20261220-123905_memrev014_types-docstring-stale-claim.md`; the `RetrievalMode` vocabulary decision; `scripts/agent/commands/utils.py`'s declared surface (commands batch); the production deploy handoff (user's decision, Plan Phase 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the new scan test as the behavior lock (companion, Phase 2) | Completed | 20261220-175017 | 20261220-175043 | Red until step 2 lands; same commit scan test created; confirmed red pre-change (3 failed) |
| 2 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-175043 | 20261220-175915 | import block and __all__ deleted; docstring lists the 16 sub-modules with retrieval_helpers-aligned colons |
| 3 | Run the validation sequence (`rules/toolchain.md`) and record the post-change graph counts (`REQ-007`) | Completed | — | 20261220-175915 | Report only; no merge executed scan test 3 passed; lint-imports 10 KEPT; ref-table no drift; REQ-005 control pair 17 passed; tests/agent/memory+tests/tools 4115 passed; graph: agent.memory fan-in 0 fan-out 0 (was fan-out 12), types fan-in 1 (was 2) crosses ADR-019 single-importer threshold - report only, no merge; unit-end full filtered suite + diff-cover Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261220-175915 | No documentation row in this Plan N/A: no docs target; rg docs/ finds no package-surface claims |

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
- **Requirement ID**: `REQ-002` (no declared surface remains), `REQ-003` (no private export), `REQ-004` (sub-module list matches the directory), `REQ-006` (scan-pattern regression lock)
- **Source issue**: `issues/20261220-114221_memrev013_memory-package-all-surface.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-123259_memrev013_memory-package-all-surface.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-164640
- **Related target files**: `scripts/agent/memory/__init__.py`, `tests/tools/test_memory_package_surface_scan.py`
