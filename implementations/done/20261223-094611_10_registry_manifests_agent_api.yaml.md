## Goal
- Modify: regenerate the manifest. Reason: The signatures of `execute_one_tool_call` and `prepare_tool_calls` change.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `registry/manifests/agent_api.yaml`.

## Assumptions
- Repository evidence (from the Plan): Entries with `tuple[str, str, dict, str, bool, str]` and `list[_PrepFailure]` (checked in Step 3).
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
`registry/manifests/agent_api.yaml`
### Procedure
- Regenerate the manifest.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- `uv run python tools/generate_reference_table.py --manifests`, then `uv run python tools/generate_reference_table.py --check`.
- Expected changes: signatures of `execute_one_tool_call` and `prepare_tool_calls`.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/generate_reference_table.py --check` reports no drift.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-4` (REQ-001): The reference-table check passes.

## Out of Scope
- Result content, truncation, `tool_result_pairing`; rewriting the dated dead-code table of ADR-019.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-173600 | 20261223-173615 | Gated: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md phase all - it edits tool_runner.py first; Gated: plans/20261223-014640_sessref003_remove-unused-save-many.md phase all - it rewrites a round-completion test and wording first |
| 2 | Add or update tests per Validation plan | Completed | — | 20261223-173615 | Gated: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md phase all - it edits tool_runner.py first; Gated: plans/20261223-014640_sessref003_remove-unused-save-many.md phase all - it rewrites a round-completion test and wording first |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261223-173615 | Gated: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md phase all - it edits tool_runner.py first; Gated: plans/20261223-014640_sessref003_remove-unused-save-many.md phase all - it rewrites a round-completion test and wording first |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261223-003815_mcpcallref007_named-tool-result-type.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020529_mcpcallref007_named-tool-result-type.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094611
- **Related target files**: `registry/manifests/agent_api.yaml`
