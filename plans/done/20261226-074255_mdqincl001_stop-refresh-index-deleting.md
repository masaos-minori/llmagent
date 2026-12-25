## Goal
- Use one root-relative `include_globs` rule for explicit files and directory scans, so one run never both indexes and deletes a file.

## Priority
Low

## Scope
- **In-Scope**: include matching in discovery and explicit-path validation, tests, and the mdq document.
- **Out-of-Scope**: Shipped glob defaults; a new reply line naming unmatched files; lifetime of symlink aliases across scanned directories.
- **Dependencies**: N/A: none

## Background
Commit `92d0e9cc9` closed the same defect for `exclude_globs` only.

## Problem
`_validated_indexable_path()` accepts an explicit `.md` file without applying `include_globs`. `compute_dirs_to_scan()` then scans its parent, and `_delete_stale_entries()` removes it because `iter_indexable_files()` does not list it. With `include_globs=["public/*.md"]`, refreshing `docs/private.md` reports `Indexed: 1` and `Deleted from index: 1` in one run, on every run. `index_paths` keeps the same file in the index.

## Reason for Change
The result claims an indexed file that is not in the index, and the two tools disagree on what may be indexed. The shipped `include_globs=["*.md"]` is not affected.

## Implementation Intent
Skip an explicit file that no include pattern matches (the rule `exclude_globs` follows), and judge include patterns from the allowed root in scans too.

## Requirements
- `REQ-001`: an explicit file not matched by `include_globs` from its allowed root is skipped by `index_paths` and `refresh_index`.
- `REQ-002`: a directory scan finds every file the explicit rule accepts, so it is not deleted as stale.
- `REQ-003`: the chosen rule is documented.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/index_scan.py` | Add `is_included` and make `iter_indexable_files` also match multi-segment patterns from the allowed root. | Scan and explicit rules differ. | REQ-001, REQ-002 | `iter_indexable_files` uses `rglob` from the scanned directory (checked in Step 3) | `tests/mcp_servers/mdq/test_mdq_include_rule.py` | Verified |
| `scripts/mcp_servers/mdq/index_decision.py` | Modify `_validated_indexable_path` to skip a file that `is_included` rejects. | Explicit files bypass `include_globs`. | REQ-001 | `_validated_indexable_path` applies only `is_excluded` (checked in Step 3) | N/A: covered with the scan rule tests | Verified |
| `docs/22_mcp/mcp_04_04_mdq.md` | Update the index scan semantics paragraph. | It says include applies to scans only. | REQ-003 | "`include_globs` applies to scans only." (checked in Step 3) | N/A | Verified |
| `tests/mcp_servers/mdq/test_mdq_include_rule.py` | Create the include-rule tests. | No test covers explicit files under `include_globs`. | REQ-001, REQ-002 | `_validated_indexable_path` and `iter_indexable_files` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/mdq/indexer.py` | Calls the validation and the stale deletion. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): with `public/*.md`, both tools skip an explicit `docs/private.md`, dry run included.
- `AC-2` (`REQ-002`): refreshing an explicit `public/a.md` reports no deletion and keeps the row; scanning `public/` finds it.
- `AC-3` (`REQ-003`): the document states the rule.

## Tests
New `tests/mcp_servers/mdq/test_mdq_include_rule.py` for `REQ-001` and `REQ-002`.

## Documentation Impact
Required by `REQ-003`: update the mdq document.

## Assumptions
- Matching from the allowed root is a superset of every directory-relative `rglob` match, so no file discovered today is lost.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/index_scan.py` | Modify | Low | N/A | N/A | copied by deploy.sh; restart the service |
| `scripts/mcp_servers/mdq/index_decision.py` | Modify | Low | N/A | N/A | copied by deploy.sh; restart the service |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify | Low | N/A | N/A | none |

## Design
Owner decision (Unresolved Question of the Issue), recommended option taken: skip, not keep. Keeping would make a row's lifetime depend on which path a later refresh names. Include patterns are relative to the allowed root, as the document already states for both glob keys. Verified in Step 3: the same delete-after-index also hits a matching `public/a.md`, because a scan of `public/` found nothing; REQ-002 covers it. Single-segment patterns (the shipped `*.md`) add no scan.

## Implementation steps
1. **Phase 1: Scan rule**
   - [ ] Add `is_included` and the root-relative scan match (REQ-001, REQ-002; `scripts/mcp_servers/mdq/index_scan.py`).
2. **Phase 2: Explicit paths**
   - [ ] Update `_validated_indexable_path` and run the new tests (REQ-001; `scripts/mcp_servers/mdq/index_decision.py`).
3. **Phase 3: Documentation**
   - [ ] Update the scan semantics text (REQ-003; `docs/22_mcp/mcp_04_04_mdq.md`).
4. **Phase 4: Tests**
   - [ ] Add the include-rule tests and run them (REQ-001, REQ-002; `tests/mcp_servers/mdq/test_mdq_include_rule.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/mdq/index_scan.py` | Unit | `uv run pytest tests/mcp_servers/mdq` | pass | 1196 passed (`tests/agent/test_tool_policy.py`, github security, mdq) at plan time |
| `scripts/mcp_servers/mdq/index_decision.py` | Unit | `uv run pytest tests/mcp_servers/mdq` | pass | 1196 passed (`tests/agent/test_tool_policy.py`, github security, mdq) at plan time |

## Risks
- **Risk**: an explicit non-matching file that was indexed is now skipped and removed by the next refresh → **Mitigation**: document it; the shipped `*.md` is unaffected.
- **Risk**: a scan below a directory prefix now finds files → **Mitigation**: they are exactly those a root scan already finds.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Scan rule | Completed | — | — |  |
| 2 | Explicit paths | Completed | — | — |  |
| 3 | Documentation | Completed | — | — |  |
| 4 | Tests | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-074640_01_scripts_mcp_servers_mdq_index_scan.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-074640_02_scripts_mcp_servers_mdq_index_decision.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-074640_03_docs_22_mcp_mcp_04_04_mdq.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-074111_mdqincl001_stop-refresh-index-deleting.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-074255
- **Evidence revision**: b2408629236243c1e64d928e33ebfe58dc703cdf
- **Related target files**: `scripts/mcp_servers/mdq/index_scan.py`, `scripts/mcp_servers/mdq/index_decision.py`, `docs/22_mcp/mcp_04_04_mdq.md`, `tests/mcp_servers/mdq/test_mdq_include_rule.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/index_scan.py` | 1 | AC-1 | `tests/mcp_servers/mdq/test_mdq_include_rule.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/mcp_servers/mdq/test_mdq_include_rule.py` | 4 | AC-1 | `tests/mcp_servers/mdq/test_mdq_include_rule.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria | `scripts/mcp_servers/mdq/index_scan.py` | 1 | AC-2 | `tests/mcp_servers/mdq/test_mdq_include_rule.py` | Derived from confirmed evidence |
| REQ-002 | Acceptance Criteria | `tests/mcp_servers/mdq/test_mdq_include_rule.py` | 4 | AC-2 | `tests/mcp_servers/mdq/test_mdq_include_rule.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/index_decision.py` | 2 | AC-1 | `tests/mcp_servers/mdq/test_mdq_include_rule.py` | Explicit in issue |
| REQ-003 | Documentation Impact | `docs/22_mcp/mcp_04_04_mdq.md` | 3 | AC-3 | documentation checkers | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-074640 -->
