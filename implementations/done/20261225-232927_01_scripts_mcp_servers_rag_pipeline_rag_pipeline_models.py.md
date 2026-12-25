## Goal
Replace the six str() coercions.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- A present None is treated as absent (get_typed), like the other typed keys; TOML cannot express null.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`
### Procedure
Replace the six str() coercions.
### Method
Direct edit.
### Details
REQ-001: A non-string value for llm_url, embed_url, rag_db_path, sqlite_vec_so, or either prompt template raises ValueError; absent keys keep defaults and the shipped config loads unchanged.

## Compatibility considerations
A mistyped value now fails at load; None yields the default instead of the text None.

## Security considerations
Stricter startup validation.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/rag_pipeline -q`

## Completion criteria
- REQ-001 holds and the validation passes.

## Out of Scope
- Other validators.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-233013 | 20261225-233013 |  |
| 2 | Run the validation | Completed | 20261225-233013 | 20261225-233013 |  |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261225-210917_ragcfg001_type-check-the-string.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-232920_ragcfg001_type-check-the-string.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-232927
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`
