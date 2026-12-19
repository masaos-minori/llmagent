## Goal

Set the capacity copy values in the read-side RAG pipeline config equal to the RAG owner and delete its marker comment (`REQ-003`, owner-copy equality for the validator).

## Scope
**Release unit**: capacity-values-and-config-tests

- In scope: the capacity comment block of `config/rag_pipeline_mcp_server.toml`.
- Out of scope: the owner file (row 2); the crawler copy (row 3); the `[dedup]` threshold keys of MCP server configs (Plan Out-of-Scope).

## Assumptions
- The eight pairs written here are byte-equal to the row 1 and row 2 values (owner-copy equality).
- The four pairs are the owner-approved interim values (Plan `Assumptions`); the interim label is carried by the docs rows (`REQ-013`).

## Design decisions

- Byte-equal copy of the owner row 2 values for the same reason as row 3: the validator compares copy maps against the owner map.

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`config/rag_pipeline_mcp_server.toml`

### Procedure
1. Delete the marker comment at `config/rag_pipeline_mcp_server.toml:21`.
2. Replace the commented capacity key enumerations with the eight real assignments from row 1's Method block.

### Method
Write exactly the eight keys and values from row 1's Method block.

### Details
N/A: identical value table to rows 1 to 3.

## Compatibility considerations

A copy mismatch fails the validator assertions row 6 exercises.

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run python tools/check_config_comment_length.py` — within bounds.
- After rows 2 and 6 land: `uv run pytest tests/rag/test_config_resolution.py -q` — equality passes.

## Completion criteria

- The eight copy keys equal the owner values and the marker text is gone (`AC-4` for this file).

## Out of Scope

- The read-side server wiring: this Plan wires the RAG owner process only (`REQ-009`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the eight copy keys and delete the marker (`REQ-003`) | Completed | 2026-12-19 | 2026-12-19 | Byte-equal to rows 1/2/3 values (growth-rate floats). Files: `config/rag_pipeline_mcp_server.toml` |
| 2 | Add or update tests per Validation plan | N/A | — | — | test update is row 6's document |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | comment-length gate pass; RAG config pytest via row 6 (targeted 40 passed) and the end-of-unit full-suite run (20272 passed, failures resolved: contract-drift manifest exception, reference-table manifest regeneration) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A |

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
- **Requirement ID**: `REQ-003` (copy values equal to the RAG owner in the read-side config)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `config/rag_pipeline_mcp_server.toml`
