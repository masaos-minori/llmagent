## Goal
- `db_03` and `rules/env.md` say that `create_schema()` initializes the rag, session and workflow schemas, and that the event bus database is created by the EventBus-owned tool.

## Priority
Medium

## Scope
- **In-Scope**: The opening sentence and recreate runbook step 4 of `db_03` section 8, and the Database sentence of `rules/env.md`.
- **Out-of-Scope**: Code changes; `db_07` and `deployment_01`, which are correct.
- **Dependencies**: N/A: none

## Background
- `create_schema.create_schema` calls the rag, session and workflow functions only.
- `deploy/init_db.sh` creates and verifies `eventbus.sqlite` with `python -m eventbus.db_tools ensure`.

## Problem
- `db_03` section 8 opens with four schemas and contradicts a later bullet of the same section.
- `rules/env.md` says `create_schema()` creates all four in order.
- Runbook step 4 offers `create_schema()` as a way to recreate any refused database, including `eventbus.sqlite`.

## Reason for Change
An operator could believe the event bus database was recreated.

## Implementation Intent
Name the three schemas and point to `python -m eventbus.db_tools ensure` for the fourth.

## Requirements
- `REQ-001`: Neither file states or implies that `create_schema()` creates the eventbus schema, and both name `python -m eventbus.db_tools ensure` as its creator.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Modify: correct the opening sentence of section 8 and runbook step 4. | Both cover `eventbus.sqlite` with `create_schema()`. | REQ-001 / AC-1, AC-2 | Line `initializes all four schemas (rag, session, workflow, eventbus)` and step `deploy/init_db.sh` or `create_schema()` (checked in Step 2). | N/A: documentation | Verified |
| `rules/env.md` | Modify: correct the Database sentence, in Japanese as the file is. | It says `create_schema()` creates four schemas in order. | REQ-001 / AC-1, AC-2 | Sentence `rag → session → workflow → eventbus の順に一括作成` (checked in Step 2). | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/create_schema.py` | Defines what `create_schema` calls. | REQ-001 |
| `deploy/init_db.sh` | Shows how the event bus database is created. | REQ-001 |
| `scripts/eventbus/db_tools.py` | Provides the `ensure` subcommand. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n 'all four schemas|workflow → eventbus の順' docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md rules/env.md` returns nothing.
- `AC-2` (REQ-001): Both files name `python -m eventbus.db_tools ensure` for `eventbus.sqlite`, and `uv run python tools/run_validation_gates.py` passes.

## Tests
- `REQ-001`: documentation checkers and the two `rg` checks; no code test.

## Documentation Impact
This Plan is the documentation change (REQ-001).

## Assumptions
- Runbook step 4 is in scope although the Issue names two sentences: it carries the same claim, and the Acceptance Criteria cover it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `rules/env.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A. Verified `create_schema` body and `init_db.sh`. `rules/env.md` is a covered instruction file: 7285 B of 20480 B, so the sentence change fits. The eventbus DDL source (`scripts/eventbus/schema.sql`) may be named in the same sentence, because `schema_sql.py` is not its source.

## Implementation steps
1. **Phase 1: Correct the sentences and verify**
   - [ ] Correct the two sentences in `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` (REQ-001)
   - [ ] Correct the sentence in `rules/env.md` (REQ-001)
   - [ ] Run the `rg` checks and `tools/run_validation_gates.py`; no deploy step, since no `scripts/` or `config/` file changes (REQ-001)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Both files | Checkers | `rg` of AC-1 and `uv run python tools/run_validation_gates.py` | No match; gates pass | AC-1 `rg` matches both files now; gates Pass |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: The env rule and `db_03` drift again → **Mitigation**: Both point to the same command.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Doc correction | Completed | — | 20261223-164353 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-163103_01_docs_41_db_db_03_architecture_and_schema-migration-and-scaling.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-163103_02_rules_env.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004411_dbref012_create-schema-eventbus-claim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-021508
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`, `rules/env.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: name the three schemas | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 1 | AC-1, AC-2 | rg and checkers | Confirmed by repository evidence |
| REQ-001 | Required Changes: name the three schemas | `rules/env.md` | 1 | AC-1, AC-2 | rg and checkers | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-163103 -->
