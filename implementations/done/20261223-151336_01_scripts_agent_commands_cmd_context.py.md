## Goal
- Modify: remove `_DIFF_HEADER_RE`, its comment and `import re`.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/commands/cmd_context.py`.

## Assumptions
- The overlaps with the cmdref003 and sessref001 Plans are compatible: they change or read other parts of the file.

## Design decisions
- Path A. Consumer scan: `rg` finds no other reference in `scripts/` or `tests/`. Fallout check: the file shrinks; nothing pins its content.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/commands/cmd_context.py`
### Procedure
- Remove the constant, comment and import in `scripts/agent/commands/cmd_context.py` (REQ-001)
- Hand off the deploy of `scripts/agent/commands/cmd_context.py` to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (REQ-001)
### Method
- They are unused.
### Details
- They are unused.
- `REQ-001`: `cmd_context.py` defines no `_DIFF_HEADER_RE`, comment for it, or `import re`.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/commands/test_agent_cmd_context.py tests/agent/commands/test_cmd_context_refactor.py -q`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`
- `rg -n '_DIFF_HEADER_RE|^import re' scripts/agent/commands/cmd_context.py`

## Completion criteria
- `AC-1` (REQ-001): `rg -n '_DIFF_HEADER_RE|^import re' scripts/agent/commands/cmd_context.py` returns nothing.
- `AC-2` (REQ-001): `ruff`, `mypy` and the two `cmd_context` test files pass.

## Out of Scope
- Other `cmd_context` code; the token-display module merge.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-153029 | 20261223-153029 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-153029 | 20261223-153029 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-153029 | 20261223-153029 | Implemented; validation gates and tests passed |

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
- **Source issue**: issues/20261223-003826_cmdref006_unused-diff-header-regex.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-021505_cmdref006_unused-diff-header-regex.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-151336
- **Related target files**: `scripts/agent/commands/cmd_context.py`
