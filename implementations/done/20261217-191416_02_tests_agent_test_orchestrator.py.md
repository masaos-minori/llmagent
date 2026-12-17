## Goal
- Delete the five test assignments that mirror the removed write (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the five `ctx_obj.workflow.current_workflow_version = orch._workflow_def.version` lines inside the `_fake_activate` helpers.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 (the adapter write), 02 (the five test assignments), then 03 (the two declarations); one commit. Removing the declarations last keeps every intermediate state importable and green.
- Overlap judgments (Step 2): the flowrev011 Plan also edits `workflow_engine_adapter.py` (engine and tracer injection typing, other region) and the flowrev018 Plan also edits `tests/agent/test_orchestrator.py` (connection escape hatch, other helpers): compatible; locate sites by content. Step 3a re-run: the eight sites are unchanged in content, line numbers shifted (declarations 353-354, test assignments 504, 597, 696, 1076, 1166).
- Owner decision recorded as recommendation taken: delete rather than repair (no replacement feature).


- Memo3 adversarial revalidation at HEAD `2e05acd4e` (2026-12-17): all eight sites match the Step 3a
  re-run — adapter write `workflow_engine_adapter.py:309`, test assignments `:504`, `:597`, `:696`,
  `:1076`, `:1166`, declarations `context.py:353-354`; `rg 'current_workflow_version|last_session_id'
  docs registry` finds no match, so the post-delete grep AC has no docs or registry follow-up.
- Correction from memo3 adversarial revalidation: the frozen Validation plan line
  `uv run mypy scripts tests/agent` is not the repository's canonical type check —
  `tests/agent` is not in the CI-checked set and carries a 1115-error baseline of its own.
  Use the canonical invocation from `rules/toolchain.md`:
  `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (measured clean at
  721 source files with this Plan's edits applied).

## Design decisions
- Delete only those lines; keep `ctx_obj.workflow.active = True` and every assertion.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/agent/test_orchestrator.py`

### Procedure
1. Re-locate the five lines with `rg`. 2. Delete them. 3. Run the file.

### Method
- `rg -n "current_workflow_version" tests/agent/test_orchestrator.py` lists the five lines; remove each.

### Details
- No other test in the file reads the field; the helpers still set `active`.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/test_orchestrator.py tests/agent/workflow/test_adapter_alias_surface.py -q`; `uv run ruff check`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- No assignment remains and the file passes unchanged otherwise (`REQ-002`).

## Out of Scope
- Other helpers and assertions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the five assignments | Completed | 20261217-221117 | 20261217-221117 | implemented 2026-12-17: all 8 sites deleted (adapter write, 5 test assignments, 2 declarations); rg sweep clean; mutation check reproduced the type error; reference table no drift; 391 tests green; canonical mypy clean |
| 2 | Run the orchestrator tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261217-221117 | 20261217-221117 | implemented 2026-12-17: all 8 sites deleted (adapter write, 5 test assignments, 2 declarations); rg sweep clean; mutation check reproduced the type error; reference table no drift; 391 tests green; canonical mypy clean |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261214-135109_flowrev009_drop-dead-workflow-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-201104_flowrev009_drop-dead-workflow-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191416
- **Related target files**: `tests/agent/test_orchestrator.py`
