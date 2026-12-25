# State each DB retention default once

## Priority
Low

## Summary
Make `DbMaintenanceConfig` the only place in `scripts/db/` that states the retention defaults.

## Background
`issues/done/20261224-115030_cfgdefault001_single-owner-config-defaults.md` applied this rule to other modules; `scripts/db/` was not in its target list.

## Problem
The twelve maintenance defaults are written as `DbMaintenanceConfig` field defaults (`maintenance.py:237-246` and the two fields above them) and again as literals in `from_mapping` (`:262-291`). `RetentionConfig` (`:310-311`), `CorruptArchiveRetentionConfig` (`:334-335`), and `ArtifactRetentionConfig` (`artifact_retention.py:47-52`) state them a third time.

## Reason for Change
Changing one copy silently leaves the others.

## Implementation Intent
`from_mapping` and the three projection classes reference the `DbMaintenanceConfig` field defaults (for example `cls.retention_max_sessions`).

## Target Files or Areas
- `scripts/db/maintenance.py`
- `scripts/db/artifact_retention.py`

## Required Changes
- Replace the repeated literals with references to the owning field defaults, including `wal_checkpoint_mode`.

## Constraints
No default value changes; the no-argument constructors used by tests keep working.

## Acceptance Criteria
- Each default value appears once under `scripts/db/`.
- Existing tests pass.

## Testing Expectations
Run `ruff check`, `ruff format --check`, `mypy`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/db`.

## Documentation Impact
N/A: documented values do not change

## Out of Scope
`config/agent.toml` and the projection classes themselves.

## Dependencies
Edits `artifact_retention.py`, as does the artifact-retention sweep issue (`dbsweep001`); do not run in parallel.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-read each literal against its field before replacing it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-165433
- **Related target files**: scripts/db/maintenance.py, scripts/db/artifact_retention.py

## Verification (adversarial, 2026-12-25)
- Confirmed: the literals equal their fields (re-read pairwise). `helper.checkpoint(mode="TRUNCATE")` is a separate method default, not a `DbMaintenanceConfig` default, and `db.helper` cannot import `db.maintenance`; it stays.
