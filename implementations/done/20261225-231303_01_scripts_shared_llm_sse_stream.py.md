## Goal
Define LlmStreamSettings; use it; remove the ref parameter.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- The class lives in llm_sse_stream, the lowest layer that reads it.
- Callbacks stay keyword arguments; read_next_chunk takes its two settings keyword-only.
- Retry predicate helpers keep their parameters; the call sites pass them from the object.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/shared/llm_sse_stream.py`
### Procedure
Define LlmStreamSettings; use it; remove the ref parameter.
### Method
Direct edit.
### Details
REQ-001: `LlmStreamSettings` (new) carries the request and retry settings; no stream function takes them positionally; LLMClient builds it on each call so hot reload keeps working.
REQ-002: `stat_parse_errors_ref` is removed; parse errors are counted only from the parser after the loop; payloads, retry and partial-output behaviour are unchanged.

## Compatibility considerations
Internal signatures only.

## Security considerations
N/A: no security control involved.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/shared tests/agent -q`

## Completion criteria
- REQ-001, REQ-002 holds and the validation passes.

## Out of Scope
- Collapsing the handler classes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-231710 | 20261225-231710 |  |
| 2 | Run the validation | Completed | 20261225-231710 | 20261225-231710 |  |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-211414_llmparams001_bundle-llm-stream-settings.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-231257_llmparams001_bundle-llm-stream-settings.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-231303
- **Related target files**: `scripts/shared/llm_sse_stream.py`
