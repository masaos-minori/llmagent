## Goal
Call `find_issue_header_findings` for non-archived issues in both collection paths of `tools/check_workitem_structure.py` and document the findings in its module docstring (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the import of the new finder, the two issue branches, and the docstring paragraph on issue findings.
- Not in scope: other kinds, the `--archived-status` mode, and the output format.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 23 unchanged, 0 changed), so Step 3a re-verification was skipped.
- Both `collect_single_file_findings` and `collect_findings` already have an issue branch next to a non-archived branch for plans and procedures, and `_is_archived(doc_path)` identifies `<dir>/done/` documents.
- Existing issue fixtures in `tests/tools/test_check_workitem_structure.py` use `- **Generated at**: 20261117-000000` and temporary filenames without a timestamp prefix, so only the value format is checked for them; that module must keep passing (Plan unknown UNK-02, resolved by running it).
- The module is 17668 B against the 24576 B gate; the change adds a few lines.

## Design decisions
- Call the finder only when the document is not archived, in both paths, so a repository-wide scan with `--include-done` and a `--file` run over an archived issue report no header findings.

## Alternatives considered
Rejected: applying the rule to archived issues with a baseline (the legacy exceptions are numerous and old; the Plan scopes the rule to active issues).

## Implementation
### Target file
`tools/check_workitem_structure.py`

### Procedure
1. Add `find_issue_header_findings` to the `from tools._workitem_leftover_rules import (...)` block.
2. In `collect_single_file_findings`, inside `if kind == "issue":`, after the leftover call add `if not _is_archived(doc_path): findings.extend(find_issue_header_findings(doc_path, ROOT_DIR))`.
3. In `collect_findings`, inside `if kind == "issue":`, after the leftover call add the same guarded call.
4. Extend the module docstring paragraph on issues ("For an issue, plan, or procedure, it additionally reports ...") with the two header findings for non-archived issues.

### Method
- Use `Edit` calls on exact strings; keep the existing blocks' formatting (`ruff format` afterwards).
- Run `uv run ruff format` and `uv run ruff check --fix` on the module.

### Details
- After the change run `uv run python tools/check_workitem_structure.py` over the tree: it must print `No findings.` (all open issues pass); `--include-done` is not expected to be clean for other reasons and is not a gate here.
- Run `tests/tools/test_check_workitem_structure.py` and fix a fixture only as a Fallout amendment if it fails because of the new findings.

### Companion test files
- `tests/tools/test_check_workitem_structure.py`
  - Procedure: make the `_filled_issue` fixture a realistic issue: a `# ` title line first and a Traceability `Generated at` that equals the timestamp of the file name each test uses (the two failing tests, `test_filled_issue_has_no_leftover_and_exits_zero` and `test_braces_in_the_documents_own_content_are_not_reported`, write `issues/20260104-00000N_issue.md`); keep every other test unchanged. Added by a fallout amendment of the Plan (2026-12-02).
  - Validation: `uv run pytest tests/tools/test_check_workitem_structure.py -v` passes.

## Compatibility considerations
Stricter for active issues: a malformed header is now a finding; archived files are unaffected.

## Security considerations
N/A: read-only checker.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_workitem_issue_header.py tests/tools/test_check_workitem_structure.py -v`.
- `uv run ruff format --check tools/check_workitem_structure.py`; `uv run ruff check tools/check_workitem_structure.py`; `uv run mypy --no-namespace-packages tools`; `uv run bandit tools/check_workitem_structure.py -c pyproject.toml`.
- `uv run python tools/check_workitem_structure.py` (no findings).

## Completion criteria
- Both collection paths report the header findings for a non-archived issue and none for an archived one; the existing tests pass.

## Out of Scope
- The finder itself (row 3); the tests of the new findings (row 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-165447 | 20261202-165447 | Files: `tools/check_workitem_structure.py`; stale check clean |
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
- **Requirement ID**: `REQ-004` (checker wiring for non-archived issues)
- **Source issue**: issues/20261202-153146_pipeaudit002_issue-batch-generated-at.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154626_pipeaudit002_issue-batch-generated-at.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-161351
- **Related target files**: `tools/check_workitem_structure.py`, `tests/tools/test_check_workitem_structure.py`
