## Goal
`REQ-003`: import `PromptSetup` from `agent.startup` and keep all 3 tests.

## Scope
**Release unit**: merge

## Assumptions
- Overlap judgment (Plan Assumptions): sequencing dependency with the startuprev002 Plan on `scripts/agent/startup.py` (its call-site edits; this document rebases onto them); compatible overlaps with the startuprev001, startuprev010 and startuprev011 Plans. Cite statements, not line numbers.
- Released together (unit `merge`): deleting the module breaks the test import until procedure 04 repoints it.
- The file stays separate (lower-risk default), so its row in `tools/test_taxonomy_baseline.txt` stays.

## Design decisions
- Change the import and the module docstring path only; test bodies stay intact.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (fold the test file into `tests/agent/test_startup.py`, keep the module).

## Implementation
### Target file
`tests/agent/test_startup_prompt_setup.py`

### Procedure
Edit the import and docstring of `tests/agent/test_startup_prompt_setup.py`.

### Method
Replace `from agent.startup_prompt_setup import PromptSetup` with `from agent.startup import PromptSetup` (isort order); in the module docstring replace `agent/startup_prompt_setup.py: PromptSetup class` with `agent/startup.py: PromptSetup class`.

### Details
Keep the file name and every test function; do not fold it into `tests/agent/test_startup.py`.

## Compatibility considerations
Test-only change.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/test_startup_prompt_setup.py -v` collects the same 3 tests and passes; `uv run ruff check tests/agent/test_startup_prompt_setup.py`.

## Completion criteria
- The file imports from `agent.startup`; the same 3 tests pass.

## Out of Scope
Folding the file into another test module.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the import and docstring (Method above) | Completed | — | — | REQ-003 import repointed to agent.startup (isort order after agent.context), module docstring path updated to agent/startup.py; file name, the historical migrated-tests sentence, and all three test functions kept, so the 3 node ids are unchanged; the test_taxonomy baseline row stays as assumed. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | pytest and ruff the same 3 tests collect and pass; ruff pass. Completion criterion met only with procedures 01-02 in the same commit. |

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
- **Requirement ID**: `REQ-003` (tests repointed)
- **Source issue**: issues/20261214-092815_startuprev009_merge-startup-prompt-setup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174918_startuprev009_merge-startup-prompt-setup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-192011
- **Related target files**: `tests/agent/test_startup_prompt_setup.py`
