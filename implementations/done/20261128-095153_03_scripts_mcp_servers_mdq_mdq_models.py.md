## Goal

Remove the 9 response models in `scripts/mcp_servers/mdq/mdq_models.py` that no production code produces, including the empty `IndexMetadata` placeholder, so the module declares only shapes that have a consumer (`REQ-004`, every model has a production consumer; `AC-4`).

## Scope
**Release unit**: N/A: not part of a release unit

- 9 class definitions are deleted; no remaining definition is touched.
- The enforcement is the guard test in row 09, which is written before the deletion (plan Phase 1 pin) and flipped to the guard assertion in plan Phase 3.

## Assumptions

- Removal is the plan default because no producer exists. Implementing the shapes would make the service return models, which is a behavior change owned by the mdqmcp001 and mdqmcp008 plans.
- Verified at current HEAD: zero references to `ParsedSectionRequest`, `SearchDocsResponse`, `GetChunkResponse`, `OutlineResponse`, `IndexPathsResponse`, `RefreshIndexResponse`, `IndexMetadata`, `StatsResponse`, and `GrepDocsResponse` outside `mdq_models.py` in `scripts/`, `tests/`, and `docs/`.
- `IndexMetadata` (`mdq_models.py`, Step 3b correction 20261130: the procedure recorded line 311, it is at line 438 at current HEAD) is `pass`-only and is named only by `StatsResponse.index_metadata` (line 449); at current HEAD `stats()` builds no metadata dict from `index_state` (its docstring in `scripts/mcp_servers/mdq/mdq_service.py`, line 437; the procedure recorded 334), so the model has no producer left and is removed. Re-confirmed 20261130: the only non-pyc reference to `IndexMetadata` outside `mdq_models.py` is row 09's pin set.
- `vulture --min-confidence 80` reports nothing for this module, because these are public definitions, which is why the static dead-code gate cannot catch them and the guard test is the enforcement.
- `tools/check_docstrings_baseline.txt` records this module as `missing separator`; the entry stays valid because no module docstring changes. Step 3b correction 20261130: the line number the procedure recorded for the entry resolved to the neighboring `mdq_tools.py` entry at current HEAD, so no line number is restated here. Module size 24062 B at current HEAD (Step 3b correction 20261130: the procedure and the plan's Predictable-fallout note record 12071 B, the size at plan time), below the 24576 B gate, and the deletions only reduce it.

## Design decisions

- Delete rather than implement: a declared shape with no producer reads as a contract, which is the problem `REQ-004` states.
- `IndexMetadata` is deleted with `StatsResponse` rather than kept as a placeholder, because its only consumer is the dead model being removed.
- The guard's consumer rule excludes `mdq_models.py` itself, so a definition referenced only from inside the module does not satisfy `AC-4`; this is what keeps `IndexMetadata`-like placeholders from passing the guard.

## Alternatives considered

- Keep the models and add producers in the service: rejected here, it is a behavior change owned by another plan.
- Rely on `vulture`: rejected, it reports nothing for these definitions (plan Design, Step 5 baseline).

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_models.py`

### Procedure
1. Delete the 9 class definitions. Step 3b correction 20261130: the positions the procedure recorded at plan time are stale; the definitions are at these lines at current HEAD — `ParsedSectionRequest` (70, recorded 59), `SearchDocsResponse` (387, recorded 264), `GetChunkResponse` (393, recorded 270), `OutlineResponse` (411, recorded 288), `IndexPathsResponse` (422, recorded 295), `RefreshIndexResponse` (428, recorded 301), `IndexMetadata` (438, recorded 311), `StatsResponse` (444, recorded 317), `GrepDocsResponse` (468, recorded 341).
2. Leave every other definition in place.

### Method

- Apply after row 09's guard test exists, so the deletion is the flip of a recorded assertion rather than an untracked removal (plan Phase 1 then Phase 3).
- `radon cc -s` reports rank A for every function and class in this module, so no complexity threshold is affected by the deletions.
- `bandit -c pyproject.toml` reports no Medium or High finding for this module, and the deletions add none.
- Post-execution note 20261130: stale detection run before writing reported no findings; run after the deletions it reports the 9 names as missing from source, which is the expected state for a procedure whose subject is a removal.

### Details

- Retained shapes: the internal DTOs with consumers (`ParsedSection`, `ChunkRecord`, `SearchResultItem`, `OutlineHeading`, `GrepDocMatch`) and the metadata shapes the audit layer reads (`SearchDocsMetadata`, `IndexPathsMetadata`, `GrepDocsMetadata`).
- Retained request models and exception classes are unchanged, so the schema parity established by the mdqmcp008 plan is not disturbed.

## Compatibility considerations

- 15 `scripts/` modules and 33 test modules import this module at current HEAD (Step 3b correction 20261130: the procedure recorded 10 and 20, the counts at the plan's evidence revision); none imports a deleted name, so no consumer changes.
- `tests/mcp_servers/mdq/test_mdq_model_usage.py` (row 09) is the test that documents the change: its pin records the 9 names before the deletion, and its guard assertion after it.

## Security considerations

- `N/A: definition removal only.` No authorization, path, or scope field is involved.

## Rollback considerations

- Revert the commit. No persisted state, migration, or config key depends on the deleted definitions.

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_mdq_model_usage.py -m repo_scan` — the guard (`AC-4`)
- `uv run ruff check scripts/mcp_servers/mdq/mdq_models.py && uv run mypy scripts/mcp_servers/mdq/mdq_models.py`
- Full sequence per `rules/toolchain.md`, including the diff-scoped coverage gate at the 90 percent threshold.

## Completion criteria

- The 9 names are absent from the module (`AC-4`).
- Every remaining definition has at least one consumer in `scripts/` outside this module, as the guard test asserts (`AC-4`).
- No import of a deleted name fails anywhere in `scripts/`, `tests/`, or `docs/`.

## Out of Scope

- The guard test itself (`tests/mcp_servers/mdq/test_mdq_model_usage.py`, row 09).
- Any response-model behavior change, which belongs to the mdqmcp001 and mdqmcp008 plans.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261130-143549 | 20261130-143549 | Plan Phase 3 Plan Phase 3. Step 3b corrections applied before writing: the 9 definitions are at lines 70, 387, 393, 411, 422, 428, 438, 444, 468 at current HEAD, and the recorded positions, module size, baseline line, and import counts were stale. 66 lines deleted; the module is 22516 B after the deletions. No other definition touched. |
| 2 | Add or update tests per Validation plan | Completed | 20261130-143549 | 20261130-143549 | The pin and the guard live in row 09 The test change in this cycle is the flip row 09 records for plan Phase 3: the pin test and the 9-name inventory literal are removed from tests/mcp_servers/mdq/test_mdq_model_usage.py, leaving the guard assertion, and the module docstring now names the guard. Guard run with -m repo_scan passes; mutation check with a temporary class that has no consumer fails the guard, so the assertion is not vacuous, then reverted. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261130-143549 | 20261130-143549 | ruff format/check clean; mypy clean on both files; lint-imports 9 contracts kept; check_docstrings OK (263 grandfathered, the missing separator entry for this module unchanged); check_module_size OK; check_test_taxonomy no findings; tests/mcp_servers/mdq 656 passed 14 deselected; full suite 16851 passed 4 skipped at the Phase 3 boundary; diff-cover N/A: definition removal only, no executable line added. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A for this row: the documentation change is row 06 |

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
- **Requirement ID**: REQ-004 (every model has a production consumer), AC-4
- **Source issue**: `issues/20261119-142132_mdqmcp010_mdq-release-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-203046_mdqmcp010_mdq-release-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-095153
- **Related target files**: `scripts/mcp_servers/mdq/mdq_models.py`
