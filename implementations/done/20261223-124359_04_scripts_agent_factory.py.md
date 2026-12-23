## Goal
- Modify the router construction to stop passing the tool executor.

## Scope
**Release unit**: lifecycle surface removal
- One file: `scripts/agent/factory.py`.

## Assumptions
- No code outside the repository calls these private-module members.
- Overlaps with the other lifecycle Plans (startref002, startref003, startref004, startref006, startref008) are compatible: they edit other statements.

## Design decisions
- Path B: removes public methods and a constructor parameter.
- The Issue marks a possible future status surface `Needs confirmation`. The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Option A (chosen): remove. It has no production caller (`rg` over `scripts`, `tools`, `config`, `deploy`, `init.d`), and `/mcp status` uses `get_process_info()` per server.
- Option B: keep for a future surface. Rejected: speculative code contrary to the zero-caller rule; re-adding it is a few lines.
- The archived cliplc007 Plan REQ-009 names `list_processes()`/`get_process_info()` snapshots and `/mcp status`; its visibility guarantee stays through the latter two.
- Consumer scan (`rg`): test users are the five test modules above; the Issue names only the factory test as a row.
- The factory keeps building the tool executor and calling `set_lifecycle()`.
- Predictable fallout check: files shrink; no module-level public symbol changes, so the generated reference is unaffected.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/factory.py`
### Procedure
- Remove the argument (`REQ-003`; `scripts/agent/factory.py`).
- Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-003`; `scripts/agent/factory.py`).
### Method
- The parameter is removed.
### Details
- The parameter is removed.
- `REQ-003`: Neither router class takes a `tool_executor` argument, and the factory passes none.

### Companion test files
- `tests/agent/test_agent_factory.py`
  - Procedure: Modify: delete the config-listing and `shutdown_idle` cases and drop the constructor argument.
  - Validation: `uv run pytest tests/agent/test_agent_factory.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_agent_factory.py tests/agent/test_http_lifecycle*.py tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_mcp_lifecycle.py`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-2` (`REQ-003`): Neither router class takes `tool_executor` and `mypy` passes.

## Out of Scope
- Merging the collaborator class into the router; `get_process_info()` and `/mcp status`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261223-002425_startref005_unused-lifecycle-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013845_startref005_unused-lifecycle-surface.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124359
- **Related target files**: `scripts/agent/factory.py`, `tests/agent/test_agent_factory.py`
