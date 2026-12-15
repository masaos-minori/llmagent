## Goal
Call `super().__init__()` without arguments (``REQ-003`, `REQ-006`, `REQ-007``).

## Scope
**Release unit**: mixin constructor chain

In scope: Call `super().__init__()` without arguments. Not in scope: the other mixin files.

## Assumptions
- Delete-and-annotate only: no new base helper and no `__init_subclass__` hook (Plan Implementation Intent).
- `CommandRegistry.__init__` keeps the order `self._ctx`, `self._out`, then the base call, so `_SessionMixin` still reads both attributes when it builds its collaborators.
- Line numbers are the current ones at HEAD; the Plan's evidence lines drifted by a few lines after other Plans were frozen.

## Design decisions
- Remove only forwarders that add no behavior; keep the one initializer with real work.

## Alternatives considered
A shared base-class helper was rejected: the forwarders are simply deleted.

## Implementation
### Target file
`scripts/agent/commands/registry.py`

### Procedure
1. Replace `super().__init__(ctx, out)` with `super().__init__()` after the two assignments. 2. Leave the fail-fast validation loop and the `Any` import (still used by the handler typing) untouched.

### Method
Edit the file, then run the focused tests after each step.

### Details
Current lines `registry.py:66-84`; the dispatch-lookup Plan edits other hunks of this file.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands tests/agent/test_history_compression_consistency.py -q`
- `uv run ruff check scripts tests`, `uv run mypy --no-namespace-packages scripts/agent/commands`, `PYTHONPATH=scripts uv run lint-imports`
- `rg -n "super\(\).__init__\(\*args" scripts/agent/commands` returns nothing

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- The dispatch lookup and handler typing in `registry.py`, the correlation helper, `token_display.py`, the two existing bandit B101 findings, any behavior change.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Completed | 20261215-155802 | 20261215-155802 | Step2 clean; Files: scripts/agent/commands/registry.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-155802 | 20261215-155802 |  |
| 3 | Update documentation: covered by the documentation documents of this Plan, if any | Completed | 20261215-155802 | 20261215-155802 |  |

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
- **Requirement ID**: `REQ-003`, `REQ-006`, `REQ-007`
- **Source issue**: issues/20261214-102119_replrev001_remove-mixin-passthrough-inits.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-203040_replrev001_remove-mixin-passthrough-inits.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-120102
- **Related target files**: `scripts/agent/commands/registry.py`
