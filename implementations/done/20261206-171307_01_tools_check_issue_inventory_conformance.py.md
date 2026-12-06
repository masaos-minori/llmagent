# Implementation Procedure: add Part 5 (ADR Approval Ledger) checks to the inventory conformance checker

## Goal

Give `tools/check_issue_inventory_conformance.py` coverage of Part 5 of
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`: field completeness
(REQ-001, six named fields and heading match), duplicate `AAL` IDs (REQ-002), ascending ID
order (REQ-003), and the entry-side half of approved-but-active (REQ-004, recorded Approver
or Date), all at `ERROR` severity.

## Scope
**Release unit**: N/A: not part of a release unit

Modify only `tools/check_issue_inventory_conformance.py` plus its companion test file. The
cross-file half of REQ-004 (approval recorded in the ADR's `### Approval Record`) belongs to
the sibling procedure for `tools/check_adr_structure.py` (seq 03). CI integration is already
in place through the governance CI job
(`.github/workflows/governance-docs-consistency.yml`, lines 14/31/64); `rules/tool-gates.md`
has no row for this checker and no pre-commit hook runs it, so no gate or CI change here
(Step 3a finding, 2026-12-06).

## Assumptions

- New findings are `ERROR` (Blocking), per the Plan's Assumptions; existing `Warning`-level
  classes are not changed.
- The live Part 5 content passes every new check today (verified in the Plan's Step 2), and
  the live run's pre-existing `MCP-003` ERROR (exit 1) is not this procedure's regression.
- `tools/_docs_consistency_lib.py` (`Issue`, `report_and_exit`) and `tools/_docs_markdown.py`
  (`DocFile`) remain sufficient; no shared-base change.

## Design decisions

- Part 5 parsing lands in a new function `parse_ledger_entries` (new) scoped to the
  `## Part 5` section; `parse_entries` keeps its Parts 1–4 part tracking unchanged, so
  existing check functions see no `Entry` behavior change.
- One check function per violation class keeps each function small. Measured radon maximum is
  C(20) at `parse_entries` and `check_referential_integrity`; `check_vocabulary` is C(11)
  (`radon cc -s -n C`, 2026-12-06, correcting the previously recorded C(11) maximum). The four
  new functions must stay at grade B or lower so this procedure adds no new C-grade function.
- The docstring's validation list is the checker's normative coverage statement — it gains
  a Part 5 item naming the four new checks.
- REQ-004's entry-side rule applies to Active Items entries only, and `Entry` has no
  subsection field, so the Active Items scope is enforced in `parse_ledger_entries` (new): it
  returns Part 5 entries found after the `### Active Items` heading, leaving `Entry` unchanged.

## Alternatives considered

- Extending `check_template_field_count` with a Part 5 field set — rejected: that check
  compares per-part field counts, while REQ-001 requires named fields plus a heading-value
  match, and adding `Part 5` to its part mapping would change existing Part 1–4 semantics
  (see the Plan's Design section, D1).

## Implementation
### Target file
`tools/check_issue_inventory_conformance.py`

### Procedure

1. Add `parse_ledger_entries` (new): parse entry headings (`#### AAL-NNN`) inside the Part 5
   section, restricted to entries after its `### Active Items` heading, into entry id, field
   name/value map, and line numbers, reusing the `Entry` dataclass with `part="Part 5"`.
2. Add four `ERROR` check functions, each taking the `DocFile` and returning `list[Issue]`:
   `check_ledger_fields` (new) for REQ-001, `check_ledger_duplicate_ids` (new) for REQ-002,
   `check_ledger_order` (new) for REQ-003, and `check_ledger_approved_active` (new) for the
   Approver/Date half of REQ-004.
3. Wire the four calls into `main()`'s check chain and add the Part 5 item to the docstring's
   validation list.

### Method

- REQ-001: every Part 5 entry must carry the six field bullets (ID, ADR, Decision, Approver,
  Date, Scope) and the ID field value must equal the heading id, matching `AAL-NNN`
  (three digits).
- REQ-002: no `AAL` heading id may appear twice across Part 5 entries.
- REQ-003: heading ids within Active Items must strictly ascend in document order.
- REQ-004 (entry-side): an Active Items entry whose Approver or Date field bullet is recorded
  (value other than `Not recorded`) is flagged — the policy's removal condition already holds,
  so the entry should have been removed.

### Details

- `Issue` findings use the Part 5 entry heading line number, `file=GOVERNANCE_DOC_NAME`, and
  messages naming the entry id, matching the existing check functions' message style.
- No change to `_ALLOWED_STATUS_BY_PART`, `FIELD_BULLET_RE`, or `HEADING_RE` — reuse them.

### Companion test files

- `tests/tools/test_check_issue_inventory_conformance.py`
  - Procedure: add a valid Part 5 fixture and one invalid fixture per new check class (one
    violation per fixture, existing `tmp_path` pattern; REQ-006), plus a live-document test
    asserting the four new checks report nothing on the live governance document (AC-06). The
    live-document assertion follows the existing precedent at
    `TestStatusValues.test_live_governance_document_is_clean` (line 500); `TestGovernanceDocPathIntegration`
    only resolves `GOVERNANCE_DOC_PATH` on disk, so it does not cover content. The file has no
    Part 5 fixture today.
  - Validation: `uv run pytest tests/tools/test_check_issue_inventory_conformance.py`; the
    live checker run must show no new Part 5 finding (the pre-existing `MCP-003` ERROR stays).

## Compatibility considerations

- No public API or shared-constant change; consumers are the CI governance CI job, the
  `rules/tool-gates.md` tool row, and the existing tests. `tests/tools/test_run_validation_gates.py`'s
  pinned gates mapping must stay unchanged.
- `tools/TOOL_DESCRIPTIONS.md` row sync: the row for this checker is updated by the sibling
  procedure (seq 06). `check_tool_descriptions_sync.py` compares tool names against the live
  `tools/` directory (plus naming convention and config references); it does not compare
  docstring text with the row, so the docstring/row wording match is a project convention, not
  an enforced check (Step 3a finding).
- Module size: 21436 B now; growth must stay below the 32768 B `tools/` gate (the module is not
  in `tools/check_module_size_tools_baseline.txt`).
- `def main() -> None` with `sys.exit(...)` at `tools/check_issue_inventory_conformance.py:531`
  deviates from `tools/TOOL_DESCRIPTIONS.md`'s `main(argv) -> int` convention. Pre-existing; this
  procedure only extends the check chain inside it and does not change the signature.

## Security considerations

- N/A: read-only documentation checker over repository markdown; no input outside the repo,
  no persistence, no network.

## Rollback considerations

- N/A: revert the commit; no data or contract to migrate.

## Validation plan

| Step | Command | Expected outcome |
|---|---|---|
| Tool gates | `uv run ruff format tools/check_issue_inventory_conformance.py`; `uv run ruff check tools/check_issue_inventory_conformance.py --fix`; `uv run mypy tools/check_issue_inventory_conformance.py`; `uv run bandit -c pyproject.toml tools/check_issue_inventory_conformance.py` | Clean |
| Targeted tests | `uv run pytest tests/tools/test_check_issue_inventory_conformance.py` | New fixtures pass per class; existing tests green |
| Impact-based run | `uv run pytest tests/tools/ -q`; `uv run python tools/check_test_taxonomy.py` | All green |
| Complexity and size | `uv run radon cc tools/check_issue_inventory_conformance.py -s -n C`; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | No new C-grade function (baseline: C(20) at `parse_entries`/`check_referential_integrity`); module stays below the 32768 B `tools/` gate and is not in either baseline |
| Live smoke run | `uv run python tools/check_issue_inventory_conformance.py` | No new Part 5 finding; the pre-existing `MCP-003` ERROR is unchanged |

## Completion criteria

- Each of the four check classes has a valid and an invalid fixture that pass.
- The live Part 5 content produces no finding from the new checks (AC-01–AC-04 fixtures
  demonstrate the exit-1 `ERROR` behavior per class).
- Static gates and the targeted test run are clean; the tool-description row update (seq 06)
  keeps `check_tool_descriptions_sync.py` green.

## Out of Scope

- Changing `governance_03` content (ledger entries), including `MCP-003` remediation.
- The ADR-side half of REQ-004 (seq 03); documentation and tool-row updates (seq 05, seq 06).
- New tool creation; CI file changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `parse_ledger_entries` (new), four Part 5 ERROR check functions, `main()` wiring, and the docstring entry | Completed | 20261206-180432 | 20261206-181132 | code and tests landed; targeted tests 42 passed |
| 2 | Add companion fixtures per check class plus the live-document test | Completed | — | 20261206-181132 | fixtures per check class plus live-document test |
| 3 | Run the tool gates and targeted/impact-based test sequence | Completed | — | 20261206-184426 | as recorded earlier; end-of-batch run confirms it - full suite 17637 passed with 1 pre-existing unrelated failure (tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_memory_commands_in_registry), diff-cover 95% at --fail-under=90 pass; one test added afterwards (test_heading_that_is_not_an_aal_id_is_skipped) covers the order check's non-AAL skip branch |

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
- **Requirement ID**: REQ-001 (six-field completeness), REQ-002 (duplicate IDs), REQ-003 (ascending order), REQ-004 (entry-side approved-but-active); companion fixtures for REQ-006 (test fixtures per class)
- **Source issue**: issues/done/20261127-085939_amem011_approval-ledger-checks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261206-164638_amem011_approval-ledger-checks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-171307
- **Related target files**: `tools/check_issue_inventory_conformance.py`, `tests/tools/test_check_issue_inventory_conformance.py`
