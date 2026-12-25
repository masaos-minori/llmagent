## Goal
- A file matched by `exclude_globs` is never indexed, so no refresh can delete a row that another request created on purpose.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Glob matching syntax; `include_globs` behavior for explicit paths; purge behavior for rows of excluded files.
- **Dependencies**: N/A: none

## Background
`exclude_globs` applies to directory scans only; an explicit file path is checked for the `.md` suffix only.

## Problem
An explicitly indexed excluded file is deleted by a later refresh of a parent directory. Scan matching is also relative to the scanned directory, so naming `drafts` itself indexes files that `drafts/**` excludes.

## Reason for Change
Index content depends on which directory a later refresh names.

## Implementation Intent
One predicate over the canonical path relative to the allowed roots, used by explicit paths and by scans.

## Requirements
- `REQ-001`: An explicitly given file matched by `exclude_globs` is not indexed by `index_paths` or `refresh_index`.
- `REQ-002`: Exclusion is judged on the canonical path relative to the allowed roots, so the named directory does not change the result.
- `REQ-003`: The result text names each explicitly given path that was excluded, as a root-relative identifier, in executed and preview runs.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/index_scan.py` | Modify the file to add `is_excluded()` judging the canonical path relative to the allowed roots, and apply it in the scan. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/mcp_servers/mdq/index_scan.py` (checked in Step 2) | N/A: covered through the index_decision.py row | Verified |
| `scripts/mcp_servers/mdq/index_counters.py` | Modify the file to record excluded explicit paths on both tallies and the refresh summary. | REQ-003 requires it. | REQ-003 / AC-3 | `scripts/mcp_servers/mdq/index_counters.py` (checked in Step 2) | N/A: covered through the index_decision.py row | Verified |
| `scripts/mcp_servers/mdq/index_decision.py` | Modify the file to refuse an excluded explicit file in path validation and render it in a preview. | REQ-001, REQ-003 requires it. | REQ-001, REQ-003 / AC-1, AC-3 | `scripts/mcp_servers/mdq/index_decision.py` (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | Verified |
| `scripts/mcp_servers/mdq/indexer.py` | Modify the file to report excluded paths from `index_paths` and `refresh_paths`. | REQ-003 requires it. | REQ-003 / AC-3 | `scripts/mcp_servers/mdq/indexer.py` (checked in Step 2) | N/A: covered through the index_decision.py row | Verified |
| `scripts/mcp_servers/mdq/mdq_service.py` | Modify the file to render excluded paths in the refresh text. | REQ-003 requires it. | REQ-003 / AC-3 | `scripts/mcp_servers/mdq/mdq_service.py` (checked in Step 2) | N/A: covered through the index_decision.py row | Verified |
| `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | Create the new file with the regression tests. | REQ-001, REQ-002, REQ-003 requires it. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | `tests/mcp_servers/mdq/` (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify the file to state the exclusion rule. | REQ-001, REQ-002, REQ-003 requires it. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | `docs/22_mcp/mcp_04_04_mdq.md` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/mdq/auth.py` | Canonical-path authorization that the predicate mirrors. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Indexing or refreshing an excluded file by name leaves no row for it.
- `AC-2` (`REQ-002`): Refreshing an excluded directory or its parent yields the same rows.
- `AC-3` (`REQ-003`): The result text names the excluded path.

## Tests
- `REQ-001`: `uv run pytest tests/mcp_servers/mdq -q -n logical`.
- `REQ-002`: `uv run pytest tests/mcp_servers/mdq -q -n logical`.
- `REQ-003`: `uv run pytest tests/mcp_servers/mdq -q -n logical`.

## Documentation Impact
Index scan semantics (REQ-001, REQ-002, REQ-003).

## Assumptions
- Owner decision (batch instruction, recommended option): exclusion patterns bind explicit file paths; the path is skipped and reported, not raised as an error.
- A row of an excluded file is still purged by a refresh, so adding an exclusion keeps its purge effect.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/index_scan.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/index_counters.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/index_decision.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/indexer.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | Create | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify | Low | N/A | N/A | not applicable |

## Design
- Task path: B.
- `is_excluded()` matches the resolved path relative to each containing allowed root; suffix matching makes this a superset of the scan-relative match.
- The scan keeps its existing name-relative filter and adds the canonical one, so a symlink name cannot bring an excluded target in.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/mcp_servers/mdq/index_scan.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Change `scripts/mcp_servers/mdq/index_counters.py` (REQ-003).
3. **Phase 3**
   - [ ] Change `scripts/mcp_servers/mdq/index_decision.py` (REQ-001, REQ-003).
4. **Phase 4**
   - [ ] Change `scripts/mcp_servers/mdq/indexer.py` (REQ-003).
5. **Phase 5**
   - [ ] Change `scripts/mcp_servers/mdq/mdq_service.py` (REQ-003).
6. **Phase 6**
   - [ ] Change `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` (REQ-001, REQ-002, REQ-003).
7. **Phase 7**
   - [ ] Change `docs/22_mcp/mcp_04_04_mdq.md` (REQ-001, REQ-002, REQ-003).
8. **Phase 8**
   - [ ] Run the validation plan (`REQ-001`, `REQ-002`, `REQ-003`); deploy is a hand-off to `skills/deploy/SKILL.md` after commit and push.

### Release units
**Unit**: mdq-exclusion | **Phases**: 1, 2, 3, 4, 5, 6 | **Reason**: callers and tests need all phases

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/mcp_servers/mdq -q -n logical` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A refresh of an excluded directory now purges rows that it indexed before. → **Mitigation**: This is what the exclusion states; the rule is documented and reported to the owner.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | — | — |  |
| 2 | Phase 2 | Completed | — | — |  |
| 3 | Phase 3 | Completed | — | — |  |
| 4 | Phase 4 | Completed | — | — |  |
| 5 | Phase 5 | Completed | — | — |  |
| 6 | Phase 6 | Completed | — | — |  |
| 7 | Phase 7 | Completed | — | — |  |
| 8 | Phase 8 | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-072134_01_scripts_mcp_servers_mdq_index_scan.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-072134_02_scripts_mcp_servers_mdq_index_counters.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-072134_03_scripts_mcp_servers_mdq_index_decision.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-072134_04_scripts_mcp_servers_mdq_indexer.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261226-072134_05_scripts_mcp_servers_mdq_mdq_service.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261226-072134_07_docs_22_mcp_mcp_04_04_mdq.md.md | 7 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-011101_mdqglob001_refresh-deletes-excluded-explicit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-072040
- **Evidence revision**: 0e934f51d08e28d59602f04de4ee219d8f61f5ff
- **Related target files**: `scripts/mcp_servers/mdq/index_scan.py`, `scripts/mcp_servers/mdq/index_counters.py`, `scripts/mcp_servers/mdq/index_decision.py`, `scripts/mcp_servers/mdq/indexer.py`, `scripts/mcp_servers/mdq/mdq_service.py`, `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py`, `docs/22_mcp/mcp_04_04_mdq.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent | `scripts/mcp_servers/mdq/index_scan.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | Derived from confirmed evidence |
| REQ-002 | Acceptance Criteria | `scripts/mcp_servers/mdq/index_scan.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/mcp_servers/mdq/index_counters.py` | 2 | AC-3 | `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | Derived from confirmed evidence |
| REQ-001 | Implementation Intent | `scripts/mcp_servers/mdq/index_decision.py` | 3 | AC-1, AC-3 | `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes | `scripts/mcp_servers/mdq/index_decision.py` | 3 | AC-1, AC-3 | `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes | `scripts/mcp_servers/mdq/indexer.py` | 4 | AC-3 | `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes | `scripts/mcp_servers/mdq/mdq_service.py` | 5 | AC-3 | `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | Derived from confirmed evidence |
| REQ-001 | Implementation Intent | `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | 6 | AC-1, AC-2, AC-3 | `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | Derived from confirmed evidence |
| REQ-002 | Acceptance Criteria | `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | 6 | AC-1, AC-2, AC-3 | `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | 6 | AC-1, AC-2, AC-3 | `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py` | Derived from confirmed evidence |
| REQ-001 | Implementation Intent | `docs/22_mcp/mcp_04_04_mdq.md` | 7 | AC-1, AC-2, AC-3 | N/A | Derived from confirmed evidence |
| REQ-002 | Acceptance Criteria | `docs/22_mcp/mcp_04_04_mdq.md` | 7 | AC-1, AC-2, AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/22_mcp/mcp_04_04_mdq.md` | 7 | AC-1, AC-2, AC-3 | N/A | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-072134 -->
