## Goal

Make the removed-document-name rule detect the basenames the doc set actually uses today, and narrow the historical exemption so it only exempts a line whose named identifier is marked as historical in the same sentence (`REQ-001`, `REQ-002`, `REQ-005`; `AC-001`, `AC-002`, `AC-005`).

## Scope
**Release unit**: N/A: not part of a release unit

One shared library file: `tools/_docs_consistency_lib.py`. The behavior it changes is consumed by `tools/check_docs_consistency.py` (Plan row 4 documents it) and by `tests/tools/test_removed_memory_surface_scan.py`; the fixtures that pin the new behavior are Plan row 3.

## Assumptions

- Verified 20261210: the bare-filename pattern at `tools/_docs_consistency_lib.py` line 44 required a two-digit prefix, so `` `agent_11_99_gone.md` `` was not matched (`findall` returned `[]`) while `` `05_gone.md` `` was (`findall` returned `['05_gone.md']`). Every current `docs/` page basename carries an area prefix (`agent_11_03_...`, `governance_04_...`, `adr_02_05_008_...`), so the rule was blind to the names it exists to catch.
- Verified 20261210: `tools/_docs_consistency_lib.py` lines 45-57 `_HISTORICAL_MARKERS` includes `resolved`, and `is_historical_line` (lines 69-72) tests the whole line, so it returns `True` for `This claim is resolved elsewhere:`, a stale claim with an incidental marker word.
- Verified 20261210: `tools/_docs_consistency_lib.py` line 179 `check_removed_file_references` skips a line when `is_historical_line` accepts it, then compares each backticked basename against the basenames found under `docs/`.
- Verified 20261210: that comparison is why a name that exists only outside `docs/`, such as the repository-root routing file, is reported as a nonexistent doc file by any pattern broad enough to match it.
- Verified 20261210 (UNK-01): a pattern scoped to the documentation basename set (area prefix plus a two-digit chapter segment) reports 0 findings over the live `docs/` tree, while a pattern matching any backticked `*.md` basename reports 10 findings in 8 files (seven `memo-issue.md` provenance citations, three `routing.md` citations). The widening is scoped, not general.
- Verified 20261210 (UNK-02): four live `docs/` lines name a retired Memory scan name and each keeps a marker in the same sentence after the narrowing - `docs/00_governance/governance_03_issue-and-uncertainty-management.md` line 149 (`historical`), `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` line 64 (`historical`, `retired`), `docs/23_agent/agent_08_03_configuration-tools-memory.md` line 70 (`retired`), `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` line 52 (`legacy`, `retired`).
- Verified 20261210: dropping `resolved` from the marker set produces no new finding in any domain - `check_docs_consistency.py` was run for all eight `DOMAIN_PREFIXES` keys with the marker set patched to the narrowed set and each run printed `No issues found.` with exit 0, identical to the baseline run.
- The six other `is_historical_line` call sites in `tools/check_docs_consistency.py` (lines 524, 580, 640, 694, 854 and 897) exempt whole lines for command-drift and reference checks; they keep whole-line semantics because none of them names a specific identifier.

## Design decisions

- The exemption is split into two rules instead of one: `is_historical_line` stays the whole-line marker test for the call sites that have no named target, and `is_historical_mention` (new) is the sentence-scoped test used where a specific basename is being judged. A rule that can name the identifier it excuses should judge the sentence that names it.
- Marker set: add `retired` and drop `resolved`. `retired` is the word this repository uses for a removed artifact (ADR-008 evidence rows, the retired-memory scan names); `resolved` states the state of an issue, not of an artifact, which is exactly the incidental-marker false negative `AC-002` targets.
- The widened pattern is `_DOCS_BASENAME_RE` (new), replacing the two-digit-only pattern at line 44: `` `((?:[a-z][a-z0-9]*_)?[0-9]{2}_[a-z0-9_-]+\.md)` `` - an optional lowercase area prefix followed by a two-digit chapter segment. It matches `agent_11_99_gone.md`, `governance_04_documentation-checks.md`, `adr_02_05_008_db-seven-sqlite-store-separation.md` and the legacy `05_gone.md` shape, and it does not match `routing.md`, `memo-issue.md` or a work-item filename such as `20261208-110540_memc006_memory-docs-gate-regen.md`.
- The constant is renamed rather than kept, because it is module-private (`tools/_docs_consistency_lib.py` line 192 is its only other reference) and its name promises the two-digit shape it no longer has; no importing file needs an edit.
- Sentence boundaries are computed on a copy of the line with backticked spans blanked out, so the dot inside a basename never splits the sentence that contains it.

## Alternatives considered

- Match any backticked `*.md` basename: rejected by the UNK-01 measurement - it reports 10 findings that are provenance and root-file citations rather than removed documentation pages, and `check_removed_file_references` compares against `docs/` basenames only, so a correct root-level citation such as `routing.md` would become an error.
- Change `is_historical_line` itself into the sentence-scoped test: rejected, its six other call sites in `tools/check_docs_consistency.py` and the `docs/`-side half of the removed-name scan pass a line with no target identifier, and `tools/check_docs_consistency.py` is not a row of this Plan's frozen table.
- Keep `resolved` in the marker set and only add sentence scoping: rejected, `AC-002` requires a stale claim whose only marker is `resolved` to be reported, and the four protected live lines stay exempt on their other markers (verified 20261210).

## Implementation
### Target file
`tools/_docs_consistency_lib.py`

### Procedure
- Replace the two-digit-only bare-filename pattern at line 44 with `_DOCS_BASENAME_RE` (new) using the scoped pattern above, and update the module docstring comment block at lines 36-42 if it states the two-digit shape.
- Update `_HISTORICAL_MARKERS` at lines 45-57: add `"retired"`, delete `"resolved"`. Keep `削除済み` and `旧`: the existing fixture `tests/tools/test_check_agent_docs_consistency.py::TestCheckRemovedFileReferences::test_historical_marker_line_skipped` names a removed page in Japanese.
- Add `_SENTENCE_END_RE` (new) matching the terminator run `[.!?:;。；：！？]+`, and `_blank_backticked_spans` (new): return a copy of the line with every character between a pair of backticks replaced by a space, so terminators inside inline code do not create boundaries.
- Add `is_historical_mention` (new), signature `(line: str, start: int, end: int) -> bool`: locate the sentence containing `start:end` by taking the last terminator that ends at or before `start` and the first terminator that starts at or after `end` in the blanked copy, slice the original line with those offsets, and return whether any narrowed marker occurs in that slice, case-insensitively.
- In `check_removed_file_references` at `tools/_docs_consistency_lib.py` lines 179-203: remove the whole-line `is_historical_line` skip, iterate the matches of `_DOCS_BASENAME_RE` (new) in the line first, and skip a match only when `is_historical_mention` (new) accepts the sentence that contains it. Keep the Issue message text unchanged so Plan row 3 fixtures and Plan row 4 wording stay valid.
- Keep `is_historical_line` exported and behaviorally unchanged except for the marker set, because `tools/check_docs_consistency.py` line 52 and `tests/tools/test_removed_memory_surface_scan.py` line 33 import it.

### Method
- Edit the three module-level constants, add the two private helpers next to `is_historical_line` (lines 69-72), and edit the loop body inside `check_removed_file_references`; no signature changes to any exported checker.
- Order the change so that the fixture run of Plan row 3 can be executed against the old code first (`tools/check_docs_structure.py`-independent), then apply this file, then re-run.

### Details
- The exemption is per match, not per line: a line that names one retired page and one live-but-renamed page must report the second while exempting the first.
- An unbalanced backtick on a single line extends the blanking to the line end; that can only widen a sentence for the exemption test, and the live corpus has no such line in the four protected rows, so it is accepted rather than handled specially.
- `_DOCS_BASENAME_RE` (new) deliberately requires a two-digit chapter segment after the optional area prefix, which is what keeps `memo-issue.md` and `routing.md` out of the check; Plan row 4 records the citations as follow-up findings instead.
- The retired-name scan path (`tests/tools/test_removed_memory_surface_scan.py` `find_retired_name_hits_in_docs`) is affected only by the marker set, never by the pattern; its own fixtures must stay green.

## Compatibility considerations

- Behavior change surface: `check_docs_consistency.py` `removedfiles` severity `ERROR`, the six other `is_historical_line` call sites (marker set only), and the removed-name scan's docs-side exemption (marker set only). Measured 20261210: all eight domains report zero findings before and after the narrowed marker set, and the scoped pattern adds zero findings to the live tree, so no documentation file needs a corrective edit from this change.
- `tools/check_docs_quality.py` line 59 keeps its own `_HISTORICAL_MARKERS` copy and its own marker behavior; it is not a target row and is not touched. The duplication is reported as a follow-up finding at Plan step 4.
- `tools/check_docs_consistency.py` is a Reference File of this Plan: read to confirm its domain tables need no change, never edited.

## Security considerations

- N/A: a documentation consistency checker. It reads `docs/` as text and writes no file; no path handling outside `docs_dir` and no subprocess.

## Rollback considerations

- Revert this file alone (`git checkout -- tools/_docs_consistency_lib.py`). Plan row 3 fixtures and Plan row 4 wording are then the only residue; reverting this file makes the new fixtures fail, which is the intended signal, so revert the two together if the rule is withdrawn.

## Validation plan

- `uv run pytest tests/tools/test_check_docs_consistency_checks.py tests/tools/test_check_agent_docs_consistency.py tests/tools/test_check_docs_consistency_port.py tests/tools/test_removed_memory_surface_scan.py` exits 0, and the Plan row 3 fixtures fail against the pre-change code.
- `uv run python tools/check_docs_consistency.py --domain <d>` for every key of `DOMAIN_PREFIXES` exits 0 with `No issues found.`, reproducing the 20261210 measurement.
- `uv run python tools/check_docs_structure.py docs/23_agent/*.md --area agent` and `uv run python tools/run_validation_gates.py` exit 0.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit -c pyproject.toml -q` on the changed file report no findings.

## Completion criteria

- `` `agent_11_99_gone.md` `` in a live `docs/` line without a same-sentence marker is reported as an `ERROR`; `` `05_gone.md` `` still is.
- A line whose only marker word is `resolved` is reported; a line whose named basename is called `retired`, `removed`, `historical`, `legacy`, `削除済み` or `旧` in the same sentence is exempt.
- A line that names a nonexistent doc basename and, in a different sentence, mentions a marker word is reported.
- The four protected live `docs/` lines and the eight domain runs report zero findings, and all cited commands exit 0 with their exit codes recorded.

## Out of Scope

- The fixtures that pin the new behavior (Plan row 3) and the tool-description row that documents it (Plan row 4).
- `tools/check_docs_quality.py` and its private copy of the marker set.
- `tools/TOOL_DESCRIPTIONS.md`, `docs/23_agent/agent_00_document-guide.md` (Plan row 5) and `docs/10_adr/adr_01_index.md` (Plan row 6).
- Adding a follow-up Issue for the `memo-issue.md` and `routing.md` citations: recorded, not fixed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the pattern, narrow the marker set, add the two helpers and the sentence-scoped exemption | Completed | 20261210-124940 | 20261210-124940 |  |
| 2 | Confirm the Plan row 3 fixtures fail before and pass after this change | Completed | 20261210-124940 | 20261210-124940 | fixtures failed before (5 failed, 22 passed), all 66 pass after; repo_scan selection adds 3 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-124940 | 20261210-124940 | four test files 66 passed, repo_scan selection 3 passed, all eight domain runs exit 0 with No issues found., ruff/mypy/bandit clean, run_validation_gates.py fast mode green |
| 4 | Report the per-file diff and the follow-up findings this file surfaces | Completed | 20261210-132847 | 20261210-132847 | targeted run 66 passed across the four consistency test files; repo_scan selection 3 passed 30 deselected; all eight check_docs_consistency --domain runs exit 0; ruff format and check, mypy, bandit clean; batch end: full suite 19083 passed 14 skipped, diff-cover gate pass |

### Verification Findings
- (confirmed) dependency gate 20261210-122718: `tools/compute_plan_dependency_order.py --plan plans/done/20261208-110540_memc006_memory-docs-gate-regen.md` reports this Plan `Ready`, `Gated: (none)`; structure and stale-reference checks pass for this document.
- (confirmed) `_HISTORICAL_MARKERS` at lines 45-58 contains `resolved` and no `retired`, and `check_removed_file_references` (lines 179-205) skips the whole line at line 190 before matching, so the exemption is line-wide rather than per mention: `AC-001` reproduced.
- (confirmed) the bare-filename pattern at line 44 matched only `` `NN_*.md` ``; a probe of the live `docs/` tree finds no current-style basename (`agent_11_99_gone.md`-shaped names return no match), reproducing the pattern gap.
- (confirmed) the scoped pattern `` `(?:[a-z][a-z0-9]*_)?[0-9]{2}_[a-z0-9_-]+\.md` `` with the narrowed sentence-scoped exemption reports zero findings across `docs/` today, and all eight `uv run python tools/check_docs_consistency.py --domain <d>` runs (agent, mcp, rag, deployment, overview, eventbus, shared, db) exit 0: the Compatibility measurement at line 59 holds, so no documentation file needs a corrective edit from this change.
- (confirmed) exactly four lines of the documentation tree carry a retired-name identifier: `docs/00_governance/governance_03_issue-and-uncertainty-management.md` line 149, `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` line 64, `docs/23_agent/agent_08_03_configuration-tools-memory.md` line 70 and `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` line 53.
- (confirmed) each of those four lines carries a marker that survives the narrowed set, so removing the dropped marker regresses no live finding of the retired-name scan.
- (deviation) no live `docs/` line relies on `resolved` alone today, so the `resolved`-only false ERROR is a fixture-only case: `AC-002` is demonstrated by the Plan row 3 fixtures that construct such a line, not by a corpus finding. The live-corpus branch of the Method (correcting a document) is therefore not expected to run.
- (confirmed) `check_removed_file_references(docs_dir: Path, files: list[DocFile])` (line 179) takes two arguments and no `repo_root`; the exported signature stays unchanged, and `is_historical_line` is imported at `tools/check_docs_consistency.py` line 52 and `tests/tools/test_removed_memory_surface_scan.py` line 33, so the marker-set-only change is the whole surface for those callers.
- (confirmed) evidence-freshness pass 20261210-122718 reports `tests/tools/test_removed_memory_surface_scan.py` changed since the recorded revision `affcbd475c83`; re-reading it confirms the symbol-and-key name set, the four scan roots and the docs-side `is_historical_line` exemption are still as this document states.
- (confirmed) `issues/20261210-092951_adrval001_adr-validator-gap-hardening.md` names this file as a shared target but forbids its own edits to `is_historical_line` and to the bare-filename pattern; that issue has no Plan or procedure yet, so this row applies the pattern and marker change first and no parallel edit exists.

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | The Plan row 3 fixtures must exist and be run against the pre-change code before this change lands, so the intended failures are recorded as `AC-002` evidence rather than as breakage | Yes: batch execution order set to Plan row 3 step 1, then this row, then Plan row 3 step 2 | 20261210-122718 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005`
- **Source issue**: issues/20261207-160244_memc006_memory-docs-gate-regen.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-110540_memc006_memory-docs-gate-regen.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-085517
- **Related target files**: `tools/_docs_consistency_lib.py`
