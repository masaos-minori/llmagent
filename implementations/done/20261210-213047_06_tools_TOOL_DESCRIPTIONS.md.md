## Goal
- Update both `tools/TOOL_DESCRIPTIONS.md` rows for `check_test_taxonomy.py` (the routing-table row
  and the tool-catalog row) so they describe the new report-only unconditional-skip output, and reword
  the tool-catalog row's "Reports six categories, all hard failures" to match the checker docstring
  written in the same commit.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: row 129 (the `Checkers and Gates` routing-table row) and row 335 (the tool-catalog row) of
  `tools/TOOL_DESCRIPTIONS.md`.
- Out of scope: every other row of both tables; `routing.md` itself (its table is generated from /
  kept in sync with this file by `check_tool_descriptions_sync.py`, which the Plan's verification step
  runs); the governance documents (procedures 04 and 05).

## Assumptions
- The Plan row names exactly two rows ("both `tools/TOOL_DESCRIPTIONS.md` rows for the checker"); the
  verified current positions are line 129 (routing table) and line 335 (tool catalog), and the only
  "all hard failures" phrasing is in the tool-catalog row (line 335).
- Both rows are single physical lines with pipe-separated cells; edits stay inside the description
  cell of the `check_test_taxonomy.py` row and never add or remove a pipe.

## Design decisions
- Describe the informational output as a separate clause after the six hard-finding categories, using
  the same terms as the docstring (`unconditional skip`, `skipif(<literal true>)`, "informational",
  "never a finding, never an exit-code change") so the three texts (docstring, governance_01,
  governance_04, this file) stay one vocabulary.
- Keep the exit-code sentence untouched (`0` clean, `1` a rule violation or blocking failure, `2`
  input error): the rule does not change exit semantics, and a reader must not infer otherwise from
  this row.

## Alternatives considered
- Adding a new routing-table row for the skip rule: rejected — the rule ships inside the existing
  checker, not as a new gate; a new row would break `check_tool_descriptions_sync.py`'s one-row-per-
  tool expectation.
- Rewording only the tool-catalog row: rejected — the Plan row names both rows, and the routing-table
  row also enumerates what the checker enforces.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
- In-cell text extension on two single-line table rows: append one clause to each description cell,
  and replace one phrase in the tool-catalog row.

### Method
1. Routing-table row (line 129): inside the description cell, after
   "`--junit-xml` prints the characterization and contract sections grouped by module", insert
   "; also reports unconditional `skip` and `skipif(True)` markers as an informational list that never
   changes the exit code" before the exit-code clause.
2. Tool-catalog row (line 335):
   - Replace `Reports six categories, all hard failures:` with
     `Reports six categories as hard findings:` (exact final phrase must match the checker docstring
     written by procedure 01 in the same commit).
   - After the sentence ending `... which the per-test-marker rule cannot resolve).`, insert:
     `Additionally reports unconditional `skip` and `skipif(<literal true>)` markers at module, class,
     and function level as an informational printed list: that list never enters the findings and
     never changes the exit code; only `pytest.mark.*` spellings are detected.`
   - Leave the citation-definition sentence, scan-scope sentence, `--junit-xml` sentence, and the
     exit-code sentence unchanged.
3. Re-derive both rows' exact current text with grep before editing; the line numbers above are from
   the evidence revision and can shift as earlier procedures land.

### Details
- Pipe discipline: the inserted text must contain no `|` character; wrap code spellings in backticks.
- `check_tool_descriptions_sync.py` compares this file against `routing.md` and the tools inventory:
  if the checker's behavior section is mirrored in `routing.md`, mirror the same clause there in the
  same commit only if the sync checker requires it — the Plan's row names only this file, so run the
  checker first and edit `routing.md` only if it reports drift.

## Compatibility considerations
- Consumers of these rows are documentation readers and the sync checker; no runtime behavior changes.
- `tools/TOOL_DESCRIPTIONS.md` is rsynced to the deployment per `rules/env.md` (tools/ deploy scope);
  no `deploy.sh` edit is needed (Plan verification: all six rows are repository files).

## Security considerations
- None: documentation text only.

## Rollback considerations
- Restore the two rows from the pre-change revision; the rows are independent of other table rows.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` (and `routing.md` drift check it performs)
- Companion pin: `uv run pytest tests/tools/test_check_tool_descriptions_sync.py -q`
- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_content_policy.py`
  (the file lives under `tools/`, but the Plan's verification step runs the docs gates over the commit)
- Full `rules/toolchain.md` sequence.

## Completion criteria
- Both rows describe the informational unconditional-skip output, and the tool-catalog row's finding
  phrase is textually consistent with the checker docstring from the same commit.
- `check_tool_descriptions_sync.py` exits 0.

## Out of Scope
- `routing.md` edits unless the sync checker reports drift.
- The governance documents (procedures 04 and 05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-234218 | 20261210-234218 | Files: tools/TOOL_DESCRIPTIONS.md. Rows re-derived before editing: routing-table row 129, tool-catalog row 335 (both single physical lines, no pipe added). Tool-catalog phrase changed to 'Reports six categories as hard findings:' and the informational clause appended; exit-code sentence untouched. |
| 2 | Add or update tests per Validation plan | Completed | 20261210-234218 | 20261210-234218 | N/A: no test change needed; companion pin passes (tests/tools/test_check_tool_descriptions_sync.py). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-234218 | 20261210-234218 | End-of-batch full suite (-n logical, --cov=scripts): 4 failed / 19029 passed / 1 skipped; all 4 failures are the out-of-scope untracked tests/tools/test_legacy_memory_surface_inventory.py. check_tool_descriptions_sync.py exits 0 and reports no routing.md drift, so routing.md was not edited. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | The documentation edit is this procedure's target (row 1); no other docs row matched. |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/done/20261209-180645_test003_skip-marker-rule-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-204922_test003_skip-marker-rule-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-213047
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md` (Plan target-table row 6; its `Related Tests`
  cell is `tests/tools/test_check_tool_descriptions_sync.py`, which `tools/check_plan_target_rows.py`
  does not classify as a companion of another row, so this document carries no companion)
