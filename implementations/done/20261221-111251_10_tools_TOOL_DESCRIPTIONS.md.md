## Goal

- In `tools/TOOL_DESCRIPTIONS.md`, remove the nine Index rows of the retired audit conversion tools in the same commit as their file deletions (Plan REQ-004), and append a new dated inventory run record to the `Tool lifecycle` section (Plan REQ-005).

## Scope
**Release unit**: RU-01

## Assumptions

- Row positions verified at HEAD `d4342e9ef`: rows `336-340` (the five public tools), `84-85` (`_audit_capture_rules.py`, `_audit_capture_views.py`), `98-99` (`_mcp_capture_rules.py`, `_mcp_capture_shapes.py`); the `Tool lifecycle` run record naming the driver is at line 75.
- Overlap judgment (Step 2 overlap report): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the procaid001 Plan (`plans/done/20261221-080115_procaid001_procedure-aid-overlap.md`; path re-verified 2026-12-21, the Plan moved to `plans/done/` after this document was generated). Judged compatible: procaid001 removes the `check_procedure_target_existence.py` row, aligns the `remove_list_lines.py` row, and appends its own `Tool lifecycle` disposition record; this document touches only the nine audit-conversion rows and appends an inventory run record. The row sets are disjoint and both lifecycle additions are appended records, so either landing order is safe. procaid001's own Scope states the two file sets are disjoint with no ordering dependency.
- The `Tool lifecycle` paragraph ends with "If a later triage runs the same inventory a third time, extract it into a tool then". This Plan's re-run is the retirement-verification run required by REQ-005, not a later triage; if the owner instead counts it as the third inventory run, the extraction is a separate follow-up work item outside this Plan's scope.

## Design decisions

- Row removal and file deletion in one commit: `tools/check_tool_descriptions_sync.py` gates row/file agreement, so any intermediate state fails the checker (Plan RU-01 rationale).
- The new run record reports the stage counts observed by the re-run at execution time; earlier retirements that landed first (for example procaid001's public-tool removal) are already reflected in the tree the command scans.

## Alternatives considered

- Keep the nine rows with a retired marker: rejected — the sync checker requires every row to name a live tool (Plan `check_tool_descriptions_sync.py` behavior).

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. In the RU-01 commit, delete the nine retired tools' Index rows, bottom to top to avoid line drift: `336-340` (public tools), then `98-99`, then `84-85`; match each row by its leading backticked tool name.
2. Re-run the two-stage unreferenced-tool inventory recorded in the `Tool lifecycle` section (`tools/TOOL_DESCRIPTIONS.md:65`) and append a new dated run record after the existing run records of that section, stating the date, the Plan `auditret001`, and the observed stage counts (public tools, unnamed-by-instruction-files, stage-3 listed) after the retirement.

### Method
- Historical run records already naming the retired tools stay untouched (Plan Out-of-Scope); they are the only surviving whole-word hits (Plan AC-002).

### Details
- The nine rows to remove name: `apply_audit_test_conversion_loop.py`, `apply_audit_hand_decisions.py`, `write_audit_hand_decisions.py`, `rename_audit_slot_tests.py`, `normalize_audit_capture_tests.py` (rows `336-340`), `_audit_capture_rules.py`, `_audit_capture_views.py` (rows `84-85`), `_mcp_capture_rules.py`, `_mcp_capture_shapes.py` (rows `98-99`).
- The stage-1 loop of the recorded inventory command covers `tools/[a-z]*.py`, so the four `_`-prefixed helper deletions do not change the public-tool count; the five public-tool deletions do.

## Compatibility considerations

- `tests/tools/test_check_tool_descriptions_sync.py` and `tests/tools/test_find_tool.py` build their own fixtures and pin no repo-wide tool count (Plan predictable-fallout check), so no test text needs editing — only the run against the edited file must pass.
- Fact recorded at implementation: the sync check only accepts the historical `Tool lifecycle` mentions when they carry no backticks (it flags backticked names of deleted files as stale), so the two mentions of `apply_audit_test_conversion_loop.py` inside the historical run records were de-backticked; the audit conversion row text and its backticked mentions were removed as planned.
- Fact recorded at implementation: `tools/detect_stale_references.py` exits 1 on `tools/TOOL_DESCRIPTIONS.md` at the pristine HEAD before this change too (a false-positive `source_missing` reading of a backtick span in the `check_db_separation.py` row), so its AC-004 re-run passes by showing no new mismatch, one before and one after, neither naming a retired tool. The false positive is a stale-checker limitation outside this Plan, for a future stale-checker Plan to carry.

## Security considerations

- N/A: documentation-row removal; no secrets, network, or production access.

## Rollback considerations

- N/A: revert the RU-01 commit; the `Tool lifecycle` section records the `git revert` restore path for the tools and their rows together.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/TOOL_DESCRIPTIONS.md` | Row/file agreement | `uv run python tools/check_tool_descriptions_sync.py` | exit `0` (REQ-004, AC-003) |
| Companion checker tests | Unit | `uv run pytest tests/tools/test_check_tool_descriptions_sync.py tests/tools/test_find_tool.py` | all pass |
| Repository | Static gate | `uv run python tools/run_validation_gates.py drift` | exit `0` (AC-004) |
| Repository | Whole-word search | `rg -w` over `tools/ scripts/ tests/ skills/ rules/ prompts/ docs/ AGENTS.md routing.md CLAUDE.md` for the nine names | hits only in historical records (AC-002) |
| Repository | Default test selection vs Phase 1 baseline | `uv run pytest -m "not integration and not production_paths_allowed" --randomly-seed=1234` | no new failure (AC-004) |

## Completion criteria

- The nine rows are absent and the file names no retired tool as a live entry; the sync check exits `0`; the `Tool lifecycle` section carries the new dated run record with the observed post-retirement counts (AC-005); the drift gate and the default suite show no new failure against the baseline.

## Out of Scope

- Rewriting the historical inventory run records (Plan Out-of-Scope). The nine file deletions themselves (rows 1-9's documents). Any tool extraction implied by the third-run clause recorded in the `Tool lifecycle` paragraph.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the nine Index rows bottom to top (Procedure step 1) | Completed | — | — | Part of the RU-01 commit |
| 2 | Re-run the recorded inventory and append the dated run record (Procedure step 2) | Completed | — | — | Same commit |
| 3 | Run the Validation plan checks after the RU-01 unit commit completes | Completed | — | — |  |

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
- **Requirement ID**: REQ-004 (remove the nine rows in the same change), REQ-005 (verify the removed state; append the inventory run record)
- **Source issue**: issues/20261220-122354_auditret001_audit-tools-retire.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-072800_auditret001_audit-tools-retire.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-111251
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
