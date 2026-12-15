## Goal
Remove exactly the `agent/shared/enums.py	missing separator` line (`REQ-003`).

## Scope
**Release unit**: stub deletion and baseline

In scope: one line of tool data. Not in scope: the `agent/shared/__init__.py` and `agent/shared/exceptions.py` lines.

## Assumptions
- `tools/check_docstrings.py` treats a baseline entry for a file without that violation as stale, so this edit is required once the stub is deleted.
- Both remaining `agent/shared` lines stay valid because those files still lack the separator.
- No overlap with another Frozen Plan on these files (`check_plan_target_overlaps.py`). The memory vocabulary deletion Issue (`memrev010`) names the pointer text; whichever lands second rewrites it in `scripts/agent/shared/__init__.py`.

## Design decisions
- Edit by hand; do not use `--update-baseline`, which could rewrite other lines.

## Alternatives considered
Regenerating the baseline with `--update-baseline` was rejected: it could change unrelated entries.

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`

### Procedure
1. Delete the line `agent/shared/enums.py	missing separator`. 2. Run `uv run python tools/check_docstrings.py` and confirm OK with 257 grandfathered entries.

### Method
Verify with `git diff tools/check_docstrings_baseline.txt` that only one removed line appears.

### Details
The file is tab-separated; keep the other lines byte-identical.

## Compatibility considerations
N/A: tool data.

## Security considerations
N/A: documentation text and gate data only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docstrings.py` (OK before the change, stale-baseline failure after deleting the file, OK after the baseline edit)
- `PYTHONPATH=scripts uv run python -c "import agent.shared, agent.shared.exceptions, agent.shared.retry_helper, agent.tool_approval"`
- `uv run pytest tests/tools/test_check_docstrings.py tests/agent`
- `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- `git diff` shows only the removal of the `agent/shared/enums.py` line (`REQ-003`).
- `tools/check_docstrings.py` reports OK.

## Out of Scope
- `scripts/agent/shared/exceptions.py` (it defines `StartupInterrupted` and stays), the real-declaration sub-2KB modules, static enforcement of the `agent/shared/` import rules, and the memory vocabulary deletion.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push; confirm whether the deploy tool removes the deleted file from `/opt/llm/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the baseline line | Pending | — | — | release unit with the deletion document |
| 2 | Run `tools/check_docstrings.py` to OK | Pending | — | — |  |
| 3 | Run the validation sequence | Pending | — | — |  |
| 4 | Update documentation: N/A | Pending | — | — |  |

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
- **Requirement ID**: `REQ-003` (shrink the baseline)
- **Source issue**: issues/20261214-141010_mcprev010_fold-shared-signpost-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-100126_mcprev010_fold-shared-signpost-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-102040
- **Related target files**: `tools/check_docstrings_baseline.txt`
