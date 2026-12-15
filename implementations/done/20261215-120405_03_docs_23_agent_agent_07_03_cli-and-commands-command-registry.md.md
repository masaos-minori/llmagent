## Goal
Fix the subclass examples at line 83 (``REQ-003``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Fix the subclass examples at line 83. Not in scope: the other documents of this Plan.

## Assumptions
- The three classes have no raiser in `scripts`, `tests`, `docs`, `tools`, or `registry` apart from the definitions, one test, one doc sentence, and the manifest rows (Plan Step 2).
- `_emit_command_error` classifies `CommandValidationError`, `CommandParseError`, and `CommandDispatchError` alike (`registry.py:155-166`); the repoint therefore keeps the asserted rendering.
- The manifest and generated reference are regenerated, never hand-edited.

## Design decisions
- Delete, do not replace; repoint the one test to a live class.

## Alternatives considered
Keeping `UnknownPresetError` as a documented probe was rejected: a live class renders identically.

## Implementation
### Target file
`docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`

### Procedure
1. Reword the `[usage]` bullet so the subclass example names only `UnknownSubcommandError` (and the three base classes). 2. Run the doc gates.

### Method
Edit the file, then run the focused tests after each step.

### Details
Line `agent_07_03...:83`; English only.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands -q`
- `uv run ruff check scripts tests`, `uv run mypy --no-namespace-packages scripts/agent/commands`, `PYTHONPATH=scripts uv run lint-imports`
- `rg -n "CommandRenderingError|UnknownTierError|UnknownPresetError" scripts tests docs registry`

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- Unknown-tier rejection, a rendering-error contract, any change to `_emit_command_error`, new exception classes.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Completed | 20261215-162204 | 20261215-162204 | Step2 clean; Files: docs/23_agent/agent_07_03_cli-and-commands-command-registry.md |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-162204 | 20261215-162204 |  |
| 3 | Update documentation: the `agent_07_03` and generated documents of this Plan | Completed | 20261215-162204 | 20261215-162204 |  |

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
- **Source issue**: issues/20261214-102120_replrev002_trim-command-exceptions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-114352_replrev002_trim-command-exceptions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-120405
- **Related target files**: `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`
