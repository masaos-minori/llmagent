## Goal
- Delete `tools/retarget_http_lifecycle_integration_tests.py`, one of the 15 unreferenced one-shot `tools/` scripts the Plan dispositioned as retired, so the live `tools/` directory and its documented inventory stop carrying a script whose pass is finished (`REQ-001`, `REQ-003`).

## Scope
**Release unit**: retire-and-sync

## Assumptions
- The Plan's Design dispositions table row for `retarget_http_lifecycle_integration_tests.py` holds this tool's retirement evidence, re-verified at HEAD `624fda63f`; this document states the change, not the evidence trail.
- The deletion lands in the Plan phase that lists `tools/retarget_http_lifecycle_integration_tests.py` in `Implementation steps`, together with the removal of its `tools/TOOL_DESCRIPTIONS.md` entries through Plan row 16 in the same commit: deleting the file while its backticked name survives is a stale-documented finding, and removing the row while the file exists is an undocumented-file finding (`tools/check_tool_descriptions_sync.py`, `rules/tool-gates.md`).
- None of the 13 kept tools changes in this Plan (`AC-3`), and `tools/check_tool_descriptions_sync.py` itself is not modified: it derives the live and documented sets from the directory and the file, so it has no per-tool expectation to update.

## Design decisions
- Remove rather than mark retired in place (Plan Design decision `D1`): `tools/` has no retired-tool holding area, and a row that keeps the name keeps a documented tool the checker cannot pair with a file.
- History is the substitute for an archive copy (Plan Design decision `D2`): the commit that created the script and the archived Plan and procedure records that used it remain in `git log`, `plans/done/`, and `implementations/done/`, so traceability survives the deletion.

## Alternatives considered
- Keep the file and annotate its inventory row as retired: rejected — `REQ-002` requires the documented inventory to match the live directory, and the annotated form keeps a tool name the sync check reads as a live tool.
- Move the file into a `tools/archive/` subdirectory: rejected — `tools/check_tool_descriptions_sync.py` reads documented names from backticked `*.py` text, and a moved file would need either a new inventory form or an exemption entry, neither of which the Plan allows.

## Implementation
### Target file
`tools/retarget_http_lifecycle_integration_tests.py`

### Procedure
- [ ] Immediately before the removal commit, confirm no live file names it: `rg -F "retarget_http_lifecycle_integration_tests.py" -- tools tests scripts config docs skills prompts rules AGENTS.md routing.md CLAUDE.md`. The only permitted hits are this file's own text and its `tools/TOOL_DESCRIPTIONS.md` entries located from the Plan's Background row map (`REQ-008`; `AC-1`)
- [ ] `git rm tools/retarget_http_lifecycle_integration_tests.py`
- [ ] Remove its Index row, its detail row, and any prose mention through Plan row 16 in the same commit (`REQ-005`, `REQ-006`; `AC-4`)

### Method
- Plain file deletion: no symbol or constant relocation, no edit to any kept tool, no change to `.github/workflows/*.yml`, `.pre-commit-config.yaml`, or `tox.ini` (the Plan's configuration-coupling check found none for this name).

### Details
- The Plan's Background row map lists which of the three kinds of `tools/TOOL_DESCRIPTIONS.md` entry this tool has (Index row, detail row, prose mention); re-read the file before editing it, because open sibling Plans shift row anchors.
- After the deletion the recorded inventory command in the new `Tool lifecycle` section (Plan row 16) must list the 13 kept tools and not this name (`AC-2`).

## Compatibility considerations
- Historical records that name this tool (`plans/`, `implementations/done/`, `issues/done/`) keep their text as a record of the pass that used it; `tools/detect_stale_references.py` resolves citations in open procedure documents, and no open document names this tool (`AC-1`).
- `tools/` size baseline is not edited: the Plan verified no baseline entry exists for this file, and a removal only lowers the count (`AC-6`).

## Security considerations
- N/A: no credential, config, or production code path is touched; the removed script is a repository-local editing aid that is no longer run.

## Rollback considerations
- `git revert` of the removal commit restores the file and its inventory entries together, which is the restore path the Plan records for every row (`AC-1` substitute, Plan `D2`). Reverting the file alone leaves an undocumented live file, which `tools/check_tool_descriptions_sync.py` reports.

## Validation plan
- `rg -F "retarget_http_lifecycle_integration_tests.py" .` after the commit — matches only `plans/`, `implementations/done/`, `issues/done/`, and commit history (`AC-1`).
- `uv run python tools/check_tool_descriptions_sync.py` and `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` — exit 0 with the name gone from both the live directory and the documented set (`AC-4`, `AC-5`).
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` — passes with one fewer file and no baseline edit (`AC-6`).
- `uv run python tools/detect_stale_references.py` on this document and `uv run python tools/run_validation_gates.py` after the Plan's phases land (`AC-7`).

## Completion criteria
- `tools/retarget_http_lifecycle_integration_tests.py` does not exist and the removal commit records a `deleted file mode` entry for it.
- `tools/TOOL_DESCRIPTIONS.md` carries no Index row, detail row, or prose mention presenting this tool as live (`AC-4`).
- The commit that removes this file also removes its inventory entries, and `uv run python tools/check_tool_descriptions_sync.py` exits 0 on the committed tree (`AC-5`).

## Out of Scope
- Editing any of the 13 kept tools, `tools/check_tool_descriptions_sync.py`, or `tests/tools/test_check_tool_descriptions_sync.py` (`AC-3`, `AC-5`).
- Editing archived records that name this tool.
- Adding a replacement script for the pass this tool performed: the Plan records the cycle aids it keeps instead.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete `tools/retarget_http_lifecycle_integration_tests.py` together with its `tools/TOOL_DESCRIPTIONS.md` entries in one commit | Completed | 2026-12-13 | 2026-12-13 | release unit retire-and-sync verified at a94145d91 - no live reference outside its own source and its inventory row, landed with its rows in commit ddfcd11d4 |
| 2 | Run the deletion scan and inventory checker for this row | Completed | 2026-12-13 | 2026-12-13 | scan clean, sync check exit 0, its 9 tests passed, size gate exit 0 with no baseline edit, the stale finding is this cycle's own deletion recorded here |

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
- **Requirement ID**: REQ-001, REQ-003 / AC-1, AC-3
- **Source issue**: issues/20261212-130113_toolinv001_triage-unreferenced-tools.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-104306_toolinv001_triage-unreferenced-tools.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-181356
- **Related target files**: `tools/retarget_http_lifecycle_integration_tests.py`
