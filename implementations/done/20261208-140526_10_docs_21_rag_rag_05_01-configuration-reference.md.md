## Goal

Document the single immutable configuration object and the strict boolean and numeric range rules of the RAG MCP server (`REQ-009`).

## Scope
**Release unit**: N/A: not part of a release unit

The Pipeline MCP keys section of the page; intent and constraints only (no code catalogs).

## Assumptions

- Written after the code rows land so each statement matches the code.
- Rules to state: boolean keys accept only TOML booleans (strings, integers and null fail startup with the key name); numeric ranges (`embed_retry`, `embed_workers`, top-k values, `max_chunks_per_doc`, `mqe_n_queries` >= 1; `sqlite_busy_timeout_ms` >= 0; `rag_min_score` finite and >= 0); the MCP server builds one immutable configuration object at startup and the posture, the pipeline and the fingerprint read that same object.
- Overlap judgment (sequencing, recorded through the Plans' `Depends on` bullets): the RAG startup-posture, pipeline-outcomes and contract-drift Plans (ragrem002, ragrem004, ragrem010) also target files of this Plan and wait for this Plan's DTO, so the edits are sequential, not competing.

## Design decisions

- Add one short subsection under the existing keys description; no tables of code symbols.

## Alternatives considered

N/A: documentation.

## Implementation
### Target file
`docs/21_rag/rag_05_01-configuration-reference.md`

### Procedure
- Add the three statements above near the stage-switch and limit key descriptions (around lines 61-66).

### Method
- English text; follow `skills/DESIGN.md` docs content policy.

### Details
- Run `uv run python tools/check_docs_consistency.py --domain rag`.

## Compatibility considerations

Documentation only.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The page states the single configuration object and the strict and range rules and the checks pass.

## Out of Scope

- Other pages.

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
- **Requirement ID**: `REQ-009` (configuration reference)
- **Source issue**: issues/20261125-093146_ragrem001_rag-runtime-tool-contracts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-193117_ragrem001_rag-runtime-tool-contracts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-140526
- **Related target files**: `docs/21_rag/rag_05_01-configuration-reference.md`
