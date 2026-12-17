## Goal
Rename the `last_timings` fixture keys to the production class-name vocabulary and update the assertion that echoes them (`REQ-001`: fixtures use stage class-name keys; `REQ-002`: no `scripts/` change, payload shape unchanged).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the two fixture sites at `:240` and `:274` and the echoing assertion at `:250` of this one file. Out of scope: every other file and the empty-dict fixtures.

## Assumptions
- Production writes `self.last_timings[stage.__class__.__name__]` at `scripts/rag/stage_lifecycle.py:68`; the stage classes are `MqeStage` (`scripts/rag/stages/mqe.py`) and `SearchStage` (`scripts/rag/stages/search.py`). The service passes the dict through at `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:222`. The Plan's evidence revision predates a later upstream change to that service file; its line `:222` was re-verified at procedure generation.
- The Plan counts three fixture sites; the file has exactly two non-empty `last_timings` fixtures (`:240`, `:274`) plus the assertion at `:250`; the other matches (`:372`, `:597`) and `test_rag_pipeline_server_endpoints.py:712` are empty dicts and stay.
- Baseline: `uv run pytest tests/mcp_servers/rag_pipeline -q` gives 272 passed before the change.

## Design decisions
- Use the exact class names `MqeStage` and `SearchStage`; keep the values (`0.1`, `0.2`) unchanged.

## Alternatives considered
N/A: rejected alternative (production enum keys) is out of scope per the Plan.

## Implementation
### Target file
`tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`

### Procedure
1. At `:240` change `{"mqe": 0.1, "search": 0.2}` to `{"MqeStage": 0.1, "SearchStage": 0.2}`.
2. At `:250` change the `result.elapsed` assertion to the same dict.
3. At `:274` change `{"mqe": 0.1}` to `{"MqeStage": 0.1}`.

### Method
Plain text edit of dict literal keys; locate by content, not line number.

### Details
- Do not touch the empty-dict fixtures or any `scripts/` file.

## Compatibility considerations
N/A: test-only change.

## Security considerations
N/A: no security-relevant change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/rag_pipeline -q` gives 272 passed.
- `rg -n "last_timings" tests/mcp_servers/rag_pipeline` shows only class-name keys or empty dicts.
- `uv run ruff check tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` is clean and `git diff --stat` lists no `scripts/` file.

## Completion criteria
- No `"mqe"` or `"search"` timing key remains in the file, and the pass count is unchanged.

## Out of Scope
- Any `scripts/` file, the `stage_results` fixtures, and the empty-dict `last_timings` fixtures.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-151143 | 20261217-151143 | Files: tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py; stale check clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) and the Validation plan checks | Completed | 20261217-151143 | 20261217-151143 | ruff and gates clean; tests/mcp_servers/rag_pipeline 272 passed (unchanged); full suite 19888 passed; diff-cover N/A (no scripts change) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261216-195217_mcpfix001_rag-timings-fixture-keys.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-143815_mcpfix001_rag-timings-fixture-keys.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-150428
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`
