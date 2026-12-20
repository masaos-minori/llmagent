## Goal
- Delete the two unused memory vocabulary names `SourceType` and `ExtractionDecision` with their re-export, test, pointer text, manifest entries, and generated rows; leave `RetrievalMode` for the `/stats` counter work that designs one typed mode value.

## Priority
Low

## Scope
- **In-Scope**: delete `SourceType` (`types.py`) and `ExtractionDecision` (`enums.py`); remove the `SourceType` re-export and module-summary mention in `memory/__init__.py`; delete `TestSourceType`; update the canonical-source pointer text that names `ExtractionDecision`; regenerate the manifest and reference table.
- **Out-of-Scope**: `RetrievalMode` (decided with the `/stats` counters Issue, `memrev005`, per the Issue's 2026-12-15 update), `DedupAction` and `DEDUP_THRESHOLDS` (owned by the dedup threshold Issue, `memrev003`), the module merges, adding `SourceType` to `RETIRED_MEMORY_SYMBOLS`, and any behavior change.
- **Dependencies**: Sequencing-only: land before the module-merge Issue (`memrev009`) Merge 2, which merges `enums.py`, `exceptions.py`, and `types.py`; coordinate with the dedup threshold Issue (`memrev003`), which also edits `enums.py` and the manifest, so use separate commits and regenerate once per commit. The pointer text naming `ExtractionDecision` lives in `scripts/agent/shared/enums.py` until the shared signpost fold lands, then in `scripts/agent/shared/__init__.py`; whichever lands second rewrites it once. No blocking dependency.

## Background
`SourceType` (`scripts/agent/memory/types.py:13`) and `ExtractionDecision` (`scripts/agent/memory/enums.py:47`) have no reader: `rg -n "SourceType|ExtractionDecision" scripts tests` finds the definitions, one re-export of `SourceType` (`memory/__init__.py:38,45`), its own test class, the pointer docstring, and manifest and generated rows. `RetrievalMode` (`enums.py:12`) is equally unread, and the retriever records mode as bare strings.

## Problem
Two published names describe a vocabulary the code never uses; `SourceType`'s members equal the retired dual-model types and the keys of `DEDUP_THRESHOLDS`, a collision risk. Verification against the tree confirmed the Issue and added: `SourceType` is the only one of the three re-exported from the package, `memory/__init__.py:15` mentions it in the module summary, the `agent/shared/enums.py` pointer is itself scheduled for relocation by the signpost fold, and `tests/tools/test_removed_memory_surface_scan.py` already carries a `RETIRED_MEMORY_SYMBOLS` list that the Issue deliberately does not extend. The Issue's 2026-12-15 update makes `RetrievalMode` a design step with `memrev005`, so it is not deleted here.

## Reason for Change
Removes two unread public names and their manifest surface before the layer becomes production code with a stable contract.

## Implementation Intent
Delete, do not reserve. Keep the `RetrievalMode`, `EventType`, `ResolutionState`, `RelationType`, `DedupAction`, `DedupPolicy`, and `DEDUP_THRESHOLDS` text byte-identical.

## Requirements
- `REQ-001`: Delete `SourceType` from `types.py`, its import and `__all__` entry and module-summary mention in `memory/__init__.py`, and `TestSourceType` with its import in `tests/agent/memory/test_memory_types.py`.
- `REQ-002`: Delete `ExtractionDecision` from `enums.py` (`:47-53`).
- `REQ-003`: Update the pointer docstring that names `ExtractionDecision` so it no longer names a deleted symbol, keeping `RetrievalMode` and the tool-enum pointer.
- `REQ-004`: Regenerate `registry/manifests/memory_api.yaml` and the generated reference table so the two names disappear and no other row changes.
- `REQ-005`: `RetrievalMode`, `DedupAction`, `DEDUP_THRESHOLDS`, and all live vocabulary stay unchanged; no behavior change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/memory/test_memory_types.py` | Modify | Delete `TestSourceType` and drop `SourceType` from the import and the docstring | REQ-001; AC-2 | `tests/agent/memory/test_memory_types.py:4,13,15-35` (checked in Step 3) | itself | Verified |
| `scripts/agent/memory/__init__.py` | Modify | Remove the `SourceType` import, `__all__` entry, and module-summary mention | REQ-001, REQ-005; AC-1 | `scripts/agent/memory/__init__.py:15,38,45` (checked in Step 3) | `tests/agent/memory/test_memory_docs_examples.py` | Verified |
| `scripts/agent/memory/types.py` | Modify | Delete the `SourceType` class | REQ-001; AC-1 | `scripts/agent/memory/types.py:13-24`; `EmbeddingErrorKind` and `EmbeddingResult` stay (checked in Step 3) | `tests/agent/memory/test_memory_types.py` | Verified |
| `scripts/agent/memory/enums.py` | Modify | Delete the `ExtractionDecision` class | REQ-002, REQ-005; AC-1 | `scripts/agent/memory/enums.py:47-53`; no reader (checked in Step 3) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `scripts/agent/shared/enums.py` | Modify | Remove `ExtractionDecision` from the pointer docstring | REQ-003; AC-3 | `scripts/agent/shared/enums.py:4` names `ExtractionDecision, RetrievalMode`; the file is scheduled for relocation by the signpost fold (checked in Step 3) | N/A: docstring only | Verified |
| `registry/manifests/memory_api.yaml` | Modify | Regenerate with the manifest generator | REQ-004; AC-4 | `registry/manifests/memory_api.yaml:39-40,227-228` (checked in Step 3) | N/A: generated file | Verified |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Regenerate the guarded block | REQ-004; AC-4 | `docs/23_agent/agent_11_04_memory-module-reference-generated.md:48,85` (checked in Step 3) | N/A: generated file | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/tools/test_removed_memory_surface_scan.py` | `RETIRED_MEMORY_SYMBOLS` guards retired names; read to confirm the change needs no entry | REQ-001 |
| `scripts/agent/memory/ingestion.py` | Uses `DEDUP_THRESHOLDS` and `DedupPolicy`, owned by the threshold Issue and not touched here | REQ-005 |
| `scripts/agent/memory/retriever.py` | Records retrieval mode as strings; the reason `RetrievalMode` is deferred | REQ-005 |

## Acceptance Criteria
- AC-1: `rg -n "SourceType|ExtractionDecision" scripts tests docs registry` returns no match, and `RetrievalMode`, `DedupAction`, `DEDUP_THRESHOLDS` are unchanged (REQ-001, REQ-002, REQ-005).
- AC-2: `uv run pytest tests/agent/memory tests/tools/test_removed_memory_surface_scan.py -q` passes with the `EmbeddingResult` tests intact (REQ-001).
- AC-3: the pointer docstring names only existing symbols (REQ-003).
- AC-4: after `uv run python tools/generate_reference_table.py --manifests --type memory`, only the two removed names disappear and `--check` reports no drift (REQ-004).
- AC-5: `uv run ruff check scripts tests`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run python tools/check_docstrings.py` pass (REQ-005).

## Tests
- Existing tests suffice: the only test of the deleted names is `TestSourceType`, deleted with them; `EmbeddingResult` coverage stays (REQ-001).
- `tests/tools/test_removed_memory_surface_scan.py` runs to prove the edit introduces no retired name (REQ-005).
- `rg` sweep of AC-1 is the proof that nothing else read the names (REQ-002).

## Documentation Impact
Generated only: the manifest and `agent_11_04` are regenerated (REQ-004); no prose document names the two symbols (`rg` over `docs`). `uv run python tools/generate_reference_table.py --check` confirms no drift.

## Assumptions
- Not adding `SourceType` to `RETIRED_MEMORY_SYMBOLS` follows the Issue's explicit omission; revisit only on owner request.
- If the signpost fold has landed when this is implemented, the pointer edit applies to the docstring in `scripts/agent/shared/__init__.py` instead and this row's file is re-verified then.
- Overlap with the dedup threshold Issue on `enums.py` and the manifest is sequencing only: separate commits.
- Overlap: no other Frozen Plan on these files at planning time.
- Overlap on `registry/manifests/memory_api.yaml` and the generated memory reference table with the other memory Plan that regenerates them (project parameter removal and unused vocabulary removal) was judged compatible in Step 8b: they change different manifest rows (signatures of `extract_memories` and `score` versus the `SourceType` and `ExtractionDecision` entries); land one at a time and regenerate once per commit.
- Overlap with the dedup threshold Plan on `scripts/agent/memory/enums.py` and `scripts/agent/memory/__init__.py` was judged compatible in Step 8b: that Plan deletes `DedupAction`, `DEDUP_THRESHOLDS`, and the policy `action` field and its export, this Plan deletes `SourceType` and `ExtractionDecision`; disjoint hunks, separate commits.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `RetrievalMode` should be repaired to the strings the code produces or deleted | Decision belongs with the `/stats` counters work per the Issue's 2026-12-15 update | Deferred to that Issue's plan; not blocking this Plan | False |
| UNK-02 | Whether the names were reserved for planned work | No ADR, docs, or manifest comment records a reservation | Plan deletes; reintroduce with a consumer if needed | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/memory/test_memory_types.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/__init__.py` | Modify | Medium | 2 | High (86% single author) | not applicable (rsynced) |
| `scripts/agent/memory/types.py` | Modify | Low | 1 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/memory/enums.py` | Modify | Low | 2 | High (89% single author) | not applicable (rsynced) |
| `scripts/agent/shared/enums.py` | Modify | Low | 0 | High (75% single author) | not applicable (rsynced) |
| `registry/manifests/memory_api.yaml` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: seven modification targets including the package re-export surface and generated files.

Architecture: `PYTHONPATH=scripts uv run lint-imports` unaffected (names only). Dependency graph: `rg -n "SourceType|ExtractionDecision" scripts tests docs registry tools` lists exactly the definitions, one re-export, one test class, the pointer, and the manifest and generated rows. Consumer scan (removal of a public name): all candidates are target rows; no production reader.

Predictable fallout check: generated blocks - two manifest entries and two generated rows disappear; pinned counts - none found; module size - all files small; skill size and tool inventory: not affected.

Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: no port, database, lock, or dependency change, so `ss` and `pip-audit` do not apply.

Validation quality baseline (HEAD `24eb0ee2f`, 2026-12-15): `vulture --min-confidence 80` over `scripts/agent/memory` exit 0 (60-confidence enum members are not reported at 80); the deleted classes have no executable code, so `radon` and `bandit` have nothing to measure. diff-cover: no executable line changes except import and export lines; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Remove `SourceType`**
   - [ ] Delete `TestSourceType`, then the re-export and summary mention, then the class (REQ-001; `tests/agent/memory/test_memory_types.py`, `scripts/agent/memory/__init__.py`, `scripts/agent/memory/types.py`)
2. **Phase 2: Remove `ExtractionDecision` and its pointer**
   - [ ] Delete the class and the pointer docstring entry (REQ-002, REQ-003, REQ-005; `scripts/agent/memory/enums.py`, `scripts/agent/shared/enums.py`)
3. **Phase 3: Regenerate the manifest and reference table**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests --type memory` and confirm only the two names disappeared (REQ-004; `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`)
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the validation plan; the changes are rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-005; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/` | Unit | `uv run pytest tests/agent/memory tests/tools/test_removed_memory_surface_scan.py -q` | Pass at every phase |
| `scripts/` | Static | `uv run ruff check scripts tests`; `uv run mypy scripts`; `uv run python tools/check_docstrings.py` | Clean; no new finding |
| manifest and reference | Generator | `uv run python tools/generate_reference_table.py --manifests --type memory`; `uv run python tools/generate_reference_table.py --check` | Only the two names disappear; no drift |
| repository | Claim sweep and contract | `rg -n "SourceType|ExtractionDecision" scripts tests docs registry`; `PYTHONPATH=scripts uv run lint-imports` | No match; 10 kept, 0 broken |

## Risks
- **Risk**: the generator rewrites more than the two entries → **Mitigation**: inspect the diff and stop if other rows change.
- **Risk**: the shared pointer edit lands in a file the fold deleted → **Mitigation**: re-verify the file at implementation time; apply to `scripts/agent/shared/__init__.py` if the fold landed.
- **Risk**: the `enums.py` edit collides with the threshold Issue → **Mitigation**: separate commits, one manifest regeneration per commit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: remove `SourceType` (rows 1-3) | Completed | — | 20261215-131933 |  |
| 2 | Phase 2: remove `ExtractionDecision` and its pointer (rows 4-5) | Completed | — | 20261215-131933 |  |
| 3 | Phase 3: regenerate manifest and reference (rows 6-7) | Completed | — | 20261215-131933 |  |
| 4 | Phase 4: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-112142_02_scripts_agent_memory___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-112142_03_scripts_agent_memory_types.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-112142_04_scripts_agent_memory_enums.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112142_05_scripts_agent_shared_enums.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112142_06_registry_manifests_memory_api.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-112142_07_docs_23_agent_agent_11_04_memory-module-reference-generated.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-192210_memrev010_drop-unused-memory-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-105136
- **Evidence revision**: 24eb0ee2fb90f9d7fd0da9dc815989fc9815bf6c
- **Related target files**: `tests/agent/memory/test_memory_types.py`, `scripts/agent/memory/__init__.py`, `scripts/agent/memory/types.py`, `scripts/agent/memory/enums.py`, `scripts/agent/shared/enums.py`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent; `types.py:13-24`, `__init__.py:15,38,45`, `test_memory_types.py:13-35` | `tests/agent/memory/test_memory_types.py` | 1 | AC-2 | `tests/agent/memory/test_memory_types.py` | Confirmed by repository evidence |
| REQ-001 | Issue Implementation Intent; `types.py:13-24`, `__init__.py:15,38,45`, `test_memory_types.py:13-35` | `scripts/agent/memory/__init__.py` | 1 | AC-1 | `tests/agent/memory/test_memory_docs_examples.py` | Confirmed by repository evidence |
| REQ-005 | Issue Constraints and the 2026-12-15 update | `scripts/agent/memory/__init__.py` | 1 | AC-1 | `tests/agent/memory/test_memory_docs_examples.py` | Explicit in issue |
| REQ-001 | Issue Implementation Intent; `types.py:13-24`, `__init__.py:15,38,45`, `test_memory_types.py:13-35` | `scripts/agent/memory/types.py` | 1 | AC-1 | `tests/agent/memory/test_memory_types.py` | Confirmed by repository evidence |
| REQ-002 | Issue Implementation Intent | `scripts/agent/memory/enums.py` | 2 | AC-1 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-005 | Issue Constraints and the 2026-12-15 update | `scripts/agent/memory/enums.py` | 2 | AC-1 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-003 | Issue Implementation Intent; `scripts/agent/shared/enums.py:4` | `scripts/agent/shared/enums.py` | 2 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact; manifest `:39-40,227-228`, generated rows `:48,85` | `registry/manifests/memory_api.yaml` | 3 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact; manifest `:39-40,227-228`, generated rows `:48,85` | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | 3 | AC-4 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-112142 -->
