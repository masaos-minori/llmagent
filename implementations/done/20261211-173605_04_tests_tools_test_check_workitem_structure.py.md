## Goal
Add the checker-side filename fixtures that pin the `filename-slug` rule and its exclusions, so they fail now and pass only after the checker wiring lands (REQ-004 defines the reported and excluded names, REQ-006 requires a failing fixture per new behavior).

## Scope
**Release unit**: checker-slug-finding

Fixtures in `tests/tools/test_check_workitem_structure.py` only.

## Assumptions
- The module writes documents with `_write(dir_path, filename, content)` (line 59) under the `issue_root` fixture (line 442), which installs the real templates and repoints `cwis.ROOT_DIR` at `tmp_path`.
- `_filled_issue(timestamp)` (line 431) produces a filled Issue whose content produces no finding and whose Traceability `Generated at` equals the filename timestamp, so a fixture's finding list isolates the filename rule.
- The module's 26 timestamped fixture names are all `20260104-000000_issue.md`-shaped (no id segment), so none gains a finding (measured in Plan Step 3).
- The shared builder `find_filename_slug_findings` exists by then: procedure 02 has a lower sequence number.

## Design decisions
- Assert the full finding list (`[f["category"] for f in findings] == ["filename-slug"]`) rather than membership, so the exclusions are proven by the same fixture that proves the report.
- Drive the archived exclusion through `cwis.main(["--file", ...])` on a name under `issues/done/`, which is how the checker's own `_is_archived` guard decides.
- Reuse `_filled_issue` instead of writing minimal bodies, so no fixture accidentally asserts a content finding.

## Alternatives considered
N/A: the Plan fixed the fixture set (Plan `## Tests`, REQ-004 row).

## Implementation
### Target file
`tests/tools/test_check_workitem_structure.py`

### Procedure
1. Add a dotted-slug fixture: `_write(issue_root, "20261211-000000_gate001_bad.slug.md", _filled_issue("20261211-000000"))`; assert one `filename-slug` finding whose `file` is `issues/20261211-000000_gate001_bad.slug.md`, and `cwis.main(["--file", str(doc)]) == 1`.
2. Add a five-word fixture: `20261211-000000_gate001_one_two_three_four_five.md`; same assertions (the slug exceeds the four-word cap).
3. Add the archived counterparts under `issue_root / "done"` with the same two names; assert `collect_single_file_findings` returns no `filename-slug` finding and `cwis.main(["--file", ...]) == 0`.
4. Add a compliant three-part name: `20261211-000000_gate001_fix-the-thing.md`; assert no finding and exit 0.
5. Add an `unknowns` companion name: `20261211-000000_unknowns.md` written with `_skeleton("unknowns-issue.md")`; assert no `filename-slug` finding (the companion kind resolves first).
6. Add one assertion that the module's existing `20261211-0000NN_issue.md`-shaped names produce no `filename-slug` finding.
7. Leave every existing fixture and assertion unchanged (REQ-006).

### Method
- Fixture timestamps are the same in the filename and in `_filled_issue`, so the `generated-at-invalid` and `first-line-not-heading` rules stay silent and the finding list isolates the new category.
- Report tests use both `cwis.collect_single_file_findings` and the `--file` CLI path, matching the two collection paths procedure 05 wires.

### Details
- The dotted slug fails the charset half of `[a-z0-9]+(?:[_-][a-z0-9]+){0,3}`; the five-word slug fails the count half, so the pair covers both halves of the rule.
- `test_ordinary_issue_named_like_a_companion_is_still_an_issue` (line 1069) writes `20261125-091717_gate001_unknowns.md`: its slug is one compliant word, so its existing assertions must keep passing unchanged.
- The companion name in step 5 never reaches the `issue` kind because `companion_kind` resolves it first (`tools/_workitem_companion_kinds.py`).

## Compatibility considerations
- Only new fixtures are added; no existing `len(findings)`, `detail` list, or exit-code assertion is edited, and the 26 existing timestamped names are outside the new rule by the id-segment condition.
- The fixtures are local to `tmp_path`, so the live `issues/` corpus is untouched and `AC-4`'s corpus run stays a separate check.

## Security considerations
N/A: test fixtures over filenames and template bodies only.

## Rollback considerations
N/A: revert the commit; the fixtures are additive.

## Validation plan
`uv run pytest tests/tools/test_check_workitem_structure.py -q` (expected red until the checker-slug-finding unit completes); `uv run python tools/check_workitem_structure.py` on the live corpus (must stay exit 0); `uv run python tools/check_workitem_structure.py --file implementations/20261211-173605_04_tests_tools_test_check_workitem_structure.py.md`.

## Completion criteria
- The dotted-slug and five-word fixtures report `filename-slug` naming the file, and the archived, compliant, companion, and no-id-segment names report none (`REQ-004`, `AC-3`, `AC-4`).
- The two reported-name fixtures fail against the pre-change checker and pass after procedure 05 lands (`AC-6`); the exclusion fixtures hold in both states, so they pin the boundary rather than fail first (verification correction: a pre-change checker reports no category at all).
- `uv run pytest tests/tools/ -q` reports no failure in the untouched fixtures of this module.

## Out of Scope
- `tools/check_workitem_structure.py` and `tools/_workitem_slug_rules.py` (procedures 05 and 02).
- The live `issues/` and `issues/done/` corpora: no fixture renames or touches a real document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the reported-name fixtures (dotted slug, five-word slug) | Completed | 20261211-182846 | 20261211-182846 | Files: tests/tools/test_check_workitem_structure.py |
| 2 | Add the exclusion fixtures (archived, compliant, companion, no id segment) | Completed | 20261211-182846 | 20261211-182846 | Files: tests/tools/test_check_workitem_structure.py |
| 3 | Run the module tests and the live-corpus checker run | Completed | 20261211-182847 | 20261211-183543 | module run: 2 failed / 109 passed; the 2 failures are the reported-name fixtures, allowed red until procedure 05; live-corpus check_workitem_structure.py exit 0; awaiting end-of-batch full suite after unit wiring: module 111 passed; unit-end full suite: 19281 passed, 1 skipped; diff-cover: no scripts/ diff lines (N/A) |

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
- **Requirement ID**: `REQ-004` (report the bad slug, exclude the four name classes), `REQ-006` (failing fixture per behavior)
- **Source issue**: issues/20261211-104220_toolslug001_validate-issue-filename-slugs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-171702_toolslug001_validate-issue-filename-slugs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-173605
- **Related target files**: `tests/tools/test_check_workitem_structure.py`
