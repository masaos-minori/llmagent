## Goal
- Decide whether the memory package's declared surface is a contract, act on the recorded decision, and make `scripts/agent/memory/__init__.py` describe the package as it actually is: no unused re-export surface, no private export, and a sub-module list that matches the directory contents.

## Priority
Medium

## Scope
- **In-Scope**: the `__all__` declaration and the package-level import block of `scripts/agent/memory/__init__.py`, its module docstring sub-module list, one new scan-pattern regression test, and the post-change graph re-scan report.
- **Out-of-Scope**: any merge of `agent.memory.types`, `enums.py`, or `exceptions.py`, each gated by `ADR-019`'s per-candidate approval; the `types.py` docstring claim, tracked by a separate memory review finding; the `RetrievalMode` vocabulary decision; `scripts/agent/commands/utils.py`'s declared surface, tracked in the commands batch.
- **Dependencies**: `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) supplies the candidate rule, the package-identity exemption, and the approval gate the consequence note depends on. Within this Plan the code change lands before the post-change re-scan, which is the row order below. N/A: no ordering dependency on another Plan or Issue.

## Background
- `scripts/agent/memory/__init__.py` is 2446 B, above `ADR-019`'s 2 KB limit, and is a package-identity file exempt from the candidate rule (checked in Step 2).
- `:40-75` declares 23 names, one for each of the 23 imported symbols (`:18-38`), including the private helper `_floats_to_blob` (entry at `:66`, imported from `agent.memory.mapper` at `:30`). Correction to the Issue's citations: the Issue cites the private entry as `:60` and the declared surface as `:40-67`; verified at HEAD `7a1e0d968` the entry is at `:66` and the block is `:40-75`. The import block starts at `:18`, not `:16` (`:16` closes the docstring).
- Graph counts from `tools/scan_import_graph.py` at HEAD `7a1e0d968`: `agent.memory` fan-in 0, so no module inside `scripts/` imports through the package surface (checked in Step 2).
- `tools/scan_reexport_usage.py --facade scripts/agent/memory/__init__.py` at HEAD `7a1e0d968`: all 23 names are `re-export-only` with 0 body uses; every consumer of each name imports through the owning module, not through the package (checked in Step 2).
- The only repository code that imports through the package is `from agent.memory import write_ops` in `tests/db/test_session_vector_mode.py:19`, `tests/agent/memory/test_memory_layer.py:19`, `tests/agent/memory/test_memory_vec_session.py:17`; `write_ops` is not in the declared surface, and `from package import submodule` resolves through the submodule, not through `__all__` or the import block, so these tests are unaffected by the removal (checked in Step 2).
- Consumers of `_floats_to_blob` read it through `scripts/agent/memory/mapper.py` (`retriever.py:25`, `write_ops.py:18`, `tests/agent/memory/test_mapper.py:14`), never through the package (checked in Step 3 consumer scan).
- The module docstring lists 12 sub-modules (`:3-15`); the package holds 17 `.py` files, 16 sub-modules plus `__init__.py`. `retrieval_helpers`, `scoring`, `snippet_filter`, `write_ops` are absent from the list (checked in Step 2).
- No checker reads the declaration: `__all__` appears in `tools/` only as the description of `tools/scan_reexport_usage.py` itself and its own test fixture, and the memory API manifest records names by file with no `__init__.py` row (checked in Step 2). No documentation page states that the memory package surface is an import path (`rg "__all__|re-export|public surface" docs/23_agent/` finds no claim) (checked in Step 2).
- Consequence, not a current fact: `agent.memory.types` has fan-in 2 at HEAD `7a1e0d968` and one of the two importers is the package itself (`:35`). If the package stops importing it, `types.py` (780 B) becomes a single-importer candidate with `scripts/agent/memory/embedding_client.py` as its target under `ADR-019`. The same removal drops the package edge from every imported module, lowering each module's fan-in by 1; `types.py` is the only module that crosses the candidate threshold, because the others stay above it (`enums` 8, `exceptions` 6, `models` 12 at HEAD) (checked in Step 2; needs a re-scan after the change before it can be acted on).

## Problem
The package presents a public surface that no consumer uses and no checker validates. Because nothing imports through the package, the declaration changes no behavior, yet it keeps 23 names alive as a contract and exports a private helper as if it were public. The docstring lists 12 sub-modules while the package holds 16, so a reader looking for the redaction, scoring, write-path, or rank-fusion module finds no entry, and a reader treating the surface as the package API cannot tell which names are intended.

## Reason for Change
The re-export pattern exists so callers can import names from the package instead of from the module that owns them, and no caller does. Keeping it preserves an import path nothing depends on, exports a private name against `skills/DESIGN.md`, and makes the package's graph edges change candidate status through the package edge rather than through real consumers.

## Implementation Intent
Record the contract decision, then act on the recommended branch: the surface is not a contract, so delete `__all__` and the package-level imports, leaving the submodules as the import path, and stop exporting the private helper. Rewrite the docstring sub-module list to the 16 modules, one responsibility line each. Lock the result with a scan-pattern test that asserts the package exports no `__all__` and no private name, and re-run the graph scan after the change to report the current `types.py` count.

## Requirements
- `REQ-001`: the contract decision is recorded before code changes; the recorded decision is non-contract (recommended branch), justified by fan-in 0, zero consumers through the package, and no checker or documentation claim.
- `REQ-002`: no declared surface remains in `scripts/agent/memory/__init__.py`: `__all__` and the package-level import block are removed, leaving the package as a docstring-only package file.
- `REQ-003`: the package exports no private name; `_floats_to_blob` is not imported or declared by the package.
- `REQ-004`: the docstring sub-module list matches the package contents, 16 entries, each stating the module's responsibility.
- `REQ-005`: the three package-path tests keep working unchanged, because `write_ops` is reached through the submodule path.
- `REQ-006`: a scan-pattern regression test locks the decision: the package has no `__all__` block and no private-name import, and the docstring list matches the directory contents.
- `REQ-007`: the post-change graph scan for `agent.memory.types` is re-run and the new count reported; no merge is executed, and `uv run lint-imports` stays at 10 kept, 0 broken.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/__init__.py` | Modify | Remove `__all__` and the package-level import block; rewrite the docstring sub-module list to the 16 modules, one responsibility line each. | `REQ-002`, `REQ-003`, `REQ-004` | `scripts/agent/memory/__init__.py:1-15` docstring, `:18-38` imports, `:40-75` declared surface, `:66` private entry, 2446 B (checked in Step 2). | `tests/tools/test_memory_package_surface_scan.py` | Verified |
| `tests/tools/test_memory_package_surface_scan.py` | New | Add the regression test, following the scan pattern of `tests/tools/test_removed_memory_surface_scan.py`: text-only, no imports from `scripts/`, asserting no `__all__`, no private-name package import, and a docstring list that matches the directory. | `REQ-006` | `tests/tools/test_removed_memory_surface_scan.py:27-41` is the scan pattern the Issue names: text-only, no imports from scripts/. `tests/db/test_db_public_api.py:38-43` is the surface-pin pattern, and no memory-package equivalent exists (checked in Step 2). | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/db/test_session_vector_mode.py` | Package-path consumer (`:19`), read only; must stay green unchanged (`REQ-005`). | `scripts/agent/memory/__init__.py`, `REQ-005` |
| `tests/agent/memory/test_memory_layer.py` | Package-path consumer (`:19`), read only; must stay green unchanged (`REQ-005`). | `scripts/agent/memory/__init__.py`, `REQ-005` |
| `tests/agent/memory/test_memory_vec_session.py` | Package-path consumer (`:17`), read only; must stay green unchanged (`REQ-005`). | `scripts/agent/memory/__init__.py`, `REQ-005` |
| `tests/agent/memory/test_mapper.py` | Reads `_floats_to_blob` through `agent.memory.mapper` (`:14`), not through the package (`REQ-003`); unaffected. | `REQ-003` |
| `scripts/agent/memory/mapper.py` | Owns `_floats_to_blob` (`:23`); the owner module stays the import path. | `REQ-003` |
| `scripts/agent/memory/retrieval_helpers.py`, `scripts/agent/memory/scoring.py`, `scripts/agent/memory/snippet_filter.py`, `scripts/agent/memory/write_ops.py` | Provide the responsibility lines for the four docstring entries `REQ-004` adds; read only. | `scripts/agent/memory/__init__.py`, `REQ-004` |
| `registry/manifests/memory_api.yaml` | Records names by file with no `__init__.py` row, so the manifest is unaffected; read only. | `REQ-002` |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Generated reference; re-checked with `tools/generate_reference_table.py --check`, not hand-edited. | `REQ-002`, `AC-5` |
| `tools/scan_import_graph.py` | Source of the post-change count for `REQ-007`. | `REQ-007` |
| `skills/DESIGN.md` | Private names must not be part of a declared public surface; the import-layer contract must stay 10 kept, 0 broken. | `REQ-003`, `REQ-007` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the recorded decision is non-contract with the three evidence grounds, and the contract branch is closed unless the owner overrides.
- `AC-2` (`REQ-002`, `REQ-003`): `scripts/agent/memory/__init__.py` contains no `__all__` block and no private-name import; no declared name remains.
- `AC-3` (`REQ-004`): the docstring sub-module list equals the 16 `.py` sub-modules in the directory, one responsibility line each.
- `AC-4` (`REQ-006`): the new scan-pattern test asserts no `__all__`, no private-name import, and the docstring-directory match, and passes.
- `AC-5` (`REQ-005`, `REQ-007`): `uv run lint-imports` reports 10 kept and 0 broken, `tests/agent/memory/` and `tests/db/test_session_vector_mode.py` and `tests/agent/memory/test_memory_vec_session.py` stay green, the reference-table check reports no drift, and the post-change scan output for `agent.memory.types` is recorded in the implementation report.

## Tests
- `T-1` (`REQ-006`): new scan-pattern test `tests/tools/test_memory_package_surface_scan.py`, text-only, asserting no `__all__` block in `scripts/agent/memory/__init__.py`, no private-name package-level import, and that the docstring sub-module list matches the directory contents.
- `T-2` (`REQ-005`): the three package-path tests run unchanged and stay green, confirming the submodule path resolves without the package import block.
- `T-3` (`AC-5`): `tests/agent/memory/`, `tests/tools/`, `uv run lint-imports`, `uv run python tools/generate_reference_table.py --check`, and `uv run python tools/run_validation_gates.py`.
- `T-4` (`REQ-007`): post-change `uv run python tools/scan_import_graph.py agent.memory agent.memory.types`; expected `agent.memory` fan-in 0, `agent.memory.types` fan-in 1, no cycle.

## Documentation Impact
No `docs/*.md` content change: no documentation page states that the memory package surface is an import path (checked in Step 2), and the manifest records names by file. The module docstring sub-module list is source documentation and is a target row. The generated memory reference table is re-checked, not hand-edited. If the owner overrides to the contract branch, the documentation must state which names are intended for import through the package, which would add a documentation target row.

## Assumptions
- The package surface is not a contract, on the repository evidence: fan-in 0, all 23 names re-export-only with consumers importing through the owning module, no checker reading `__all__`, no documentation claim. This is the judgment call that selects the removal branch; the contract branch stays open as `UNK-01`.
- `from agent.memory import write_ops` resolves through the submodule, so the three tests stay green without changes; no test depends on the package import block as a side effect.
- The responsibility lines for the four new docstring entries come from each module's own first-line docstring, not from a symbol list.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the package surface is intended as the memory package's public API despite having no consumer, no checker, and no documentation claim. | The answer is an owner statement about intended API; no repository record reserves it. | Recommended option recorded in Design: treat it as non-contract and remove it. Owner confirms or overrides; an override switches to the contract branch and adds a documentation row. | False |
| UNK-02 | Whether the three `from agent.memory import write_ops` tests should import `agent.memory.write_ops` directly instead of through the package name. | None blocking: evidence shows they work through the submodule path either way. | Recommended option recorded in Design: keep the tests as they are; they are current-behavior consumers of the submodule path and need no change. Owner confirms or overrides; an override changes only those three import lines. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/__init__.py` | Modify | Medium | 4 | High (89% single author) | not applicable (rsynced) |
| `tests/tools/test_memory_package_surface_scan.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |

## Design
- Path B classification: the decision concerns the package's declared public surface, a runtime-facing contract question, and the change moves graph edges that affect `ADR-019` candidate status; 2 target rows.
- Architecture analysis: the change removes edges only, adds none, so `skills/DESIGN.md`'s import-layer contract is unaffected; `uv run lint-imports` reports 10 contracts KEPT and 0 broken at HEAD `7a1e0d968` and must stay there (`REQ-007`).
- Dependency graphing (`tools/scan_import_graph.py` at HEAD `7a1e0d968`): `agent.memory` fan-in 0, fan-out 12; `agent.memory.types` fan-in 2 (package plus `embedding_client.py`), fan-out 0; no cycle touches either. Post-change expectation, recorded as the `T-4` result rather than as a fact now: package fan-out drops to 0, `types.py` fan-in drops to 1, and the fan-in of each of the other 11 imported modules drops by 1; only `types.py` crosses `ADR-019`'s single-importer threshold, the rest stay above it. No merge is executed by this Plan; the count is reported so the owner's per-candidate approval decision is current.
- Consumer scan (`uv run python tools/scan_change_consumers.py --seed scripts/agent/memory/__init__.py --seed _floats_to_blob`, testmon state 0.1 days old): target rows are `scripts/agent/memory/__init__.py` and the new test row; reference rows are the three package-path tests, `scripts/agent/memory/mapper.py`, `tests/agent/memory/test_mapper.py`, `registry/manifests/memory_api.yaml`, and `docs/23_agent/agent_11_04_memory-module-reference-generated.md`; `scripts/agent/memory/retriever.py` and `scripts/agent/memory/write_ops.py` consume `_floats_to_blob` through `mapper.py` and are `not affected: they do not import through the package`; the historical inventory record in the archived implementations archive names `scripts/agent/memory/__init__.py` as a scanned path and is `not affected: historical record`; the consumer-scan tool itself and its test are `not affected: they scan text generically, not this package`.
- Predictable fallout check: module size — no recorded size baseline row for `scripts/agent/memory/__init__.py`, and package-identity files are exempt from the `ADR-019` candidate rule, so no baseline row; the file drops below 2 KB after removal but stays exempt as a package-identity file; skill size — no covered instruction file changes; pinned counts — no test pins the memory package surface, the only `__all__` pins are for other packages (`tests/db/test_db_public_api.py`, `tests/shared/`), so no pin row; tool inventory — no tool added or removed, `tools/scan_reexport_usage.py` and `tools/scan_import_graph.py` are read-only planning aids used by this Plan; generated blocks — `uv run python tools/generate_reference_table.py --check` reports no drift at HEAD, the memory manifest has no `__init__.py` row, and the new test file is a test, not a generated block; removed-name scan — `tests/tools/test_removed_memory_surface_scan.py` asserts absence of retired names, and this Plan removes no name it tracks, so it is unaffected.
- Design decision (`REQ-001`, alternatives): non-contract removal was chosen over keeping the surface with a named consumer because there is no consumer, no checker, and no documentation claim, and because a contract with no consumer is indistinguishable from dead surface. The contract branch is viable only by owner decision; if chosen, it requires naming a consumer and removing the private entry, which adds a documentation row and keeps the graph edge. The recorded decision follows the recommended option per the task instruction; `UNK-01` carries the owner confirmation.
- `UNK-02` decision: keep the three package-path tests unchanged. Changing them to `from agent.memory import write_ops`-to-direct imports would add test churn for no behavioral gain, since both forms resolve through the submodule after the removal.

## Implementation steps
1. **Phase 1: Record the decision**
   - [ ] Record the non-contract decision (`REQ-001`; recorded in this Plan's Design section), no file change.
2. **Phase 2: Behavior lock**
   - [ ] Add `tests/tools/test_memory_package_surface_scan.py` asserting no `__all__` block, no private-name package-level import, and that the docstring sub-module list matches the directory contents (`REQ-006`; `tests/tools/test_memory_package_surface_scan.py`).
3. **Phase 3: Core change**
   - [ ] Remove `__all__` and the package-level import block, leaving the package file as docstring-only (`REQ-002`, `REQ-003`; `scripts/agent/memory/__init__.py`).
   - [ ] Rewrite the docstring sub-module list to the 16 modules, one responsibility line each, taken from each module's own first-line docstring (`REQ-004`; `scripts/agent/memory/__init__.py`).
4. **Phase 4: Validation & Deployment**
   - [ ] Run the new test, `tests/agent/memory/`, `tests/tools/`, `tests/db/test_session_vector_mode.py`, `uv run lint-imports`, `uv run python tools/generate_reference_table.py --check`, and `uv run python tools/run_validation_gates.py`; the three package-path tests stay unchanged as the `REQ-005` control (`AC-4`, `AC-5`; `scripts/agent/memory/__init__.py`, `tests/tools/test_memory_package_surface_scan.py`).
   - [ ] Re-run `uv run python tools/scan_import_graph.py agent.memory agent.memory.types` after the change and record the post-change counts in the implementation report; do not execute any merge (`REQ-007`; report only).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `scripts/agent/memory/__init__.py` change; prerequisite: the change is committed and pushed first, and deploying is the user's decision (approval gate) (`AC-5`; `scripts/agent/memory/__init__.py`).

### Release units
**Unit**: behavior lock and change | **Phases**: 2, 3 | **Reason**: the new test asserts absence of the `__all__` block and the package import lines, so Phase 2 alone leaves the suite red until Phase 3 removes them; the two phases land in one commit.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/__init__.py` | Static scan-pattern test | `uv run pytest tests/tools/test_memory_package_surface_scan.py` | No `__all__`, no private-name import, docstring list matches the 16 sub-modules. |
| `scripts/agent/memory/__init__.py` | Regression, package-path consumers | `uv run pytest tests/agent/memory/ tests/db/test_session_vector_mode.py tests/agent/memory/test_memory_vec_session.py` | Green; `write_ops` resolves through the submodule path unchanged. |
| `scripts/agent/memory/` | Architecture contract | `uv run lint-imports` | 10 kept, 0 broken. |
| `agent.memory`, `agent.memory.types` | Graph re-scan | `uv run python tools/scan_import_graph.py agent.memory agent.memory.types` | Package fan-in 0; `types` fan-in 1 post-change; no cycle; count recorded for the `ADR-019` decision. |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Generated-block freshness | `uv run python tools/generate_reference_table.py --check` | No drift. |

## Risks
- **Risk**: an external tool or operator workflow imports memory names through the package even though no repository consumer does → **Mitigation**: the decision is recorded as the recommended option with `UNK-01` open; a confirmed override restores the surface as a documented contract, so the change is reversible.
- **Risk**: the post-change `types.py` single-importer count invites an immediate merge before owner approval → **Mitigation**: `REQ-007` requires reporting the count only; `ADR-019`'s per-candidate approval gate and a passing `lint-imports` run stay prerequisites, and this Plan executes no merge.
- **Risk**: the docstring list drifts from the directory again after a future module is added → **Mitigation**: `T-1` locks the match as an assertion, not as prose, so adding a module without a docstring entry fails the test.
- **Risk**: the three package-path tests could break if a future check replaces them with direct module imports while the package file is docstring-only → **Mitigation**: `T-2` keeps them as the control; `UNK-02` records that they are current-behavior consumers of the package name.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the non-contract decision (`REQ-001`) | Pending | — | — | N/A: decision recorded in this Plan's Design section |
| 2 | Add the scan-pattern regression test (`REQ-006`) | Completed | — | 20261220-175938 | `tests/tools/test_memory_package_surface_scan.py` |
| 3 | Remove `__all__` and the import block, rewrite the docstring list (`REQ-002`, `REQ-003`, `REQ-004`) | Completed | — | 20261220-175938 | `scripts/agent/memory/__init__.py` |
| 4 | Run tests, gates, graph re-scan, and deploy hand-off (`REQ-007`, `AC-4`, `AC-5`) | Pending | — | — | `scripts/agent/memory/__init__.py` |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-164640_01_scripts_agent_memory___init__.py.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-114221_memrev013_memory-package-all-surface.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-123259
- **Evidence revision**: 7a1e0d9688cb945091149e5622fd3478c5b80657
- **Related target files**: `scripts/agent/memory/__init__.py`, `tests/tools/test_memory_package_surface_scan.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Unresolved Questions; fan-in 0, `tools/scan_reexport_usage.py` all re-export-only, no `__all__` consumer in `tools/` or `docs/` (checked in Step 2) | N/A: decision record, no file row | Phase 1 | AC-1 | — | Needs confirmation |
| REQ-002 | Required Changes; `scripts/agent/memory/__init__.py:40-75`, `:18-38` (checked in Step 2) | `scripts/agent/memory/__init__.py` | Phase 3 | AC-2 | T-1 | Confirmed by repository evidence |
| REQ-003 | Required Changes; `scripts/agent/memory/__init__.py:30`, `:66`; consumers read through `mapper.py` (checked in Step 3) | `scripts/agent/memory/__init__.py` | Phase 3 | AC-2 | T-1 | Confirmed by repository evidence |
| REQ-004 | Required Changes; `scripts/agent/memory/__init__.py:3-15` lists 12, directory holds 16 sub-modules (checked in Step 2) | `scripts/agent/memory/__init__.py` | Phase 3 | AC-3 | T-1 | Confirmed by repository evidence |
| REQ-005 | Constraints; `tests/db/test_session_vector_mode.py:19`, `tests/agent/memory/test_memory_layer.py:19`, `tests/agent/memory/test_memory_vec_session.py:17` (checked in Step 2) | N/A: verification only, no file row | Phase 4 | AC-5 | T-2 | Confirmed by repository evidence |
| REQ-006 | Testing Expectations; pattern `tests/tools/test_removed_memory_surface_scan.py` (checked in Step 2) | `tests/tools/test_memory_package_surface_scan.py` | Phase 2 | AC-4 | T-1 | Confirmed by repository evidence |
| REQ-007 | Required Changes and Acceptance Criteria; `agent.memory.types` fan-in 2 at HEAD `7a1e0d968`, one importer is the package at `:35` (checked in Step 2) | N/A: verification only, no file row | Phase 4 | AC-5 | T-4 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-164640 -->
