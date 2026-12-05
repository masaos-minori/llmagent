## Goal

Remove the symbol references that do not resolve at HEAD and state the surviving `MemoryStore` contract instead
of the retired write path.

## Scope
**Release unit**: documentation symbol references

Plan step 4 (Phase 4) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 7): Modify — remove the `upsert()` and `count_vec()` references and the present-tense write path for
the retired tables.

## Assumptions

- `scripts/agent/memory/store.py` exposes `get_event` and `search_events` only, so `upsert()` and
  `count_vec()` cannot be kept with a historical marker: they are symbol references the checker resolves
  against `scripts/`.
- The three warnings for this file are reported by `check_compat_shims.py --check-doc-symbols` at `:34`, so the
  fix must remove the backticked names, not rephrase around them.
- Table names may survive as historical record; symbol names may not, because the checker's contract differs
  (Plan `Design`).

## Design decisions

- The paragraph is rewritten to the contract that exists at HEAD rather than deleted, so the API reference keeps
  its purpose (which accessor performs the write and how `vec0` failure is handled).

## Alternatives considered

- Adding an allowance entry to `check_compat_shims.py`: rejected, because the Plan does not change `tools/` and
  the names are genuinely undefined.

## Implementation
### Target file
`docs/41_db/db_05_api_and_operations-protocol-and-backend.md`

### Procedure

Rewrite the memory paragraph so it describes the surviving `MemoryStore` contract and drops `upsert()`,
`count_vec()` and `agent/memory/count_ops.py`; phrase the retired tables as historical record.

### Method

Name only symbols that resolve under `scripts/` at HEAD, and state the error behavior that the current code
implements; keep retired table names inside a sentence carrying a marker from `tools/_docs_consistency_lib.py`.

### Details

Line to correct: `docs/41_db/db_05_api_and_operations-protocol-and-backend.md:34`, the paragraph that asserts
`add()` inserts into `memories` and `memories_fts`, `upsert()` syncs FTS and vec, and `MemoryStore.count_vec()`
and `agent/memory/count_ops.py` raise `sqlite3.OperationalError`. The reference source is
`scripts/agent/memory/store.py`.

## Compatibility considerations

Read by `tools/check_docs_consistency.py --domain db` and `tools/check_compat_shims.py --check-doc-symbols`;
cited by 6 files in `docs/`. `tests/tools/test_check_compat_shims.py::TestProductionCategoryZero::test_real_repo_manifest_passes`
and `::test_live_manifest_is_clean` evaluate the whole `docs/` set, so they stay red until rows 2, 10, 11, 12 and
this row are done.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_compat_shims.py --check-doc-symbols`: 0 issues for this file (AC-006).
- `uv run python tools/check_docs_consistency.py --domain db`: no issues.
- `uv run pytest tests/tools/test_check_compat_shims.py -q`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

Every symbol named in the file resolves under `scripts/`, the write-path description matches the surviving
contract, and the compat-shims tests change from failing to passing (AC-002, AC-003, AC-006).

## Out of Scope

`scripts/agent/memory/models.py:102`, whose `ConsistencyReport` docstring still names the retired tables and is a
reference row (Plan A7, `UNK-04`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the `:34` paragraph and remove `upsert()`, `count_vec()` per Procedure/Method/Details | Pending | — | — | Plan step 4, frozen row 7; release unit "documentation symbol references" |
| 2 | Run the documentation checkers (`check_compat_shims.py --check-doc-symbols`, `check_docs_consistency.py --domain db`, `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`) and `uv run python tools/run_validation_gates.py` | Pending | — | — | `rules/tool-gates.md` docs and compat rows |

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
- **Requirement ID**: `REQ-002` (retired-name statements are historical phrasing and current-state claims match `scripts/`); `AC-002`, `AC-003`, `AC-006`, `AC-007`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261205-193311
- **Related target files**: `docs/41_db/db_05_api_and_operations-protocol-and-backend.md`
