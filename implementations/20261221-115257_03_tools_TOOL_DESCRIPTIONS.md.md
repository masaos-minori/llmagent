## Goal

- Record the triaged disposition of the three procedure-cycle aids in `tools/TOOL_DESCRIPTIONS.md`: remove the retired tool's row and add one `Tool lifecycle` paragraph naming the retirement and both keeps with reasons (Plan REQ-001, REQ-003, REQ-004, AC-001, AC-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Verified at HEAD `d4342e9ef`: the file is 214028 B; the retired tool's row is at `tools/TOOL_DESCRIPTIONS.md:229`; the row of `tools/remove_list_lines.py` is at `tools/TOOL_DESCRIPTIONS.md:249` and already describes the general scope without naming a specific work-list file; the `## Tool lifecycle` section starts at line 61 and its historical run paragraphs record the 13 kept aids (lines around 75) without naming origins for all of them.
- `tools/set_cycle_rows.py` originates from the archived Plan plans/done/20261204-210831_amem008_legacy-memory-removal.md (file exists; Plan Background facts re-confirmed this cycle); its `--memo` default names memo3.md, which exists at HEAD as an untracked owner-maintained file.
- Overlap judgment (Plan Design, re-confirmed by `tools/check_plan_target_overlaps.py` this cycle): auditret001 (`plans/done/20261221-072800_auditret001_audit-tools-retire.md`) also modifies this file; compatible — that Plan removes the audit-conversion tool rows and adds its own lifecycle paragraph; this document removes the `check_procedure_target_existence.py` row and adds a separate appended paragraph; the row sets are disjoint.
- The file is not a module-size-measured file (Plan Design predictable-fallout check).

## Design decisions

- One appended paragraph at the end of the `## Tool lifecycle` section, after the existing inventory-run records, stating: (a) `tools/check_procedure_target_existence.py` is retired by this triage, one of the 13 kept aids, with the non-use evidence (whole-word search showing only archived records) and the replacement reason (the live condition is reported by `tools/detect_stale_references.py` through its symbol-existence and companion-path checks); (b) `tools/remove_list_lines.py` is kept with the generalized docstring wording; (c) `tools/set_cycle_rows.py` is kept, its originating Plan named as amem008 (archived), with the Plan's keep rationale that the attribution removes the written-for-one-plan doubt (Plan REQ-003/REQ-004).
- Historical inventory-run paragraphs are not edited (Plan Assumptions 3); the new paragraph only references them.
- The `remove_list_lines.py` row is re-read for agreement with the new docstring wording and edited only if it diverges (Plan Design: the row already matches).

## Alternatives considered

- Editing each of the three tools' rows to carry its disposition inline: rejected — the Plan's Design puts dispositions in one lifecycle paragraph and keeps rows as capability descriptions, which `check_tool_descriptions_sync.py` compares against tool docstrings.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Remove the row line `tools/TOOL_DESCRIPTIONS.md:229` (the table row whose first cell names `tools/check_procedure_target_existence.py` at HEAD) in the same commit as the file deletion recorded by the retirement row document (REQ-001, AC-001).
2. Add the `Tool lifecycle` paragraph described in Design decisions at the end of the `## Tool lifecycle` section (section starting at `tools/TOOL_DESCRIPTIONS.md:61`), after the existing inventory-run records (REQ-003, REQ-004, AC-003).
3. Re-read the `tools/TOOL_DESCRIPTIONS.md:249` row (the row of `tools/remove_list_lines.py`) against the edited tool docstring for agreement; edit only on divergence (REQ-002 consumer check).
4. Run `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py` (fast) plus `uv run python tools/run_validation_gates.py drift`; the fast run must show the same gate selections as the pre-change run (REQ-005, REQ-006, AC-005).

### Method
- Row removal uses the exact line at HEAD; the paragraph is plain Markdown (no code fences) so the description-file conventions list at the top of the file stays intact.
- Naming the originating Plan inside the paragraph uses its full `plans/done/...` path to satisfy the skills-reference style used by the neighboring records.

### Details
- The paragraph must state the overlap decision sentence only as disposition rationale, not as process commentary; it names the reason class (a live tool already reports the same condition) per the Plan Goal.
- No count pinned in tests depends on the number of rows: only `check_tool_descriptions_sync.py` compares rows to the live directory (Plan Design predictable-fallout check).

## Compatibility considerations

- The sync gate passes only when the row removal (this document) and the file deletion (retirement row document) land in the same commit (AC-001).
- Churn on this file is very high (Plan Affected areas: 143 commits in 30 days); re-locate the lifecycle section end and both rows at implementation time before editing.

## Security considerations

- N/A: documentation dispositions in a tool inventory file.

## Rollback considerations

- `git revert` of the implementing commit restores the row and removes the paragraph.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/TOOL_DESCRIPTIONS.md` | Gate | `uv run python tools/check_tool_descriptions_sync.py` | Exit 0 (rows agree with the live directory, AC-001/AC-002) |
| `tools/TOOL_DESCRIPTIONS.md` | Fast gate | `uv run python tools/run_validation_gates.py` plus `... drift` | Same selections and Pass as the pre-change run (AC-005) |
| Disposition records | Manual check against Plan Goal | read the new paragraph against AC-003 | Names the retirement with reason, both keeps with reasons, amem008 for `set_cycle_rows.py` |

## Completion criteria

- The retired row is gone, the lifecycle paragraph carries the retirement plus both keeps with their reasons, and the sync and fast/drift gates pass with unchanged selections (Plan AC-001, AC-003, AC-005 for this file).

## Out of Scope

- The tool file deletion itself (retirement row document). The docstring edit (the `remove_list_lines.py` row document). Editing any archived Plan or the historical inventory-run paragraphs (Plan Out-of-Scope, Assumptions 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | |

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
- **Requirement ID**: REQ-001 (row removal), REQ-003 (retirement disposition), REQ-004 (keep dispositions with amem008 attribution)
- **Source issue**: issues/20261220-122355_procaid001_procedure-aid-overlap.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-080115_procaid001_procedure-aid-overlap.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-115257
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
