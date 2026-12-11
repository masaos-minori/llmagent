## Goal
Wire the shared slug finding builder into the structure checker so a non-archived `issues/` filename outside the rule is reported (REQ-004 defines what is reported and excluded, REQ-005 keeps this file under the size gate).

## Scope
**Release unit**: checker-slug-finding

`tools/check_workitem_structure.py` only.

## Assumptions
- `tools/_workitem_slug_rules.py` exports `find_filename_slug_findings`, returning finding dicts already shaped `category`, `file`, `detail`; procedure 02 has a lower sequence number.
- The `kind == "issue"` and `not _is_archived(doc_path)` guard already exists in both collection paths (lines 280-283 and 306-311), so the new rule joins it instead of defining its own scope test.
- Size measured in Plan Step 3: 18183 bytes, headroom 14585 bytes against the 32768-byte gate, no row in `tools/check_module_size_tools_baseline.txt`.
- The fixtures of procedure 04 already express the reported and excluded names.

## Design decisions
- Call the shared builder from both collection paths rather than adding a third path: `collect_single_file_findings` (lines 274-291) serves `--file` and `collect_findings` (lines 300-321) serves the directory scan, and the rule must behave identically in both.
- Reuse the existing guard pair instead of re-deriving the archive decision here, so `issues/done/` stays excluded through the single `_is_archived` helper.

## Alternatives considered
- Implement the filename rule inline in this file — rejected: REQ-005 forbids adding the finding body here, and it would recreate the divergence the shared module removes (REQ-003).

## Implementation
### Target file
`tools/check_workitem_structure.py`

### Procedure
1. Add one import to the `tools._workitem_*` import block (lines 84-106): `from tools._workitem_slug_rules import find_filename_slug_findings` (new), ordered so ruff's `I` rules stay satisfied.
2. In `collect_single_file_findings`, inside the existing `if kind == "issue":` block, extend the findings inside the same `if not _is_archived(doc_path):` branch that runs `find_issue_header_findings` (lines 280-283).
3. In `collect_findings`, do the same inside its `if kind == "issue":` / `if not _is_archived(doc_path):` branch (lines 306-311), passing `ROOT_DIR` as the sibling rules do.
4. Add the filename rule to the module docstring's rule list (lines 5-66) and name the `filename-slug` category in the parser `description=` block (lines 352-366), which is where the other category names are listed.

### Method
- Two one-line `findings.extend(...)` calls plus the import; the finding body stays in the shared module.
- No change to `discover_documents`, `infer_kind`, the exit-code logic, the JSON/CSV output formatting, or the `--archived-status` mode.

### Details
- `--include-done` still does not report these names: the guard is `_is_archived`, not the scan selection, so archived documents stay excluded in both modes (REQ-004).
- Companion names never reach the new call because `companion_kind` resolves them to their own kinds before the `issue` branch runs.

## Compatibility considerations
- The four subprocess callers (`tools/finalize_procedures.py`, `tools/generate_repeated_procedures.py`, `tools/check_procedure_batch.py`, `tools/amend_plan.py`) always pass `--file` on a procedure document, so `kind` is `implementation` and the new branch never runs (Plan Design, dependency graphing).
- Corpus behavior is unchanged today: all 14 active `issues/` slugs satisfy the rule, so `uv run python tools/check_workitem_structure.py` keeps exiting 0 (`AC-4`); the 1029 non-compliant archived slugs stay unread by this rule.
- No finding category is removed or renamed, and no caller parses the category list.

## Security considerations
N/A: filename string inspection only; the path is already resolved by the checker's own document discovery.

## Rollback considerations
N/A: revert the commit; removing the two calls and the import restores the previous finding set.

## Validation plan
`uv run pytest tests/tools/test_check_workitem_structure.py -q`; `uv run python tools/check_workitem_structure.py` (live corpus, must exit 0); `wc -c tools/check_workitem_structure.py` and `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`; then the full `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `--file` on a dotted-slug or five-word-slug name under `issues/` reports `filename-slug` naming the path, and the archived, compliant, companion, and no-id-segment names report nothing (`AC-3`).
- The live corpus run exits 0 with the new rule active (`AC-4`).
- The file stays below 32768 bytes with an unmodified baseline (`AC-5`).
- The procedure 04 fixtures pass and no pre-existing fixture in that module changed meaning (`AC-6`).

## Out of Scope
- `tests/tools/test_check_workitem_structure.py` (procedure 04) and `tools/_workitem_slug_rules.py` (procedure 02).
- `tools/TOOL_DESCRIPTIONS.md` (procedure 06).
- `skills/issue-creator/SKILL.md` and `tools/check_module_size_tools_baseline.txt`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Import the shared builder and call it from both collection paths | Completed | 20261211-183544 | 20261211-183544 | Files: tools/check_workitem_structure.py |
| 2 | Name the new category in the module docstring and the parser description | Completed | 20261211-183544 | 20261211-183544 | Files: tools/check_workitem_structure.py |
| 3 | Run the module tests, the live-corpus check, and the tools size gate | Completed | 20261211-183544 | 20261211-183544 | Files: tools/check_workitem_structure.py wc -c: 18183 -> 18637 (+454 B, headroom 14131), size gate Pass, baseline untouched; module 111 passed; live corpus exit 0; ruff+mypy+lint-imports Pass |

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
- **Requirement ID**: `REQ-004` (report the bad slug, exclude the four name classes), `REQ-005` (stay under the size gate)
- **Source issue**: issues/20261211-104220_toolslug001_validate-issue-filename-slugs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-171702_toolslug001_validate-issue-filename-slugs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-173605
- **Related target files**: `tools/check_workitem_structure.py`
