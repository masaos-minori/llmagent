## Goal
Delete the test module for removed helpers in `tests/rag/test_rag_url_cache.py`: It tests only the cached URL helpers

## Scope
- **In-Scope**: `tests/rag/test_rag_url_cache.py`
- **Out-of-Scope**: every other file.
**Release unit**: summarize-removal

## Assumptions
- The evidence recorded in the source Plan still holds: imports `_get_cached_llm_url`.

## Design decisions
`rg` over `scripts/` finds the names only in `llm_client.py`, `llm_prompts.py`, and docstrings of `pipeline.py`.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`tests/rag/test_rag_url_cache.py`

### Procedure
1. Delete the file if every test targets a removed helper; otherwise keep the remaining tests.

### Method
Direct edit; removal or move only, with no new behavior.

### Details
Related requirement: REQ-002.

## Compatibility considerations
N/A: no supported external caller of the removed or moved names exists.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
Revert the commit that carries this change.

## Validation plan
| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tests/rag/test_rag_url_cache.py` | Unit | `uv run pytest tests/rag tests/agent/test_tool_runner.py -q` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
Agent history compaction; MQE, rerank, refiner, and embedding behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Validate | Completed | 2026-12-24 | 2026-12-24 | |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-191432_ragref001_remove-rag-tool-summarization.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-191927_ragref001_remove-rag-tool-summarization.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-192227
- **Related target files**: `tests/rag/test_rag_url_cache.py`
