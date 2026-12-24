## Goal
- Session handling code is split into smaller functions, chains causes, and uses pathlib.

## Priority
Medium

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: none.
- **Dependencies**: N/A: none

## Background
Sites were measured with ruff and an AST line count; see the source Issue.

## Problem
Long functions, idiom gaps, and dropped exception causes listed in the source Issue.

## Reason for Change
The owner asked to split long functions, apply Python idiom and type hints, make error handling explicit, and merge small files.

## Implementation Intent
Extract private helpers, chain causes, apply idiom, name constants; keep behavior.

## Requirements
- `REQ-001`: Each listed site is resolved or recorded as intentionally unchanged, with no behavior change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/context.py` | Refactor context.py | Chain the config-load cause. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/context_budget_gate.py` | Refactor context_budget_gate.py | Annotate `llm_cfg` with its config type. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/diagnostic_store.py` | Refactor diagnostic_store.py | Chain the redaction cause and merge the nested condition. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/services/session_restore.py` | Refactor session_restore.py | Extract the orphan-run scan and row synthesis from `repair_orphan_tool_calls`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/session_message_repo.py` | Refactor session_message_repo.py | Combine the nested `with` statements. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/session_persister.py` | Refactor session_persister.py | Extract the summary construction from `persist_session_diagnostics`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/wal_checkpoint_manager.py` | Refactor wal_checkpoint_manager.py | Use `pathlib` for the backup path checks, copy, replace, and cleanup. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/context.py` | Current behavior | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Tests under `tests/agent` pass and the static gates are clean.

## Tests
- `REQ-001`: Existing tests: `tests/agent`.

## Documentation Impact
N/A: no documented name moves.

## Assumptions
- Implementation result: the backup directory keeps os.path.dirname, which treats a bare file name differently from Path.parent.
- Existing tests pin the behavior of the refactored code.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/context.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/context_budget_gate.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/diagnostic_store.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/services/session_restore.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/session_message_repo.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/session_persister.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/wal_checkpoint_manager.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |

## Design
Sites read at HEAD. Kept unchanged: none.

## Implementation steps
1. **Phase 1: Refactor**
   - [x] Refactor context.py (`scripts/agent/context.py`; REQ-001)
   - [x] Refactor context_budget_gate.py (`scripts/agent/context_budget_gate.py`; REQ-001)
   - [x] Refactor diagnostic_store.py (`scripts/agent/diagnostic_store.py`; REQ-001)
   - [x] Refactor session_restore.py (`scripts/agent/services/session_restore.py`; REQ-001)
   - [x] Refactor session_message_repo.py (`scripts/agent/session_message_repo.py`; REQ-001)
   - [x] Refactor session_persister.py (`scripts/agent/session_persister.py`; REQ-001)
   - [x] Refactor wal_checkpoint_manager.py (`scripts/agent/wal_checkpoint_manager.py`; REQ-001)
2. **Phase 2: Deployment and verification**
   - [x] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/agent -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD fb87250b3 |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A refactor changes behavior → **Mitigation**: keep messages, exception types, and ordering; run the existing tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Refactor | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Deployment and verification | Completed | 2026-12-24 | 2026-12-24 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| 20261224-210934_01_scripts_agent_context.py.md | 1 | Procedure | Completed | — | — |
| 20261224-210934_02_scripts_agent_context_budget_gate.py.md | 1 | Procedure | Completed | — | — |
| 20261224-210934_03_scripts_agent_diagnostic_store.py.md | 1 | Procedure | Completed | — | — |
| 20261224-210934_04_scripts_agent_services_session_restore.py.md | 1 | Procedure | Completed | — | — |
| 20261224-210934_05_scripts_agent_session_message_repo.py.md | 1 | Procedure | Completed | — | — |
| 20261224-210934_06_scripts_agent_session_persister.py.md | 1 | Procedure | Completed | — | — |
| 20261224-210934_07_scripts_agent_wal_checkpoint_manager.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-205520_r2session001_session-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-210932
- **Evidence revision**: fb87250b3e514dd4ab7751a9de2abe7707bad9a9
- **Related target files**: `scripts/agent/context.py`, `scripts/agent/context_budget_gate.py`, `scripts/agent/diagnostic_store.py`, `scripts/agent/services/session_restore.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/session_persister.py`, `scripts/agent/wal_checkpoint_manager.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/context.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/context_budget_gate.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/diagnostic_store.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/services/session_restore.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/session_message_repo.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/session_persister.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/wal_checkpoint_manager.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-210934 -->
