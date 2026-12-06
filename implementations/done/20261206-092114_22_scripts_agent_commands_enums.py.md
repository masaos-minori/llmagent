## Goal

Make the generator-owned `DbAction` row carry a marker the docs check accepts, by correcting the source docstring.

## Scope
**Release unit**: documentation symbol references

Plan step 11 (Phase 11) of Plan `plans/done/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 22, added 2026-12-06 by user decision): Modify — reword the `DbAction` docstring so the line carries the
`legacy` marker and states that the command group is not registered.

## Assumptions

- The generator copies the source docstring into `registry/manifests/agent_api.yaml` and then into the guarded block, so
  the manifest summary and the block both change when the docstring changes. The manifest is generator output, not a
  hand-edited file.
- `check_docs_consistency.py` `check_command_drift` skips a line that `tools/_docs_consistency_lib.py`
  `is_historical_line` accepts, so a marker in the docstring clears the warning on the generated row.
- `DbAction` has no consumer under `scripts/`, so the row records the state; it does not implement a command group.

## Design decisions

- The wording keeps the historical name and adds the marker on the same line, which is the convention both checks
  implement, rather than removing the command name from the docstring, because the name is the information the reader
  needs.
- The statement that the group is not registered is added, because the docstring currently asserts availability for a
  group that `_COMMANDS` does not contain.

## Alternatives considered

- Hand-editing the generated block: rejected, ADR-015 INV-01.
- Adding `/db` to `_COMMANDS`: rejected, that is a feature change, not documentation synchronization, and it is not a row
  of this Plan.
- Registering the warning as a known failure: rejected, because the check is a documentation consistency check with an
  accepted marker convention that the source can satisfy.

## Implementation
### Target file
`scripts/agent/commands/enums.py`

### Procedure

Reword the `DbAction` docstring at `:24`, then run `uv run python tools/generate_reference_table.py --manifests` so the
manifest summary and the three guarded blocks are regenerated from the source, and verify with `--check`.

### Method

Keep the line within 88 characters. Use the marker word `legacy` and the current state (`absent from _COMMANDS`), which
is what the check requires on the generated row.

### Details

Line to correct: `scripts/agent/commands/enums.py:24` ("Actions available under the /db command group.") to
"Actions available under the legacy /db command group, absent from _COMMANDS." `DbAction` members are unchanged.

Step 3a findings recorded before execution:
- `:24` is confirmed at HEAD and `DbAction` has no consumer under `scripts/`, so the change is wording only.
- `check_docs_consistency.py --domain agent` reports 1 WARNING at `agent_14:47`, whose text is this docstring, and the
  warning existed at HEAD at line 49 of the committed block, so it is not introduced by row 18.
- The summary text is stored in `registry/manifests/agent_api.yaml:88`, so this row changes the manifest content as
  generator output. Procedure 18 stated the manifest is not modified, which holds for row 18 alone; the manifest changes
  through this row, so procedure 18's statement is recorded as amended.
- No test hardcodes the current summary text (`grep` over `tests/`, `tools/`, `docs/`, `registry/` matches only the
  generated block and the manifest), so no assertion needs updating.

## Compatibility considerations

Read by `tools/generate_reference_table.py`, which regenerates `registry/manifests/agent_api.yaml` and
`docs/23_agent/agent_14_reference-api-subpackages-generated.md`; read by `tools/check_docs_consistency.py`
through the generated row. Part of the release unit, so the release-unit acceptance is confirmed at the end-of-unit run.

## Security considerations

N/A: docstring wording. `bandit` reports no finding on this file.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run ruff format --check scripts/agent/commands/enums.py`, `uv run ruff check scripts/agent/commands/enums.py`.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`.
- `PYTHONPATH=scripts uv run lint-imports`.
- `uv run bandit -c pyproject.toml scripts/agent/commands/enums.py`.
- `uv run pytest tests/tools/test_generate_reference_table.py -q`.
- `uv run python tools/generate_reference_table.py --check`: exit 0.
- `uv run python tools/check_docs_consistency.py --domain agent`: 0 errors and 0 warnings (AC-003).
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed files.

## Completion criteria

The docstring carries the `legacy` marker and states the command group is absent from `_COMMANDS`, the regenerated block
and the manifest match the source, `--check` exits 0, and the agent domain reports 0 errors and 0 warnings (AC-003,
AC-004, AC-007).

## Out of Scope

Adding `/db` to `_COMMANDS` in `scripts/agent/commands/command_defs_list.py`; `tools/_docs_consistency_lib.py` marker
list (`UNK-03`); the other `enums.py` docstrings.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the `DbAction` docstring at `:24` per Procedure/Method/Details | Completed | 20261206-092247 | 20261206-092247 | Plan step 11, frozen row 22 reworded :24 to the legacy marker and the current state, within 88 characters |
| 2 | Run `uv run python tools/generate_reference_table.py --manifests` and verify with `--check` | Completed | 20261206-092247 | 20261206-092247 | generator only the generator run rewrote registry/manifests/agent_api.yaml summary line 88 and the guarded block row in agent_14. --check exits 0 |
| 3 | Run the code-change validation sequence (`rules/toolchain.md`) and `check_docs_consistency.py --domain agent` | Completed | 20261206-092247 | 20261206-092247 | ruff, mypy, lint-imports, bandit, targeted test ruff format and check clean, mypy no issues in 686 source files, lint-imports keeps 10 contracts, bandit 0 findings, tests/tools/test_generate_reference_table.py passes 33 tests, check_docs_consistency --domain agent reports no issues so AC-003 is met |
| 4 | Run `uv run python tools/run_validation_gates.py` | Completed | 20261206-092247 | 20261206-092247 | `rules/tool-gates.md` gates pass with no failure |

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
- **Requirement ID**: `REQ-002` (a current-state claim must match `scripts/` at HEAD); `AC-003`, `AC-004`, `AC-007`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-092114
- **Related target files**: `scripts/agent/commands/enums.py`
