## Goal
Make `Alternatives Considered` an optional heading and add the approval record format check to the ADR structure checker (`REQ-005`, `REQ-003`, `REQ-009`; `Plan`: plans/20261209-171429_adrpolicy001_adr-retention-policy-revision.md)

## Scope
**Release unit**: adr-retention-cutover

## Assumptions
- Release unit adr-retention-cutover (Plan Phases 1 to 5): the Issue requires one commit, and Phase 1 alone fails `generate_adr_authority.py --check`. Run the static checks per row and the unit validation named in the last row of the unit (seq 12).
- Phase 1 of the Plan; first row. The module is 22025 B (gate 32768 B); the additions are about 2 KB, so no split row (Plan fallout check). `check_pending_approval_form` (complexity C, 11) is not changed.
- The format rules were probed over all 17 ADR files before the Plan: every one passes (Plan Step 3). Re-run the probe idea through the real checker after the edit: `uv run python tools/check_adr_structure.py` must exit 0 with no ADR edit.
- Only an ADR whose `## Status` value is `Accepted` is checked; `Proposed` and `Withdrawn` ADRs are not (Plan D2). `_status_value(doc.lines)` already returns that value.

## Design decisions
- The heading model gets one more tuple, `_OPTIONAL_HEADINGS` (new), so the single normative source still holds every heading; `_HEADING_ORDER` places the optional heading between `Rationale` and `Consequences` (Plan D1).
- The approval check reuses `_approval_record_lines` and the existing `Issue` shape; it adds one finding function and one registration in `collect_issues`, and changes no existing function's behavior (REQ-003: the pending-form and ledger checks stay untouched).

## Alternatives considered
Keep the heading in `_REQUIRED_HEADINGS` and add a skip set: rejected in Plan D1 (the generated mirror would still call it required). Require a dated, referenced record for every approval: rejected in Plan D2 (it fails the twelve grandfathered ADRs).

## Implementation
### Target file
`tools/check_adr_structure.py`

### Procedure
1. Remove `"Alternatives Considered"` from `_REQUIRED_HEADINGS` and add `_OPTIONAL_HEADINGS = ("Alternatives Considered",)` directly after it, with a comment that it is allowed only between `Rationale` and `Consequences`.
2. Rebuild `_HEADING_ORDER` so it is: the required headings before `Consequences`, then `_OPTIONAL_HEADINGS` (new), then the required headings from `Consequences` up to `Verification`, then `_CONDITIONAL_HEADINGS`, then the required headings from `Verification` on.
3. Leave `check_section_headings` unchanged: it already reads `_HEADING_ORDER` for allowed and ordered headings and `_REQUIRED_HEADINGS` for presence, so the optional heading is neither required nor out of place when absent.
4. Add `check_approval_record_format(docs)` (new) after `check_pending_approval_form` and call it from `collect_issues` after `check_status_values`.
5. Update the module docstring (the list of checks and check (c)) and the `--help` description so they name the optional heading and the approval record format check.

### Method
- `check_approval_record_format` (new): skip a file whose name does not match `_ADR_FILE_RE`; skip unless `_status_value` returns `Accepted`; when no line matches `_APPROVAL_RECORD_RE` report ERROR `Accepted ADR has no '### Approval Record' section` (line 0); otherwise read the bullets from `_approval_record_lines(doc)` with a regular expression `^- \*\*(Approved By|Approval Date|Approval Reference)\*\*:\s*(.*)$`.
- For each of the three keys: no bullet is ERROR `Approval Record has no '<key>' bullet` (line of the section heading); a value that is empty or a placeholder (case-insensitive `pending`, `tbd`, `todo`, `n/a`, a dash, an em dash) is ERROR `Approval Record '<key>' is a placeholder`; for `Approval Date` a value that does not start with `YYYY-MM-DD` or `Not recorded` is ERROR `Approval Record 'Approval Date' is neither YYYY-MM-DD nor 'Not recorded'`.
- Keep each helper under complexity C: one helper reads the bullets into a dictionary of `(line number, value)` lists, one helper validates a key; the finding function only loops.

### Details
- A record with several bullets of one key (ADR-003 states two records, each with its own bullets) is valid when every bullet passes; the check does not require exactly one.
- Compare the new finding text with `governance_04` section 10 (row 9) so the documented list and the messages agree.
- No change to `_LEDGER_*`, `check_pending_approval_form`, `check_reverse_references`, or the `DD-NN` rules.

### Companion test files
- `tests/tools/test_check_adr_structure.py`
  - Procedure: Import `_OPTIONAL_HEADINGS` (new) and `check_approval_record_format` (new). Add `class TestOptionalHeading` (new): a complete ADR built from `_REQUIRED_HEADINGS` without the optional heading passes; the same ADR with `## Alternatives Considered` inserted after `## Rationale` passes; the heading placed after `## Consequences` reports `out of order`; `_HEADING_ORDER` lists the optional heading between `Rationale` and `Consequences`. Add `class TestCheckApprovalRecordFormat` (new) with a helper that builds an ADR from `## Status`, `Accepted`, `### Approval Record`, and bullet lines: a dated record passes; a `Not recorded (...)` date passes; two bullet sets (ADR-003 style) pass; a missing `### Approval Record` heading, each missing key, a `pending`, `TBD`, and empty value, and a malformed date (`2026/12/01`, `yesterday`) each report ERROR; a `Proposed` and a `Withdrawn` ADR with no record are not checked; a non-ADR file name is ignored. Leave the pending-form, ledger, and `DD-NN` tests unchanged.
  - Validation: `uv run pytest tests/tools/test_check_adr_structure.py -v`; then `uv run python tools/check_adr_structure.py` exits 0 on the real ADRs.

## Compatibility considerations
Existing ADRs all carry `## Alternatives Considered` and a valid record, so they pass unchanged. The checker's exit code changes only for an Accepted ADR with a missing or malformed record, which none has today.

## Security considerations
N/A: the checker reads Markdown files and writes nothing.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_adr_structure.py -v`
- `uv run ruff format --check tools/check_adr_structure.py tests/tools/test_check_adr_structure.py` and `uv run ruff check tools/check_adr_structure.py tests/tools/test_check_adr_structure.py`; `uv run mypy --no-namespace-packages tools/check_adr_structure.py tests/tools/test_check_adr_structure.py`; `uv run bandit tools/check_adr_structure.py tests/tools/test_check_adr_structure.py -c pyproject.toml`
- `uv run python tools/check_adr_structure.py` exits 0 over every current ADR (AC-9); `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` reports no new violation; `uv run radon cc -n C tools/check_adr_structure.py` lists no new function above C.

## Completion criteria
- `Alternatives Considered` is optional and positioned between `Rationale` and `Consequences`; an ADR with and without it passes.
- A malformed or missing approval record of an Accepted ADR is reported as ERROR; all 17 current ADRs still pass; the new tests pass.

## Out of Scope
The generator and the mirror (rows 5 and 7); the preservation checker (row 3); any ADR body.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-173847 | 20261209-173948 | Step 2: stale check clean (not stale; sibling resolution ok); freshness unchanged; working tree clean at baseline ; Files: tools/check_adr_structure.py, tests/tools/test_check_adr_structure.py |
| 2 | Update the companion test file as described in Companion test files | Completed | 20261209-173948 | 20261209-173948 | TestOptionalHeading and TestCheckApprovalRecordFormat added (70 passed) |
| 3 | Run the static checks and the companion tests (`rules/toolchain.md`); the unit validation runs after seq 12 | Completed | 20261209-173948 | 20261209-175102 | release unit adr-retention-cutover static checks passed (ruff, mypy, bandit, radon C(12) new function, module size 26026 B, gates); awaiting the end-of-unit full run ; allowed red state (release unit): tests/tools/test_generate_adr_authority.py::test_live_docs_and_model_have_no_drift fails (governance_01 mirror drift) until seq 05 and 07 regenerate it; Step 5: N/A no docs/00_index.md task-scope row for the changed files ; end-of-unit run (release unit adr-retention-cutover): full suite 18672 passed, 1 unrelated pre-existing failure (tests/audit_store/test_maintenance_cli.py restore case; no audit_store file touched); five ADR checkers, generate_adr_authority.py --check, mypy (733 files), lint-imports, run_validation_gates.py pass; diff-cover N/A (changed Python files are under tools/ and tests/tools/, which --cov=scripts does not measure) |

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
- **Requirement ID**: `REQ-005`, `REQ-003`, `REQ-009`
- **Source issue**: issues/20261207-122928_adrpolicy001_adr-retention-policy-revision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-171429_adrpolicy001_adr-retention-policy-revision.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-172818
- **Related target files**: `tools/check_adr_structure.py`, `tests/tools/test_check_adr_structure.py`
