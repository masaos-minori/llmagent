## Goal
- grep_docs reports the source line of a match and the parser records the section's last source line.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Schema change, search ranking, indexing fenced content, regex flags.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Stored content drops fence blocks and leading blank lines, so `start_line + k` is wrong for most files and `end_line` is short.

## Reason for Change
See the source Issue.

## Implementation Intent
Let the parser return the line map and re-derive it at grep time, without a schema change.

## Requirements
- `REQ-001`: For an unchanged parsed file every reported line number equals the source line of the match.
- `REQ-002`: `end_line` is the last source line of the section.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/parser.py` | Modify the parser to add `parse_sections`, line numbers and end_line. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/mcp_servers/mdq/parser.py` (checked in Step 2) | N/A: covered through the grep companion | Verified |
| `scripts/mcp_servers/mdq/mdq_models.py` | Modify ParsedSection and the GrepDocMatch docstring. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/mdq/mdq_models.py` (checked in Step 2) | N/A: covered through the grep companion | Verified |
| `scripts/mcp_servers/mdq/db_grep.py` | Modify grep to locate source lines. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/mdq/db_grep.py` (checked in Step 2) | `tests/mcp_servers/mdq/test_db_grep.py` | Verified |
| `scripts/mcp_servers/mdq/mdq_service.py` | Modify the grep_docs call to pass max_file_bytes. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/mdq/mdq_service.py` (checked in Step 2) | N/A: covered through the grep companion | Verified |
| `tests/mcp_servers/mdq/test_db_grep.py` | Modify the tests. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `tests/mcp_servers/mdq/test_db_grep.py` (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify the grep location semantics. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `docs/22_mcp/mcp_04_04_mdq.md` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/mdq/index_write.py` | Truncation of stored content. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): For an unchanged parsed file every reported line number equals the source line of the match.
- `AC-2` (`REQ-002`): `end_line` is the last source line of the section.

## Tests
- `REQ-001`: `uv run pytest tests/mcp_servers/mdq -q -n logical`.
- `REQ-002`: `uv run pytest tests/mcp_servers/mdq -q -n logical`.

## Documentation Impact
Update the grep location semantics.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/parser.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_models.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/db_grep.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/mdq/test_db_grep.py` | Modify | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify | Low | N/A | N/A | not applicable |

## Design
- Task path: B.
- Owner decision (recommended option): no schema change, so no archive-and-recreate; grep re-parses each matching, already authorized file, bounded by max_file_bytes.
- Indexed content, chunk IDs and search results do not change.
- When the section cannot be located the previous estimate is reported.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/mcp_servers/mdq/parser.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Change `scripts/mcp_servers/mdq/mdq_models.py` (REQ-001).
3. **Phase 3**
   - [ ] Change `scripts/mcp_servers/mdq/db_grep.py` (REQ-001).
4. **Phase 4**
   - [ ] Change `scripts/mcp_servers/mdq/mdq_service.py` (REQ-001).
5. **Phase 5**
   - [ ] Change `tests/mcp_servers/mdq/test_db_grep.py` (REQ-001, REQ-002).
6. **Phase 6**
   - [ ] Change `docs/22_mcp/mcp_04_04_mdq.md` (REQ-001, REQ-002).
7. **Phase 7**
   - [ ] Run the validation plan (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/mcp_servers/mdq -q -n logical` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: Grep now reads source files. → **Mitigation**: Only paths the service authorized, bounded by max_file_bytes; no file text is returned, only line numbers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261226-002449 | 20261226-002449 |  |
| 2 | Phase 2 | Completed | 20261226-002449 | 20261226-002449 |  |
| 3 | Phase 3 | Completed | 20261226-002449 | 20261226-002449 |  |
| 4 | Phase 4 | Completed | 20261226-002449 | 20261226-002449 |  |
| 5 | Phase 5 | Completed | 20261226-002449 | 20261226-002449 |  |
| 6 | Phase 6 | Completed | 20261226-002449 | 20261226-002449 |  |
| 7 | Phase 7 | Completed | 20261226-002449 | 20261226-002449 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-002413_01_scripts_mcp_servers_mdq_parser.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002413_02_scripts_mcp_servers_mdq_mdq_models.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-002413_03_scripts_mcp_servers_mdq_db_grep.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-002413_04_scripts_mcp_servers_mdq_mdq_service.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261226-002413_06_docs_22_mcp_mcp_04_04_mdq.md.md | 6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-000148_mdqline001_report-real-grep-line.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-002406
- **Evidence revision**: ced00ef7ef5cf068a9ba437df749d185a2b2b8c1
- **Related target files**: `scripts/mcp_servers/mdq/parser.py`, `scripts/mcp_servers/mdq/mdq_models.py`, `scripts/mcp_servers/mdq/db_grep.py`, `scripts/mcp_servers/mdq/mdq_service.py`, `tests/mcp_servers/mdq/test_db_grep.py`, `docs/22_mcp/mcp_04_04_mdq.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/parser.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_db_grep.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/mcp_servers/mdq/parser.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_db_grep.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/mdq_models.py` | 2 | AC-1 | `tests/mcp_servers/mdq/test_db_grep.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/db_grep.py` | 3 | AC-1 | `tests/mcp_servers/mdq/test_db_grep.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/mdq_service.py` | 4 | AC-1 | `tests/mcp_servers/mdq/test_db_grep.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/mdq/test_db_grep.py` | 5 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_db_grep.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/mdq/test_db_grep.py` | 5 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_db_grep.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/22_mcp/mcp_04_04_mdq.md` | 6 | AC-1, AC-2 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_04_04_mdq.md` | 6 | AC-1, AC-2 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-002413 -->
