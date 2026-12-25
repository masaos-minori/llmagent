## Goal
- Report a malformed `entities` column as `MemorySchemaError` naming it, and flatten two helpers.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: The canonical schema, the retriever, and default values.
- **Dependencies**: N/A: none

## Background
`row_to_event` converts `episodic_events` rows for both the store and the retriever. Its other field parsers raise `MemorySchemaError`, a `ValueError` subclass.

## Problem
- `_parse_tags` parses the `entities` column, but its messages say `tags`.
- A string that is not JSON escapes `_parse_tags` as `orjson.JSONDecodeError`, not `MemorySchemaError`, and without the field name.
- `_parse_importance` raises `TypeError` inside a `try` only to catch it and re-raise.
- `_opt_str_or_none` is an alias of `_opt_str_default(d, key, None)` with a second name for the same thing.

## Reason for Change
A corrupted row should say which field is bad, with the same error type as the other fields.

## Implementation Intent
Rename the parser after the column, wrap the decode error, and flatten the two other helpers.

## Requirements
- `REQ-001`: `_parse_entities` (renamed from `_parse_tags`) names `entities` and raises `MemorySchemaError` from a JSON decode error.
- `REQ-002`: `_parse_importance` is a type check and one raise; `_opt_str_or_none` is merged into `_opt_str_default` with a `None` default; returned values are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/mapper.py` | Modify the three helpers and their call sites. | Wrong field name and leaked decode error. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/agent/memory/mapper.py` `_parse_tags`, `_parse_importance`, `_opt_str_or_none`; `rg` finds no other user (checked in Step 2) | `tests/agent/memory/test_mapper.py` | Verified |
| `tests/agent/memory/test_mapper.py` | Modify: add a non-JSON `entities` case. | Covers REQ-001. | REQ-001 / AC-1 | existing module (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/exceptions.py` | `MemorySchemaError` is a `ValueError`. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A non-JSON `entities` string raises `MemorySchemaError` mentioning `entities`.
- `AC-2` (`REQ-002`): Existing mapper, store, and retriever tests pass.

## Tests
- `REQ-001`: A non-JSON `entities` string raises `MemorySchemaError` mentioning `entities`.
- `REQ-002`: Existing mapper, store, and retriever tests pass.

## Documentation Impact
N/A: internal mapper.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/mapper.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/memory/test_mapper.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: A (2 files).
- `orjson.JSONDecodeError` is already a `ValueError`, so `except ValueError` callers keep matching.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/agent/memory/mapper.py`, `tests/agent/memory/test_mapper.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Run the validation plan; hand off deployment to `skills/deploy/SKILL.md` after push (owner decides) (all requirements).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/agent/memory -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A caller catches the decode error type specifically. → **Mitigation**: `rg JSONDecodeError scripts/agent/memory` finds none.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | — | 20261225-214943 |  |
| 2 | Phase 2 | Completed | 2026-12-25 | 2026-12-25 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-214852_01_scripts_agent_memory_mapper.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210328_memmap001_clarify-memory-mapper-errors.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-214845
- **Evidence revision**: 813f73f93b9ba268cc0d743c5089349f6b3792a9
- **Related target files**: `scripts/agent/memory/mapper.py`, `tests/agent/memory/test_mapper.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/memory/mapper.py` | 1 | AC-1, AC-2 | `tests/agent/memory/test_mapper.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/memory/mapper.py` | 1 | AC-1, AC-2 | `tests/agent/memory/test_mapper.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/memory/test_mapper.py` | 1 | AC-1 | `tests/agent/memory/test_mapper.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-214852 -->
