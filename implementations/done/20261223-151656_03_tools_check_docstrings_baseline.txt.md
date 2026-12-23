## Goal
- Modify: remove the row of the deleted module.

## Scope
**Release unit**: models-merge
- One file: `tools/check_docstrings_baseline.txt`.

## Assumptions
- The cmdref002 Plan lands first, so the moved class has no `rag_db_configured` field.
- Shared manifest, generated table and baseline edits with other Plans are compatible: regeneration is repeated and each Plan removes its own baseline rows.

## Design decisions
- The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Options: (A) approve the merge; (B) reject it and keep the module.
- Choice: A, approve.
- Reason: `StatsViewModel` is the return type of `_collect_stats` and is consumed only by the same mixin, so type and producer belong together. The name `commands/models.py` suggests a shared model module, which it is not. The merged file is about 7 KB, far below the 32768 B gate, and no test, tool or deploy script imports the module.
- Rejected option B: it would be worth keeping if a second command needed view models; none does.
- Consumer scan (`rg`, checked in Step 3): the importer (target row), the manifest and generated rows (target rows), the baseline row (target row), the dated ADR-019 text: not affected. No symbol is renamed. Fallout check: no inventory or pinned count changes.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`
### Procedure
- Remove the row from `tools/check_docstrings_baseline.txt` (REQ-002).
### Method
- A row for a missing file is stale.
### Details
- A row for a missing file is stale.
- `REQ-002`: The manifest and the generated reference table are regenerated, not hand-edited, and the docstring baseline row is removed.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/commands`
- `uv run python tools/generate_reference_table.py --check`
- `uv run python tools/check_module_size.py`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-2` (REQ-002): `tools/generate_reference_table.py --check` reports no drift and `tools/check_docstrings.py` passes.

## Out of Scope
- Changing fields or behavior, other ADR-019 candidates, and editing the dated ADR-019 inventory (ADR-019 records each merge by its own plan and procedure).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-153445 | 20261223-153445 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-153445 | 20261223-153445 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-153445 | 20261223-153445 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261223-003827_cmdref007_merge-commands-models-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-025344_cmdref007_merge-commands-models-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-151656
- **Related target files**: `tools/check_docstrings_baseline.txt`
