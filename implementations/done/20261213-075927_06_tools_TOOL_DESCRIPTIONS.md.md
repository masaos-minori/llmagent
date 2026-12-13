## Goal

Add the `run_tests_isolated.py` row to `tools/TOOL_DESCRIPTIONS.md` and reconcile the pinned weak-verb prose
count in the naming-convention line at `tools/TOOL_DESCRIPTIONS.md:5` from six to seven (Plan REQ-008, AC-8).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one new row in the Index table's Validation runner group, after the `run_tests_at_ref.py` row at
  `tools/TOOL_DESCRIPTIONS.md:234`, and the prose count on the naming-convention line at
  `tools/TOOL_DESCRIPTIONS.md:5`.
  The plan measured that row at `235` at `98094f3b6`.
- Out of scope: every other catalog row, the generated blocks, the tool implementation (procedure
  `20261213-075927_02`), and the `WEAK_VERB_TOOLS` entry (procedure `20261213-075927_05`).

## Assumptions

- Catalog row positions shift when another plan edits the file, so re-read it immediately before editing; the
  numbers recorded here are the ones measured at `98094f3b6`.
- Corrected cross-plan claim: the plan `plans/20261213-004519_adrpres001_adr-preservation-mode.md` is archived
  and its two rows landed, so the summary row for `check_adr_preservation.py` is at
  `tools/TOOL_DESCRIPTIONS.md:121` and its detail row is at `tools/TOOL_DESCRIPTIONS.md:289`. The plan recorded
  `120` and `289` at `98094f3b6`, so only the summary-row position needed correcting. The plans still active on
  this file are `plans/20261213-101650_citetool001_consolidate-citation-tools.md` and
  `plans/20261213-104306_toolinv001_triage-unreferenced-tools.md`; both only remove rows, and each records
  that it adds and removes no `WEAK_VERB_TOOLS` entry, so neither collides with the count change here. The
  count word is still re-derived from `len(WEAK_VERB_TOOLS)` at edit time.
- The count-drift test that keeps this change honest already exists at `98094f3b6`
  (`tests/tools/test_check_tool_descriptions_sync.py:88,96-103`), so this row needs no new test.
- Cross-plan overlap on this file: the other plan that had rows on it wrote only the two
  `check_adr_preservation.py` rows, verified above, and adds no tool, so the pinned count is not affected by
  it; the edits are row-disjoint and whichever plan edits the file last re-reads it first.

## Design decisions

- One Index row in the existing style, stating the tool's purpose, and no change history in the row.

## Alternatives considered

- Adding a detail-table row as well: rejected, the sibling tool `run_tests_at_ref.py` is documented by its
  Index row alone (`tools/TOOL_DESCRIPTIONS.md:234` before this edit), so one row satisfies the checker and
  AC-8.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure

- Re-read the file, then add one Index row for `run_tests_isolated.py` in the Validation runner group, after
  the `run_tests_at_ref.py` row, naming the ad hoc purpose: the capability probe, the no-shell re-exec into
  its own mount namespace, tmpfs over the seven writable-state roots only, the documented local selection
  with `-p no:randomly`, the JUnit XML, delegation to `compare_test_baseline.py`, the fixed artifact note,
  and the 0/1/2 exit mapping.
- Change the prose count in the naming-convention line (`tools/TOOL_DESCRIPTIONS.md:5`) from six to seven.
- Change nothing in the other rows and keep the generated blocks untouched.

### Method

Re-read the file immediately before editing, then add the row and the count in place.

### Details

- The sync check compares the catalog against the live directory
  (`tools/check_tool_descriptions_sync.py:64-70`), so the tool file and its row must land in the same change.
  Narrowed claim: the check verifies that every live public tool file has a backticked name somewhere in the
  catalog, not that the row's wording matches the implementation, so the row text is correct by the
  documentation rule, not by the checker. Run the check after procedure `20261213-075927_02` lands.
- The count test reads the prose line from the catalog and compares it with `len(WEAK_VERB_TOOLS)`, so the
  number written here is what the existing test pins. Narrowed claim: that pin is enforced by the test only;
  `check_tool_descriptions_sync.py` itself does not read the prose count, so the checker can pass while the
  prose drifts.

## Compatibility considerations

- `rules/tool-gates.md:26` requires a `tools/` addition and the catalog row in the same change, so this row
  lands with procedures `20261213-075927_02` and `20261213-075927_05`.
- No document cites this catalog by line number for this change, so no citation moves.

## Security considerations

N/A: catalog text.

## Rollback considerations

N/A: revert the commit; the row then documents a tool that does not exist, which the sync check reports.

## Validation plan

- `uv run python tools/check_tool_descriptions_sync.py` — passes with the row, the weak-verb entry, and the
  reconciled count.
- `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` — the existing count test passes at seven.
- `uv run python tools/run_validation_gates.py` — the applicable documentation checkers pass.

## Completion criteria

- AC-8 holds: the Index row names the tool, the pinned count equals `len(WEAK_VERB_TOOLS)` at seven (the
  plan's "eight" was the stale claim corrected above), and
  `uv run python tools/check_tool_descriptions_sync.py` exits 0.

## Out of Scope

- The tool implementation and the `WEAK_VERB_TOOLS` entry (procedures `20261213-075927_02` and
  `20261213-075927_05`).
- Any `rules/toolchain.md` sentence or `rules/tool-gates.md` row for this tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read the catalog, add the row, and reconcile the count | Completed | 20261213-145909 | 20261213-145909 | row added in the Validation runner group after the run_tests_at_ref.py row, re-read at HEAD (234, not 235); prose count reconciled six to seven, the plan's seven-to-eight claim corrected |
| 2 | Run `check_tool_descriptions_sync.py`, the existing count test, and the validation gates | Completed | 20261213-145909 | 20261213-145909 | check_tool_descriptions_sync.py exit 0, the count test passes at seven, check_docs_quality.py exit 0, check_module_size.py exit 0, run_validation_gates.py exit 0 |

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
- **Requirement ID**: `REQ-008` (the catalog gains the tool row and the pinned weak-verb count matches
  `len(WEAK_VERB_TOOLS)`)
- **Source issue**: `issues/done/20261211-104228_testhost001_host-independent-tests.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261212-211633_testhost001_host-independent-tests.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-075927
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
