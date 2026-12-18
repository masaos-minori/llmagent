## Goal
- `REQ-004`: add the pipeline use and the command to the `view_md_sections.py` index row.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `view_md_sections.py` index row of `tools/TOOL_DESCRIPTIONS.md` (the row that starts with `| `view_md_sections.py` | Tool index |`). The tool has no detail row, so none is added.

## Assumptions
- Step 3a (2026-12-18): `tools/check_evidence_freshness.py check` reports nothing cited changed since the recorded revision; the line citations of the Plan carry no symbol, so `check_plan_citations.py --drift` reports them `unchecked` and they were read by hand.

- Overlap judgment (Step 2, `check_plan_target_overlaps.py`): the Plans for wfimp011, wfimp012, wfimp013, and wfimp014 also target `skills/plan-to-implementation-procedure/workflow.md`, `skills/plan-to-implementation-procedure/SKILL.md`, `tools/TOOL_DESCRIPTIONS.md`, or `tools/check_skill_size_baseline.txt`; they edit other lines or rows, so they are compatible. A later cycle re-reads the baseline row before recording.

## Design decisions
- Append one sentence to the row, keep the existing description verbatim.

## Alternatives considered
N/A: the Plan's Design records the alternatives (a `--preset` option, column cuts, offset reads) and why they were not chosen.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Append to the end of the row's last cell, before the closing ` |`, the sentence in Method.
2. Run `uv run python tools/check_tool_descriptions_sync.py`.

### Method
Sentence to append (after a semicolon): `; the plan-to-implementation-procedure Step 2 reads a Plan's orientation sections with it (`view_md_sections.py {plan_path} --section "## Goal" --section "## Scope" --section "## Unknowns" --section "## Implementation Target Files" --section "## Implementation steps"`) and any other section on demand`

### Details
- Only the row of `view_md_sections.py` changes; the rows of other tools belong to the sibling Plans.
- Keep the row on one line, as the sync checker reads it by line.

## Compatibility considerations
N/A: documentation text only; no tool, test, or CLI changes.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` exits 0.
- `git diff tools/TOOL_DESCRIPTIONS.md` shows one changed line.

## Completion criteria
- The index row names the command; the sync check passes.

## Out of Scope
- Every file other than the target; the other Plans that edit the same files (see Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Append the sentence to the index row | Completed | 20261218-141557 | 20261218-141557 | Files: tools/TOOL_DESCRIPTIONS.md; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Run `check_tool_descriptions_sync.py` and the gates | Completed | 20261218-141557 | 20261218-141557 | Validation: run_validation_gates.py 0 Fail; check_skills_references, check_tool_descriptions_sync, check_skill_size ok; Step 4: N/A no Python change, full suite 20042 passed 1 skipped; Step 5: N/A no docs/00_index.md mapping other than the changed file itself |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261217-195120_wfimp009_plan-section-read.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-130644_wfimp009_plan-section-read.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-132927
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
