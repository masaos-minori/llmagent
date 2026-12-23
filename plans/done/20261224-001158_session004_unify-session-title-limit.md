## Goal
- Keep one session title length limit and remove the dead listing truncation.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: session001 (shares session.py and tests).

## Background
- The display constant in `session.py` and the storage constant in `session_store_repo.py` are both 32; `SESSION_TITLE_TRUNCATE_AT` in `commands/session_title.py` is the display constant minus 3 (29).
- A comment in `services/session_title.py` refers to three title length constants.
- The only title update truncates before writing, so the listing's longer-than-32 branch is dead.

## Problem
Duplicate constants and dead truncation.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Own the limit next to the store statement and derive the fallback ellipsis from it.

## Requirements
- `REQ-001`: One constant, `SESSION_TITLE_MAX_CHARS` in `session_store_repo.py`, expresses the title limit.
- `REQ-002`: `/session list` prints the stored title without its own truncation.
- `REQ-003`: Stored and fallback titles keep their current lengths.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/session_store_repo.py` | Modify: rename the storage constant to `SESSION_TITLE_MAX_CHARS` and update the docstrings. | It becomes the single limit. | REQ-001, REQ-003; AC-1, AC-3 | set_title truncates with it (checked in Step 2) | `tests/agent/test_session_store_repo.py` | Verified |
| `scripts/agent/session.py` | Modify: remove `SESSION_TITLE_DISPLAY_MAX_CHARS`. | It duplicates the storage constant. | REQ-001; AC-1 | session.py module constant (checked in Step 2) | `tests/agent/test_agent_session.py` | Verified |
| `scripts/agent/commands/session_title.py` | Modify: import the single constant, remove `SESSION_TITLE_TRUNCATE_AT` and compute the ellipsis cut as the limit minus 3. | The derived constant served the listing. | REQ-001, REQ-003; AC-1, AC-3 | _fallback_title (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify: remove the lazy title import and listing truncation and use the renamed constant in the rename message. | Every write goes through `set_title`, which truncates. | REQ-002, REQ-001; AC-2, AC-1 | rg 'UPDATE sessions SET title' scripts: only session_store_repo.set_title (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/services/session_title.py` | Modify: correct the comment that refers to three title length constants. | It would be stale. | REQ-001; AC-1 | comment above _TITLE_PROMPT_INPUT_MAX_CHARS (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/agent/test_agent_session.py` | Modify: delete the two-names test and its imports. | One constant remains. | REQ-001; AC-1 | test_storage_and_display_limits_are_separate_names (checked in Step 2) | `tests/agent/test_agent_session.py` | Verified |
| `tests/agent/test_session_store_repo.py` | Modify: import and use the renamed constant. | The name changes. | REQ-001, REQ-003; AC-1, AC-3 | set_title truncation test (checked in Step 2) | `tests/agent/test_session_store_repo.py` | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify: delete the listing truncation test. | The branch is removed. | REQ-002; AC-2 | test_long_titles_are_truncated_at_the_display_limit (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -e 'SESSION_TITLE_DISPLAY_MAX_CHARS' -e 'SESSION_TITLE_STORAGE_MAX_CHARS' -e 'SESSION_TITLE_TRUNCATE_AT' scripts tests` finds nothing.
- `AC-2` (`REQ-002`): `_session_list` has no title slicing and no lazy title import.
- `AC-3` (`REQ-003`): The storage truncation and fallback ellipsis tests pass.

## Tests
- tests/agent/test_agent_session.py
- tests/agent/test_session_store_repo.py
- tests/agent/commands/test_agent_cmd_session.py

## Documentation Impact
None: documents mention only an unnamed title limit, which stays accurate.

## Assumptions
- Existing databases hold no title longer than 32 characters because `set_title` has always truncated.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/session_store_repo.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/session.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/commands/session_title.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/commands/cmd_session.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/services/session_title.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_agent_session.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_session_store_repo.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low | N/A | N/A | rsynced |

## Design
`commands/session_title.py` and `cmd_session.py` import from `agent.session_store_repo`, which imports nothing from `agent.session`.

## Implementation steps
1. **Phase 1: Unify limit**
   - [ ] Rename, delete duplicates and the dead branch. (REQ-001, REQ-002, REQ-003; `scripts/agent/session_store_repo.py`, `scripts/agent/session.py`, `scripts/agent/commands/session_title.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/services/session_title.py`)
2. **Phase 2: Update tests**
   - [ ] Adjust the three test modules. (REQ-001, REQ-002, REQ-003; `tests/agent/test_agent_session.py`, `tests/agent/test_session_store_repo.py`, `tests/agent/commands/test_agent_cmd_session.py`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: removing the source symbols and updating their tests cannot pass validation separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit/Integration | uv run pytest tests/agent/test_agent_session.py tests/agent/test_session_store_repo.py tests/agent/commands/test_agent_cmd_session.py | all pass | Not run at plan time |
| repository | Full suite | uv run pytest | all pass | Not run at plan time |
| scripts and tests | Static | uv run ruff check scripts tests; uv run mypy; uv run lint-imports | no new findings | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A title longer than the limit written outside `set_title` would now print in full → **Mitigation**: No such writer exists in `scripts/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Unify limit | Completed | — | 20261224-013446 |  |
| 2 | Update tests | Completed | — | 20261224-013446 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003534_01_scripts_agent_session_store_repo.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003534_02_scripts_agent_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003534_03_scripts_agent_commands_session_title.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003534_04_scripts_agent_commands_cmd_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003534_05_scripts_agent_services_session_title.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003534_08_tests_agent_commands_test_agent_cmd_session.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234645_session004_unify-session-title-limit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001158
- **Evidence revision**: dc7083ebf79fed6e91f145d7828402aabc59933a
- **Related target files**: `scripts/agent/session_store_repo.py`, `scripts/agent/session.py`, `scripts/agent/commands/session_title.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/services/session_title.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_session_store_repo.py`, `tests/agent/commands/test_agent_cmd_session.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/session_store_repo.py` | 1 | AC-1, AC-3 | `tests/agent/test_session_store_repo.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/session_store_repo.py` | 1 | AC-1, AC-3 | `tests/agent/test_session_store_repo.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/session.py` | 1 | AC-1 | `tests/agent/test_agent_session.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/commands/session_title.py` | 1 | AC-1, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/commands/session_title.py` | 1 | AC-1, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/commands/cmd_session.py` | 1 | AC-2, AC-1 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/commands/cmd_session.py` | 1 | AC-2, AC-1 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/services/session_title.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_agent_session.py` | 2 | AC-1 | `tests/agent/test_agent_session.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_session_store_repo.py` | 2 | AC-1, AC-3 | `tests/agent/test_session_store_repo.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_session_store_repo.py` | 2 | AC-1, AC-3 | `tests/agent/test_session_store_repo.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/commands/test_agent_cmd_session.py` | 2 | AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003534 -->
