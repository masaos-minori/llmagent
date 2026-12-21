## Goal
- Replace the stale import directive at `scripts/db/store_protocols.py:15` with the wording that matches the surface the repository actually allows (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit (single phase plus verification)

- In scope: the module-docstring line `:15` only.
- Plan: `plans/20261221-140211_dbrev005_store-protocols-stale-docstring.md`, row 1.
- `docs/00_index.md` task-scope mapping: N/A per the Plan's Documentation Impact (the docstring is the document being fixed).

## Assumptions
- Runs after `plans/20261221-135740_dbrev004_store-impl-unused-surface.md` Phase 1, whose frozen table is the delete route: `scripts/db/store_impl.py` is deleted and the protocol bodies are gone, so no contracts remain in this module. The Plan's delete-route wording therefore says helpers only, not "contracts and helpers" (adjusted at procedure generation 2026-12-21).
- The Plan's own procedure does not rewrite `:15` (its row targets the mapping block `:6-8` and the protocol section); the overlap note in that Plan's Design is the basis for this document being the one that fixes the line.
- The edit stays inside the same paragraph structure, so `tools/check_docstrings_baseline.txt:101` keeps its "empty description" state; AC-002 confirms it empirically at implementation.

## Design decisions
- State the allowed surface positively and keep the prohibition, matching `docs/41_db/db_04` section 1a's surviving rule: helpers are imported directly from `db/store_protocols.py`; there is no `db/store.py` facade and none must be added.
- Do not name an implementation module: the dependency Plan's frozen decision removed the implementations.

## Alternatives considered
- Deleting the line entirely (the Issue's alternative): rejected here because the file's purpose is to state the import surface, and the no-facade rule is the claim developers need; the Plan's Implementation Intent wording keeps it as one sentence.

## Implementation
### Target file
`scripts/db/store_protocols.py`

### Procedure
- Replace the line `:15` (`Stable import surface: use db/store.py for all imports.`) with: "Import surface: embedding helpers are imported directly from `db/store_protocols.py`; there is no `db/store.py` facade — do not add one."
- Do not change any other docstring line, import, or executable line.

### Method
- English prose, one claim per sentence (`rules/skill-runtime.md` Output language); the line stays one sentence inside the module docstring.

### Details
- HEAD line `:15`: `Stable import surface: use db/store.py for all imports.`
- `tests/tools/test_check_compat_shims.py` is the Plan row's Related Tests reference, not a companion: it is not a row of the Plan's Implementation Target Files, so it is not modified by this procedure; it pins the `from db.store import` prohibition (`TestRemovedStoreImportsStillFlagged::test_db_store_import_still_flagged`, `:1333-1336`).

## Compatibility considerations
- Docstring text only; helper consumers (`scripts/db/config.py`, `create_schema.py`, `rag_consistency.py`, `rag_consistency_queries.py`, `agent/factory.py`, `agent/memory/mapper.py`, `agent/memory/embedding_client.py`, `rag/llm_client.py`, `rag/ingestion/embedding.py`) are unchanged (REQ-002).

## Security considerations
- N/A: no security-relevant change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `rg "db/store.py" scripts/db` — no hits (AC-001).
- `uv run pytest tests/tools/test_check_compat_shims.py tests/db -q` — green, unchanged (AC-002).
- `uv run python tools/check_docstrings.py` — Pass, baseline entry `:101` still valid (AC-002).
- `uv run python tools/run_validation_gates.py` — Pass.

## Completion criteria
- `rg` finds no `db/store.py` directive in `scripts/db`, the compat-shim tests and `tests/db` stay green, and the docstring baseline state is unchanged (AC-001, AC-002).

## Out of Scope
- The `store_impl` deletion and the protocol-body removal handled by `plans/20261221-135740_dbrev004_store-impl-unused-surface.md` (row 3, whose procedure does not touch `:15`); `tests/tools/test_check_compat_shims.py`; other `tools/check_docstrings_baseline.txt` entries.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-074956 | 20261222-074956 | Files: scripts/db/store_protocols.py (line replaced with the procedure sentence; citations drifted after batch 4: docstring line :15 -> :11, baseline entry :101 -> :100). AC-001 interpretation: the only rg hit is the new prohibition sentence itself, which states the current spec; no import directive remains |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-074956 | 20261222-074956 | tests/tools/test_check_compat_shims.py + tests/db 954 passed; check_docstrings Pass, baseline entry :100 keeps the empty-description state; gates Pass; end-of-batch filtered full suite with coverage Pass, diff-cover Pass |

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
- **Requirement ID**: `REQ-001` (no surviving `db/store` import directive in `scripts/db`), `REQ-002` (consumers and the compat prohibition stay green)
- **Source issue**: `issues/done/20261221-055133_dbrev005_store-protocols-stale-docstring.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-140211_dbrev005_store-protocols-stale-docstring.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-205813
- **Related target files**: `scripts/db/store_protocols.py`
