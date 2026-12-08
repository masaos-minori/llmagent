## Goal

Tighten the four tool input schemas and declare the delete tool's resource scope so the published contract bounds every input (`REQ-005`).

## Scope
**Release unit**: single-dto

`TOOL_LIST` only; names, status and safety metadata are unchanged. The consistency test is the companion.

## Assumptions

- Plan correction 2026-12-08 (owner approval): the posture-view derivation moved from `rag_pipeline_security.py` (no change needed) to `rag_pipeline_server.py`, and the release unit `single-dto` was declared for phases 2 and 3.
- `ResourceKeyKind` has no `"url"` kind (`scripts/shared/tool_metadata.py`); `non_escalating` is used because `scripts/agent/tool_policy.py` reads only `path`-kind keys (verified).
- Bounds (design choice, recorded here and documented by the docs procedure): `lang` enum `["ja", "en"]`; `limit` integer `minimum` 1, `maximum` 200, `default` 20; `query` and `url` `minLength` 1; `history_context` `maxItems` 10 with item `maxLength` 1000; `rag_debug_pipeline` has no `debug` property.
- `rag_run_pipeline.debug` stays (its response difference is documented and implemented).
- Overlap judgment (sequencing, recorded through the Plans' `Depends on` bullets): the RAG startup-posture, pipeline-outcomes and contract-drift Plans (ragrem002, ragrem004, ragrem010) also target files of this Plan and wait for this Plan's DTO, so the edits are sequential, not competing.

## Design decisions

- Edit the dictionaries in place; do not add helper code to the module.
- `rag_delete_document.resource_scope_keys` becomes `{"url": "non_escalating"}` and must pass `validate_tool_schema_v2()`.

## Alternatives considered

N/A: the Plan's Design section records the alternatives.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`

### Procedure
- `rag_run_pipeline`, `rag_debug_pipeline`: add `minLength: 1` to `query`; add `maxItems` and item `maxLength` to `history_context`.
- `rag_list_documents`: add the `lang` enum and the `limit` bounds with default 20.
- `rag_delete_document`: add `minLength: 1` to `url` and the resource scope mapping.

### Method
- JSON Schema keywords only (`minLength`, `maxItems`, `maxLength`, `enum`, `minimum`, `maximum`, `default`).

### Details
- Check `rg -n 'rag_list_documents|rag_delete_document' scripts tests` for fixtures that copy the old schema.

### Companion test files
- `tests/shared/test_rag_tools_consistency.py`
  - Procedure: Add bound tests per tool (enum, limit range, minLength, history bounds, no `debug` on the debug tool, delete scope mapping passes `validate_tool_schema_v2`) and a registry-versus-`TOOL_LIST` comparison for name, properties, required, types, enums, bounds, `is_write`, `requires_serial` and resource scope; locate the registry builder in `scripts/agent/services/mcp_tool_discovery_registry.py` first (`Needs confirmation`, non-blocking).
  - Validation: `uv run pytest tests/shared/test_rag_tools_consistency.py`.

## Compatibility considerations

Out-of-range `limit` or `lang` and blank `query` / `url` are now rejected by the schema; published names and safety metadata are unchanged.

## Security considerations

The delete tool keeps its `WRITE_DANGEROUS` tier and serial execution.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/shared/test_rag_tools_consistency.py tests/mcp_servers/rag_pipeline`.

## Completion criteria

- Every bound is in the schema and the comparison test passes; `validate_tool_schema_v2()` accepts the delete mapping.

## Out of Scope

- Service-side rejection (service row).
- Tool names or safety metadata.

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
- **Requirement ID**: `REQ-005`, `REQ-008` (tightened tool schemas, delete scope)
- **Source issue**: issues/20261125-093146_ragrem001_rag-runtime-tool-contracts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-193117_ragrem001_rag-runtime-tool-contracts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-140526
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`, `tests/shared/test_rag_tools_consistency.py`
