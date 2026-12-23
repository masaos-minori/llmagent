## Goal
- Modify `_reject()` and the annotations to use `ToolExecutionResult`, delete the `_PrepFailure` alias, and change `isinstance(resolved, tuple)` to the dataclass. Reason: It produces the tuple.

## Scope
**Release unit**: result type
- One file: `scripts/agent/tool_preparation.py`.

## Assumptions
- Repository evidence (from the Plan): `_PrepFailure = tuple[...]` (line 68), `_reject` returns a 6-tuple, `isinstance(resolved, tuple)` after `_resolve_replay_call_id` (checked in Step 3).
- The sessref003 Plan edits other lines of `tool_round_completion.py`; ordering after it avoids a textual conflict.
- `agent/tool_models.py` gains production importers, which outdates one row of the ADR-019 scan without changing the policy.
- Overlaps with the mcpcallref001, mcpcallref002, wfref003 and startref/sessref Plans on test modules, `agent_api.yaml` and `agent_13` are on other cases or rows and are compatible; re-run the attribute conversion over any test those Plans add.

## Design decisions
- The alias `_PrepFailure` is removed; annotations name `ToolExecutionResult` directly.
- `_resolve_replay_call_id()` returns `str | ToolExecutionResult`. Leaving `isinstance(resolved, tuple)` would pass a rejection object on as the call id, so this line is part of the change.
- `_collect_tool_result_msgs()` reads the attributes into the same local names; `llm_text` is still reassigned locally.
- Consumer scan: trial in a scratch copy of `tests/agent` and `tests/integration` failed exactly in the six test modules listed as targets.
- Module size: `tool_runner.py` 29060 B before the earlier Plans; the change adds an import and a few characters, under the 32768 B gate.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/tool_preparation.py`
### Procedure
- Return `ToolExecutionResult` from `_reject()`, delete `_PrepFailure`, and change the `isinstance(resolved, tuple)` check.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- Import from `agent.tool_models`; construct with keywords `tc_id, name, args, full_text, is_error, llm_text`.
- `_resolve_replay_call_id()` returns `str | ToolExecutionResult`; the caller tests `isinstance(resolved, ToolExecutionResult)`. Leaving the tuple test would pass a rejection on as the call id.
- Update annotations of `_prepare_one`, `prepare_tool_calls` and the failure lists, and the comment and docstrings that describe the 6-tuple.

### Companion test files
- `tests/agent/test_tool_preparation.py`
  - Procedure: Replace tuple unpacking and `failures[0][n]` reads with attribute reads; asserted values stay.
  - Validation: `uv run pytest tests/agent/test_tool_preparation.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_tool_preparation.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` report nothing.
- `PYTHONPATH=scripts uv run lint-imports` reports 0 broken contracts.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-1` (REQ-001): No six-field tuple annotation remains in the three modules.
- `AC-2` (REQ-002): A replay-directive ambiguity still rejects the call: the rejection object is not treated as a call id.

## Out of Scope
- Result content, truncation, `tool_result_pairing`; rewriting the dated dead-code table of ADR-019.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-172155 | 20261223-172619 | Gated: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md phase all - it edits tool_runner.py first; Gated: plans/20261223-014640_sessref003_remove-unused-save-many.md phase all - it rewrites a round-completion test and wording first |
| 2 | Add or update tests per Validation plan | Completed | — | 20261223-172619 | Gated: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md phase all - it edits tool_runner.py first; Gated: plans/20261223-014640_sessref003_remove-unused-save-many.md phase all - it rewrites a round-completion test and wording first |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261223-172619 | Gated: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md phase all - it edits tool_runner.py first; Gated: plans/20261223-014640_sessref003_remove-unused-save-many.md phase all - it rewrites a round-completion test and wording first |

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
- **Source issue**: issues/20261223-003815_mcpcallref007_named-tool-result-type.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020529_mcpcallref007_named-tool-result-type.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094611
- **Related target files**: `scripts/agent/tool_preparation.py`, `tests/agent/test_tool_preparation.py`
