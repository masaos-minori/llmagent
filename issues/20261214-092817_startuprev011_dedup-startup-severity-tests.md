# Deduplicate the startup severity-classification test harness and class

## Priority
Low

## Summary
`tests/agent/test_startup.py` and `tests/agent/test_startup_severity_classification.py` define the same test class name `TestCheckServicesSeverityClassification` and near-identical `_make_startup_ctx` / `_run_check_services` harnesses. Consolidate the severity-classification coverage into the dedicated file with one harness, removing the duplicate class from `test_startup.py` without losing any test.

## Background
`tests/agent/test_startup_severity_classification.py` was added as the behavior-lock cross-reference for the severity-mapping table in `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` (its module docstring states this). `tests/agent/test_startup.py` (800 lines) independently grew a class with the same name (line 176) plus its own harness (lines 89, 103); the severity file has its own copies of both harness functions (lines 25, 42) with slightly different signatures.

## Problem
- Two files define `TestCheckServicesSeverityClassification` (Explicit in code, Confidence: High). pytest reports them as distinct nodes, but readers and search tooling cannot tell which file owns which severity assertion, and a severity fix must be checked in two places.
- Two harness copies (`_make_startup_ctx`, `_run_check_services`) patch the same five pipeline checks with the same clean-pass mocks; they have already diverged (the severity file's `_make_startup_ctx` takes `memory_embed_dim`, the other takes none), which is the classic drift signature of duplicated fixtures.

## Reason for Change
The severity-mapping documentation cross-reference deserves one authoritative test file; keeping both copies risks the next severity change being applied to only one of them.

## Implementation Intent
Diff the two same-named class bodies test by test. Move any unique tests from `test_startup.py`'s class into the dedicated file, delete the duplicate class and the redundant harness from `test_startup.py`, and make the remaining harness serve any other `test_startup.py` classes that also call `_run_check_services` (line 173 shows `TestStartupOrchestratorSetupPrompt`-adjacent usage of the stage kwarg).

## Target Files or Areas
- `tests/agent/test_startup.py` (lines 89, 103, 176-456 region)
- `tests/agent/test_startup_severity_classification.py` (lines 25, 42, 124-479)

## Required Changes
- Test-body diff of the two `TestCheckServicesSeverityClassification` classes; classify each pair as duplicate / distinct.
- Move distinct tests into `test_startup_severity_classification.py`; delete the duplicate class from `test_startup.py`.
- Keep exactly one copy of `_make_startup_ctx` / `_run_check_services`; if `test_startup.py` still needs them for remaining classes, import the harness from a shared test helper module instead of copying it.
- Keep total severity-test coverage equal or greater than before.

## Constraints
- Characterization rule: every severity assertion currently exercised (mcp_auth, readiness, mcp_tool_discovery, routing_drift, routing_safety_tiers, rag_consistency) must still exist somewhere after consolidation; the doc cross-reference in the severity file's docstring must stay accurate.
- Do not touch production code; tests-only change.
- `tests/agent/test_startup.py` classes unrelated to severity (`TestStartupMemoryFailures`, `TestBuildAgentConfigErrorPath`, etc.) stay in place.

## Acceptance Criteria
- `rg "class TestCheckServicesSeverityClassification" tests` matches exactly one file.
- `_make_startup_ctx` and `_run_check_services` each exist exactly once across `tests/agent/` (or once in a shared helper imported by both files).
- Combined severity-test count is not lower than before, and both files pass.

## Testing Expectations
- This is a test-consolidation change itself: run `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_severity_classification.py -v` before and after and compare node lists (removed nodes must each map to a survivor in the severity file).
- No production-code changes, so no additional lint/type gates beyond the suite.

## Documentation Impact
None required; verify the severity file's docstring cross-reference to `agent_10_01` remains valid after the move.

## Out of Scope
- Any change to `_check_services` production behavior or severity classification.
- The severity file's mock design (patch names mirror `agent.startup` import sites) beyond harness consolidation.

## Dependencies
- If `issues/20261214-092810_startuprev004_remove-dead-startup-validation.md` lands first and moves `startup_validation.py`'s logger, confirm patch targets in both files still apply (they patch `agent.startup` names, so no coupling expected).

## Unresolved Questions
- Which file is the survivor is fixed by the summary (dedicated severity file); confirm during the diff that no `test_startup.py`-only severity test exists that the dedicated file's harness cannot express (its kwargs already cover both stages).

## AI Implementation Instruction
Tests-only consolidation. Diff before deleting: never remove a test whose assertions have no equivalent in the survivor file. Compare pytest node counts as acceptance evidence.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` startup path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-092817
- **Related target files**: `tests/agent/test_startup.py`, `tests/agent/test_startup_severity_classification.py`
