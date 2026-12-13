## Goal
- Give every source-line citation tool a recorded disposition: retire the one-off reporters that nothing uses, keep the two repair tools and give them the tests they never had, and leave the checker and the Plan-citation tools untouched so the per-cycle runner stays wired.

## Priority
Low

## Scope
- **In-Scope**:
  - Retiring `tools/verify_procedure_citations.py` and `tools/locate_citation_candidates.py` (read-only reporters pinned to archived documents).
  - Retiring `tools/fix_procedure_citations.sh` (batch wrapper whose hardcoded document glob matches nothing).
  - New test modules for the two surviving repair tools: `tools/fix_procedure_line_citations.py` and `tools/fix_citation_drift.py` (behavior unchanged; the tests characterize it).
  - Inventory sync in `tools/TOOL_DESCRIPTIONS.md` (three rows deleted).
  - A before-and-after citation-findings comparison over the open Plans and procedures.
- **Out-of-Scope**:
  - Changing any surviving tool's behavior or command line (`check_plan_citations.py`, `check_procedure_line_citations.py`, `_workitem_citation_check.py`, and the two repair tools stay byte-identical).
  - Changing citation rules in `skills/DESIGN.md` or any skill file (the Issue forbids it).
  - Rewriting existing line citations in Plans or procedures.
  - Merging citation checks into the procedure-check runner (owned by `plans/done/20261213-095612_procchk001_unify-procedure-check-runners.md`, implemented at `3521c9bd6`).
  - `tools/apply_procedure_corrections.py` (a distinct Step 3a JSON-table fixer; it is not one of the six and belongs to the `toolinv001` inventory).
- **Dependencies**: Related, no required order: `plans/done/20261213-095612_procchk001_unify-procedure-check-runners.md`, implemented at `3521c9bd6` — its check table (`tools/_procedure_checks.py:30`) and `_IN_PROCESS` entry (`tools/_inprocess_checks.py:37`) call `tools/check_procedure_line_citations.py` at its current command line, which this Plan keeps unchanged; the checker is referenced through the unified runner either way. Related, no required order: `issues/20261212-130113_toolinv001_triage-unreferenced-tools.md` — this Plan records the disposition of the six citation tools plus `fix_procedure_citations.sh`, so the `toolinv001` inventory skips those seven files.

## Background
Verified against master at `39ce3a226` (the Issue was verified at `7f6e7ee35`; every claim was re-checked in Step 2 at the current HEAD, one claim corrected as noted):
- `Explicit in code`: the six citation tools exist: `tools/check_plan_citations.py` (97 lines), `tools/check_procedure_line_citations.py` (113), `tools/verify_procedure_citations.py` (104), `tools/locate_citation_candidates.py` (91), `tools/fix_procedure_line_citations.py` (127), `tools/fix_citation_drift.py` (580, matching the Issue's "about 580"), plus the shared library `tools/_workitem_citation_check.py` (171) and the batch wrapper `tools/fix_procedure_citations.sh` (checked in Step 2).
- `Claim corrected`: the Issue's Background line "`tools/_workitem_citation_check.py` is the shared library of the first" is wrong. Its importers are `tools/check_workitem_structure.py:95` and `tools/backtick_plan_related_tests.py:28`; `tools/check_plan_citations.py` imports only `tools._tool_common` (`tools/check_plan_citations.py:29`). Its regexes (`tools/_workitem_citation_check.py:22-24`: path-cell, test-path, code-span) handle plain `File Path` citations without line numbers, a different rule from any `path:LINE` tool — so "the two keep separate citation regular expressions" is confirmed, and they do not share any check at all (checked in Step 2).
- `Explicit in data`: tests exist only for `check_plan_citations`, `check_procedure_line_citations`, and `_workitem_citation_check` (`tests/tools/test_check_plan_citations.py`, `tests/tools/test_check_procedure_line_citations.py`, `tests/tools/test_workitem_citation_check.py`); no test references the other four (checked in Step 2). Skill references exist only for `check_plan_citations` (`skills/issue-creator/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md:190`); none of the other six, nor the wrapper, is referenced in `skills/`, `prompts/`, `rules/`, `docs/`, `AGENTS.md`, `routing.md`, `templates/`, CI, or hooks (checked in Step 2).
- `Needs confirmation` answered by measurement: `verify_procedure_citations.py` is a one-off tool, not a general reporter — its argparse defaults are pinned to archived documents: `--docs` defaults to `implementations/20261128-*_*.md` and `--plan` defaults to `plans/done/20261127-203046_mdqmcp010_mdq-release-readiness.md` and is appended unconditionally (`tools/verify_procedure_citations.py:60-70`). A run at HEAD reported 30 flags, all from that pinned document set; `check_procedure_line_citations.py` over every open `implementations/*.md` reported zero findings (checked in Step 2). They answer different questions: verify flags "symbol named on the document line absent from the cited line", including bare forms (`line 12`, `Name (12)`, `tools/verify_procedure_citations.py:23-24`); the checker verifies every backticked identifier inside the cited range for any document given and already prints the identifier's real line as `drift` (`tools/check_procedure_line_citations.py:83-84`), which is exactly the candidate information `locate_citation_candidates.py` prints. `tools/locate_citation_candidates.py:35` imports `citations` and `source_lines` from verify (checked in Step 2).
- `Explicit in data` (git history): creation commits — `check_plan_citations.py` 2026-11-24 (`94eab21c1`); `verify_procedure_citations.py` and `fix_citation_drift.py` 2026-11-28 (`672201509`), plus `3672093c1` adding `--accept-mapped`; `locate_citation_candidates.py` 2026-11-28 (`a7cb3afec`); `fix_procedure_line_citations.py` and `fix_procedure_citations.sh` 2026-12-09 (`2dafd17e0`, "commit the procedure-cycle tools registered in the tools overview"). The only recorded use of `fix_citation_drift.py` on real documents: commit `cf657e2ea` (2026-11-30) body — "tools/fix_citation_drift.py --base 919a37684 renumbered the qualified citations it can see" (checked in Step 2). The wrapper's hardcoded loop `for f in implementations/20261207-161213_*.md` matches zero files at HEAD; that cycle's 29 documents are in `implementations/done/` (checked in Step 2).
- Consumers (`tools/scan_change_consumers.py`, six seeds, checked in Step 3): `verify` is consumed only by `locate` and its own `tools/TOOL_DESCRIPTIONS.md` row; `locate` only by itself and its row; `fix_procedure_line_citations.py` only by the wrapper; `fix_citation_drift.py` only by itself and its row; `check_procedure_line_citations.py` by its test module, the unified runner `tools/_procedure_checks.py:30` and `tools/_inprocess_checks.py:37` (re-measured at HEAD `624fda63f`: the two runners the procchk001 Plan retired were deleted there), `tools/apply_procedure_corrections.py:10` (docstring), the wrapper, and `tools/fix_procedure_line_citations.py:3`; `check_plan_citations.py` by its test module, skills, and its row.
- Naming and inventory: `check`, `verify`, `locate`, `fix` are in `ALLOWED_VERBS` (`tools/check_tool_descriptions_sync.py:46-51`), so retiring the three tools touches no `WEAK_VERB_TOOLS` entry and not the pinned prose count. `_documented_tool_files` parses only backticked `.py` names (`tools/check_tool_descriptions_sync.py:65-71`), so deleting the `.sh` row is a documentation action with no checker coupling; deleting the two `.py` rows must land with the file deletions (stale-row detection compares documented versus live `.py` files, `tools/check_tool_descriptions_sync.py:132-136`) (checked in Step 3).

## Problem
Six entry points answer variants of "does this citation still say what the document claims"; four have no tests, two are pinned to documents that are now archived, one wrapper points at a glob that matches nothing, and the untested 580-line repair tool is the one with the most complex functions (radon `process_document` F, `main` D in Step 5).

## Reason for Change
The Issue's reason holds at HEAD: untested repair tools that rewrite documents are a correctness risk when used after a rebase (the repository rebases every sync cycle via `git-commit-and-sync`), and each dead entry point is a `tools/TOOL_DESCRIPTIONS.md` row and a reader-confusion cost. Nothing is failing, so the priority is Low.

## Implementation Intent
Record the per-tool disposition first (done in this Plan's Background and Design decisions), then retire the two pinned reporters and the dead wrapper in one commit together with their inventory rows, and give the two surviving repair tools characterization tests without changing their behavior. `check_plan_citations.py`, `check_procedure_line_citations.py`, and `_workitem_citation_check.py` stay byte-identical.

## Requirements
- `REQ-001`: Each of the six tools has a recorded disposition with the evidence above: keep (`check_plan_citations`, `check_procedure_line_citations`, `fix_procedure_line_citations`, `fix_citation_drift`), retire (`verify_procedure_citations`, `locate_citation_candidates`), plus retire `fix_procedure_citations.sh`.
- `REQ-002`: `verify_procedure_citations.py` and `locate_citation_candidates.py` are deleted with no remaining live reference in the repository (only historical records in `plans/`, `implementations/done/`, and commit history).
- `REQ-003`: `fix_procedure_citations.sh` is deleted (its hardcoded glob matches no document).
- `REQ-004`: The two surviving repair tools get passing tests without behavior change: clean document leaves the document byte-identical and exits 0; dry-run default never writes; the drift tool resolves `ok`, `moved`, `removed`, `ambiguous`, and `mapped` citations in a fixture git repository, honors `--dry-run` and `--accept-mapped`.
- `REQ-005`: Surviving commands stay unchanged: `check_plan_citations.py`, `check_procedure_line_citations.py`, `_workitem_citation_check.py`, `fix_procedure_line_citations.py`, `fix_citation_drift.py` are not modified (this also keeps the procchk001 check-table entry valid).
- `REQ-006`: `tools/TOOL_DESCRIPTIONS.md` loses exactly the `verify_procedure_citations.py`, `locate_citation_candidates.py`, and `fix_procedure_citations.sh` rows; surviving rows and `WEAK_VERB_TOOLS` are unchanged.
- `REQ-007`: A citation-check run over the open Plans and procedures reports the same findings before and after the retirements (the checkers are untouched, so parity is by construction and is verified by a before-and-after run).
- `REQ-008`: `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py` pass.

## Implementation Target Files
**Freeze status**: Frozen (all six rows `Verified` per Initial validation; the overlap check below lists candidates only)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_fix_citation_drift.py` | Create (new test module) | Characterization tests for the 580-line rebase renumberer, today the most complex untested citation tool | REQ-004 / AC-2 | No test references it today (checked in Step 2); radon `process_document` F, `main` D (checked in Step 5); recorded use at `cf657e2ea` (2026-11-30) (checked in Step 2) | `tests/tools/test_fix_citation_drift.py` | Verified |
| `tests/tools/test_fix_procedure_line_citations.py` | Create (new test module) | Characterization tests for the surviving line-citation fixer: dry-run default, clean-document no-op, symbol-only rewrite | REQ-004 / AC-2 | No test references it today (checked in Step 2); its only live consumer is the dead wrapper (checked in Step 3) | `tests/tools/test_fix_procedure_line_citations.py` | Verified |
| `tools/verify_procedure_citations.py` | Delete (retired) | One-off reporter pinned to archived documents by its argparse defaults; its review role is covered by the checker's `drift` output | REQ-001, REQ-002 / AC-1, AC-3 | Defaults pinned to `implementations/20261128-*_*.md` and a `plans/done/` document (`tools/verify_procedure_citations.py:60-70`) (checked in Step 2); zero tests/skills/rules/CI references (checked in Step 2); consumer scan lists only `locate` and its own inventory row (checked in Step 3) | `tests/tools/test_check_procedure_line_citations.py` (existing; carries the surviving report behavior) | Verified |
| `tools/locate_citation_candidates.py` | Delete (retired) | Companion of the retired reporter (imports it at `tools/locate_citation_candidates.py:35`); its candidate lines duplicate the checker's `drift` output | REQ-001, REQ-002 / AC-1, AC-3 | Import at `tools/locate_citation_candidates.py:35` (checked in Step 2); zero consumers besides its inventory row (checked in Step 3) | `tests/tools/test_check_procedure_line_citations.py` (existing) | Verified |
| `tools/fix_procedure_citations.sh` | Delete (retired) | Batch wrapper whose hardcoded `implementations/20261207-161213_*.md` glob matches zero files; those documents are archived | REQ-001, REQ-003 / AC-1, AC-3 | `ls implementations/20261207-161213_*.md` returns nothing at HEAD; 29 matching files sit in `implementations/done/` (checked in Step 2) | `tests/tools/test_fix_procedure_line_citations.py` (replaces the batch wiring with a tested CLI loop) | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Delete the three retired rows so documented and live inventories match | REQ-006, REQ-002, REQ-003 / AC-4 | Stale-row check compares documented `.py` rows against live files (`tools/check_tool_descriptions_sync.py:65-71`, `132-136`) (checked in Step 3); rows exist at `tools/TOOL_DESCRIPTIONS.md` (measured at HEAD `624fda63f`: the `.sh` row at line 215, the `verify` row at 240, the `locate` row at 241) | `tests/tools/test_check_tool_descriptions_sync.py` (existing, unchanged) | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, **), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/fix_citation_drift.py` | The behavior the new tests characterize: citation forms, `ok`/`moved`/`removed`/`ambiguous`/`mapped` resolution, `--base auto`, `--doc-rev`, `--accept-mapped`, working-tree substitution | REQ-004, REQ-005 |
| `tools/fix_procedure_line_citations.py` | The behavior the new tests characterize: one-line-one-identifier rule, `--window` re-cite, symbol-only rewrite, dry-run default | REQ-004, REQ-005 |
| `tools/check_procedure_line_citations.py` | The checker whose `drift` output replaces the retired reporters, and whose CLI the procchk001 Plan pins | REQ-005, REQ-007 |
| `tools/check_plan_citations.py` | Parity run over open Plans (read-only print path), must stay unchanged | REQ-005, REQ-007 |
| `tests/tools/test_check_procedure_line_citations.py` | Existing fixture pattern for clean and stale procedure documents, reused by the new test modules | REQ-004 |
| `tests/tools/test_manage_binaries.py` | Existing temporary-git-repository fixture pattern needed by the drift-tool tests | REQ-004 |
| `skills/DESIGN.md` | "No source-code line numbers" — the citation rule the fixer rewrites toward; states what the tests must not contradict | REQ-004, REQ-005 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002, REQ-003): `verify_procedure_citations`, `locate_citation_candidates`, and `fix_procedure_citations.sh` appear in no live file after the change (`rg` matches only `plans/`, `implementations/done/`, `issues/done/`, and commit history), and each disposition is recorded in the change record.
- `AC-2` (REQ-004): Both new test modules pass, each including the clean-document no-op (document byte-identical, exit 0) and a dry-run run that writes nothing.
- `AC-3` (REQ-005): `git diff` after implementation touches none of `check_plan_citations.py`, `check_procedure_line_citations.py`, `_workitem_citation_check.py`, `fix_procedure_line_citations.py`, `fix_citation_drift.py`.
- `AC-4` (REQ-006): `uv run python tools/check_tool_descriptions_sync.py` passes with the three rows gone.
- `AC-5` (REQ-007): The before-and-after citation-check runs over open Plans and procedures report identical findings.
- `AC-6` (REQ-008): `uv run python tools/run_validation_gates.py` passes.

## Tests
- `tests/tools/test_fix_citation_drift.py` (new), characterization over a fixture git repository (pattern of `tests/tools/test_manage_binaries.py`):
  - A document citing a line moved by a later commit is renumbered (`moved`), cited content verified, with `--base` set to the fixture base revision.
  - A citation whose content was deleted is reported (`removed`) and not rewritten.
  - A citation matching two positions is reported (`ambiguous`) and not rewritten.
  - A content-changed citation stays `mapped` (reported) unless `--accept-mapped` renumbers it while the claim symbol is inside the mapped block.
  - `--dry-run` writes nothing; a write run applies atomically; a second run over an already-corrected document changes nothing (exit 0).
  - A clean document (every citation `ok`) exits 0 with the document byte-identical (`REQ-004` no-op criterion).
- `tests/tools/test_fix_procedure_line_citations.py` (new), fixture pattern of `tests/tools/test_check_procedure_line_citations.py`:
  - A clean procedure document exits 0 and stays byte-identical, both without and with `--apply`.
  - Without `--apply` the fixer only prints (dry-run default), file unchanged.
  - A stale single-identifier citation is re-cited to the tight range containing it within `--window`.
  - A line quoting more than one identifier is rewritten to the symbol-only form.
  - A cited file that does not exist is reported and never rewritten.
- Existing `tests/tools/test_check_procedure_line_citations.py`, `tests/tools/test_check_plan_citations.py`, `tests/tools/test_workitem_citation_check.py`, and `tests/tools/test_check_tool_descriptions_sync.py` run unchanged as regression guards (`REQ-005`, `REQ-006`).

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` loses the three retired rows (`REQ-006`). No `docs/*.md` change is required (`N/A: no docs/ file references the retired tools — checked in Step 2`); no `skills/`, `rules/`, or `prompts/` change is made (the Issue forbids editing skill citation rules, and none of the retired names is referenced there anyway).

## Assumptions
- The memo1 owner-confirmation policy ("examine in detail and proceed with the recommended option") resolves the Issue's "AI Implementation Instruction: ... stop for confirmation before retiring any tool" and the "Retiring more than one file needs explicit user confirmation first" constraint as owner-confirmation items decided in Design decisions D1, D3, D4; the owner can veto before implementation starts. This Plan is document-only; no file is deleted until the frozen Plan is implemented.
- `tools/` is rsync-adjacent tooling: no `scripts/` or `config/` file changes, so no `deploy.sh` line changes are needed (the `fill_affected_areas.py` run records the per-file deploy impact).
- The checker and Plan-citation tools staying byte-identical is sufficient to keep the procchk001 Plan's `_IN_PROCESS` entry and check-table row valid without any coordination run between the two Plans.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `verify_procedure_citations.py` or `locate_citation_candidates.py` was used by ad-hoc manual review after creation, since using them changes documents, not the tools (the Issue states this is 不明) | Git commits record tool-authored effects only when the commit message names the tool; only `fix_citation_drift.py` has such a record | Repo evidence is decisive against keeping them as general tools: zero tests, zero skill/rule/CI references, defaults pinned to archived documents, zero consumers besides each other; the capabilities they add are reproduced by the checker's `drift` output and `check_plan_citations`. If a need surfaces, restoring them is `git revert` of one deletion commit | False |
| UNK-02 | Whether `fix_citation_drift.py` was used in the 2026-12-13 rebase cycle: commit `43e04128d` re-resolved citations without naming the tool, so the last named use stays 2026-11-30 (`cf657e2ea`) | Commit bodies do not record which citation tool produced each re-cite | Keep-plus-test disposes the tool correctly under either answer: if it is in live use the tests protect a live path immediately, if not, tests make a later retirement decision evidence-based. A future audit finding no use can file a follow-up retirement issue | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for these same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/tools/test_fix_citation_drift.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/tools/test_fix_procedure_line_citations.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tools/verify_procedure_citations.py` | Delete | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/locate_citation_candidates.py` | Delete | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/fix_procedure_citations.sh` | Delete | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 145 (re-measured at HEAD `624fda63f`) | High (100% single author) | not applicable (not rsynced) |

## Design
Path classification: Path B. Six target rows, two new test modules, three deletions, and an inventory edit exceed the Path A limit; the consumer scan ran in Step 3 and the Path B analyses completed in Step 5 (`workflow-path-b.md`). Design decisions follow `skills/python-design` applied narrowly (Step 4 decision entries and the phase list).

### Architecture and contracts
- The citation family after the change: `check_procedure_line_citations.py` (report, per document, `drift` with the real line) → `fix_procedure_line_citations.py` (apply the checker's findings to the document) → `fix_citation_drift.py` (renumber after a rebase through git diff mapping) → `check_plan_citations.py` (read-only print for Plan claims). No surviving tool imports another; `locate` was the only cross-import in the family and it dies with its pair. `tools/fix_citation_drift.py:49` imports `tools._workitem_fields.source_plan` (for `--base auto`), shared and untouched.
- `tools/` is not in `.importlinter`'s `root_packages`, so the import-layer contract does not bind these scripts; the one-way pairing above is the local convention enforced by review (checked in Step 3).
- Public contract changes: none for survivors. Deletions remove three commands; `check_procedure_line_citations.py` keeps `main(argv)`, `--quiet`, and exit codes 0/1/2 exactly as the procchk001 Plan's check table and `_IN_PROCESS` entry expect.

### Design decisions (alternatives, compatibility impact)
- `D1` — Retire `verify_procedure_citations.py` and `locate_citation_candidates.py` without merging. The Issue's Implementation Intent prefers "merging read-only reporting into `check_procedure_line_citations.py` as report options"; that alternative was examined and rejected: (a) verify is not a general reporter — its defaults pin it to archived documents and its `--plan` default is appended unconditionally (`tools/verify_procedure_citations.py:60-70`), so a merge would first require rewriting its CLI; (b) its unique value (candidate lines for a stale citation) already exists in the checker as `drift: ... found at line N` (`tools/check_procedure_line_citations.py:83-84`); (c) its bare-form handling (`line 12`, `Name (12)`) is handled by `fix_citation_drift.py`, which is kept; (d) merging would add modes to the one tool procchk001 pins for stability and tests. Zero consumers, zero tests, zero recorded uses since creation (`672201509`, `a7cb3afec`, 2026-11-28). Compatibility impact: none in-repo (no callers); external ad-hoc use is `UNK-01` with `git revert` as the restore path.
- `D2` — Keep `fix_procedure_line_citations.py` and add tests. Evidence of current use: created 2026-12-09 together with its batch wrapper for the 20261207 procedure cycle, and it implements the "one line, one line-level identifier" rule that `skills/code-implementation/workflow-edge.md` states (its docstring cites the rule). The Issue keeps a repair tool "only if the evidence shows current use"; the evidence is thin but nonzero, and the alternative (retire it) has no replacement: `apply_procedure_corrections.py` applies hand-written JSON tables, a different function. The untested-while-kept risk the Issue names is answered by the new test module, not by deletion. Alternative rejected: retire (loses the only automatic re-citer that enforces the skill's citation rule on procedure documents).
- `D3` — Keep `fix_citation_drift.py` and add tests. It is the only automatic post-rebase renumberer, the repository rebases every sync cycle, and its one recorded named use (`cf657e2ea`, 2026-11-30) is 13 days before the Issue, not stale. It is also the Issue's central risk (untested, 580 lines, radon F-rank `process_document`): the mitigation the Issue itself asks for is tests. Alternative rejected: retire (would make the next rebase's citation renumbering manual, the labor `cf657e2ea` records). `UNK-02` tracks the usage evidence gap.
- `D4` — Retire `fix_procedure_citations.sh`. Its hardcoded `implementations/20261207-161213_*.md` glob matches zero files at HEAD (documents archived), its only content is a loop over the two kept tools, and no live file references it. Deleting it prevents the next cycle from inheriting a dead wrapper; the batch need is a one-line `for f in implementations/*.md; do uv run python tools/fix_procedure_line_citations.py "$f"; done` whenever it returns. The `_documented_tool_files` checker parses only backticked `.py` names (`tools/check_tool_descriptions_sync.py:69-71`), so its row removal is a documentation action, not a checker coupling.
- `D5` — No merge into the checker and no flag additions anywhere: every survivor stays byte-identical (`REQ-005`), which is also what keeps the procchk001 `_IN_PROCESS` equivalence test valid regardless of which Plan lands first.

### Path B analyses (Step 5)
- Architecture: the six files import standard library plus `tools._tool_common` (`tools/check_plan_citations.py:29`) and `tools._workitem_fields` (`tools/fix_citation_drift.py:49`) only; `.importlinter` excludes `tools/`; deleting `verify` removes the only citation-family import edge (Step 3).
- Dependency graphing: `tools/scan_change_consumers.py` (seeds: the six tools) found the consumer sets recorded in Background — no test consumer for the four untested tools (testmon lists only `test_check_procedure_line_citations.py` and `test_check_plan_citations.py`), no config or hook consumers. Files requiring changes: exactly the six rows above (checked in Step 3).
- Historical: churn in 30 days is 1-3 commits per file (creation commits; `fix_citation_drift.py` 3, `fix_procedure_line_citations.py` 2, others 1); no high-churn file is touched (checked in Step 3, Step 5). radon over the five Python family files: `fix_citation_drift.py` `process_document` F, `main` D, `resolve` C; `fix_procedure_line_citations.py` `fix_document` D; the rest C — the untested functions are exactly the complex ones, which is what the Phase 1 tests target (checked in Step 5).
- Operational dependency inspection: N/A — no MCP server, service port, database file, or dependency version is touched, so no `ss`/`fuser`/`pip-audit` run applies. Persisted schema check: N/A (no DDL or migration) (checked in Step 3).
- Validation quality baseline (Step 5, commands recorded in the Validation plan): vulture (min-confidence 80) over the four Python targets reported no findings; bandit over the same four files reported 7 pre-existing High-confidence findings (fixed-argv `subprocess` usage, the pattern already carried with `# nosec` justifications in this repository); no entry in `tools/check_module_size_tools_baseline.txt` names any citation tool, so no size pin applies (checked in Step 5).

### Predictable fallout checklist (Step 3, `workflow-edge.md`)
- Module size: only deletions and test-file creations; no file grows; no baseline entry applies (checked in Step 5). Not affected.
- Skill size: no skill, rule, prompt, template, `routing.md`, or `AGENTS.md` line names any retired tool (checked in Step 2). Not affected.
- Pinned counts: `tests/tools/test_check_tool_descriptions_sync.py:95-103` pins the weak-verb prose count; this Plan adds no `WEAK_VERB_TOOLS` entry and removes none (`verify`/`locate`/`fix` are allowed verbs, `tools/check_tool_descriptions_sync.py:46-51`), so the pinned word stays "seven" at HEAD and must still be re-read at edit time because sibling Plans (`testhost001`) may change it first. No other pinned count applies (checked in Step 3).
- Tool inventory: row 6 is the target row; `check_tool_descriptions_sync.py` itself is not modified (no entry, no exemption change). The deleted `.py` rows and the deleted files must land in one commit (release unit 1) (checked in Step 3).
- Generated blocks: `tools/` is not a generated-reference-table domain and no `docs/` content names the retired tools (checked in Step 2). Not affected.

## Implementation steps
1. **Phase 1: Lock the surviving repair tools with tests** (rows 1-2; independently validatable — pure additions, no existing file changes)
   - [ ] Write `tests/tools/test_fix_procedure_line_citations.py` covering the clean-document no-op, dry-run default, `--window` re-cite, multi-identifier symbol-only rewrite, and never-rewrite-missing-file cases against `tools/fix_procedure_line_citations.py` unchanged (`REQ-004`; `tests/tools/test_fix_procedure_line_citations.py`)
   - [ ] Write `tests/tools/test_fix_citation_drift.py` over a fixture git repository covering `ok`/`moved`/`removed`/`ambiguous`/`mapped`, `--accept-mapped`, `--dry-run`, the already-corrected second pass, and the clean-document no-op against `tools/fix_citation_drift.py` unchanged (`REQ-004`; `tests/tools/test_fix_citation_drift.py`)
2. **Phase 2: Retire the dead entry points and sync the inventory** (rows 3-6; release unit 1)
   - [ ] Run the before-and-after citation baseline: `uv run python tools/check_procedure_line_citations.py` over every open `implementations/*.md` and `uv run python tools/check_plan_citations.py` over every open `plans/*.md` claim line; record the output (`REQ-007`; `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Delete `tools/verify_procedure_citations.py`, `tools/locate_citation_candidates.py`, and `tools/fix_procedure_citations.sh` (`REQ-002`, `REQ-003`; `tools/verify_procedure_citations.py`, `tools/locate_citation_candidates.py`, `tools/fix_procedure_citations.sh`)
   - [ ] Delete the three matching rows from `tools/TOOL_DESCRIPTIONS.md` in the same commit (`REQ-006`; `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Re-run the citation parity comparison and the full validation sequence (Validation plan) (`REQ-007`, `REQ-008`)

No deploy step: no `scripts/` or `config/` file changes (`skills/deploy` hand-off not needed).

### Release units
**Unit**: retire-and-inventory | **Phases**: 2 | **Reason**: rows 3-6 cannot land apart — `check_tool_descriptions_sync.py` reports a stale documented row for each deleted `.py` tool whose row remains (`tools/check_tool_descriptions_sync.py:132-136`), so the two file deletions and the row removals must land in one commit; `fix_procedure_citations.sh` has no checker coupling but its row is removed in the same commit for a single coherent inventory change.

## Validation plan
Baseline (Step 5, commands run at clean HEAD `39ce3a226`): `radon cc` on the five family files (results in the Path B analyses); `uv run vulture tools/verify_procedure_citations.py tools/locate_citation_candidates.py tools/fix_procedure_line_citations.py tools/fix_citation_drift.py --min-confidence 80` (no findings); `uv run bandit -r tools/verify_procedure_citations.py tools/locate_citation_candidates.py tools/fix_procedure_line_citations.py tools/fix_citation_drift.py -c pyproject.toml` (7 pre-existing High-confidence subprocess findings; three of the four files are deleted, the survivors' findings are pre-existing baseline); repo-wide diff-cover baseline recorded in the procchk001 Plan's Validation plan (suite 4 failed / 19465 passed / 1 skipped at clean HEAD, all failures registered in `tools/known_test_failures_baseline.txt`; diff-cover reported no diff lines at a clean tree). The Plan raises diff-cover coverage to the `rules/toolchain.md` section 7 threshold (`--fail-under=90`): the new test modules are the diff, and the fixture git-repository pattern (`tests/tools/test_manage_binaries.py`) keeps them hermetic.

| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_fix_citation_drift.py` | Unit (fixture git repository) | `uv run pytest tests/tools/test_fix_citation_drift.py` | All cases pass against the unchanged tool (AC-2) |
| `tests/tools/test_fix_procedure_line_citations.py` | Unit (fixture procedure documents, pattern of `tests/tools/test_check_procedure_line_citations.py`) | `uv run pytest tests/tools/test_fix_procedure_line_citations.py` | All cases pass; clean document byte-identical (AC-2) |
| `tools/verify_procedure_citations.py`, `tools/locate_citation_candidates.py`, `tools/fix_procedure_citations.sh` | Deletion check | `rg -F "verify_procedure_citations|locate_citation_candidates|fix_procedure_citations" .` | Only historical records (plans, implementations/done, issues/done, commit history) match; no live reference (AC-1) |
| `tools/TOOL_DESCRIPTIONS.md` | Existing regression tests + checker | `uv run pytest tests/tools/test_check_tool_descriptions_sync.py`; `uv run python tools/check_tool_descriptions_sync.py` | Live-versus-documented inventory passes with three fewer rows (AC-4) |
| Parity of surviving checks | Before-and-after run | `uv run python tools/check_procedure_line_citations.py implementations/<each>.md --quiet` for every open procedure document and `uv run python tools/check_plan_citations.py plans/<plan>.md` before and after Phase 2 | Identical findings both sides; zero findings expected at HEAD (AC-5) |
| Whole diff | Gates + suite + coverage | `uv run ruff format --check` / `uv run ruff check` on changed files; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `uv run bandit -r tools/ -c pyproject.toml` on changed files; `uv run pytest tests/`; diff-cover sequence with `--fail-under=90`; `uv run python tools/run_validation_gates.py` | All gates green; diff coverage at or above 90% (AC-6) |

## Risks
- **Risk**: retiring `verify_procedure_citations.py` removes a citation-review lens nobody used but somebody might reach for after a rebase → **Mitigation**: the surviving pair covers the workflow — `check_procedure_line_citations.py` reports `drift` with the real line, `fix_citation_drift.py` renumbers through diff hunks including bare forms; restoring the retired pair is `git revert` of one deletion commit (`UNK-01`).
- **Risk**: characterization tests written against the F-complexity `fix_citation_drift.py` may surface latent bugs → **Mitigation**: the tests lock current behavior (the Issue's `REQ-005` forbids behavior change); any surfaced defect is recorded as a new issue, not fixed inside this Plan.
- **Risk**: the deletion commit and the `tools/TOOL_DESCRIPTIONS.md` row removals land apart and the inventory checker fails the tree → **Mitigation**: rows 3-6 are one release unit validated by `tests/tools/test_check_tool_descriptions_sync.py` plus `check_tool_descriptions_sync.py` itself before commit.
- **Risk**: cross-plan write collisions on `tools/TOOL_DESCRIPTIONS.md` (re-measured at HEAD `624fda63f`: `tools/check_plan_target_overlaps.py` reports three Frozen Plans targeting it — this Plan, the toolinv001 Plan, and the compatshim001 Plan; the `testhost001`, `adrpres001`, and `procchk001` Plans the Step 8b check listed are implemented and archived) → **Mitigation**: judged compatible row by row — `compatshim001` adds the new `_compat_pattern_prefilter.py` row and refreshes the `check_compat_shims.py` cell, `toolinv001` removes 15 retired one-shot rows plus three prose mentions and adds a `Tool lifecycle` section, and this Plan removes the three citation rows none of them touches. Only row anchors shift as sibling Plans land, so the implementer MUST re-read `tools/TOOL_DESCRIPTIONS.md` immediately before editing; a rebase that moves citation anchors is re-resolved by `tools/fix_citation_drift.py` — the tool this Plan tests first (Phase 1 before Phase 2).
- **Risk**: surviving `fix_citation_drift.py` keeps 3 High-confidence bandit findings (fixed-argv `subprocess` git calls) → **Mitigation**: pre-existing baseline at HEAD; changed-file bandit runs only on the new test modules; the existing `# nosec` justification convention applies if any line moves.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: add `tests/tools/test_fix_procedure_line_citations.py` and `tests/tools/test_fix_citation_drift.py` | Completed | — | 20261213-203432 | 23 tests pass in both new modules, deterministic across three runs, ruff and mypy clean, gates pass, diff-cover exit 0 with no coverage-measured diff lines |
| 2 | Phase 2: delete the three retired files, sync `tools/TOOL_DESCRIPTIONS.md`, parity run, full validation | Completed | — | 20261213-203432 | Release unit 1 three files git rm in one commit with the three inventory rows, row count 290 to 287, sync check exit 0, AC-1 residual matches only historical records, AC-5 parity delta is only the three retired tools own procedure docs plus the plan line count 482 to 479, full suite 19611 passed 1 skipped no failure, survivors byte-identical per AC-3 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-175457_01_tests_tools_test_fix_citation_drift.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-175457_02_tests_tools_test_fix_procedure_line_citations.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-175457_03_tools_verify_procedure_citations.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-175457_04_tools_locate_citation_candidates.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-175457_05_tools_fix_procedure_citations.sh.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-175457_06_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261212-130112_citetool001_consolidate-citation-tools.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-101650
- **Evidence revision**: 37e7517f72e6ab4c4357a4c87fcb8f584835a9c8
- **Related target files**: tests/tools/test_fix_citation_drift.py, tests/tools/test_fix_procedure_line_citations.py, tools/verify_procedure_citations.py, tools/locate_citation_candidates.py, tools/fix_procedure_citations.sh, tools/TOOL_DESCRIPTIONS.md — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary / Acceptance Criteria ("Each of the six tools has a recorded disposition") | `tests/tools/test_fix_citation_drift.py` | 1 | AC-2 | `uv run pytest tests/tools/test_fix_citation_drift.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes ("Add tests for every surviving tool that has none, including a before and after check that a repair tool changes nothing in a document that has no findings") | `tests/tools/test_fix_citation_drift.py` | 1 | AC-2 | `uv run pytest tests/tools/test_fix_citation_drift.py` | Confirmed by repository evidence |
| REQ-004 | Same as the `tests/tools/test_fix_citation_drift.py` row | `tests/tools/test_fix_procedure_line_citations.py` | 1 | AC-2 | `uv run pytest tests/tools/test_fix_procedure_line_citations.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes ("Apply the decision: merge, keep, or retire each tool"); zero consumers (Step 3) | `tools/verify_procedure_citations.py` | 2 | AC-1 | Deletion check in the Validation plan | Confirmed by repository evidence |
| REQ-002 | Required Changes; pinned argparse defaults at `tools/verify_procedure_citations.py:60-70` (Step 2) | `tools/verify_procedure_citations.py` | 2 | AC-1, AC-3 | Deletion `rg` check | Confirmed by repository evidence |
| REQ-001 | Same disposition evidence as `tools/verify_procedure_citations.py` | `tools/locate_citation_candidates.py` | 2 | AC-1 | Deletion check in the Validation plan | Confirmed by repository evidence |
| REQ-002 | Import coupling at `tools/locate_citation_candidates.py:35` (Step 2) | `tools/locate_citation_candidates.py` | 2 | AC-1, AC-3 | Deletion `rg` check | Confirmed by repository evidence |
| REQ-001 | Background: the Issue lists six tools; the wrapper is their live consumer (Step 3) | `tools/fix_procedure_citations.sh` | 2 | AC-1 | Deletion check in the Validation plan | Confirmed by repository evidence |
| REQ-003 | Dead glob evidence: zero matches for `implementations/20261207-161213_*.md` at HEAD (Step 2) | `tools/fix_procedure_citations.sh` | 2 | AC-1, AC-3 | Deletion `rg` check | Confirmed by repository evidence |
| REQ-006 | Required Changes ("Update `tools/TOOL_DESCRIPTIONS.md`"); stale-row logic at `tools/check_tool_descriptions_sync.py:132-136` (Step 3) | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-4 | `tests/tools/test_check_tool_descriptions_sync.py`; `uv run python tools/check_tool_descriptions_sync.py` | Confirmed by repository evidence |
| REQ-007 | Acceptance Criteria ("reports the same findings before and after the merge") | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-5 | Before-and-after runs of `check_procedure_line_citations.py` and `check_plan_citations.py` | Derived from confirmed evidence |
| REQ-005 | Constraints ("check_plan_citations.py stays available at its documented skill step"); procchk001 dependency line | N/A: constraint on reference files, no modification target | 1, 2 | AC-3 | `git diff` scope check; existing test modules unchanged | Confirmed by repository evidence |
| REQ-008 | Acceptance Criteria | N/A: repository-wide validation gate run, no file target | 2 | AC-6 | `uv run python tools/run_validation_gates.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-175457 -->
