## Goal
Write the mapping in the fixture and add extractor tests (``REQ-004`, `REQ-005``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Write the mapping in the fixture and add extractor tests. Not in scope: the other documents of this Plan.

## Assumptions
- Decision recorded in the Plan: the owner is the mapping `REPL_RESERVED_COMMAND_HELP` (`{"/exit": "Exit the REPL"}`) in `command_defs_list.py`; `REPL_RESERVED_COMMANDS = frozenset(REPL_RESERVED_COMMAND_HELP)` is derived from it.
- The docs checker reads the owner by source text (`extract_registered_command_names` is regex-based, no import); the mapping must stay a flat literal so the regex works.
- The legacy `/help` line is `"  /exit"` followed by 23 spaces and `Exit the REPL` (name column 28); output must be byte-identical.
- `command_defs_list.py` gains no import.

## Design decisions
- One owner module that stays a leaf; consumers read it by import (scripts) or by source text (tools).

## Alternatives considered
A lazy import in the checker was rejected: it would break the synthetic-repository tests.

## Implementation
### Target file
`tests/tools/test_check_docs_consistency_checks.py`

### Procedure
1. Make `_command_repo` also write `REPL_RESERVED_COMMAND_HELP = {"/exit": "Exit the REPL"}` into the synthetic `command_defs_list.py`. 2. Add a test that `extract_reserved_command_names` on the real repository equals the imported `REPL_RESERVED_COMMANDS`. 3. Add a synthetic-repository test with two reserved names. 4. Keep `test_command_coverage_clean` passing.

### Method
Edit the file, then run the focused tests after each step.

### Details
Fixture at lines `:92-96`.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands/test_command_def_sync.py tests/agent/commands/test_command_registry_consistency.py tests/tools/test_check_docs_consistency_checks.py tests/tools/test_check_agent_docs_consistency.py -q`
- `uv run python tools/check_docs_consistency.py --domain agent` (same result as before)
- `uv run ruff check scripts tools tests`, `uv run mypy --no-namespace-packages scripts/agent/commands scripts/agent/repl.py`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- A second reserved command, the other docs-gate checks, the `repl_input_loop.py` copy, moving `_COMMANDS`.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Completed | 20261215-173846 | 20261215-173846 | Step2 clean; Files: tests/tools/test_check_docs_consistency_checks.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-173846 | 20261215-173846 |  |
| 3 | Update documentation: none expected (`agent_07_03:42` already says `/exit` is REPL-reserved) | Completed | 20261215-173846 | 20261215-173846 |  |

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
- **Requirement ID**: `REQ-004`, `REQ-005`
- **Source issue**: issues/20261214-102123_replrev005_single-source-reserved-commands.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-114648_replrev005_single-source-reserved-commands.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-120642
- **Related target files**: `tests/tools/test_check_docs_consistency_checks.py`
