## Goal

- Retire `tools/check_procedure_target_existence.py`: remove the file together with its `tools/TOOL_DESCRIPTIONS.md` row in the same change and record the non-use evidence in the `Tool lifecycle` section (Plan REQ-001, AC-001).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Verified at HEAD `d4342e9ef`: the tool is 3199 B; a whole-word search over `tools/ scripts/ rules/ skills/ docs/ tests/` returns only its own file (lines 2, 12) and the `tools/TOOL_DESCRIPTIONS.md` row (line 229); the only further mentions are archived records (`plans/done/20261213-104306_toolinv001_triage-unreferenced-tools.md`, `plans/done/20261220-112906_toolretire001_retire-unreferenced-tools.md`, `plans/done/20261221-074945_stalebt001_stale-backtick-span.md`, `issues/done/`, `implementations/done/`) (Plan Background).
- Plan Assumptions 2: `find_tool.py` discoverability does not force a keep; the disposition is the maintainer confirmation `rules/pipeline.md` asks for and the tool is restorable via git.
- The overlap judgment (Plan Design): auditret001 (see `plans/done/20261221-072800_auditret001_audit-tools-retire.md`) also modifies `tools/TOOL_DESCRIPTIONS.md`; judged compatible — that Plan removes the audit-conversion tool rows, this document removes the `check_procedure_target_existence.py` row; the row sets are disjoint.
- The companion `tests/tools/test_remove_list_lines.py` belongs to the kept tool, not to this retirement (Plan Target rows); this document carries no companion.

## Design decisions

- Follow the Plan Design retirement mechanism: the file is deleted in the working tree (a single-file deletion, allowed by the repository execution policy) and its `tools/TOOL_DESCRIPTIONS.md` row is removed in the same commit, per the retire-then-remove-row rule of `rules/pipeline.md:33-34`; no `git rm` step is scripted here.
- The non-use evidence sentence (whole-word search result, the two `detect_stale_references.py` symbols at `:596` and `:607` that make the gate the replacement) is written by the lifecycle paragraph of the `tools/TOOL_DESCRIPTIONS.md` row document; this document only lands the deletion so the sync gate can pass in the same commit.

## Alternatives considered

- Keep the tool as a per-batch convenience run: rejected — Plan REQ-001 records the owner decision (proceed with the recommended option): the live condition is already reported by `tools/detect_stale_references.py` (`symbol_missing` at its `:596` and path-shape check at `:607`, verified this cycle) and a per-claim companion listing has no consumer left (Issue Unresolved Question 1 resolved by the replacement gate).

## Implementation
### Target file
`tools/check_procedure_target_existence.py`

### Procedure
1. Delete the file `tools/check_procedure_target_existence.py` (3199 B) in the working tree, and remove its `tools/TOOL_DESCRIPTIONS.md:229` row (the table row naming that file at HEAD) in the same change (REQ-001; the row edit itself is coordinated with the descriptions-file row document).
2. Run the retirement checks (REQ-001, AC-001): whole-word search for the tool name over `tools/ scripts/ rules/ skills/ docs/ tests/` (expect hits only in archived records and this Plan), `uv run python tools/check_tool_descriptions_sync.py`, and `uv run python tools/run_validation_gates.py drift`; all exit 0.

### Method
- The deletion is ordered before the lifecycle-paragraph addition of the descriptions-file row document so the sync gate never sees a row without its file or a file without its row mid-commit.
- No other live file references the tool (verified this cycle), so no caller rewrite is needed.

### Details
- Exit-code semantics of the removed tool (0 completed, 1 no document matched, 2 usage error) disappear with it; no gate consumes them.
- Restoring the tool later requires `git revert` of the removal commit (Plan Risks mitigation; `rules/pipeline.md:38`), not `find_tool.py`.

## Compatibility considerations

- `tools/check_tool_descriptions_sync.py` and the drift gate must pass in the same commit as the deletion (AC-001); the descriptions-file row document lands the row removal and the lifecycle paragraph, so the two documents execute as one commit.
- Archived Plan and issue records naming the tool are never edited (Plan Out-of-Scope).
- Fact recorded at implementation: after the change, a whole-word search over `tools/ scripts/ rules/ skills/ docs/ tests/` hits only `tools/TOOL_DESCRIPTIONS.md`, where the sole mention is the `Tool lifecycle` disposition paragraph the same Plan requires (REQ-004); the name inside that paragraph carries no backticks because `check_tool_descriptions_sync.py` flags a backticked mention of a deleted file as stale. The Plan's AC-001 search condition is read as the absence of a live code or gate reference, matching the same-Plan requirement to record the disposition.

## Security considerations

- N/A: removal of a read-only checker; no data or service impact.

## Rollback considerations

- `git revert` of the implementing commit restores both the file and the descriptions row (Plan Assumptions 2).

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/check_procedure_target_existence.py` retirement | Gate | whole-word search over `tools/ scripts/ rules/ skills/ docs/ tests/`; `uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/run_validation_gates.py drift` | Search hits only archived records and this Plan; both checks exit 0 (AC-001) |

## Completion criteria

- The file and its descriptions row are gone, the whole-word search shows no live reference, and the sync and drift gates pass (Plan AC-001 for this file).

## Out of Scope

- The `Tool lifecycle` paragraph wording (the descriptions-file row document). The `remove_list_lines.py` docstring and its tests (their row documents). Editing any archived Plan (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | N/A | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — |  |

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
- **Requirement ID**: REQ-001 (retire the existence tool with its row)
- **Source issue**: issues/20261220-122355_procaid001_procedure-aid-overlap.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-080115_procaid001_procedure-aid-overlap.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-115257
- **Related target files**: `tools/check_procedure_target_existence.py`
