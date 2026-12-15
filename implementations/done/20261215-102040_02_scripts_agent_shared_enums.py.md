## Goal
Delete the docstring-only module (`REQ-002`), after the pointers live in the package docstring.

## Scope
**Release unit**: stub deletion and baseline

In scope: the file deletion. Not in scope: `scripts/agent/shared/exceptions.py`, which now holds `StartupInterrupted`.

## Assumptions
- No importer exists: a repository search for `agent.shared.enums` and `agent/shared/enums` over scripts, tests, docs, tools, and registry returns only the baseline line and issue or plan text (Plan Step 2).
- Deleting the file makes its baseline line stale, so the baseline document must land in the same commit (release unit).
- No overlap with another Frozen Plan on these files (`check_plan_target_overlaps.py`). The memory vocabulary deletion Issue (`memrev010`) names the pointer text; whichever lands second rewrites it in `scripts/agent/shared/__init__.py`.

## Design decisions
- Delete with `git rm` semantics (single file, no confirmation needed per `AGENTS.md`).

## Alternatives considered
Leaving an empty stub was rejected: it is the code-free module being removed.

## Implementation
### Target file
`scripts/agent/shared/enums.py`

### Procedure
1. Confirm the pointers are present in `scripts/agent/shared/__init__.py`. 2. Delete `scripts/agent/shared/enums.py`. 3. Run `tools/check_docstrings.py` and observe the stale-baseline failure for `agent/shared/enums.py`. 4. Continue with the baseline document.

### Method
Use a single-file delete only; no directory removal.

### Details
`rg -n "No public" scripts` must return no match; `ls scripts/agent/shared/` shows no `enums.py` and still shows `exceptions.py`.

## Compatibility considerations
N/A: no importer.

## Security considerations
N/A: documentation text and gate data only.

## Rollback considerations
Restore the file from git history together with the baseline line.

## Validation plan
- `uv run python tools/check_docstrings.py` (OK before the change, stale-baseline failure after deleting the file, OK after the baseline edit)
- `PYTHONPATH=scripts uv run python -c "import agent.shared, agent.shared.exceptions, agent.shared.retry_helper, agent.tool_approval"`
- `uv run pytest tests/tools/test_check_docstrings.py tests/agent`
- `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- `scripts/agent/shared/enums.py` does not exist and `rg -n "No public" scripts` returns no match (`REQ-002`).
- `exceptions.py` is untouched.

## Out of Scope
- `scripts/agent/shared/exceptions.py` (it defines `StartupInterrupted` and stays), the real-declaration sub-2KB modules, static enforcement of the `agent/shared/` import rules, and the memory vocabulary deletion.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push; confirm whether the deploy tool removes the deleted file from `/opt/llm/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete `scripts/agent/shared/enums.py` | Completed | 20261215-220536 | 20261215-220536 | release unit with the baseline document Pointers confirmed present in the package docstring (procedure 01). Single-file delete via git rm, no directory removal. |
| 2 | Run the docstring gate and confirm the stale entry | Completed | — | 20261215-220824 | Stale failure confirmed as expected: 1 stale entry for agent/shared/enums.py after the deletion. rg -n "No public" scripts returns no match; enums.py gone, exceptions.py stays. |
| 3 | Run the validation sequence | Completed | — | 20261215-220824 | Validation sequence Pass after the baseline edit in procedure 03: import sanity ok; tests/tools/test_check_docstrings.py + tests/agent 5776 passed; lint-imports 10 kept 0 broken; module size ALL OK; reference table no drift. |
| 4 | Update documentation: N/A | N/A | — | 20261215-220824 |  |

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
- **Requirement ID**: `REQ-002`, `REQ-004` (delete the stub)
- **Source issue**: issues/20261214-141010_mcprev010_fold-shared-signpost-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-100126_mcprev010_fold-shared-signpost-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-102040
- **Related target files**: `scripts/agent/shared/enums.py`
