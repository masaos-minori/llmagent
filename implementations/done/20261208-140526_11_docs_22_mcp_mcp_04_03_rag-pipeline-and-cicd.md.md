## Goal

State the tightened RAG tool input bounds in the rag-pipeline-mcp section (`REQ-009`).

## Scope
**Release unit**: N/A: not part of a release unit

The `Tool output contract` and `Configuration notes` bullets of the rag-pipeline-mcp section.

## Assumptions

- Bounds to state (from the tools procedure): `lang` is `ja` or `en`; `limit` is an integer from 1 to 200 (default 20); `query` and `url` must be non-blank; `history_context` is bounded (10 entries of at most 1000 characters); `rag_debug_pipeline` takes no `debug` argument and always collects stage output; the delete tool declares a `url` scope key of kind `non_escalating`.
- The overlapping audit Plan edits only the no-auto-retry statement of the same page; the edits are in different bullets (compatible).
- Overlap judgment (sequencing, recorded through the Plans' `Depends on` bullets): the RAG startup-posture, pipeline-outcomes and contract-drift Plans (ragrem002, ragrem004, ragrem010) also target files of this Plan and wait for this Plan's DTO, so the edits are sequential, not competing.

## Design decisions

- One bullet per tool group; intent and constraints only.

## Alternatives considered

N/A: documentation.

## Implementation
### Target file
`docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`

### Procedure
- Add the bounds bullet to the tool output contract list and the single-configuration-object sentence to the configuration notes.

### Method
- English text; no signature tables.

### Details
- Run `uv run python tools/check_docs_consistency.py --domain mcp`.

## Compatibility considerations

Documentation only.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain mcp` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The bounds match the code and the checks pass.

## Out of Scope

- Other servers' sections.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-142500 | 20261208-142500 |  |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261208-142500 | 20261208-142500 | full suite -n 2 with coverage: 18181 passed, 1 failed (tests/tools/test_check_compat_shims.py::test_live_manifest_is_clean, caused by the stale build_rag_cfg_adapter reference in docs/40_shared/shared_02_01_types_and_protocols-core-types.md; fixed as fallout and re-run green); diff-cover 100% on 53 changed lines |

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
- **Requirement ID**: `REQ-009` (tool reference)
- **Source issue**: issues/20261125-093146_ragrem001_rag-runtime-tool-contracts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-193117_ragrem001_rag-runtime-tool-contracts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-140526
- **Related target files**: `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`
