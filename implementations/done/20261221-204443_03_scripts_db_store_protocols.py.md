## Goal
- Remove the `VectorStore`/`DocumentStore` protocol bodies and the implementation-mapping docstring block from `scripts/db/store_protocols.py`, keeping the three embedding helpers unchanged (REQ-002).

## Scope
**Release unit**: Code and inventory deletion

- In scope: the mapping block of the module docstring (`:6-8`), the protocol section (`:56-145`: header comment, `VectorStore` `:59-82`, `DocumentStore` `:83-145`), and the imports that become unused (`typing.Protocol`/`runtime_checkable` at `:18`, `db.models.DocumentRow` at `:22`; corrected at Plan verification 2026-12-21).
- The helpers `get_embedding_dims` (`:27`), `get_embedding_bytes` (`:32`), `validate_embedding_blob` (`:37`) stay byte-identical; `shared.vector_validation` imports (`:20`) stay used by `validate_embedding_blob`.
- Plan: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`, row 3.
- `docs/00_index.md` task-scope mapping: N/A, code change; no `docs/` file is edited by this procedure.

## Assumptions
- Production consumers import helpers only (verified at HEAD 2026-12-21): `agent/factory.py:26`, `agent/memory/mapper.py:15`, `agent/memory/embedding_client.py:14`, `rag/llm_client.py:21`, `rag/ingestion/embedding.py:21`, and `scripts/db` modules (`config.py:35` et al.); no test site imports the protocol classes except the deleted companion of Plan row 1.
- `scripts/db/__init__.py` must import no protocol names after this change; the same commit removes them there (Plan row 4), so the change is applied together with row 4.
- `DocumentRow` in `scripts/db/models.py` stays exported (Plan Assumptions); only its import here is dropped.

## Design decisions
- Keep the file for the helpers only; the module docstring keeps its header path and its helper list, dropping the mapping block (REQ-002). The stale `db/store.py` import-surface line `:15` is left to the sibling Plan's procedure (overlap note).
- Delete `runtime_checkable`/`Protocol` and the `DocumentRow` import rather than keeping them unused, so `ruff` F401 stays clean.

## Alternatives considered
- N/A: the keep route is the Plan's rejected route (UNK-01 resolved as delete).

## Implementation
### Target file
`scripts/db/store_protocols.py`

### Procedure
- Remove `:6-8` from the module docstring (the Protocol → SQLite implementation mapping); do not reword the other docstring lines, and do not change the import-surface line `:15` ("Stable import surface: use db/store.py for all imports."), which `plans/20261221-140211_dbrev005_store-protocols-stale-docstring.md` replaces in the next pass (shared-file overlap note, 2026-12-21).
- Remove the protocol section: the section header comment (`:56`), `@runtime_checkable class VectorStore` (`:59-82`), and `@runtime_checkable class DocumentStore` (`:83-145`), including the `chunk_insert` manual-sync note (`:138-139`).
- Remove the now-unused imports `from typing import Protocol, runtime_checkable` (`:18`) and `from db.models import DocumentRow` (`:22`). Keep `from shared.vector_validation import VectorFault, blob_violation` (`:20`).
- Do not change the helper functions (`:27`, `:32`, `:37`) or the `QWEN3_EMBEDDING_DIMS` constant they depend on.

### Method
- English prose in the docstring (`rules/skill-runtime.md` Output language); no behavioral change in the helpers.

### Details
- `tests/db/test_embedding_dimension.py` is the Plan row's Related Tests reference, not a companion: it is not a row of the Plan's Implementation Target Files, so it is not modified by this procedure; it imports `get_embedding_dims` only.

## Compatibility considerations
- `import db` must not re-export the deleted protocol names; covered by Plan row 4 in the same commit.
- No runtime behavior change: helper signatures and error types unchanged.

## Security considerations
- N/A: no security-relevant change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/db/test_embedding_dimension.py -q` — green (helper coverage stays green).
- `uv run pytest tests/db -q` and `PYTHONPATH=scripts uv run lint-imports` — green, 10 contracts kept (AC-002).
- `uv run ruff check scripts/db/store_protocols.py` — no unused imports.
- `uv run python tools/check_docstrings.py` — Pass.
- `uv run python tools/run_validation_gates.py` — Pass.

## Completion criteria
- The file defines only the three embedding helpers, no implementation-mapping claim remains, the production helper imports still resolve, and the checks above are green (AC-002).

## Out of Scope
- `scripts/db/__init__.py` re-exports (Plan row 4); `scripts/db/models.py` and the `shared/vector_validation` contract (unchanged); `docs/41_db/db_05` protocol text (Plan row 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-073735 | 20261222-073735 | Files: scripts/db/store_protocols.py (mapping block removed; protocol section header comment and both protocol classes removed incl. the chunk_insert sync note; unused typing and DocumentRow imports removed; helpers byte-identical; import-surface line :15 left untouched for the dbrev005 sibling procedure) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-073735 | 20261222-073735 | test_embedding_dimension green; tests/db green; lint-imports 10 kept, 0 broken; ruff no unused imports; check_docstrings Pass; gates Pass; end-of-batch full suite Pass, diff-cover Pass |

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
- **Requirement ID**: `REQ-002` (helpers unchanged, no protocol definitions, no mapping claim)
- **Source issue**: `issues/20261221-055132_dbrev004_store-impl-unused-surface.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-204443
- **Related target files**: `scripts/db/store_protocols.py`
