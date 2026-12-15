## Goal
`REQ-002`: update the module docstring's cross-reference to the new location of `PromptSetup`.

## Scope
**Release unit**: merge

## Assumptions
- Overlap judgment (Plan Assumptions): sequencing dependency with the startuprev002 Plan on `scripts/agent/startup.py` (its call-site edits; this document rebases onto them); compatible overlaps with the startuprev001, startuprev010 and startuprev011 Plans. Cite statements, not line numbers.
- Released together (unit `merge`): deleting the module breaks the test import until procedure 04 repoints it.

## Design decisions
- Docstring only.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (fold the test file into `tests/agent/test_startup.py`, keep the module).

## Implementation
### Target file
`scripts/agent/prompt_source.py`

### Procedure
Edit one phrase of the module docstring of `scripts/agent/prompt_source.py`.

### Method
Replace `(``agent.startup_prompt_setup``)` with `(``agent.startup``)` in the sentence naming the startup path.

### Details
Do not change any code; keep the docstring's other claims (leaf `shared`, read boundary) intact.

## Compatibility considerations
Documentation text only.

## Security considerations
N/A: docstring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run ruff check scripts/agent/prompt_source.py`; `rg "startup_prompt_setup" scripts` matches nothing afterwards.

## Completion criteria
- The docstring names `agent.startup`.

## Out of Scope
Any change to prompt resolution.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the docstring phrase (Method above) | Completed | — | — | REQ-002 the one docstring phrase replaced, (agent.startup_prompt_setup) -> (agent.startup); no code touched, other claims kept. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | ruff and the scan ruff pass; rg startup_prompt_setup over scripts returns nothing. |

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
- **Requirement ID**: `REQ-002` (reference updated)
- **Source issue**: issues/20261214-092815_startuprev009_merge-startup-prompt-setup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174918_startuprev009_merge-startup-prompt-setup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-192011
- **Related target files**: `scripts/agent/prompt_source.py`
