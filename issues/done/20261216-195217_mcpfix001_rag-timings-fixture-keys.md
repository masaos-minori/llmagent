# Align the rag-pipeline MCP timings fixture keys with the production class-name vocabulary

## Priority
Low

## Summary
Fix the `last_timings` fixtures in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`, which set enum-style keys `{"mqe": 0.1, "search": 0.2}` while production keys `pipeline.last_timings` by stage class name (`MqeStage`, `SearchStage`, ...).

## Background
Filed as the first follow-up named in `REQ-009` of `plans/done/20261215-113740_piprev010_stage-name-vocabulary-mix.md`. piprev010 Decision A kept the class-name vocabulary for stage timings and pinned it in docs (`docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`, commit 290d1adb6: "the `timings` keys are the class names"); this fixture is the recorded residue that contradicts that documented fact.

## Problem
Production writes `self.last_timings[stage.__class__.__name__]` (`scripts/rag/stage_lifecycle.py:73`), so a real run yields keys like `MqeStage` and `SearchStage`. Measured at HEAD 290d1adb6: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py:240` sets `pipeline.last_timings = {"mqe": 0.1, "search": 0.2}`, `:250` asserts `result.elapsed == {"mqe": 0.1, "search": 0.2}`, and `:274` sets `pipeline.last_timings = {"mqe": 0.1}`. The production consumer passes the dict through unchanged (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:222` `elapsed=dict(pipeline.last_timings)`), so the test pins a key vocabulary no production path can ever produce (Explicit in code).

## Reason for Change
A fixture that encodes a nonexistent vocabulary is the exact drift class piprev010 exists to remove; a maintainer copying the fixture shape would write enum keys for a payload a real run never carries. The fix is fixture-only and cannot change production behavior.

## Implementation Intent
Recommendation: change the fixture keys to the class names (`{"MqeStage": 0.1, "SearchStage": 0.2}` and `{"MqeStage": 0.1}`) and update the matching assertions at `:250` (and any downstream key assertion) in the same commit. Alternative (rejected): change production to enum keys - rejected by piprev010 Decision A, which records the class-name vocabulary as documented and pinned by roughly 30 assertions (Plan Design decision 1).

## Target Files or Areas
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` (`:240`, `:250`, `:274`)

## Required Changes
- Re-locate the three sites by content (`last_timings = {`, `elapsed == {`).
- Rename the fixture keys to stage class names and update the assertions that echo them.

## Constraints
- No `scripts/` file may change; the production key rule at `scripts/rag/stage_lifecycle.py:73` stays.
- The `elapsed` payload shape (dict of stage name to seconds) stays unchanged.

## Acceptance Criteria
1. `rg -n "last_timings" tests/mcp_servers/rag_pipeline` shows only class-name keys.
2. `uv run pytest tests/mcp_servers/rag_pipeline -q` is green with no changed production behavior.

## Testing Expectations
The module's own assertions are the regression proof; run `uv run pytest tests/mcp_servers/rag_pipeline -q` before and after, expecting the same pass count.

## Documentation Impact
None. `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` already states the class-name rule for `timings` keys (piprev010 commit 4); this issue makes the fixture agree with it.

## Out of Scope
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` and `scripts/rag/stage_lifecycle.py`.
- The `stage_results` fixtures of the same module, which already use class names.

## Dependencies
- Source plan: `plans/done/20261215-113740_piprev010_stage-name-vocabulary-mix.md` (done; filed from its REQ-009).

## Unresolved Questions
- None; the fixture/assertion sites are measured above.

## AI Implementation Instruction
Rename the three fixture/assertion key sites in one commit; re-run `uv run pytest tests/mcp_servers/rag_pipeline -q`. Do not touch any `scripts/` file.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261215-113740_piprev010_stage-name-vocabulary-mix.md` (REQ-009, UNK-01 context)
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261216-195217
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`
