## Goal
Add `find_issue_header_findings` (new) to the leftover rules module: report `first-line-not-heading` and `generated-at-invalid` for an issue document (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one new finder, three small module-level patterns, and the module docstring sentence.
- Not in scope: the existing leftover finders and their behavior.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 23 unchanged, 0 changed), so Step 3a re-verification was skipped.
- All 39 open issues pass both findings and `issues/done/` has legacy exceptions, so the checker (row 4) applies the finder to non-archived issues only; the finder itself does not look at the directory.
- The unknown and risk follow-up templates use an unbolded `- Generated at:` line, so a document without the bold bullet is not reported for `generated-at-invalid`; the first-line rule applies to every issue-kind document.
- The module is 6042 B against the 24576 B gate; the finder adds well under 1.5 KB.

## Design decisions
- Follow the existing finder shape: `(doc_path: Path, root: Path) -> list[dict[str, str]]` with `category`, `file`, `detail`, and the same `rel_path` computation.
- Compare the value with the filename timestamp only when the filename begins with `YYYYMMDD-HHmmss_`; otherwise check the value format alone.

## Alternatives considered
Rejected: validating inside `tools/check_workitem_structure.py` (the module is 17668 B and the finders already live here).

## Implementation
### Target file
`tools/_workitem_leftover_rules.py`

### Procedure
1. Add the patterns `_TIMESTAMP_RE` (new) for `\d{8}-\d{6}`, `_GENERATED_AT_BULLET_RE` (new) for `^- \*\*Generated at\*\*: (.*)$`, and `_FILENAME_TIMESTAMP_RE` (new) for `^(\d{8}-\d{6})_`.
2. Add `find_issue_header_findings` (new) taking the document path and the repository root: read the text; if the first line does not start with `# ` report category `first-line-not-heading` with the line (cut to 80 characters); find the bullet with a multiline search; when found, report `generated-at-invalid` if the value is not a timestamp, or if the filename carries a timestamp that differs from the value.
3. Extend the module docstring with a sentence on the header rule for active issues (what is reported and that archived files are skipped by the caller).

### Method
- Strip the value before matching; use `Path.name` for the filename pattern; return an empty list for a clean header.
- Keep the function small and typed; no `print`; comments in English.
- Run `uv run ruff format` and `uv run ruff check --fix` on the module.

### Details
- Detail strings: `first line is not a heading: <text>`, `Traceability Generated at is not a timestamp: <value>`, `Traceability Generated at <value> differs from the filename timestamp <prefix>`.
- Tests are written in the document for `tests/tools/test_workitem_issue_header.py` (the module covers the finder and its wiring together); this document's test step is satisfied by that document.

## Compatibility considerations
N/A: an additional finder; existing finders are untouched and nothing calls the new one until row 4.

## Security considerations
N/A: read-only text checks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_workitem_issue_header.py -v` (written by the test-module document).
- `uv run ruff format --check tools/_workitem_leftover_rules.py`; `uv run ruff check tools/_workitem_leftover_rules.py`; `uv run mypy --no-namespace-packages tools`; `uv run bandit tools/_workitem_leftover_rules.py -c pyproject.toml`.

## Completion criteria
- The finder returns the two findings for a bad header and nothing for a good one; static checks pass.

## Out of Scope
- Wiring into the checker (row 4); applying the finder to archived files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-165447 | 20261202-165447 | Files: `tools/_workitem_leftover_rules.py`; stale check clean |
| 2 | Add or update tests per Validation plan | Completed | 20261202-165447 | 20261202-165447 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-165447 | 20261202-165447 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-003` (issue header findings)
- **Source issue**: issues/20261202-153146_pipeaudit002_issue-batch-generated-at.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154626_pipeaudit002_issue-batch-generated-at.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-161351
- **Related target files**: `tools/_workitem_leftover_rules.py`
