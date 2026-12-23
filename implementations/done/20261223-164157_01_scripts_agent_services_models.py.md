## Goal
- Modify: delete `PurgeCounts` from the `db.models` import, from `__all__` and from the module docstring.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/services/models.py`.

## Assumptions
- No consumer outside the repository: the modules are internal to the deployed `scripts/` tree.
- Overlap judgment: the mcpcallref010 Plan adds a field to `McpProbeResult` in `scripts/agent/services/models.py`; compatible, a different part of the file.

## Design decisions
- Path B: names are removed from two modules' public surface. Deletion only, no alternative to choose.
- Consumer scan (`tools/scan_change_consumers.py` with the three names, and `rg -nw`, checked in Step 3): `scripts/db/__init__.py` (reference row, handled by the dbref009 Plan), `scripts/agent/services/models.py` (target row); no other importer of `PurgeCounts` through the agent module. The other candidates the tool listed import different names from `db.models` or only execute `db/helper.py`: not affected. Fallout check: files only shrink; no inventory or pinned count changes. Persisted schema: not touched.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/services/models.py`
### Procedure
- Delete `PurgeCounts` from `scripts/agent/services/models.py` (REQ-002).
### Method
- It re-exports a type that is removed.
### Details
- It re-exports a type that is removed.
- `REQ-002`: Delete the `PurgeCounts` import and `__all__` entry from `agent/services/models.py` and update its module docstring.
- `REQ-003`: No reference to the three names remains and behavior is unchanged.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- AC-1 `rg`
- `uv run pytest tests/db tests/agent -q -n auto`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (REQ-001, REQ-002, REQ-003): `rg -nw 'DocumentRow|PurgeCounts|coalesce_str' scripts tests tools deploy docs` returns nothing.
- `AC-2` (REQ-003): `uv run pytest tests/db tests/agent` passes, and `mypy` and `lint-imports` pass.

## Out of Scope
- `SessionRow`, `MessageRow`, `DbHealthMetrics`, `begin_exclusive`, and `WalCheckpointCounts` with its re-export.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-170540 | 20261223-170540 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-170540 | 20261223-170540 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-170540 | 20261223-170540 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: issues/20261223-004409_dbref010_unused-db-symbols.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024448_dbref010_unused-db-symbols.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-164157
- **Related target files**: `scripts/agent/services/models.py`
