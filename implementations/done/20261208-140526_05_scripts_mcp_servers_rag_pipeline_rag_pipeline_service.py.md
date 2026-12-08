## Goal

Start the pipeline from the single DTO, reject blank-after-trim query, URL and invalid list arguments at the service boundary, and drop the undeclared `debug` read (`REQ-001`, `REQ-004`, `REQ-006`, `REQ-007`).

## Scope
**Release unit**: single-dto

`start`, the removal of `_build_module_cfg`, and the three formatter methods. Its tests are the companion.

## Assumptions

- Plan correction 2026-12-08 (owner approval): the posture-view derivation moved from `rag_pipeline_security.py` (no change needed) to `rag_pipeline_server.py`, and the release unit `single-dto` was declared for phases 2 and 3.
- `start(cfg)` already receives the instance the server built the posture from; this procedure removes the adapter and the module dict so the pipeline reads the same DTO (`RagPipeline(self._http, cfg)`; `resolve_rag_config` layers an object `cfg` and the complete DTO needs no `module_cfg`).
- Error convention: the existing `fmt_delete_document` returns `Error: ...` strings for a bad argument; the new rejections use the same convention (`Error: query is required.`, `Error: lang must be 'ja' or 'en'.`, `Error: limit must be an integer between 1 and 200.`).
- `build_llm_url` / `build_embed_url` imports become unused here (the pipeline normalizes URLs itself) and are removed.
- Overlap judgment (sequencing, recorded through the Plans' `Depends on` bullets): the RAG startup-posture, pipeline-outcomes and contract-drift Plans (ragrem002, ragrem004, ragrem010) also target files of this Plan and wait for this Plan's DTO, so the edits are sequential, not competing.

## Design decisions

- Validation helpers stay private functions in this module; the schema bounds (tools row) are mirrored, not imported.
- `fmt_debug_pipeline` builds `RagRunRequest(query=..., history_context=...)` without `debug`; `run_debug_pipeline` already always captures.

## Alternatives considered

N/A: the Plan's Design section records the alternatives.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`

### Procedure
- In `start`, delete the adapter and module dict lines and pass `cfg` to `RagPipeline`; delete `_build_module_cfg` and its imports.
- In `fmt_run_pipeline` and `fmt_debug_pipeline`, reject a `query` that is not a string or is blank after `strip()`.
- In `fmt_list_documents`, reject a `lang` that is not `ja`/`en` and a `limit` that is not an integer (bool excluded) in 1..200.
- In `fmt_delete_document`, keep the existing blank-URL rejection (already present) and align its message with the helpers.
- Remove `debug=args.get("debug", False)` from `fmt_debug_pipeline`.

### Method
- `isinstance(value, bool)` must be checked before `isinstance(value, int)`.

### Details
- `rg -n '_build_module_cfg|build_rag_cfg_adapter' tests` shows the companion cases to rewrite (they import the removed adapter).

### Companion test files
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`
  - Procedure: Remove the adapter and `_build_module_cfg` cases; add: `start()` passes the same DTO object to `RagPipeline` and no `module_cfg`; blank and whitespace `query` rejected; invalid `lang` and `limit` rejected; `fmt_debug_pipeline` ignores a `debug` argument.
  - Validation: `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py`.

## Compatibility considerations

Out-of-range arguments that previously reached the manager now return an error string.

## Security considerations

Input validation only; the delete path keeps its write gate.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/mcp_servers/rag_pipeline tests/rag`.

## Completion criteria

- The pipeline is built from the single DTO; blank and out-of-range arguments are rejected; the end-of-unit run passes.

## Out of Scope

- Schema edits (tools row).
- Server posture (server row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-142500 | 20261208-142500 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261208-142500 | 20261208-142500 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-142500 | 20261208-142500 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-004`, `REQ-006`, `REQ-007` (single DTO, blank rejection, no undeclared debug)
- **Source issue**: issues/20261125-093146_ragrem001_rag-runtime-tool-contracts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-193117_ragrem001_rag-runtime-tool-contracts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-140526
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`
