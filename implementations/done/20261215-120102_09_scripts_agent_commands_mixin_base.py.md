## Goal
Delete `MixinBase.__init__` and reduce the typing import (``REQ-002`, `REQ-005`, `REQ-007``).

## Scope
**Release unit**: mixin constructor chain

In scope: Delete `MixinBase.__init__` and reduce the typing import. Not in scope: the other mixin files.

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
`scripts/agent/commands/mixin_base.py`

### Procedure
1. Delete the no-op `__init__`. 2. Keep `_ctx: AgentContext` and `_out: OutputPort = CliOutputPort()`. 3. Reduce the import to `from typing import TYPE_CHECKING` (check whether `Any` has another use in the file first).

### Method
Edit the file, then run the focused tests after each step.

### Details
Current lines `mixin_base.py:11,40-55`.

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
| 1 | Apply the change in this file | Completed | 20261215-155802 | 20261215-155802 | Step2 clean; Files: scripts/agent/commands/mixin_base.py |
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
- **Requirement ID**: `REQ-002`, `REQ-005`, `REQ-007`
- **Source issue**: issues/20261214-102119_replrev001_remove-mixin-passthrough-inits.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-203040_replrev001_remove-mixin-passthrough-inits.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-120102
- **Related target files**: `scripts/agent/commands/mixin_base.py`
