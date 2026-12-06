# Implementation procedure for tools/TOOL_DESCRIPTIONS.md

## Goal

Update the existing rows of the two checkers so the tool inventory states the new Part 5 and
reverse-reference coverage (REQ-007, tool-row sync for the checkers extended by seq 01 and seq 03).

## Scope
**Release unit**: N/A: not part of a release unit

Modify only `tools/TOOL_DESCRIPTIONS.md`. No tool is added or removed, so no new row and no
`rules/tool-gates.md` row change is needed (the existing `docs/` gate row already covers the
documentation change in seq 05).

## Assumptions

- The row text must state exactly the coverage the checker docstrings gain in seq 01 and seq
  03, so this procedure's text is finalized only after those two procedures execute. Step 3a
  (2026-12-06): `check_tool_descriptions_sync.py` does not compare docstring text with the rows —
  it checks that every `tools/*.py` name appears in the document, that names removed from `tools/`
  are not still mentioned, that CI/hook configuration references resolve, and the `<verb>_<target>.py`
  naming convention. The docstring/row wording match is a project convention (per the Plan's
  REQ-007), not a gate, so the gate result does not prove the wording matches.

## Design decisions

- Update in place: the inventory summary rows (the `check_adr_structure.py` and
  `check_issue_inventory_conformance.py` rows) and the detailed table rows for the same two
  tools — four cells total; append the new check classes without rewording the existing
  coverage statements.

## Alternatives considered

- N/A: single-file row update fixed by the plan's frozen inventory (no tool rename, no new tool).

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure

1. In the detailed table row for `check_issue_inventory_conformance.py`, extend the check list
  with the Part 5 items (six-field completeness with heading match, duplicate `AAL` IDs,
  ascending order, recorded Approver/Date in Active Items) matching its updated docstring.
2. In the detailed table row for `check_adr_structure.py`, extend check (f) with the
  approved-but-active condition and add the reverse-reference check item, matching the updated
  docstring.
3. Mirror the same two extensions in the two inventory summary rows.
4. Correct the two pre-existing factual errors inside the `check_issue_inventory_conformance.py`
   detailed row, in the same cell this procedure already edits (user-approved 2026-12-06): the row
   cites `GV-008` while the Governance Verification Matrix row for this checker is `GV-007`, and the
   row states `--format json` machine-readable output, which the tool does not implement
   (`main()` parses only the optional `doc_path` positional). Both are factual-drift corrections in
   a row already in scope, not a coverage-statement rewording.

### Method

- N/A: the sync checker defines the required wording match; keep the row format (table cells,
  one line per tool).

### Details

- N/A: no other inventory file is affected (`routing.md` headroom unchanged, per the plan's
  fallout check).
- Verified row locations (2026-12-06): Index table `## Index` — `check_adr_structure.py` line 108,
  `check_issue_inventory_conformance.py` line 130; detailed table `## Domain Documentation
  Consistency Checkers` — lines 264 and 260. The four cells are the `What it checks` column of each
  row. `check_adr_structure.py` also appears in two other rows (lines 66 and 175, and 244 and 281)
  as a referenced module of another tool; those rows describe other tools and are not edited.

## Compatibility considerations

- `tests/tools/test_check_tool_descriptions_sync.py` stays green: the tool and its test compare
  tool names, not row wording, so no tool is added or removed by this batch. Row/docstring wording
  consistency is maintained by this procedure as a convention, and the gate cannot verify it.

## Security considerations

- N/A: tool inventory documentation.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Step | Command | Expected outcome |
|---|---|---|
| Gate sync | `uv run python tools/check_tool_descriptions_sync.py` | Pass |
| Workitem gate | `uv run python tools/run_validation_gates.py` | Pass for the changed file |

## Completion criteria

- Both checkers' detailed and summary rows state the new checks; the sync gate passes after
  the docstrings of seq 01 and seq 03 land (AC-07).
- The inventory detailed row states `GV-007` and no longer claims `--format json`.

## Out of Scope

- The checker docstrings themselves (seq 01, seq 03).
- `rules/tool-gates.md` rows (the plan states no change is needed).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the detailed and summary rows of both checkers with the new check items | Completed | 20261206-183152 | 20261206-183245 | four cells updated (Index lines 108/130, detailed lines 264/260). New items written without new letter labels: the inventory detailed row's letters stop at (c) while its docstring Part 5 item is (f), and the ADR detailed row omits the decision-identifier rule that the docstring calls (g), so numbering the new items would have created a divergence. GV-008 -> GV-007 and the json-output claim removed from the inventory row |
| 2 | Run `check_tool_descriptions_sync.py` and `run_validation_gates.py` | Completed | — | 20261206-183245 | check_tool_descriptions_sync.py reports no issues; run_validation_gates.py passes for tools/TOOL_DESCRIPTIONS.md (docs quality, content policy, workitem structure, stale references all Pass) |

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
- **Requirement ID**: REQ-007 (update the existing tool-description rows)
- **Source issue**: issues/done/20261127-085939_amem011_approval-ledger-checks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261206-164638_amem011_approval-ledger-checks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-171307
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
