## Goal
`REQ-001`, `REQ-002`: delete the one-class module now that `PromptSetup` lives in `startup.py`.

## Scope
**Release unit**: merge

## Assumptions
- Overlap judgment (Plan Assumptions): sequencing dependency with the startuprev002 Plan on `scripts/agent/startup.py` (its call-site edits; this document rebases onto them); compatible overlaps with the startuprev001, startuprev010 and startuprev011 Plans. Cite statements, not line numbers.
- Released together (unit `merge`): deleting the module breaks the test import until procedure 04 repoints it.
- Run only after procedure 01 (the class must exist in `startup.py` first).

## Design decisions
- Delete the file with `git rm`; no stub or re-export is kept.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (fold the test file into `tests/agent/test_startup.py`, keep the module).

## Implementation
### Target file
`scripts/agent/startup_prompt_setup.py`

### Procedure
Delete `scripts/agent/startup_prompt_setup.py`.

### Method
1. Confirm `rg "startup_prompt_setup" scripts tests` lists only the deleted module, the docstring of `scripts/agent/prompt_source.py` (procedure 03) and the test file (procedure 04).
2. Run `git rm scripts/agent/startup_prompt_setup.py`.

### Details
The git-ignored `scripts/llmagent.egg-info/SOURCES.txt` also lists the file; it is build output and is not edited.

## Compatibility considerations
Removing the module breaks any importer of `agent.startup_prompt_setup`; the only ones are repointed by procedures 01 and 04.

## Security considerations
N/A: file deletion only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run ruff check scripts/agent && uv run mypy --no-namespace-packages`; `rg "startup_prompt_setup" scripts` matches only the allowed docstring text until procedure 03 lands.

## Completion criteria
- The file no longer exists and no importer remains.

## Out of Scope
The deletion of other modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the module (Method 1-2) | Completed | — | — | REQ-001, REQ-002 file deleted with git rm, no stub or re-export; ran after procedure 01 as required. Commit gate note: the unit members land in one commit because deleting the module breaks the test import until procedure 04 repoints it. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-135505 | 20261215-135505 | archived; the seven rows of release unit merge land in one commit (work order 01-07; procedure 01's Execute order 01-04-05-06-02 was not followed because memo3 processes rows in listed order and the commit gate for procedure 02 cannot pass before procedure 04 repoints the import; owner-confirmed practice, recorded in procedure 02 Notes) |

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
- **Requirement ID**: `REQ-001`, `REQ-002` (module removed)
- **Source issue**: issues/20261214-092815_startuprev009_merge-startup-prompt-setup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174918_startuprev009_merge-startup-prompt-setup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-192011
- **Related target files**: `scripts/agent/startup_prompt_setup.py`
