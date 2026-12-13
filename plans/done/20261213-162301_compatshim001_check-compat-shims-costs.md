## Goal
- Cut the measured wall time of the `check-compat-shims` commit hook from 24.58-25.04 s to under 12 s without changing a single thing it checks, by removing the two costs the measurement shows are avoidable (84 compat regexes run against every one of 504,460 lines, and `ast.parse` run on 1,457 Python files of which 105 can produce an AST finding), and by recording the whole-tree requirement together with the CI fact the Issue states incorrectly.

## Priority
Low

## Scope
- **In-Scope**: a new private helper module that derives, per compat pattern, the literal substrings every match must contain, plus the literal set the AST rules require; the literal guard inside `python_nodes`; the call site in `check_compat_patterns`; a `--jobs` option that runs the per-file `check_all` loop through a process pool; the tool-inventory row for the new helper; equivalence and kill tests in `tests/tools/test_check_compat_shims.py`; the `docs/00_governance/governance_04_documentation-checks.md` section 4 record of what needs the whole tree; a byte-negative rewrite of the `rules/tool-gates.md` row 40 Notes cell.
- **Out-of-Scope**: any change to the hook (`pass_filenames: false`, both flags, the entry itself, its order), to the tool's default scan set, to the allowlist (`tools/compat_exceptions.toml`), to the compat pattern table, to the CI workflow, and to `rules/tool-gates.md`'s ceiling or its baseline file; fixing individual findings the tool reports; every other hook (`mypy` is the parent Issue's separate target).
- **Dependencies**: `N/A: none` — the parent plan implements none of this and only filed the Issue and its measurement budget.
  - no ordering dependency.

## Background
`docs/00_governance/governance_04_documentation-checks.md` section 4 documents this checker, and its `GV-017` paragraph (`:292-299`) states that `check_compat_shims.py` is wired at three enforcement points: the `Backward Compatibility Check` workflow, the `check-compat-shims` pre-commit hook (which passes both opt-in flags), and the `rules/tool-gates.md` validation-gates row (which runs the checker without them). The Issue under this Plan claims the CI point does not exist and recommends correcting the tool's help text to match; that claim is contradicted by the repository, and this Plan corrects the Issue instead of the tool (see `Problem` and `Design`). This Plan is the follow-up the `hookperf001` plan (`plans/done/20261212-214456_hookperf001_hook-and-suite-timing.md`) filed for the second-most-expensive commit-time hook.

## Problem
Verified at HEAD `43f827d89` on the same 4-thread host (`os.cpu_count()` = 4) on 2026-12-13. Two runs each unless stated; every exit code is 0.

| Command | Wall | Result |
|---|---|---|
| `uv run pre-commit run check-compat-shims --all-files` | 25.04 s / 25.00 s | Passed |
| `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` | 24.76 s / 24.69 s | `All checks passed` |
| `uv run python tools/check_compat_shims.py` (no flags) | 23.40 s / 23.40 s | `All checks passed` |
| `uv run python tools/check_compat_shims.py --check-removed-names` | 24.58 s | `All checks passed` |
| `uv run python tools/check_compat_shims.py --check-doc-symbols` | 23.46 s / 23.38 s | `All checks passed` |
| `uv run python tools/check_compat_shims.py scripts/db/helper.py` | 0.13 s | `All checks passed` |
| `uv run pre-commit run check-compat-shims --files docs/22_mcp/mcp_04_05_git.md` | 25.11 s / 24.95 s | Passed — one staged file still costs the whole tree |
| `uv run pre-commit run check-compat-shims --files rules/tool-gates.md` | 0.21 s | Skipped: `(no files to check)` — no trigger match |

Three claims in the Issue are wrong or unreproducible, and all three change what the right fix is:

1. **CI does run this tool.** `.github/workflows/backward-compat-check.yml` (name `Backward Compatibility Check`, `on: push`/`pull_request` with a `paths:` filter over `scripts/**/*.py`, `docs/**/*.md`, `tests/**/*.py` and the three compat tool files) runs `python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` at `:46`. `.github/workflows/ci.yml` has no such step (`rg -c "check_compat_shims" .github/workflows/ci.yml` reports no match), which is what the Issue saw. The tool's help-text claim that "CI and pre-commit pass this flag" (`tools/check_compat_shims.py:675-681`) is therefore **true**, and the Issue's recommended option — "fix the help text" — would make an accurate comment contradict `GV-017`.
2. **The 19.83 s baseline is not reproducible.** `git diff --stat b8f2ccf25 HEAD -- tools/check_compat_shims.py tools/_compat_leftover_phrases.py tools/compat_exceptions.toml` reports nothing: the checker is byte-identical at both revisions. The corpus grew 1643 files / 501,712 lines to 1649 / 504,444 (+0.5%). Running the `b8f2ccf25` tool against the `b8f2ccf25` corpus (exported with `git archive` to `/tmp/opencode/oldcorpus`) on this host today takes 24.76 s. The 19.83 s figure is a measurement-condition artifact; this Plan uses 24.58 s (in-process `main()`) and 25.04 s (hook) as the baseline.
3. **The scan cannot be narrowed for a meaningful saving.** `check_doc_symbols` (`tools/check_compat_shims.py:306-336`) takes `repo_root` and `docs_dir` and ignores any file arguments: it walks `docs/`, collects definitions from `tools/` and resolves references against `scripts/`. It costs 0.27 s. `check_removed_name_reintroduction` is already per-file (`:513-517`, `*.md` only) and costs 1.20 s. So narrowing to staged files would save at most 1.20 s of 24.58 s while weakening the commit-time guarantee the CI point exists to duplicate — and the Issue's own Constraint requires an owner decision before any scope change. The avoidable cost is elsewhere.

Where the 24.37 s of whole-tree `check_all` work actually goes (read-only probes under `/tmp/opencode`, corpus = 1,649 files / 506,093 lines, 1,468 `.py` + 181 `.md`):

| Stage | Cost |
|---|---|
| `check_compat_patterns` — 84 patterns x every line | 16.84 s (69%) |
| AST stages (`check_mcp_health_reexport_import`, `check_gateless_discovery_construction`, `check_contract_guards`) — 4.55 s, 4.50 s, 5.44 s measured apart, sharing one `ast.parse` per file inside `check_all` | about 5.6 s (residual) |
| `check_removed_name_reintroduction` (`--check-removed-names`) | 1.20 s |
| `check_adr_prohibited_patterns` | 0.42 s |
| `check_leftover_phrases` (11 path-scoped phrases) | 0.27 s |
| `check_doc_symbols` (`--check-doc-symbols`) | 0.27 s |
| allowlist load+validate (19 entries), file discovery, `read_text` | 0.08 s total |

Reverified at HEAD `06fdd8112` on 2026-12-13 (same 4-thread host), because the recorded
`Evidence revision` names a commit that is no longer in this repository: the checker with both
flags still reports `All checks passed` with exit 0 in 24.68 s, so the 24.58-24.76 s baseline
stands. The corpus has changed since the table above was measured — upstream work deleted 15
retired `tools/` files — and the current figures are: the tool's default scan set is 1,638 files
(1,457 `.py`, 181 `.md`) totalling 504,460 lines; the hook's `files:` regex matches 1,465 tracked
paths (1,464 of them scanned files — `tools/compat_exceptions.toml` matches the regex but is
neither `.py` nor `.md`), so 174 scanned files are checked in CI yet never trigger the hook (172
`tools/*.py` beyond the two regex-named `.py` tool files, `scripts/eventbus/README.md`,
`tools/TOOL_DESCRIPTIONS.md`); the allowlist now carries 18 `[[compatibility_exceptions]]`
entries; and 105 of the 1,457 `.py` files contain at least one AST-rule anchor name
(`mcp_config`, `McpToolDiscoveryService`, `WorkflowDef`, `RetryPolicy`, `begin_stage_if_new`),
1,352 containing none. `check_attempts_ddl_nullability` is string-based, so it needs no anchor.
`rules/tool-gates.md` is 20,469 B against its 20,480 B ceiling (11 B headroom) and row 40 is
138 B; the Plan recorded 20,470 B and 10 B headroom, a 1 B error: the file has measured 20,469 B
at every revision checked from this Plan's own commit onward. `tools/TOOL_DESCRIPTIONS.md`'s
`check_compat_shims.py` row is at line 133, not 115 (the `Tool lifecycle` section added rows
above it), and that Index table now holds 46 `_`-prefixed private rows, not 59. The per-stage
second shares in the table above, and the 16.84 s to 7.74 s and 5.77 s to 0.77 s probe results,
are the earlier revision's measurements; the Phases re-measure them.

## Reason for Change
The cost is now attributable: 69% of it is one loop that runs 84 case-insensitive regexes against every line of every scanned file, and most of the rest is `ast.parse` on 1,468 files where only 119 contain any of the literals an AST rule can react to. Both are avoidable without touching what is checked, which is the only lever the Issue's own Constraints leave available (no scope narrowing without an owner decision, no weakened coverage, no dropped hook). Recording the corrected CI fact also removes a premise that would otherwise push a future contributor to delete an accurate comment.

## Implementation Intent
Keep the whole-tree scan, the hook, the flags, the pattern table and the exit semantics exactly as they are, and make the two hot loops cheaper by proving they can be skipped: a file that contains none of the literal substrings a pattern's match must contain cannot produce that pattern's finding, and a Python file that contains none of the literals the AST rules read cannot produce an AST finding. Both statements are conservative — a skipped file is provably finding-free — so coverage is unchanged by construction rather than by argument. Add ordered process-pool parallelism behind a `--jobs` option for the remaining per-file work, then record in `rules/tool-gates.md` and `docs/00_governance/governance_04_documentation-checks.md` why the scan is whole-tree and where CI runs it.

## Requirements
- `REQ-001`: a private helper derives, for each entry of `tools/check_compat_shims.py`'s 84-entry compat pattern table, the literal substrings that every match of that pattern must contain, and exposes a function that returns only the patterns whose literals are present in a file's content; a pattern whose shape yields no usable literal is never prefiltered and always runs. `check_compat_patterns` iterates that narrowed list and produces byte-identical issue strings (same text, same line numbers, same order) to today's loop over all 84 patterns.
- `REQ-002`: `tools/_compat_leftover_phrases.py`'s `python_nodes` (`:113-123`) returns no nodes for a `.py` file whose content contains none of the literals every AST rule in `check_all` must see (the names in the contract-guard tables, `begin_stage_if_new`, `lease_duration_sec`, `owner_id`, `lease_expires_at`, and the `mcp_config` re-export name), keeping its one-entry parse cache and its syntax-error behavior; every AST rule still reports a planted positive.
- `REQ-003`: `main()` runs its per-file `check_all` loop through a process pool behind a `--jobs` option defaulting to `os.cpu_count() or 1` — the precedent `tools/run_validation_gates.py:334-344` already sets — with `--jobs 1` keeping the current single-process path. Pool workers load the allowlist in a worker initializer (Python 3.14's `forkserver` start method does not inherit globals set in `main()`, measured), findings keep the current sorted-file-path order, printing stays after collection, and a worker exception makes the tool exit 1 instead of reporting fewer findings.
- `REQ-004`: nothing about what is checked changes: `.pre-commit-config.yaml:36-41` stays as it is (`pass_filenames: false`, `entry: uv run python -m tools.check_compat_shims --check-removed-names --check-doc-symbols`, the `files:` trigger regex), `main()`'s default scan set (`tools/check_compat_shims.py:713-725`) and its `done/` exclusion (`:737-741`) stay as they are, the compat pattern table, the allowlist and the two opt-in flags stay as they are, and the help text at `:675-681` keeps its CI sentence because `.github/workflows/backward-compat-check.yml:46` supports it.
- `REQ-005`: the size gates pass with no baseline change: `tools/check_compat_shims.py` stays at or below the 35,814 B recorded in `tools/check_module_size_tools_baseline.txt:3` (that baseline only shrinks, so any net growth fails the gate) — which is why the new logic lives in the helper — and the new helper stays under the 32,768 B `tools/` gate.
- `REQ-006`: the new helper is registered in `tools/TOOL_DESCRIPTIONS.md`, because `tools/check_tool_descriptions_sync.py:131-140` errors on any `tools/` file not mentioned there, and the `check_compat_shims.py` row's wording is refreshed to name `--jobs`.
- `REQ-007`: the whole-tree requirement is recorded where the governance document and the gate table already speak about this checker: `docs/00_governance/governance_04_documentation-checks.md` section 4 gains the per-stage whole-tree reason with the measured shares, the 1,464-trigger versus 1,638-scan asymmetry, and the corrected timing baseline; `rules/tool-gates.md` row 40's empty Notes cell gains "whole-tree scan by design; CI runs it too" through a rewrite that is byte-negative (measured −4 B for the candidate row), so the file stays under its 20,480 B ceiling with its headroom of 11 B and no baseline entry is added.
- `REQ-008`: the existing suites stay green: all 113 nodes of `tests/tools/test_check_compat_shims.py`, `tests/tools/test_run_validation_gates.py` (including `test_live_precommit_config_has_no_drift`), `tests/tools/test_no_compatibility_policy_gate.py` (hook and CI invocation parity), `tests/tools/test_check_tool_descriptions_sync.py`; `uv run python tools/run_validation_gates.py` and `uv run pre-commit run --all-files` exit 0.

## Implementation Target Files
**Freeze status**: Frozen (`rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze) — Initial validation ran on every row at Step 8b; the pre-freeze checks
(`tools/finalize_plan.py --apply`) passed, and the overlap report
(`tools/check_plan_target_overlaps.py`: one finding on `tools/TOOL_DESCRIPTIONS.md`, judged
compatible in `Assumptions`).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_compat_pattern_prefilter.py` | New | derive the necessary literal substrings per compat pattern and expose the per-file live-pattern list, plus the literal set the AST rules require, and host the generic ordered process-pool runner the Design places here so row 3 stays at its baselined size | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`, `AC-1`, `AC-2`, `AC-4` | 84 patterns x 506,093 lines measured 16.84 s of the 24.37 s whole-tree `check_all`; the same loop with a per-pattern literal `in` prefilter measured 7.74 s with byte-identical findings over 210 planted and live findings, mean 31.4 of 84 patterns surviving per file, 8 patterns with no usable literal (checked in Step 3) | `tests/tools/test_check_compat_shims.py` | Verified |
| `tools/_compat_leftover_phrases.py` | Modify | make `python_nodes` skip `ast.parse` for a `.py` file containing none of the literals every AST rule in `check_all` must see | `REQ-002`, `AC-2` | `python_nodes` (`:113-123`) is the shared one-entry-cached parse for the three AST stages, which cost 4.55 s, 4.50 s and 5.44 s when run apart and about 5.6 s inside `check_all`; guarding the parse by literals measured 5.77 s to 0.77 s with the same 3 findings, because only 119 of 1,468 `.py` files contained a guarded literal at the earlier revision; at `06fdd8112` the anchor set (`mcp_config`, `McpToolDiscoveryService`, `WorkflowDef`, `RetryPolicy`, `begin_stage_if_new`) matches 105 of 1,457 `.py` files, so 1,352 yield no AST finding | `tests/tools/test_check_compat_shims.py` | Verified |
| `tools/check_compat_shims.py` | Modify | call the prefiltered pattern list from `check_compat_patterns`, and run `main()`'s per-file loop through an ordered process pool behind a new `--jobs` option, keeping the hook entry, the default scan set, the flags and the help text unchanged | `REQ-001`, `REQ-003`, `REQ-004`, `REQ-005`, `AC-1`, `AC-3`, `AC-4`, `AC-7` | read-only monkeypatch of the live module through the real `main()`: 24.58 s unpatched, 15.33 s with the compat prefilter, 10.46 s with both prefilters, identical stdout and exit 0 each time; `check_all` over the corpus 24.37 s serial versus 9.25 s in a 4-worker pool and 4.80 s prefiltered plus pooled, findings identical in every run; `tools/check_module_size_tools_baseline.txt:3` records 35,814 B as a shrink-only ceiling for this file (checked in Step 3) | `tests/tools/test_check_compat_shims.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | add the "Shared base" row for the new helper and refresh the `check_compat_shims.py` row so its wording names `--jobs` and the prefilter | `REQ-006`, `AC-5` | `tools/check_tool_descriptions_sync.py:131-140` reports "exists in `tools/` but is not mentioned in `TOOL_DESCRIPTIONS.md`" for any unmentioned file, including `_`-prefixed helpers (46 such rows exist in the Index table at `06fdd8112`); `tools/TOOL_DESCRIPTIONS.md:133` is the checker's current row (it was row 115 when this Plan was written; the `Tool lifecycle` section added rows above it) | `tests/tools/test_check_tool_descriptions_sync.py` | Verified |
| `tests/tools/test_check_compat_shims.py` | Modify | add the equivalence test between the prefiltered checker and an unfiltered reference over planted positives, a planted positive per AST rule, and the `--jobs` parity plus worker-failure checks | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-008`, `AC-2`, `AC-7` | the module holds 113 nodes at 56,405 B today and the live corpus reports 0 findings, so an equivalence test is only meaningful over planted text — the probes recorded 210 findings when the allowlist is bypassed, and 3 findings in allowlisted files for the AST rules (checked in Step 3) | `tests/tools/test_check_compat_shims.py` | Verified |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | record in section 4 which stage needs the whole tree and why, the corrected 24.58 s / 25.04 s baseline, and the trigger-versus-scan asymmetry | `REQ-007`, `AC-6` | section 4 (`:92-101`) lists the scanned directories and `:292-299` names the three enforcement points including the workflow; the hook's `files:` regex matches 1,464 scanned paths while the tool's default set scans 1,638 files, so 174 files (172 `tools/*.py` beyond the two regex-named `.py` tool files, `scripts/eventbus/README.md`, `tools/TOOL_DESCRIPTIONS.md`) are checked in CI but never trigger the hook (reverified at `06fdd8112`) | `uv run python tools/run_validation_gates.py` | Verified |
| `rules/tool-gates.md` | Modify | fill row 40's empty Notes cell with the whole-tree reason and the CI fact through a rewrite whose net byte change is negative | `REQ-007`, `AC-6` | `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md` reports 20,469 B against a 20,480 B ceiling: 11 B headroom, no baseline entry for this file; the candidate row measured 138 B becoming 134 B (`-4 B`), and row 40 is 138 B at `06fdd8112` | `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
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
| `.pre-commit-config.yaml` | rows 36-41 are the hook whose entry, `pass_filenames: false` and `files:` trigger regex `REQ-004` keeps unchanged | `REQ-004` |
| `.github/workflows/backward-compat-check.yml` | `:1-18` paths filter and `:46` run step are the evidence that the help text's CI claim is true and the Issue's is not | `REQ-004`, `REQ-007` |
| `tools/_validation_gate_defs.py` | `:396-401` is the `check_compat_shims` gate: no `patterns`, so `run_validation_gates.py` never auto-selects it | `REQ-007`, `REQ-008` |
| `tools/_validation_gate_drift.py` | `:35-41` is the `COMMIT_ONLY_HOOKS` entry whose recorded reason must stay true if anything in this Plan is misapplied to the hook or the gate | `REQ-004`, `REQ-008` |
| `tests/tools/test_no_compatibility_policy_gate.py` | `:225-245` pins that both the hook entry and the CI run step carry `--check-removed-names` and `--check-doc-symbols` and no `--allowlist` | `REQ-004`, `REQ-008` |
| `tests/tools/test_run_validation_gates.py` | `:521-527` asserts the live hook config and `rules/tool-gates.md` produce zero drift errors; `:529-532` asserts every `COMMIT_ONLY_HOOKS` reason is non-blank | `REQ-007`, `REQ-008` |
| `tools/run_validation_gates.py` | `:334-344` is the repo's existing `--jobs` / `os.cpu_count()` precedent this Plan copies, and `:397-406` is the drift command that must stay green | `REQ-003`, `REQ-008` |
| `tools/check_module_size.py` | `tools/check_module_size.py` documents the shrink-only baseline semantics that cap `tools/check_compat_shims.py` at 35,814 B | `REQ-005` |
| `tools/check_module_size_tools_baseline.txt` | row 3 (`check_compat_shims.py	35814`) is the ceiling the implementation must not exceed; the file itself must stay unchanged | `REQ-005` |
| `tools/check_skill_size.py` | `:53-60` names the covered instruction files (`rules/*.md` among them, `docs/` not among them) and `:32` is the `--headroom` report mode | `REQ-007` |
| `tools/check_tool_descriptions_sync.py` | `:91-115` (private modules are exempt from the verb rule) and `:131-140` (every `tools/` file needs a mention) decide what the new helper must and need not add | `REQ-006` |
| `plans/done/20261212-214456_hookperf001_hook-and-suite-timing.md` | records the 19.83 s measurement this Plan supersedes and the follow-up filing it answers; implements none of it | `REQ-007` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`, `REQ-003`): `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` reports `All checks passed` with exit 0 in at most 11 s against the measured 24.58-24.76 s, and `uv run pre-commit run check-compat-shims --all-files` reports `Passed` in at most 12 s against the measured 24.95-25.11 s.
- `AC-2` (`REQ-001`, `REQ-002`): `uv run pytest tests/tools/test_check_compat_shims.py -q` reports 113 or more passed nodes, exit 0, including the new equivalence node, which compares the prefiltered checker against an unfiltered reference over a planted corpus that contains at least one positive per compat pattern category and per AST rule and asserts identical issue strings; the live corpus stays at 0 findings. (The module holds 113 test functions and 56,405 B at `06fdd8112`, and `--collect-only` reports 191 nodes there once parametrization is counted, so the node count only grows.)
- `AC-3` (`REQ-004`): `git diff` names no change to `.pre-commit-config.yaml`, `.github/workflows/backward-compat-check.yml`, `tools/compat_exceptions.toml`, or the `COMPAT_PATTERNS` table; `rg -n "check-compat-shims" -A 5 .pre-commit-config.yaml` still shows both flags and `pass_filenames: false`; `tests/tools/test_no_compatibility_policy_gate.py` stays green.
- `AC-4` (`REQ-005`): `wc -c tools/check_compat_shims.py` reports at most 35,814, `git diff --name-only` does not name `tools/check_module_size_tools_baseline.txt`, and `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` exits 0 with the new helper listed nowhere in the baseline (it is under 32,768 B).
- `AC-5` (`REQ-006`, `REQ-008`): `uv run python tools/check_tool_descriptions_sync.py` exits 0 and names the new helper in `tools/TOOL_DESCRIPTIONS.md`; `uv run python tools/run_validation_gates.py` exits 0; `uv run pre-commit run --all-files` exits 0.
- `AC-6` (`REQ-007`): `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md` reports `rules/tool-gates.md` at or below 20,480 B with `tools/check_skill_size_baseline.txt` unchanged (20,469 B and 11 B headroom before the edit), and `docs/00_governance/governance_04_documentation-checks.md` section 4 names the whole-tree reason per stage, the `backward-compat-check.yml` CI point, and the 1,464-trigger versus 1,638-scan asymmetry.
- `AC-7` (`REQ-003`): `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols --jobs 1` and the same command with `--jobs 4` produce identical stderr and exit 0 on the live corpus, and on a planted corpus produce identical findings; a run whose worker is forced to raise exits 1 and prints a failure rather than reporting fewer findings.

## Tests
- `REQ-001`: a new node in `tests/tools/test_check_compat_shims.py` runs the production (prefiltered) `check_compat_patterns` and a local unfiltered reference loop over one planted corpus, asserting the two issue lists are equal. The planted corpus must include, for each compat pattern category, a line that the pattern matches, so the equality claim is tested against findings rather than against two empty lists — the probes recorded 210 findings over the live corpus with the allowlist bypassed, and 0 with it applied.
- `REQ-001` negative case: a node asserting that a pattern with no derivable literal is still applied to a file that contains none of the other patterns' literals, i.e. that "no anchor" means "never skipped".
- `REQ-002`: a planted positive per AST rule (`check_mcp_health_reexport_import`, `check_gateless_discovery_construction`, each `check_contract_guards` table) in a file that contains that rule's literal, plus a node asserting a file containing none of the guarded literals yields no AST finding; the measured live-corpus AST findings (1 and 2, both in allowlisted files) stay reported the same way they are today.
- `REQ-003`: parity nodes comparing `--jobs 1` against `--jobs` equal to 2 on the live corpus and on a planted corpus (identical stderr and exit code), and a node forcing a worker failure (a planted file whose read raises) and asserting exit 1.
- `REQ-004`, `REQ-008`: no new node — the existing `tests/tools/test_check_compat_shims.py` (113 nodes), `tests/tools/test_run_validation_gates.py` and `tests/tools/test_no_compatibility_policy_gate.py` are the tests, per the Issue's Testing Expectations.
- `REQ-003`, `REQ-008`: re-measure the hook with `uv run pre-commit run check-compat-shims --all-files` twice and record wall times and exit codes, then run `uv run python tools/run_validation_gates.py`.

## Documentation Impact
`docs/00_governance/governance_04_documentation-checks.md` is updated (`REQ-007`): section 4 is the document `docs/00_index.md` maps documentation-check work to (`docs/00_index.md:88`), and it already carries this checker's scanned-directory list and the `GV-017` three-enforcement-points paragraph. `tools/TOOL_DESCRIPTIONS.md` is updated by row 4 for the tool inventory (`REQ-006`). No other `docs/` file changes: `rg -ln "check_compat_shims|check-compat-shims" docs/` matches only `docs/00_governance/governance_01_documentation-policy.md` and `docs/00_governance/governance_04_documentation-checks.md`, and the policy file records no timing or scope claim about this hook.

## Assumptions
- A literal run taken from a pattern's own source text is contained in every match of that pattern, so a file that lacks it cannot yield that pattern's finding. This is the whole basis of `REQ-001`, and it is why a pattern with no usable literal is never prefiltered.
- Matching the literals case-insensitively against the lowercased file content is safe for `COMPAT_PATTERNS`, because `_COMPAT_RE` compiles every compat pattern with `re.IGNORECASE` (`tools/check_compat_shims.py:148-150`); the case-sensitive ADR patterns are not prefiltered.
- The AST rules can only fire on syntax that contains one of the guarded names, so a `.py` file without any of them yields no AST finding; the literal set is derived from the guard tables and rule bodies in `tools/_compat_leftover_phrases.py`, not invented.
- `pool.map` preserves input order, and `main()` already sorts the file list before scanning, so findings stay in the same file-and-line order the tool prints today (measured identical output at `chunksize` 16 and 64).
- The 19.83 s figure and the 24.6 s figure describe the same code, so the difference is measurement conditions (host state at the time), not a behaviour change.
- Step 8b judgement, compatible: `tools/TOOL_DESCRIPTIONS.md` is also targeted by the citetool001 Plan (which deletes the `verify_procedure_citations.py`, `locate_citation_candidates.py` and `fix_procedure_citations.sh` rows) and the toolinv001 Plan (which deletes 15 retired one-shot rows, three prose mentions, and adds a `Tool lifecycle` section). Neither Plan names `check_compat_shims.py` or `_compat_leftover_phrases.py` (`rg -c "check_compat_shims.py"` reports no match in either Plan document), and toolinv001's candidate set is public tools only — its inventory count is "`ls tools/*.py` minus `_`-prefixed helpers" — so the three Plans write disjoint rows of the same table, and `tools/check_tool_descriptions_sync.py` compares the documented name set against the live file set, which an added row and a set of removed rows satisfy independently. No ordering dependency follows. Both of those Plans are now archived (`implementations/done/20261213-181356_*` is toolinv001's executed batch), and `uv run python tools/check_plan_target_overlaps.py` reports no overlap candidate for this Plan at `06fdd8112`.
- The new helper must not embed a compat-pattern literal or a path-scoped leftover phrase verbatim: `tools/_compat_pattern_prefilter.py` is itself a scanned `tools/*.py` file, and the exemption table in `tools/compat_exceptions.toml:192-194` names only `tools/check_compat_shims.py`. Deriving the literals at runtime from the pattern table passed as an argument keeps the helper's own text clean. If an embedded literal ever becomes unavoidable, adding its path to that table is an additional target file, `rules/workflow-lifecycle.md` Fallout class, not a silent edit.
- `tools/check_compat_shims.py` now appears only as target row 3: reading its `COMPAT_PATTERNS` table (`:46-147`), `_COMPAT_RE` (`:148-150`), `check_all` dispatch (`:647-658`), `check_doc_symbols` (`:306-336`), the help text (`:671-690`) and `main()`'s scan and printing code (`:712-780`) is recorded in the generated procedures' `Method` and `Details`, because `rules/workflow-lifecycle.md` Initial validation forbids a path in both `Implementation Target Files` and `Reference Files`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | How many patterns the production literal derivation keeps per file, and therefore where the prefiltered wall time lands: the probe's conservative split approximation kept a mean of 31.4 of 84 patterns and measured 15.33 s for `main()` with that prefilter alone | No measurement of a derivation built from the parsed pattern tree rather than the probe's split approximation | Phase 1 records the measured mean survivor count and wall time on the current 1,638-file corpus; `AC-1` is set at the pooled target (11 s / 12 s), which the measured 4.80 s scan plus startup comfortably covers | False |
| UNK-02 | Whether `--jobs` should default to `os.cpu_count() or 1` or to a lower cap, given this host has 4 threads and the hook runs alongside `mypy` (21.29 s) only in aggregate, never in the same process | No measurement of the whole hook aggregate (`uv run pre-commit run --all-files`) with a 4-worker checker | Resolved by Phase 3's two `--all-files` runs, which measure the aggregate; the owner may lower the default with `--jobs 2` if the aggregate regresses | False |
| UNK-03 | Whether the `rules/tool-gates.md` Notes cell can carry more than the measured 43 B note inside the 11 B headroom, or whether the fuller reason must live only in `docs/00_governance/governance_04_documentation-checks.md` | No byte measurement of a longer Notes rewrite that stays net-negative | Phase 5 measures the candidate row with `wc -c` before writing it and keeps the fuller reason in the governance document, which is not a covered instruction file (`tools/check_skill_size.py:53-60`) | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_compat_pattern_prefilter.py` | New | Low: imported only by `tools/check_compat_shims.py`; no `scripts/` importer exists or is added, and a new `tools/` file is gate-visible (module size, tool inventory) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tools/_compat_leftover_phrases.py` | Modify | Medium: `python_nodes` is the shared parse for three AST rules and is imported only by `tools/check_compat_shims.py` (`:38-43`); a wrong literal set silently disables an AST rule, which `AC-2`'s planted positives are designed to catch | 3 | 1 (two spellings of one author: "Masao Sugimoto", "Masao SUGIMOTO") | not applicable (rsynced) |
| `tools/check_compat_shims.py` | Modify | Medium: runs at every commit that touches `scripts/`, `docs/`, `tests/` or its own tool files, in the `Backward Compatibility Check` CI job, and as the manual `check_compat_shims` gate | 4 | 1 (two spellings of one author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: one added row and one refreshed cell; pinned by `tests/tools/test_check_tool_descriptions_sync.py` | 143 | 1 (two spellings of one author) | not applicable (rsynced) |
|  `tests/tools/test_check_compat_shims.py`  |  Modify  |  Low: test-only additions to a 113-node module no other module imports  |  2  |  1 (two spellings of one author)  |  not applicable (rsynced)  |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Low: prose in section 4; not a covered instruction file, so no size ceiling applies | 19 | 1 (two spellings of one author) | not applicable (rsynced) |
| `rules/tool-gates.md` | Modify | Low: one row's Notes cell, byte-negative; a covered instruction file at 20,469 B against a 20,480 B ceiling | 18 | 1 (two spellings of one author) | not applicable (rsynced) |

## Design
Path B: five implementation rows across `tools/`, `tests/` and `docs/`, three of them Python files under `tools/`, so Step 4's dependency inspection and Step 5's validation-quality baseline both apply. Import direction stays inside the existing contract: `tools/check_compat_shims.py` imports the new helper and `tools/_compat_leftover_phrases.py`; the new helper imports nothing from `tools/` (it takes the pattern table as an argument), which is what keeps the existing one-way dependency acyclic. Validation quality baseline for the three Python rows: `tools/check_compat_shims.py` 35,814 B (baselined, shrink-only), `tools/_compat_leftover_phrases.py` 14,319 B, both under the 32,768 B `tools/` gate; the new helper is new code with a single importer, so `radon`/`vulture`/`bandit` add nothing beyond the size and inventory gates the Step 5 predictable-fallout check names below — they are run in Phase 6 anyway and recorded with their exit codes.

- Corrected premise instead of a code fix (`REQ-004`, `REQ-007`). The Issue asks to correct the tool's help text because it believes no CI step runs the checker. `.github/workflows/backward-compat-check.yml:46` runs it with both flags, and `docs/00_governance/governance_04_documentation-checks.md:292-299` already records three enforcement points naming that workflow. Editing the help text would create a false statement and contradict the governance document, so this Plan keeps the comment and records the missing fact where the Issue said it was missing: the `rules/tool-gates.md` row's Notes cell and governance section 4.
- Why narrowing is refused even though it is the Issue's first option (`REQ-004`). `check_doc_symbols` cannot be scoped at all — its signature takes `repo_root` and `docs_dir` and it resolves doc references against `scripts/` definitions (`tools/check_compat_shims.py:306-336`) — and it costs 0.27 s. `check_removed_name_reintroduction` is already per-file and costs 1.20 s. The remaining 23 s is the base scan, whose whole-tree form is the guarantee: a commit that deletes a shim in one file is only caught if the referencing file is also read, and the 1,464 paths that trigger the hook versus the 1,638 files CI scans shows the local trigger set is already the narrower of the two. Recording the reason is therefore the Issue's sanctioned outcome, and the speed work is additive to it, not a substitute for it.
- Two conservative skips, chosen over four measured dead ends (`REQ-001`, `REQ-002`). Ruled out by measurement, not by argument: running each pattern once over whole file content with `finditer` was slower (22.81 s versus 16.94 s) and produced one finding the per-line loop does not; a single alternation of all 84 patterns was slower (20.37 s); and a single alternation of only the literal anchors was both slower (24.19 s) and not output-identical, because overlapping anchors swallow each other in a non-overlapping `finditer`. The variant that worked is per-pattern `in` checks against the lowercased file content before the per-line regex loop (16.94 s to 7.74 s, findings byte-identical over 210 findings), plus a literal guard on `python_nodes` (5.77 s to 0.77 s, same 3 findings, because 1,349 of 1,468 `.py` files contain none of the guarded names). Both keep the fallback "no usable literal means never skipped", which is what makes a skip safe.
- Parallelism as a separate, ordered layer (`REQ-003`). `check_all` is per-file pure work over already-read content, so a pool is the straightforward 2.6x. The probes established the two operational facts the implementation must respect: Python 3.14's default `multiprocessing` start method is `forkserver`, so a worker does not see a global set inside `main()` — a pool that relied on it reported 216 findings instead of 0 — and the fix is a worker initializer that loads the allowlist in each worker. Ordering is preserved because `pool.map` returns chunks in input order and `main()` sorts its file list first; measured identical findings at `chunksize` 16 and 64, and a regression at 256 (9.28 s), which the implementation records by keeping chunking small. `--jobs 1` keeps today's path as the escape hatch and the reference implementation for the parity tests.
- Size ceiling as a design constraint, not an afterthought (`REQ-005`). `tools/check_module_size_tools_baseline.txt:3` records `check_compat_shims.py` at 35,814 B, and a shrink-only baseline fails on any growth. So the derivation logic, the literal tables and the pool plumbing live in the new helper and in `tools/_compat_leftover_phrases.py`, and `check_compat_shims.py` gains only call sites. If the call sites cannot be made net-negative, the implementation stops and reports rather than re-recording the baseline: raising a grandfathering ceiling is the owner's decision, matching the Issue's Constraint against raising a covered-file ceiling.
- Predictable fallout check (`skills/issue-to-plan/workflow-edge.md` Step 3). Module size: three Python rows, all under their gates, `tools/check_compat_shims.py` at its exact baselined size. Skill size: `rules/tool-gates.md` at 20,469 B with 11 B headroom, edited byte-negatively; `docs/` is not a covered instruction file (`tools/check_skill_size.py:53-60`). Pinned counts: `tests/tools/test_no_compatibility_policy_gate.py:225-245` pins the hook and CI invocations, `tests/tools/test_run_validation_gates.py:521-532` pins hook-to-gate parity and the `COMMIT_ONLY_HOOKS` reason — both unchanged by this Plan, which is why neither is a target row. Tool inventory: the new helper needs a `tools/TOOL_DESCRIPTIONS.md` row (`tools/check_tool_descriptions_sync.py:131-140`), and the private name is exempt from the verb rule (`:99`). Generated blocks: `not affected`, no generated-reference domain is touched. CI: the `Backward Compatibility Check` job runs the tool without `--jobs`, so it inherits the new default; its measured local wall drops, so no CI step or timeout needs a change.
- Not affected. The `check_compat_shims` gate's lack of `patterns` (`tools/_validation_gate_defs.py:396-401`) and its `COMMIT_ONLY_HOOKS` entry (`tools/_validation_gate_drift.py:35-41`) stay as they are, so `run_validation_gates.py` still never runs this checker automatically — the Issue's premise that the gate runner selects it is not true today and this Plan does not change it. `tools/compat_exceptions.toml`, the 11 leftover phrases, the ADR prohibition table and the contract-guard tables keep their content. No `scripts/` or `config/` file changes, so `deploy/deploy.sh` needs no copy-line change (`not applicable (rsynced)`).

## Implementation steps
1. **Phase 1: prefilter helper (row 1)**
   - [ ] Derive, per compat pattern, the literal substrings every match must contain, with "no usable literal means never prefiltered", and expose the per-file live-pattern lookup (`REQ-001`; `tools/_compat_pattern_prefilter.py`)
   - [ ] Expose the AST-guard literal set the helper's own guard tables and rule bodies require (`REQ-002`; `tools/_compat_pattern_prefilter.py`)
   - [ ] Record the measured mean number of patterns surviving per file and the unfiltered-versus-prefiltered loop time on the current 1,638-file corpus (`UNK-01`; `tools/_compat_pattern_prefilter.py`)
2. **Phase 2: AST parse guard (row 2)**
   - [ ] Make `python_nodes` return no nodes for a `.py` file containing none of the guarded literals, keeping the one-entry cache and the syntax-error behavior (`REQ-002`; `tools/_compat_leftover_phrases.py`)
   - [ ] Re-run the three AST stages over the corpus and record the before/after wall times and finding counts (`REQ-002`; `tools/_compat_leftover_phrases.py`)
3. **Phase 3: checker and `--jobs` (row 3)**
   - [ ] Call the prefiltered pattern list from `check_compat_patterns` and confirm the emitted issue strings are unchanged (`REQ-001`; `tools/check_compat_shims.py`)
   - [ ] Add `--jobs` (default `os.cpu_count() or 1`), run the per-file loop through a pool whose workers load the allowlist in an initializer, collect findings in sorted-file order before printing, and turn a worker exception into exit 1 (`REQ-003`; `tools/check_compat_shims.py`)
   - [ ] Confirm the hook entry, the default scan set, the `done/` exclusion, the two opt-in flags and the help text's CI sentence are untouched, and that this file's size did not grow past 35,814 B (`REQ-004`, `REQ-005`; `tools/check_compat_shims.py`)
4. **Phase 4: tool inventory (row 4)**
   - [ ] Add the "Shared base" row for the new helper and refresh the checker's row to name `--jobs` and the prefilter (`REQ-006`; `tools/TOOL_DESCRIPTIONS.md`)
5. **Phase 5: equivalence and parity tests (row 5)**
   - [ ] Add the planted-corpus equivalence test against an unfiltered reference, the no-anchor-is-never-skipped case, and a planted positive per AST rule plus a none-of-the-literals case (`REQ-001`, `REQ-002`; `tests/tools/test_check_compat_shims.py`)
   - [ ] Add the `--jobs 1` versus `--jobs 2` parity nodes and the forced-worker-failure exit-1 node (`REQ-003`; `tests/tools/test_check_compat_shims.py`)
6. **Phase 6: records (rows 6-7)**
   - [ ] Write the per-stage whole-tree reason, the corrected baseline, and the 1,464-trigger versus 1,638-scan asymmetry into section 4, re-measuring the two counts and the AST anchor-hit count at execution time (`REQ-007`; `docs/00_governance/governance_04_documentation-checks.md`)
   - [ ] Rewrite row 40's trigger and Notes cells so the net byte change is negative while the Notes cell names the whole-tree design and the CI point, and confirm the headroom before and after (`REQ-007`; `rules/tool-gates.md`)
7. **Phase 7: verification (no target row)**
   - [ ] Re-measure the hook twice with `uv run pre-commit run check-compat-shims --all-files` and the tool with `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols`, recording wall times and exit codes (`AC-1`; `tools/check_compat_shims.py`)
   - [ ] Run `uv run pytest tests/tools/test_check_compat_shims.py tests/tools/test_run_validation_gates.py tests/tools/test_no_compatibility_policy_gate.py tests/tools/test_check_tool_descriptions_sync.py -q`, `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages tools`, `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`, `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md`, `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/run_validation_gates.py` and `uv run pre-commit run --all-files`, recording each exit code (`REQ-008`; `tools/_compat_pattern_prefilter.py`, `tools/_compat_leftover_phrases.py`, `tools/check_compat_shims.py`, `tools/TOOL_DESCRIPTIONS.md`, `tests/tools/test_check_compat_shims.py`, `docs/00_governance/governance_04_documentation-checks.md`, `rules/tool-gates.md`)
   - [ ] Check whether `deploy/deploy.sh` or `deploy/build_binaries.sh` needs a change: it does not, because no `scripts/` or `config/` file is touched (mandatory deployment check; `REQ-008`; `rules/tool-gates.md`)

### Release units
**Unit**: checker speed-up pair | **Phases**: 2, 3 | **Reason**: the prefilter helper's AST literal set is only exercised through `python_nodes`, and `check_compat_patterns`' equivalence test is only meaningful once the parse guard and the call site both exist; Phases 2 and 3 cannot be validated alone because Phase 2 alone leaves the 16.84 s loop and Phase 3 alone leaves the unguarded parse.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/_compat_pattern_prefilter.py` | Unit: derivation conservatism per pattern, no-anchor patterns never skipped | `uv run pytest tests/tools/test_check_compat_shims.py -q -k prefilter` | new nodes pass, exit 0 |
| `tools/_compat_leftover_phrases.py` | Unit: planted positive per AST rule plus a none-of-the-literals file | `uv run pytest tests/tools/test_check_compat_shims.py -q -k ast_guard` | every AST rule still reports its planted positive, exit 0 |
| `tools/check_compat_shims.py` | Integration: whole-corpus run with the hook's flags | `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` | `All checks passed`, exit 0, wall time at most 11 s against the measured 24.58-24.76 s |
| `tools/check_compat_shims.py` | Integration: hook path | `uv run pre-commit run check-compat-shims --all-files` (twice) | `Passed`, exit 0, wall time at most 12 s against the measured 24.95-25.11 s |
| `tools/check_compat_shims.py` | Regression: `--jobs` parity and failure visibility | `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols --jobs 1` then `--jobs 2` (live and planted corpora), plus the forced-worker-failure node | identical stderr and exit 0 on both, and exit 1 with a printed failure when a worker raises |
| `tools/check_compat_shims.py`, `tools/_compat_leftover_phrases.py`, `tools/_compat_pattern_prefilter.py` | Static | `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages tools`, `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | no new finding; the tools size gate exits 0 with the baseline file unchanged |
| `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_tool_descriptions_sync.py` | `No issues found`, exit 0, with the new helper named |
| `tests/tools/test_check_compat_shims.py` | Regression | `uv run pytest tests/tools/test_check_compat_shims.py tests/tools/test_run_validation_gates.py tests/tools/test_no_compatibility_policy_gate.py tests/tools/test_check_tool_descriptions_sync.py -q` | all nodes pass, exit 0 |
| `docs/00_governance/governance_04_documentation-checks.md`, `rules/tool-gates.md` | Consistency | `uv run python tools/run_validation_gates.py`, `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md` | every applicable gate `Pass`, exit 0; `rules/tool-gates.md` at or below 20,480 B |
| whole gate set | Regression | `uv run pre-commit run --all-files` | exit 0 |

## Risks
- **Risk**: a derived literal is not actually contained in every match of its pattern, so a file is skipped and a real finding disappears → **Mitigation**: literals are taken only from maximal literal runs of the pattern's own source text, any pattern with no usable run is never prefiltered, and `AC-2`'s equivalence node compares the prefiltered checker against an unfiltered reference over a corpus containing a planted positive per pattern category, not over the 0-finding live corpus.
- **Risk**: a future AST rule is added without adding its literal to the guard set, silently disabling that rule → **Mitigation**: the literal set is derived from the guard tables in `tools/_compat_leftover_phrases.py` rather than hand-written, `AC-2` requires a planted positive per AST rule, and the Phase 2 step records the before/after finding counts so a change in the AST stage's reported findings is visible rather than silent.
- **Risk**: pool workers fail or truncate findings, turning a blocking gate into a quiet pass → **Mitigation**: `REQ-003` requires worker exceptions to surface as exit 1, findings are collected in the current sorted-file order before printing, `--jobs 1` keeps the single-process path as the reference, and `AC-7` tests both the parity and the forced-failure direction.
- **Risk**: Python 3.14's `forkserver` start method silently gives a worker an empty allowlist, which was measured to report 216 findings instead of 0 → **Mitigation**: the allowlist and pattern tables are loaded in a worker initializer, never inherited from `main()`, and the parity nodes run against the live corpus, where an empty allowlist would produce 210 findings and fail the comparison.
- **Risk**: the checker becomes parallel while `run_validation_gates.py` also runs gates concurrently, oversubscribing this 4-thread host → **Mitigation**: the `check_compat_shims` gate carries no `patterns` and is listed in `COMMIT_ONLY_HOOKS`, so the gate runner never selects it automatically; `UNK-02` records the aggregate measurement that lets the owner lower the default to `--jobs 2`.
- **Risk**: the 11 B headroom in `rules/tool-gates.md` tempts a ceiling or baseline raise, which the Issue's Constraint forbids → **Mitigation**: `AC-6` requires `tools/check_skill_size_baseline.txt` to be absent from the diff and the file to stay at or under 20,480 B, and `UNK-03` routes any longer reason to `docs/00_governance/governance_04_documentation-checks.md`, which is not a covered instruction file.
- **Risk**: the byte-negative rewrite of row 40 drops the four scanned tree names from the trigger cell, weakening the row's readability → **Mitigation**: the names remain in the Run cell's tool (`tools/check_compat_shims.py --help` states the default set), in governance section 4's scanned-directory list, and in the workflow's `paths:` filter, and the rewrite is checked against the drift test that maps the Run cell to the gate id (`tests/tools/test_run_validation_gates.py:521-527`).

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: prefilter helper in `tools/_compat_pattern_prefilter.py` (row 1) | Pending | — | — | |
| 2 | Phase 2: AST parse guard in `tools/_compat_leftover_phrases.py` (row 2) | Pending | — | — | |
| 3 | Phase 3: checker call site and `--jobs` in `tools/check_compat_shims.py` (row 3) | Pending | — | — | |
| 4 | Phase 4: tool inventory in `tools/TOOL_DESCRIPTIONS.md` (row 4) | Pending | — | — | |
| 5 | Phase 5: equivalence and parity tests in `tests/tools/test_check_compat_shims.py` (row 5) | Pending | — | — | |
| 6 | Phase 6: records in `docs/00_governance/governance_04_documentation-checks.md` and `rules/tool-gates.md` (rows 6-7) | Pending | — | — | |
| 7 | Phase 7: verification (no target row) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-222718_01_tools__compat_pattern_prefilter.py.md | 1,7 | Procedure | Pending | — | — |
| implementations/20261213-222718_02_tools__compat_leftover_phrases.py.md | 2,7 | Procedure | Pending | — | — |
| implementations/20261213-222718_03_tools_check_compat_shims.py.md | 3,7 | Procedure | Pending | — | — |
| implementations/20261213-222718_04_tools_TOOL_DESCRIPTIONS.md.md | 4,7 | Procedure | Pending | — | — |
| implementations/20261213-222718_05_tests_tools_test_check_compat_shims.py.md | 5,7 | Procedure | Pending | — | — |
| implementations/20261213-222718_06_docs_00_governance_governance_04_documentation-checks.md.md | 6,7 | Procedure | Pending | — | — |
| implementations/20261213-222718_07_rules_tool-gates.md.md | 6,7 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261212-215343_compatshim001_check-compat-shims-costs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-162301
- **Evidence revision**: 06fdd811258661adfb75d2d829cceb883eea113c
- **Related target files**: `tools/_compat_pattern_prefilter.py`, `tools/_compat_leftover_phrases.py`, `tools/check_compat_shims.py`, `tools/TOOL_DESCRIPTIONS.md`, `tests/tools/test_check_compat_shims.py`, `docs/00_governance/governance_04_documentation-checks.md`, `rules/tool-gates.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` row 1; measured 16.84 s of the 24.37 s whole-tree `check_all` is the 84-pattern per-line loop, 7.74 s with a per-pattern literal prefilter, findings byte-identical over 210 findings | `tools/_compat_pattern_prefilter.py` | 1, 7 | AC-1, AC-2, AC-4 | `tests/tools/test_check_compat_shims.py` | Confirmed by repository evidence |
| REQ-002 | Step 3 measurement: 119 of 1,468 `.py` files contain a guarded literal, so the AST stages drop from 5.77 s to 0.77 s with the same 3 findings; `tools/_compat_leftover_phrases.py:113-123` | `tools/_compat_pattern_prefilter.py` | 1, 7 | AC-1, AC-2, AC-4 | `tests/tools/test_check_compat_shims.py` | Derived from confirmed evidence |
| REQ-005 | `tools/check_module_size_tools_baseline.txt:3` records 35,814 B for `tools/check_compat_shims.py`, and `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` exits 0 today | `tools/_compat_pattern_prefilter.py` | 1, 7 | AC-1, AC-2, AC-4 | `tests/tools/test_check_compat_shims.py` | Confirmed by repository evidence |
| REQ-002 | Step 3 measurement: 119 of 1,468 `.py` files contain a guarded literal, so the AST stages drop from 5.77 s to 0.77 s with the same 3 findings; `tools/_compat_leftover_phrases.py:113-123` | `tools/_compat_leftover_phrases.py` | 2, 7 | AC-2 | `tests/tools/test_check_compat_shims.py` | Derived from confirmed evidence |
| REQ-001 | Issue `Required Changes` row 1; measured 16.84 s of the 24.37 s whole-tree `check_all` is the 84-pattern per-line loop, 7.74 s with a per-pattern literal prefilter, findings byte-identical over 210 findings | `tools/check_compat_shims.py` | 3, 7 | AC-1, AC-3, AC-4, AC-7 | `tests/tools/test_check_compat_shims.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` row 2 (determine which work needs the whole tree); `tools/run_validation_gates.py:334-344` `--jobs` precedent; `check_all` measured 24.37 s serial, 9.25 s in a 4-worker pool, 4.80 s prefiltered plus pooled | `tools/check_compat_shims.py` | 3, 7 | AC-1, AC-3, AC-4, AC-7 | `tests/tools/test_check_compat_shims.py` | Derived from confirmed evidence |
| REQ-004 | Issue `Constraints` rows 1-3; `.pre-commit-config.yaml:36-41`; `.github/workflows/backward-compat-check.yml:46`; `tests/tools/test_no_compatibility_policy_gate.py:225-245` | `tools/check_compat_shims.py` | 3, 7 | AC-1, AC-3, AC-4, AC-7 | `tests/tools/test_check_compat_shims.py` | Explicit in issue |
| REQ-005 | `tools/check_module_size_tools_baseline.txt:3` records 35,814 B for `tools/check_compat_shims.py`, and `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` exits 0 today | `tools/check_compat_shims.py` | 3, 7 | AC-1, AC-3, AC-4, AC-7 | `tests/tools/test_check_compat_shims.py` | Confirmed by repository evidence |
| REQ-006 | `tools/check_tool_descriptions_sync.py:131-140` errors on any `tools/` file not mentioned in `tools/TOOL_DESCRIPTIONS.md`, including the 59 `_`-prefixed helper rows that exist today | `tools/TOOL_DESCRIPTIONS.md` | 4, 7 | AC-5 | `tests/tools/test_check_tool_descriptions_sync.py` | Confirmed by repository evidence |
| REQ-001 | Issue `Required Changes` row 1; measured 16.84 s of the 24.37 s whole-tree `check_all` is the 84-pattern per-line loop, 7.74 s with a per-pattern literal prefilter, findings byte-identical over 210 findings | `tests/tools/test_check_compat_shims.py` | 5, 7 | AC-2, AC-7 | `tests/tools/test_check_compat_shims.py` | Confirmed by repository evidence |
| REQ-002 | Step 3 measurement: 119 of 1,468 `.py` files contain a guarded literal, so the AST stages drop from 5.77 s to 0.77 s with the same 3 findings; `tools/_compat_leftover_phrases.py:113-123` | `tests/tools/test_check_compat_shims.py` | 5, 7 | AC-2, AC-7 | `tests/tools/test_check_compat_shims.py` | Derived from confirmed evidence |
| REQ-003 | Issue `Required Changes` row 2 (determine which work needs the whole tree); `tools/run_validation_gates.py:334-344` `--jobs` precedent; `check_all` measured 24.37 s serial, 9.25 s in a 4-worker pool, 4.80 s prefiltered plus pooled | `tests/tools/test_check_compat_shims.py` | 5, 7 | AC-2, AC-7 | `tests/tools/test_check_compat_shims.py` | Derived from confirmed evidence |
| REQ-008 | Issue `Testing Expectations`; `tests/tools/test_check_compat_shims.py` holds 113 nodes at 56,405 B today | `tests/tools/test_check_compat_shims.py` | 5, 7 | AC-2, AC-7 | `tests/tools/test_check_compat_shims.py` | Explicit in issue |
| REQ-007 | Issue `Required Changes` row 2 and `Documentation Impact`; `docs/00_governance/governance_04_documentation-checks.md:92-101` and `:292-299`; `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md` reports 20,469 B against a 20,480 B ceiling | `docs/00_governance/governance_04_documentation-checks.md` | 6, 7 | AC-6 | `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md` | Explicit in issue |
| REQ-007 | Issue `Required Changes` row 2 and `Documentation Impact`; `docs/00_governance/governance_04_documentation-checks.md:92-101` and `:292-299`; `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md` reports 20,470 B against a 20,480 B ceiling | `rules/tool-gates.md` | 6, 7 | AC-6 | `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-222718 -->
