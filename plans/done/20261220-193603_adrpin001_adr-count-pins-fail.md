## Goal
- Make the three ADR file-count-pinned tests in `tests/tools/test_check_adr_structure.py` and `tests/tools/test_check_docs_structure.py` derive their expected counts from `docs/10_adr/adr_01_index.md`, so adding an ADR no longer breaks them while an empty `docs/10_adr` glob still fails.

## Priority
Medium

## Scope
- **In-Scope**: replacing the five literal count assertions (`tests/tools/test_check_adr_structure.py:299`, `:755`; `tests/tools/test_check_docs_structure.py:336`, `:338`, `:339`) with index-derived expectations; the `tests/` search for other literal ADR or `docs/10_adr` counts (report-only; re-run 2026-12-21 at HEAD eda5f2b7d: one further index-derived count pin exists, `tests/test_run_cited_adr_tests.py:190`, pinned at 137 cited node ids read from the generated ADR index; it passes at HEAD, so per REQ-003 it is reported, not fixed); scratch verification of the add-an-ADR and empty-glob scenarios.
- **Out-of-Scope**: editing `docs/10_adr/` or the ADR checkers `tools/check_adr_structure.py` and `tools/check_docs_structure.py`; the mdq and eventbus baseline failures (issues `mdqcap001` and `ebhealth001`); why the `filemerge001` Plan did not apply the pinned-count check (the Issue proposes a separate issue only "if wanted"; not wanted here).
- **Dependencies**: N/A: none. The related Plan `filemerge001` is closed (its procedures are archived in `implementations/done/`) and this Plan changes no file it touched (checked in Step 3).

## Background
- Plan `plans/done/20261220-004357_filemerge001_small-file-merge-policy.md` created `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` and edited `docs/10_adr/adr_01_index.md`, landing in `c3ed60da0` (2026-12-20). Three tests pin the number of files in `docs/10_adr/` as a literal and broke deterministically at that commit (confirmed by `git log` on the ADR file: `c3ed60da0` is the commit that added it, and `git show --stat c3ed60da0` shows the index edit).
- The failures surfaced in the full-suite baseline taken for Plan `toolretire001`, not from a code defect.
- Drift since the Issue was filed: commit `7c27f9d9b` bumped the literals `17` -> `18` and `19` -> `20` (git log -S on `len(names) == 17` / `len(names) == 18`), so the three tests currently pass; the hand-maintained-count problem the Issue targets is unchanged.

## Problem
- Five assertions pin literal counts (`assert len(names) == 18` at `tests/tools/test_check_adr_structure.py:299`, `assert len(docs) == 20` at `:755`, and `len(files) == 18` / `len(ids) == 18` / `len(set(ids)) == 18` at `tests/tools/test_check_docs_structure.py:336`/`:338`/`:339`); every future ADR breaks the same lines again, and the resulting deterministic failures hide real regressions in the failing-set comparison (`tools/compare_test_baseline.py`).
- Each test also checks real behavior (file-name pattern, absence of decision identifiers, unique ADR ids) over the real directory; only the literal count guards against the glob matching nothing (Issue claim, confirmed: the behavior assertions sit beside the literals in both test bodies, checked in Step 3).

## Reason for Change
- The default test selection must not carry a deterministic, hand-maintained failure that recurs with every new ADR and pollutes the known-failure baseline.

## Implementation Intent
- Replace each literal with an expectation derived from the ADR List table of `docs/10_adr/adr_01_index.md` (the Issue's stated preference: "Prefer deriving the expected count from the index over a new constant"), keeping the behavior assertions untouched.

## Requirements
- `REQ-001`: Replace the five literal count assertions in the two test files with expectations derived from `docs/10_adr/adr_01_index.md`; the file-name pattern, decision-identifier-absence, and id-uniqueness assertions stay unchanged.
- `REQ-002`: Keep a guard that fails when the `docs/10_adr` glob matches nothing: the derived expectation stays non-empty (index rows) even when the directory holds no ADR file.
- `REQ-003`: Search `tests/` for other literal ADR or `docs/10_adr` counts and report them; fix only those that fail now. (Search re-run 2026-12-21 at HEAD eda5f2b7d: 19 test files cite docs/10_adr or adr_01_index as requirement citations or tmp_path fixtures — none is a repo-state count. The one additional literal count derived from the generated ADR index is `tests/test_run_cited_adr_tests.py:190`, which asserts `len(helper.extract_cited_node_ids(lines)) == 137`; it passes at HEAD (11 passed), so it is report-only per this Requirement's "fix only those that fail now" and is out of this Plan's target rows. The two `tools/*_baseline.txt` mentions are archived-procedure paths; no other failing pin exists.)
- `REQ-004`: The default test selection has no new failure compared with the `tools/compare_test_baseline.py` baseline after the change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_check_adr_structure.py` | Modify `test_every_real_adr_file_matches` and `test_current_repository_has_no_identifier_and_no_finding`; add one private index-parsing helper | Literal pins `assert len(names) == 18` (`:299`) and `assert len(docs) == 20` (`:755`) must be index-derived | REQ-001, REQ-002; AC-1, AC-2, AC-3 | `:299` and `:755` hold the literals; `discover_md_files(adr_dir, prefix="")` returns 20 files = 18 `adr_02_*` + `adr_00_document-guide.md` + `adr_01_index.md`; both tests pass at HEAD (checked in Step 3) | `tests/tools/test_check_adr_structure.py` | Verified |
| `tests/tools/test_check_docs_structure.py` | Modify `test_real_adr_files_give_unique_ids`; add the same private index-parsing helper | Literal pins `len(files) == 18`, `len(ids) == 18`, `len(set(ids)) == 18` (`:336`, `:338`, `:339`) must be index-derived | REQ-001, REQ-002; AC-1, AC-2, AC-3 | `:336`-`:339` hold the literals beside `assert check_unique_adr_ids(files) == []`; the test passes at HEAD with the bumped literal 18 (checked in Step 3) | `tests/tools/test_check_docs_structure.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_01_index.md` | The derived source of expected ADR file names: its ADR List table carries 19 `10_adr/adr_02_*` path matches, 18 unique (`adr_02_05_008` appears twice), equal to the directory glob set | REQ-001, REQ-002 (read-only; out-of-scope to edit) |
| `docs/10_adr/adr_00_document-guide.md` | One of the two non-ADR files the `:755` discovered-set expectation must name | REQ-001 (row 1) |
| `tools/_docs_markdown.py` | `discover_md_files` (`:75`) is what `:755` counts; unchanged | REQ-001 (row 1) |
| `tests/tools/test_check_auto_check_inventory.py` | Its header comment cites `test_check_adr_structure.py`'s pattern; confirmed it pins no ADR count | REQ-003 |
| `tools/compare_test_baseline.py` | Classifies the default-selection failures against the known-failure baseline for AC-4 | REQ-004 |

## Acceptance Criteria
- `AC-1` (REQ-001): The three pinned tests pass at HEAD with the derived assertions.
- `AC-2` (REQ-001): Adding a further ADR (file plus its `adr_01_index.md` row, the way `c3ed60da0` landed one) in a scratch copy, not committed, does not make them fail.
- `AC-3` (REQ-002): An empty `docs/10_adr` ADR glob still fails the tests.
- `AC-4` (REQ-004): The default selection has no new failure against the `tools/compare_test_baseline.py` baseline.
- `AC-5` (REQ-003): The Plan records the other-pin search outcome (no failing ADR-file-count pin beyond the two target files; the one currently-passing index-derived count pin `tests/test_run_cited_adr_tests.py:190` is recorded report-only), so no other failing pin remains unreported.

## Tests
- Run both test files in full: `uv run pytest tests/tools/test_check_adr_structure.py tests/tools/test_check_docs_structure.py -q` (REQ-001, REQ-002).
- Scratch copy checks for AC-2 and AC-3 (see Validation plan row 3; nothing is committed) (REQ-002).
- `uv run python tools/select_cycle_tests.py` for the cycle scope (REQ-004).
- `ruff format`, `ruff check`, and `mypy` on the two test files (REQ-001).
- `uv run python tools/check_test_taxonomy.py` reports no findings (REQ-001).

## Documentation Impact
N/A: tests-only change; the Issue states no doc update is required and its optional workflow-edge note idea stays out of scope.

## Assumptions
- The `adr_01_index.md` ADR List table is the canonical ADR inventory and the repository's ADR workflow always lands a new ADR file together with its index row; evidence: `c3ed60da0` landed `adr_02_01_019_*.md` and the 2-line index edit in one commit. The derived tests make that invariant load-bearing.
- `adr_00_document-guide.md` and `adr_01_index.md` remain the only non-`adr_02_*` files in `docs/10_adr/` (the discovered set is 20 = 18 + 2, checked in Step 3); a third such file would need its name added to the `:755` expectation.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the maintainer wants the floor to be a constant or derived from `adr_01_index.md` (Issue Unresolved Questions) | Owner preference statement | Recommend index-derived per the Issue's own preference ("Prefer deriving the expected count from the index over a new constant"); the Design section records why the constant floor was rejected; owner can override at review | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/tools/test_check_adr_structure.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/tools/test_check_docs_structure.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Index-derived expectation: a small private helper in each test file reads `docs/10_adr/adr_01_index.md` and returns the set of names matched by `10_adr/(adr_02_\d\d_\d{3}_[a-z0-9-]+\.md)`. The regex mirrors the shapes already pinned by `_ADR_FILE_RE` (`tests/tools/test_check_adr_structure.py`) and `ADR_ID_RE` (`tools/check_docs_structure.py`, imported by the second test file); set semantics absorb the duplicated `adr_02_05_008` path row.
- Duplication over a shared helper module: no `tests/tools/_*.py` helper precedent exists (checked in Step 3); `tests/tools/test_check_auto_check_inventory.py` already documents duplicating a pattern from `test_check_adr_structure.py`, so a ~6-line helper per file matches repository practice.
- Row 1: `test_every_real_adr_file_matches` replaces `assert len(names) == 18` with set equality between the glob names and the derived set (pattern assertion unchanged). `test_current_repository_has_no_identifier_and_no_finding` replaces `assert len(docs) == 20` with equality between the discovered file-name set and the derived set plus the two named support files (`adr_00_document-guide.md`, `adr_01_index.md`) (identifier assertion unchanged).
- Row 2: `test_real_adr_files_give_unique_ids` replaces the three literals with the single derived count `n = len(derived)`: `len(files) == n`, `len(ids) == n`, `len(set(ids)) == n` (the `check_unique_adr_ids(files) == []` behavior check unchanged).
- Empty-glob guard (REQ-002): the helper asserts the derived set is non-empty, so an index-table format change that breaks the regex cannot pass silently; with an index of 18 rows and an empty directory glob, every derived assertion mismatches and fails.
- Rejected alternative (constant floor, e.g. `>= 17`): it re-encodes a hand-maintained number and weakens today's guard — with 18 files, silently deleting one still satisfies `>= 17`, whereas the derived equality catches any add/remove mismatch. It also cannot express the `:755` discovered-set composition.
- Consequence recorded: the pinned tests now also enforce index/directory consistency. A file-only ADR addition (no index row) fails them; this matches the repository invariant above, and the set-difference in the assertion message names the missing row.

## Implementation steps
1. **Phase 1: Derive the counts in `tests/tools/test_check_adr_structure.py`**
   - [ ] Add the private index-derivation helper and replace the two literal pins in `test_every_real_adr_file_matches` (`:299`) and `test_current_repository_has_no_identifier_and_no_finding` (`:755`) with the derived expectations, keeping every behavior assertion (REQ-001, REQ-002; `tests/tools/test_check_adr_structure.py`)
2. **Phase 2: Derive the counts in `tests/tools/test_check_docs_structure.py`**
   - [ ] Add the same private helper and replace the three literal pins in `test_real_adr_files_give_unique_ids` (`:336`, `:338`, `:339`) with `n = len(derived)`, keeping the uniqueness behavior assertion (REQ-001, REQ-002; `tests/tools/test_check_docs_structure.py`)
3. **Phase 3: Verification and baseline comparison**
   - [ ] Run both test files in full and the scratch-copy checks for AC-2 and AC-3; run `uv run python tools/select_cycle_tests.py`, `ruff format`, `ruff check`, `mypy`, `uv run python tools/check_test_taxonomy.py`, and the default-selection comparison against the baseline (`tools/compare_test_baseline.py`), confirming no new failures (REQ-001..REQ-004; `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_docs_structure.py`)
   - N/A deploy step: no `scripts/` or `config/` change, so `skills/deploy/SKILL.md` hand-off does not apply.

### Release units
N/A: no release unit (each phase validates alone: the two test files are independent and Phase 3 only runs checks)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_check_adr_structure.py` | Unit | `uv run pytest tests/tools/test_check_adr_structure.py -q` | All pass, including the two pinned tests, with no literal count at either site |
| `tests/tools/test_check_docs_structure.py` | Unit | `uv run pytest tests/tools/test_check_docs_structure.py -q` | All pass, including `test_real_adr_files_give_unique_ids` |
| Scratch scenario (AC-2, AC-3) | Integration, scratch git worktree under `/tmp/opencode` (never committed) | In the throwaway worktree: add a stub `adr_02_01_020_*.md` plus its `adr_01_index.md` row and run the three pinned tests; then remove the `adr_02_*.md` files only and re-run; remove the worktree | First run passes (19 derived rows); second run fails with a count/set mismatch naming the missing files |
| `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_docs_structure.py` | Static analysis | `uv run ruff format`, `uv run ruff check`, `uv run mypy tests/tools/test_check_adr_structure.py tests/tools/test_check_docs_structure.py` | Clean (mypy invoked explicitly, per `rules/coding.md` mypy note for non-`tests/eventbus` test dirs) |
| Test taxonomy | Static | `uv run python tools/check_test_taxonomy.py` | No findings |
| Cycle scope | Static | `uv run python tools/select_cycle_tests.py` | Cycle scope covers the two test files |
| Default selection (AC-4) | Integration | `uv run pytest --junitxml=/tmp/opencode/adrpin001.xml` then `uv run python tools/compare_test_baseline.py /tmp/opencode/adrpin001.xml` | No new failure versus the known-failure baseline; the three pinned tests are not in the failing set |

## Risks
- **Risk**: the derived tests now fail when an ADR file and its index row are out of sync, a new failure mode versus a stale literal → **Mitigation**: the repository's ADR workflow lands file and index row together (`c3ed60da0` evidence, recorded as an Assumption); the set-difference in the assertion message names the missing row directly.
- **Risk**: the Issue's literal citations (`17`, `19`) drifted to `18`, `20` via commit `7c27f9d9b`, so edits anchored on the Issue's numbers could miss the right lines → **Mitigation**: rows and steps identify the assertions by test name and symbol, not only line numbers; `tools/check_plan_citations.py --drift` re-checks the citations.
- **Risk**: an index-table format change could make the helper's regex match nothing and pass vacuously → **Mitigation**: the helper asserts a non-empty derived set (Design), so a zero-match fails the test instead of skipping it.
- **Risk**: parallel sessions touch the same test files (the `7c27f9d9b` bump came from another session) → **Mitigation**: this Plan edits only the five named assertion sites plus a helper; re-verify the sites against HEAD before editing, per the Issue-to-Plan landing-HEAD practice.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Derive the counts in `tests/tools/test_check_adr_structure.py` | Completed | — | 20261221-175348 |  |
| 2 | Derive the counts in `tests/tools/test_check_docs_structure.py` | Completed | — | 20261221-175348 |  |
| 3 | Verification and baseline comparison | Completed | — | 20261221-175348 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-094540_01_tests_tools_test_check_adr_structure.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-094540_02_tests_tools_test_check_docs_structure.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-120055_adrpin001_adr-count-pins-fail.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-193603
- **Evidence revision**: db6101017e06964da57bd388cf928f22b6c523f4
- **Related target files**: `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_docs_structure.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes, Constraints | `tests/tools/test_check_adr_structure.py` | 1, 3 | AC-1, AC-2, AC-3 | Validation plan rows 1, 3, 4 | Explicit in issue |
| REQ-002 | Acceptance Criteria ("An empty docs/10_adr glob still fails the tests") | `tests/tools/test_check_adr_structure.py` | 1, 3 | AC-1, AC-2, AC-3 | Validation plan rows 1, 3 | Explicit in issue |
| REQ-001 | Required Changes, Constraints | `tests/tools/test_check_docs_structure.py` | 2, 3 | AC-1, AC-2, AC-3 | Validation plan rows 2, 3, 4 | Explicit in issue |
| REQ-002 | Acceptance Criteria ("An empty docs/10_adr glob still fails the tests") | `tests/tools/test_check_docs_structure.py` | 2, 3 | AC-1, AC-2, AC-3 | Validation plan rows 2, 3 | Explicit in issue |
| REQ-003 | Required Changes ("Search tests/ for other literal ADR or docs/10_adr counts and report them") | N/A: verification only, no file row | — | AC-5 | Step 3 `rg` evidence recorded in Scope and Reference Files | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria (baseline comparison) | N/A: verification only, no file row | — | AC-4 | Validation plan row 7 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-094540 -->
