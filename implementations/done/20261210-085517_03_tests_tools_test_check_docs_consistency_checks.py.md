## Goal

Add fixtures that pin the widened removed-document-name pattern and the narrowed historical exemption, including the two false-positive shapes the Plan deliberately excludes, so a later relaxation of either rule fails a test (`REQ-002`; `AC-002`).

## Scope
**Release unit**: N/A: not part of a release unit

One test file: `tests/tools/test_check_docs_consistency_checks.py`. It adds a section for the `removedfiles` rule; the rule itself is implemented in Plan row 1.

## Assumptions

- Verified 20261210: `tests/tools/test_check_docs_consistency_checks.py` defines 12 test functions and imports `tools.check_docs_consistency` as `cdc` with a `_docs_tree` helper at line 143 that writes one `doc.md` into a domain subfolder under `tmp_path/docs`; the existing `removedfiles` fixtures live in `tests/tools/test_check_agent_docs_consistency.py::TestCheckRemovedFileReferences` and are not modified by this Plan.
- Verified 20261210: `cdc.main` accepts `--docs-dir`, which the fixtures at lines 151-169 use; the new fixtures use the same end-to-end path so they exercise the exemption through the real checker, and unit-level calls to `check_removed_file_references` where a sentence pair must be judged in isolation.
- Verified 20261210: no `docs/` line names a nonexistent documentation basename today (the scoped pattern reports 0 findings over the live tree), so a fixture that reports an issue must build its own `tmp_path` tree; the live corpus is used only for the exemption guard.
- Verified 20261210: the four live `docs/` lines that name a retired Memory identifier keep an in-sentence marker after `resolved` is dropped, which is what the corpus guard asserts.
- `pyproject.toml` line 151 registers `repo_scan` for whole-repository scans; the corpus guard carries that marker so CI runs it and local iteration can deselect it.

## Design decisions

- Two fixture layers: end-to-end runs through `cdc.main` prove the shipped rule (message text, severity, exit behavior), and direct `check_removed_file_references` calls prove the per-match semantics that an end-to-end run cannot isolate (two names on one line, sentence boundary behavior).
- The fixtures name the shapes, not the implementation: `retired` versus `resolved`, area-prefixed versus two-digit basename, marker inside versus outside the sentence. A rename inside Plan row 1 cannot break them.
- A guard against the opposite direction is included: root-level names (`routing.md`) and work-item filenames must not be flagged, because the Plan scoped the pattern rather than widening it to any `.md` basename.
- The corpus guard is a `repo_scan` test asserting the four known live lines stay exempt through `is_historical_line`, rather than a snapshot of the whole tree, so it fails only when the exemption rule, not the corpus, changes.

## Alternatives considered

- Extend `tests/tools/test_check_agent_docs_consistency.py::TestCheckRemovedFileReferences` instead: rejected, the Plan's frozen table names `tests/tools/test_check_docs_consistency_checks.py` as the test row, and the agent-domain file is a domain-specific suite.
- One parametrized fixture table covering every sentence case: rejected for the two-name-per-line and boundary cases, which need distinct assertion shapes (issue count and line number), and kept separate where a shared table is clearer.

## Implementation
### Target file
`tests/tools/test_check_docs_consistency_checks.py`

### Procedure
- Import `check_removed_file_references` and `is_historical_line` from `tools._docs_consistency_lib`; `tools/_docs_consistency_lib.py` line 179 defines `check_removed_file_references(docs_dir: Path, files: list[DocFile])`, and the function builds its existence set by walking `docs_dir`, so every fixture needs a real docs tree: reuse the existing `_docs_tree` helper at line 143 of the target file for the tree, and build the matching `DocFile` with `_mk_file` at line 22, which expresses any single line, including a two-name line.
- Add `test_area_prefixed_removed_basename_is_reported` (new): a `tmp_path` docs tree whose page contains the sentence `See agent_11_99_gone.md for the earlier split.` with the basename inline-quoted in backticks; assert one `ERROR` whose message names that basename.
- Add `test_two_digit_removed_basename_is_still_reported` (new): the legacy shape `05_gone.md`, inline-quoted; assert one `ERROR`. This fixture passes before and after Plan row 1 and exists to catch a later narrowing.
- Add `test_existing_basename_mention_is_not_reported` (new): create the named page in the fixture tree and reference it; assert no issue.
- Add `test_same_sentence_historical_marker_is_exempt` (new): the sentence `agent_11_99_gone.md is historical record of the retired page.`, inline-quoted basename first; assert no issue.
- Add `test_incidental_marker_in_another_sentence_is_reported` (new): two sentences on one line, `Use agent_11_99_gone.md.` then `The issue is resolved.`; assert one `ERROR` on that line. This is the `AC-002` case.
- Add `test_retired_is_a_marker_and_resolved_is_not` (new): one tree with two pages, one exempted by `retired`, one carrying only `resolved`; assert exactly one issue and that it names the `resolved` page.
- Add `test_two_names_on_one_line_are_judged_separately` (new): one line naming an exempted retired page and a stale page; assert exactly one issue and that the exempted name is not among the reported names.
- Add `test_root_level_markdown_name_is_not_reported` (new) and `test_work_item_filename_is_not_reported` (new): lines citing `routing.md` and a `{timestamp}_{id}_{slug}.md` work-item name; assert no issue. These pin the scoping decision.
- Add `test_protected_docs_lines_stay_exempt` (new), marked `@pytest.mark.repo_scan`: read the four live lines by path and line number - `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md` and `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` - and assert `is_historical_line` accepts each.
- Keep every existing test in the file unchanged, including the `_NEW_DOMAINS` parametrized pair at lines 151-169.

### Method
- Append a `# removed doc-name rule` section after the existing domain tests, with one helper `_removed_name_issues(tmp_path, lines)` (new) that writes the tree and returns `check_removed_file_references` results, plus one end-to-end test that calls `cdc.main(["--domain", "agent", "--docs-dir", ...])` and asserts the printed `ERROR` line.
- Write the fixtures before Plan row 1 is implemented, confirm the intended failures, then re-run after it.

### Details
- The end-to-end test asserts on the message substring `reference to removed/nonexistent doc file`, which Plan row 1 promises to keep stable; if the message changes, that is a coordinated change between the two procedures and `tools/TOOL_DESCRIPTIONS.md` (Plan row 4).
- `_mk_file` at line 22 builds a `DocFile` from lines only, so the fixture tree must also create the docs directory for the "existing basename accepted" case, because the existence set is built from `docs_dir.rglob("*.md")`.
- Sentence-boundary fixtures use ASCII terminators; the Japanese markers `削除済み` and `旧` stay covered by the existing `tests/tools/test_check_agent_docs_consistency.py::TestCheckRemovedFileReferences::test_historical_marker_line_skipped` fixture rather than duplicated here.
- The corpus guard names the four lines explicitly with a comment pointing at the Plan's UNK-02 resolution, so a future reader can tell why those specific paths are pinned.

## Compatibility considerations

- The fixtures depend on Plan row 1 landing in the same commit series; run them in the order given in the Method, and record the pre-change failures as evidence for `AC-002` rather than as test breakage.
- `tests/tools/test_removed_memory_surface_scan.py` also exercises `is_historical_line` (its `test_docs_scan_reports_a_live_line_and_exempts_a_historical_one` fixture at line 219 uses `historical record`), and stays unchanged and green.
- No conftest, marker or fixture-scope change: `repo_scan` is already registered at `pyproject.toml` line 151.

## Security considerations

- N/A: test-only file that writes under `pytest` `tmp_path` and reads four repository docs lines.

## Rollback considerations

- Revert this file alone (`git checkout -- tests/tools/test_check_docs_consistency_checks.py`). If Plan row 1 is kept, the suite still passes; if both are reverted, revert them together so the suite and the rule stay consistent.

## Validation plan

- `uv run pytest tests/tools/test_check_docs_consistency_checks.py -v` exits 0 after Plan row 1, and the `AC-002` and per-match fixtures fail before it, with the failure output recorded.
- `uv run pytest tests/tools/test_check_agent_docs_consistency.py tests/tools/test_check_docs_consistency_port.py tests/tools/test_removed_memory_surface_scan.py -m ""` exits 0.
- `uv run pytest -m repo_scan tests/tools/test_check_docs_consistency_checks.py` exits 0, proving the corpus guard runs in the CI selection.
- `uv run ruff format`, `uv run ruff check` and `uv run mypy` on the file report no findings.

## Completion criteria

- A nonexistent area-prefixed basename and a nonexistent two-digit basename are both reported; an existing basename is not.
- A same-sentence `retired`, `historical`, `removed` or `legacy` marker exempts the mention; a `resolved` marker in another sentence does not.
- `routing.md` and a work-item filename are not reported, and the four protected live `docs/` lines stay exempt under `is_historical_line`.
- Every cited command exits 0, and the pre-change failures of the new fixtures are recorded as evidence.

## Out of Scope

- The rule implementation and the sentence-scoping helper (Plan row 1).
- `tests/tools/test_check_agent_docs_consistency.py` and `tests/tools/test_removed_memory_surface_scan.py`, both read-only here.
- Changing `check_removed_file_references` message text or severity.
- `tools/TOOL_DESCRIPTIONS.md` (Plan row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the fixtures and record their failures against the current rule | Completed | 20261210-124940 | 20261210-124940 | evidence for AC-002: 5 failed, 22 passed against the pre-change rule at 20261210-124940; cited helper positions are pre-change ("_mk_file" line 22, "_docs_tree" line 143; lines 29 and 150 after the edit) |
| 2 | Re-run after Plan row 1 lands and confirm all pass | Completed | 20261210-125855 | 20261210-125855 | all 66 tests in the four files pass after Plan row 1 lands; the five recorded pre-change failures are the AC-002 evidence |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-125855 | 20261210-125855 | ruff format and check, mypy and bandit clean, repo_scan selection runs 3 passed 30 deselected, eight domain runs exit 0 |
| 4 | Report the recorded pre-change failures and the final exit codes | Completed | 20261210-132847 | 20261210-132847 | 66 tests pass in the four files after Plan row 1 lands; repo_scan selection 3 passed 30 deselected; eight domain runs exit 0; ruff format and check, mypy clean; batch end: full suite 19083 passed 14 skipped, diff-cover gate pass |

### Verification Findings
- (confirmed) dependency gate 20261210-122718: the Plan is `Ready` and not `Gated`; structure and stale-reference checks pass for this document.
- (confirmed) the file holds 12 test functions today, `_mk_file` sits at line 22, `_docs_tree` at line 143, and the `cdc.main(["--domain", domain, "--docs-dir", str(docs)])` end-to-end shape at lines 151-169 is the pattern the new end-to-end fixture copies.
- (corrected) the Procedure now names `_docs_tree` at target-file line 143 as the tree builder alongside `_mk_file`: `tools/_docs_consistency_lib.py` line 179 builds its existence set by walking the `docs_dir` it is given, which `_mk_file` alone cannot supply.
- (confirmed) exactly four fixtures fail against the pre-change rule and their failure output is the `AC-002` evidence: `test_area_prefixed_removed_basename_is_reported` (new), `test_incidental_marker_in_another_sentence_is_reported` (new), `test_retired_is_a_marker_and_resolved_is_not` (new) and `test_two_names_on_one_line_are_judged_separately` (new). `test_same_sentence_historical_marker_is_exempt` (new) passes before and after, because the whole-line skip already exempts it, so it is the regression guard rather than the reproduction.
- (confirmed) `test_root_level_markdown_name_is_not_reported` (new) and `test_work_item_filename_is_not_reported` (new) pass before and after under both patterns: the leading backtick in the pattern anchors the start of the name, so a `{timestamp}_{id}_{slug}.md` citation whose first characters are the timestamp digits is not matched by the `[0-9]{2}_` segment, and `routing.md` and `memo-issue.md` carry no two-digit segment at all.
- (confirmed) the four protected lines sit at `docs/00_governance/governance_03_issue-and-uncertainty-management.md` line 151, `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` line 64, `docs/23_agent/agent_08_03_configuration-tools-memory.md` line 70 and `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` line 53.
- (confirmed) `is_historical_line` accepts each of those four lines today and under the narrowed marker set, which is what the corpus guard of this row pins.
- (confirmed) `pyproject.toml` line 151 registers `repo_scan`, and local selections deselect it, so `uv run pytest -m repo_scan tests/tools/test_check_docs_consistency_checks.py` in the Validation plan is the only local run of the corpus guard.
- (confirmed) `tests/tools/test_removed_memory_surface_scan.py` defines `test_retired_names_are_absent_from_the_scan_roots` at line 158 and `test_retired_names_are_absent_from_live_docs_lines` at line 212, and its docs-side half exempts every line `tools/_docs_consistency_lib.py` accepts as historical, so the four protected documentation lines keep their exemption and that file stays green with no edit.
- (confirmed) evidence-freshness pass 20261210-122718 reports five changed Reference Files (`docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`, `tests/tools/test_removed_memory_surface_scan.py`, `tools/TOOL_DESCRIPTIONS.md`) against revision `affcbd475c83`; re-reading them confirms the cited statements.

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | Plan row 1 (`tools/_docs_consistency_lib.py`) must be implemented before the new fixtures can pass | Yes: the batch order writes these fixtures first and records their intended failures, then lands Plan row 1, then re-runs | 20261210-122718 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261207-160244_memc006_memory-docs-gate-regen.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-110540_memc006_memory-docs-gate-regen.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-085517
- **Related target files**: `tests/tools/test_check_docs_consistency_checks.py`
