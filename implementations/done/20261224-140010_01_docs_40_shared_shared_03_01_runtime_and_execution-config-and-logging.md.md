## Goal
Replace the dated Inventory bullet by a current-state Logger-side list and update the `inventory below` wording (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- The `No root handler` bullet (the words `in the inventory below`) and the `Inventory` bullet.

## Assumptions
- Read the target passage and its owner document before editing.

- The Plan was frozen and its evidence re-verified at HEAD b85a53c50.

## Design decisions
- Minimal edit confined to the passages named in Procedure.

## Alternatives considered
- Deleting the Inventory bullet: rejected in the Plan Design (two documents reference it).

## Implementation
### Target file
`docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`

### Procedure
- In the `No root handler` bullet replace `the startup and runtime modules in the inventory below` by `the startup and runtime modules in the Logger-side list below`.
- Replace the whole `Inventory` bullet by one bullet named `Logger-side agent modules`: a module under `scripts/agent/` is on the Logger side when it imports `shared.logger` and on the `logging.getLogger` side when it only calls `logging.getLogger`, classified by AST and not by text search; the Logger-side modules are the twelve listed paths (`agent/bg_task_monitor.py` ... `agent/startup_validation.py`, copied from the re-measurement at edit time); the list is not maintained by a tool, so re-run the AST classification when a module that logs is added.
- Drop the measurement date, the HEAD hash, every count, and the non-agent file examples.

### Method
- Re-measure the twelve modules with an AST scan of `scripts/agent/**/*.py` for `shared.logger` imports first and copy exactly that list; use Edit anchored on `- **Inventory:**`.

### Details
- Keep every other bullet unchanged.

## Compatibility considerations
- Documentation only; no identifier, anchor, or numbered heading changes.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py "docs/40_shared/*.md"`
- `uv run python tools/check_docs_consistency.py --domain shared`
- `uv run python tools/check_docs_consistency.py --domain agent`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- No `2026-12-24`, `cde5d1ad`, or count remains in the bullet; the list matches the AST scan; the `No root handler` bullet names the Logger-side list.

## Out of Scope
- The decision bullets.

- Any file not named as a target of the Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | done |
| 2 | Run the validation checks named in the Validation plan | Completed | — | — | done |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-134342_shareddoc001_shared-logging-inventory.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-134748_shareddoc001_shared-logging-inventory.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-140010
- **Related target files**: `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`
