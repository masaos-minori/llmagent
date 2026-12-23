## Goal
- `agent/constants.py` is merged into its only production importer.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- ADR-019 allows merging a leaf module of 2 KB or less only with exactly one production importer; the importer is now `config_dataclasses.py`, while the ADR table still records two.
- `__main__.py` stays as the `python -m agent` entry point; `session_lifecycle.py`, `shared/exceptions.py`, and `shared/models.py` have several importers.

## Problem
A separate module holds constants only one module reads.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Move the three default tables into `config_dataclasses.py`, delete the module, and record the per-candidate approval in ADR-019.

## Requirements
- `REQ-001`: The three `_DEFAULT_*` tables live in `config_dataclasses.py` with unchanged values and `agent/constants.py` is deleted.
- `REQ-002`: No reference to the module remains outside historical records, and ADR-019 records the merge.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Modify: define the three `_DEFAULT_*` lists in the module and remove the `agent.constants` import. | It is the only production importer. | REQ-001; AC-1 | `from agent.constants import` (checked in Step 2) | `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/constants.py` | Delete: the module. | Its content moves to the importer. | REQ-001; AC-1 | `rg agent.constants` finds one importer (checked in Step 2) | `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/services/config_validators.py` | Modify: reword the comment on `REPOSITORY_CONTEXT_AUTHORITIES` so it does not name the deleted file. | The comment would point at a missing path. | REQ-002; AC-2 | comment naming `scripts/agent/constants.py` (checked in Step 2) | `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py` | Verified |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify: add a dated decision entry approving and recording the merge, leaving the measured tables unchanged. | ADR-019 requires per-candidate approval and its inventory says two importers. | REQ-002; AC-2 | Rejected table row for `agent/constants.py` (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Cites the constant names, which do not change. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Config tests and `uv run lint-imports` pass and `rg -n 'agent\.constants' scripts tests` finds nothing.
- `AC-2` (`REQ-002`): `rg -n 'agent/constants' scripts docs` matches only ADR-019 inventory and decision entries.

## Tests
- tests/agent/test_config_dataclasses.py
- tests/agent/test_config_builders.py

## Documentation Impact
ADR-019 decision entry only.

## Assumptions
- The owner's instruction to merge small files is the ADR-019 per-candidate approval, as recorded for `agent/memory/types.py`.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/constants.py` | Delete | Low | N/A | N/A | rsynced |
| `scripts/agent/services/config_validators.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Place the lists after the imports of `config_dataclasses.py`; dataclass factories keep copying them.

## Implementation steps
1. **Phase 1: Merge**
   - [ ] Move and delete. (REQ-001, REQ-002; `scripts/agent/config_dataclasses.py`, `scripts/agent/constants.py`, `scripts/agent/services/config_validators.py`)
2. **Phase 2: Record**
   - [ ] ADR-019 entry. (REQ-002; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_config_builders.py | All pass | Not run at plan time |
| scripts/agent | Static | uv run ruff check scripts/agent tests/agent | No findings | All checks passed |
| scripts/agent | Static | uv run mypy scripts/agent | No issues | Success, 169 source files |
| import contracts | Static | uv run lint-imports | No broken contract | 10 kept, 0 broken |
| whole repository | Regression | uv run pytest | All pass | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A hidden importer breaks. → **Mitigation**: Repository-wide search found none besides `config_dataclasses.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Merge | Completed | — | 20261224-011401 |  |
| 2 | Record | Completed | — | 20261224-011401 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003327_01_scripts_agent_config_dataclasses.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003327_02_scripts_agent_constants.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003327_03_scripts_agent_services_config_validators.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003327_04_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234332_agentboot004_merge-agent-constants-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-000735
- **Evidence revision**: 68eaa872f6573ef575e072f3ae93465008aa1e05
- **Related target files**: `scripts/agent/config_dataclasses.py`, `scripts/agent/constants.py`, `scripts/agent/services/config_validators.py`, `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/config_dataclasses.py` | 1 | AC-1 | `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/constants.py` | 1 | AC-1 | `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/services/config_validators.py` | 1 | AC-2 | `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003327 -->
