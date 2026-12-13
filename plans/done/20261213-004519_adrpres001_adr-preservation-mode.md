## Goal
- Give `tools/check_adr_preservation.py` an explicit, justified mode (`--expect-change <prefix>` with a required `--reason`) so that an intended correction of a `Related ADRs` or `Implementation References` item is reported as an `EXPECTED` finding instead of an ERROR, while every other finding keeps its current severity and exit code and an expectation that did not match anything fails the run.

## Priority
Low (the Issue's priority)

## Scope
- **In-Scope**: the `--expect-change` / `--reason` options and the `EXPECTED` finding class in `tools/check_adr_preservation.py`; the pairing helper that makes the option semantics unit-testable; unit tests in `tests/tools/test_check_adr_preservation.py`; the `check_adr_preservation.py` row of `rules/tool-gates.md`; the summary row and the detail row of `tools/TOOL_DESCRIPTIONS.md`.
- **Out-of-Scope**: changing which ADR sections and findings are protected (Issue `Out of Scope`); allowing `## Approval`, `## Known Deviations`, invariant, decision, or test-citation findings to be downgraded; changing the shared reporter `tools/_docs_consistency_lib.py`; the four pre-existing `tests/tools/test_legacy_memory_surface_inventory.py` failures (recorded in Risks, not fixed here); any `docs/*.md` edit.
- **Dependencies**: `N/A: none` (the Issue states `N/A: none`; Step 6 found no Plan or Issue this Plan must wait for).

## Background
- `tools/check_adr_preservation.py` compares each changed `docs/10_adr/*.md` file with its version at a Git ref and reports whether a lightweighting edit kept the ADR's content. Its docstring (line 1-2) states the purpose as "Compare ADR files against a Git base to prove a size reduction kept their content" (confirmed in Step 2).
- Item comparison is exact-text on whitespace-normalized sets: `Related ADRs` and `Implementation References` items are collected by `_list_items` (line 219, `_norm`-normalized) from the canonicalized bodies (`canonicalize_citations`, lines 287-288), and any item present on one side only is an ERROR (lines 301-307). `## Known Deviations` and `## Approval` are compared as whole-section text through `_ERROR_SECTIONS` (lines 316-318). The Issue cites "lines 285-330"; the item ERROR logic is lines 301-307 and 316-318, and lines 326-332 are the normative-keyword WARNINGs (correction recorded in Step 2).
- The adrstat001 Plan required "no ERROR" from this tool while also requiring three implementation-status items to be reworded, and its implementation produced exactly three item ERRORs plus the ADR-012 `## Data Ownership and Persistence` WARNING, accepted by hand against the Plan's expected list (`plans/done/20261211-090640_adrstat001_audit-writer-status-drift.md` lines 33, 87, 122, 143, 147; commit `8394ad7d79afb9f55fd38e5f5ca89dc94c242bbb`, whose subject names the Audit Writer status-doc fix) (confirmed in Step 2).
- `rules/tool-gates.md` row 55 is the row that selects this tool, and its own text limits the tool to a change "shortened or reworded without intending to change its decisions" (confirmed in Step 2). The gate mapping in `tools/_validation_gate_defs.py` (lines 566-576) documents the same reason: the check is content-based, so it is not auto-selected and is run by hand for a size-reduction change.

## Problem
The check has no way to express "this item was meant to change", so an approved ADR status correction is indistinguishable from lost content: the run exits 1 and a human must match each ERROR against an expected list. An acceptance criterion that cites the tool then contradicts the very change it gates (the adrstat001 Plan had to accept three ERRORs by hand).

## Reason for Change
Every ADR status correction hits the same wall (the Issue records that several are queued), and manual matching of ERROR findings to an expected list is error-prone and unverifiable after the fact.

## Implementation Intent
Add a repeatable `--expect-change <prefix>` option whose every use is paired with a required `--reason`. An expectation that matches an eligible item finding downgrades that finding to a printed `EXPECTED` finding carrying the reason; all other findings keep their current severity, and an expectation that matched nothing is reported as an ERROR so a stale expectation cannot linger. Default behavior (no options) and the exit-code contract stay unchanged.

## Requirements
- `REQ-001`: `tools/check_adr_preservation.py` accepts `--expect-change <prefix>` (repeatable) and reports a matching `Related ADRs` or `Implementation References` item finding — the `removed or changed item` and `added or changed item` pair — as an `EXPECTED` finding that prints the item and its reason, without changing any other finding.
- `REQ-002`: Each `--expect-change` requires a reason: `--reason` is repeatable and paired with `--expect-change` by order; a count mismatch, a blank prefix, or a blank reason is an argparse usage error (exit 2), never a silent default.
- `REQ-003`: An expectation that matched no eligible finding in any compared file is reported as an ERROR finding (exit 1).
- `REQ-004`: The downgrade applies only to the `Related ADRs` and `Implementation References` item findings. Invariant ids or text, test citations, `Known Deviations`, `Approval`, `Decision`, `Failure Policy`, `Data Ownership and Persistence`, normative-keyword counts, citation attributions, and the generic (`--dir`) rule set stay at their current severity even when an `--expect-change` prefix names them.
- `REQ-005`: With no `--expect-change`, the findings, report format, and exit codes are byte-for-byte what they are today; the 31 existing tests in `tests/tools/test_check_adr_preservation.py` keep passing unchanged.
- `REQ-006`: `rules/tool-gates.md` row 55 documents the option in wording that keeps the file within its recorded size ceiling.
- `REQ-007`: The `tools/TOOL_DESCRIPTIONS.md` summary row and the detail-table row for `check_adr_preservation.py` describe the option and the `EXPECTED` class, and `tools/check_tool_descriptions_sync.py` exits 0.
- `REQ-008`: The change is validated by the `routing.md` "Adding a new tool" sequence (ruff format and check, `uv run mypy` on the file, bandit, a smoke run against real repository content at commit `8394ad7d79afb9f55fd38e5f5ca89dc94c242bbb`) plus the targeted and full test runs of `rules/toolchain.md`, with commands and exit codes recorded.

## Implementation Target Files
**Freeze status**: Frozen (`rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze) — Initial validation ran on every row at Step 8b: each path
exists, each Reason for Modification states a concrete content change, each Repository
Evidence row cites a checkable location or command output measured in Step 2 or Step 3,
and each row links a Requirement or Acceptance criterion defined in this Plan; no path
appears in both tables).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_adr_preservation.py` | Modify | Add the `Expectation` value, the eligible-finding downgrade, the expectation-pairing helper, the `--expect-change` / `--reason` options, and the `EXPECTED` reporting pass in `main()` | REQ-001, REQ-002, REQ-003, REQ-004, REQ-005; AC-1, AC-2, AC-4, AC-5 | 18573 B against the 32768 B `tools/` gate of `rules/tool-gates.md:22` with no entry in `tools/check_module_size_tools_baseline.txt`; only importer is `tests/tools/test_check_adr_preservation.py` (lines 5, 180, 206); radon max `_compare_text` D (22), `vulture --min-confidence 80` and `bandit` clean; scoped coverage 78% (235 statements, 51 missed, `main()` lines 412-460 uncovered) (checked in Step 3) | `tests/tools/test_check_adr_preservation.py` | Verified |
| `tests/tools/test_check_adr_preservation.py` | Modify | Add the downgrade, fail-closed matching, protected-finding, unused-expectation, and pairing tests; keep the existing 31 tests as the characterization baseline | REQ-001, REQ-002, REQ-003, REQ-004, REQ-005; AC-1, AC-2, AC-4, AC-5 | 31 tests pass in 0.41 s at HEAD `125121392`; the module imports `compare`, `compare_generic`, and `tokens` only, never `main()` (checked in Step 3) | `tests/tools/test_check_adr_preservation.py` | Verified |
| `rules/tool-gates.md` | Modify | Row 55 must state the option and the `EXPECTED` class, because it is the row that tells an operator when to run this check | REQ-006; AC-3 | Row 55 is 496 B; file 20470 B, ceiling 20480 B, headroom 10 B per `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md`; a measured replacement row of the same meaning including the option clause is 490 B (-6 B) (checked in Step 3) | `tests/tools/test_run_validation_gates.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | The summary row (line 120) and the detail-table row (line 289) state the tool's finding classes; both must describe the new option for the description file to stay true | REQ-007; AC-6 | Line 120 and line 289 both enumerate the ERROR/WARNING classes and neither mentions an expected-change mode; `tools/TOOL_DESCRIPTIONS.md` is not covered by the size gate (checked in Step 3) | `tests/tools/test_check_tool_descriptions_sync.py` | Verified |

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
| `tools/_docs_consistency_lib.py` | `Issue` and `report_and_exit` define the severity vocabulary and the report format; `report_and_exit` (lines 664-677) builds its summary from the ERROR and WARNING buckets only, which is why an `EXPECTED` finding must not be passed to it | REQ-001, REQ-005 |
| `tools/check_tool_descriptions_sync.py` | Defines what the description file must contain (row per `tools/*.py`, allowed first verb, `WEAK_VERB_TOOLS` reasons) before the rows are edited | REQ-007 |
| `tools/_validation_gate_drift.py` | Derives checker ids from the `rules/tool-gates.md` Run cells; the row edit must keep the Run cell command unchanged so the drift check stays green | REQ-006 |
| `tests/tools/test_run_validation_gates.py` | Pins the gate-mapping drift invariant and the content-based gate's empty patterns (`test_adr_edit_does_not_auto_select_preservation_check`, lines 118-127) | REQ-006 |
| `plans/done/20261211-090640_adrstat001_audit-writer-status-drift.md` | The record of the three expected item ERRORs and the one section WARNING that the new option replaces (lines 33, 87, 122, 143, 147); its item texts are the smoke-run expectation | REQ-008 |
| `docs/00_governance/governance_01_documentation-policy.md` | Line 386 states which ADR content the check protects and that `## Approval` is never exempt; the change must not contradict it, and reading it confirms no `docs/*.md` edit is required | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-005): a reworded `Related ADRs` or `Implementation References` item named by `--expect-change` is reported as `[EXPECTED]` with its reason and the run exits 0, while an additional unnamed item change in the same run still produces its ERROR and exit 1.
- AC-2 (REQ-003): a `--expect-change` value that matches nothing produces an ERROR finding naming the unmatched prefix and the run exits 1.
- AC-3 (REQ-006): `rules/tool-gates.md` row 55 documents the option and `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md` reports the file below its ceiling after the edit.
- AC-4 (REQ-002): `--expect-change` without a matching `--reason` (or with a blank prefix or reason) exits 2 with an argparse usage message.
- AC-5 (REQ-004): a changed invariant text, `## Approval` line, `## Known Deviations` line, test citation, or `## Decision` section keeps its ERROR or WARNING severity even when an `--expect-change` prefix names it.
- AC-6 (REQ-007): both `tools/TOOL_DESCRIPTIONS.md` rows describe the option and `uv run python tools/check_tool_descriptions_sync.py` exits 0.
- AC-7 (REQ-008): in a linked worktree at commit `8394ad7d79afb9f55fd38e5f5ca89dc94c242bbb` run with `--base HEAD^`, the tool reports the three item ERRORs and the single ADR-012 section WARNING recorded in the adrstat001 Plan before the option is used, and with three `--expect-change` / `--reason` pairs reports those three as `EXPECTED`, keeps the WARNING, and exits 0.

## Tests
All tests are unit tests in `tests/tools/test_check_adr_preservation.py` and MUST fail before the change and pass after it.
- T-1 (REQ-001): a reworded `Related ADRs` item covered by one expectation yields one `EXPECTED` finding carrying the reason and no ERROR.
- T-2 (REQ-001): the same for a reworded `Implementation References` item.
- T-3 (REQ-001, REQ-005): the same comparison plus a second, unnamed item change keeps the second item's ERROR and reports the first as `EXPECTED`.
- T-4 (REQ-001): an expectation that matches only one side of a changed item keeps the unmatched side as an ERROR (fail closed).
- T-5 (REQ-003): an expectation that matches nothing produces the unused-expectation ERROR finding.
- T-6 (REQ-002): the pairing helper rejects two prefixes with one reason, and rejects a blank prefix or blank reason.
- T-7 (REQ-004): a changed invariant text, `Approval` line, `Known Deviations` line, test citation, and `Decision` section each keep their severity when named by an expectation.
- T-8 (REQ-005): the 31 existing tests pass unchanged with no expectation supplied (characterization baseline).
- Mutation check (Issue `Testing Expectations`): reverting the eligibility filter fails T-7, reverting the unused-expectation check fails T-5, reverting the downgrade fails T-1 and T-2.

## Documentation Impact
`docs/*.md`: N/A: no documentation page requires updating. The tool's protected-content rule lives in `docs/00_governance/governance_01_documentation-policy.md` line 386, which states which ADR content is protected and is unchanged by an option that only reclassifies an explicitly named, justified item edit; `docs/00_index.md`'s "Document References by Task" table points the `tools/` overview at `tools/TOOL_DESCRIPTIONS.md`, which is a `tools/` row target (REQ-006, REQ-007), not a `docs/` change.

## Assumptions
- The eligible findings are the `Related ADRs` and `Implementation References` item findings only; the Issue names them "the named items" and its Problem statement is built entirely on those findings. Falsifiable: a run where a named `--expect-change` prefix matches a test-citation finding must stay an ERROR (T-7).
- `--expect-change <prefix>` matches the `_norm`-normalized, citation-canonicalized item text by prefix, matching the Issue's `ITEM_PREFIX` naming. Falsifiable: a prefix that is not a prefix of the normalized item text matches nothing (T-5).
- `docs/00_governance/governance_01_documentation-policy.md` needs no edit because the option does not change which content is protected. Falsifiable: `uv run python tools/check_docs_content_policy.py --strict` and the documentation consistency gates exit 0 after the change.
- The Step 8b post-freeze overlap report found `tools/TOOL_DESCRIPTIONS.md` targeted by 3 other Frozen Plans (`kdsync001`, `ovlap001`, `testhost001`); those three are now archived. Correction recorded in the 20261213 procedure pass (`tools/check_plan_target_overlaps.py` at HEAD `a0fe39b21`): the current overlap candidates are `plans/20261213-101650_citetool001_consolidate-citation-tools.md`, which deletes the three retired citation-tool rows, and `plans/20261213-104306_toolinv001_triage-unreferenced-tools.md`, which removes rows 56, 58, 67, 136, 192, 193, 197, 198, 199, 231, 237, 238, 334, 335, 336, 337, 338, 340, 376 and the prose mentions at lines 56, 58, 67 and adds a `Tool lifecycle` section. This Plan writes only the `check_adr_preservation.py` rows (120 and 289 at HEAD `a0fe39b21`, both re-confirmed in the 20261213 pass): the three Plans' row sets are pairwise-disjoint, no design conflict, so the overlap is judged compatible row by row; because the other two Plans' row removals shift line numbers, the implementation re-locates both rows by tool name immediately before editing. Whichever Plan edits the file last re-reads it first.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether added or removed test-citation findings should also be eligible for `--expect-change`. The Plan adopts the recommended narrow scope (not eligible), because a test citation is the check's evidence that verification content survived and the gate comment in `tools/_validation_gate_defs.py:568-570` names that behavior as the reason the check is not auto-selected | No owner decision is recorded in the repository for widening it | Owner confirms at Plan review; widening later is an additive change to the eligible-class whitelist in `tools/check_adr_preservation.py` | False |
| UNK-02 | Whether the option should also apply to the generic non-ADR rule set (`--dir docs/24_eventbus`, `compare_generic`). The Plan adopts the recommended scope: ADR item findings only | The Issue states only the ADR item findings; no non-ADR case is recorded in the repository | Owner confirms at Plan review; the generic path keeps its current severities (REQ-004) | False |
| UNK-03 | Whether `--reason` pairs with `--expect-change` by order or is embedded in a single flag value. The Plan adopts the recommended paired-order form, following the precedent of `tools/split_module_nodes.py:412-413`, which pairs `--name` and `--range` by order | No repository rule prescribes a pairing style for repeatable options | Owner confirms at implementation review; the usage error (AC-4) makes a wrong pairing loud rather than silent | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_adr_preservation.py` | Modify | Low: the only importer is `tests/tools/test_check_adr_preservation.py`; the shared `tools/_docs_consistency_lib.py` is not modified | 4 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_adr_preservation.py` | Modify | Low: no module imports a test module | 2 | High (100% single author) | not applicable (rsynced) |
| `rules/tool-gates.md` | Modify | Medium: `tools/_validation_gate_drift.py` and `tests/tools/test_run_validation_gates.py` compare the Run cells with the gate mapping | 18 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Medium: the file is the inventory that `tools/check_tool_descriptions_sync.py` cross-checks and is edited by most tool work | 142 | High (100% single author) | not applicable (not rsynced) |

## Design
**Path classification.** Step 3 classified the Issue Path A provisionally (one tool, one test module, documentation rows) and reclassified it Path B at Step 5 because four `Implementation Target Files` rows exceed Path A's 3-row bound (`SKILL.md` Routing). `workflow-path-b.md`'s four analyses ran: architecture (`lint-imports`: 10 contracts kept, 0 broken; the tool is not named in any contract, whose `source_modules` are `scripts/` packages), dependency graphing (the tool's imports are `tools._docs_consistency_lib`, `tools._tool_common`, `argparse`, `re`, `sys`, `collections`, `dataclasses`, `pathlib`; its only importer is the test module at lines 5, 180, 206; `compare`, `compare_generic`, `tokens`, `_list_items`, `canonicalize_citations`, and `citation_attribution_issues` have no caller outside the file), historical (`git log --since=30.days` per file: 4, 2, 18, 142 commits; 90-day author counts show a single author, so `Bus Factor` is High for every row), and operational dependency inspection: not applicable — no service, port, or database file is touched, so `ss` and lock checks were not run, and no dependency is added or upgraded, so `pip-audit` was not run. Consumer scan and the predictable fallout check ran per `workflow-edge.md` and their results are the target rows and `not affected` lines below.

**Severity class.** `EXPECTED` is a finding severity used inside `tools/check_adr_preservation.py` only. `tools/_docs_consistency_lib.py` is not modified: 18 modules import `Issue`/`report_and_exit` from it, and `report_and_exit` (lines 664-677) prints the `[SEVERITY] file:line: message` lines for every issue but builds its `Found N error(s), M warning(s)` summary from the ERROR and WARNING buckets only — passing an `EXPECTED`-only list would print `Found .`. `main()` therefore partitions the findings: `EXPECTED` findings are printed by `main()` with their reason and a `N expected change(s)` line, and only the ERROR and WARNING findings go to `report_and_exit`, so the exit-code contract (1 for any ERROR) is unchanged and the shared reporter stays untouched. Alternative rejected: adding a third bucket to `report_and_exit` (blast radius 18 modules for a behavior no other tool needs).

**Expectation value and pairing.** A module-level frozen dataclass `Expectation(item_prefix: str, reason: str)` and a helper `parse_expectations(changes: list[str], reasons: list[str]) -> tuple[Expectation, ...]` that calls `parser.error` on a count mismatch or a blank value. Keeping the pairing in a helper is what makes AC-4 testable without a Git repository: `main()` builds `Expectation` objects and calls `compare()` with them. `compare(name, old, new)` keeps its positional signature and gains a keyword-only `expectations: Sequence[Expectation] = ()`, so the three existing import sites and all 31 tests keep working unchanged (REQ-005).

**Eligible findings.** The downgrade is applied where the item findings are produced (the `Related ADRs` / `Implementation References` loop at lines 301-307): a finding is eligible only if it came from that loop. A finding is downgraded when its item text starts with an `Expectation.item_prefix`; the prefix is compared against the same `_norm`-normalized, citation-canonicalized text the comparison uses, so a change of citation form is not needed to make an expectation match. Both sides of a changed item (the `removed or changed item` and the `added or changed item` findings) must match the same expectation, otherwise the unmatched side keeps its ERROR: an expectation that describes only the old wording cannot silently drop the new wording. Invariants, test citations, `_ERROR_SECTIONS` and `_WARNING_SECTIONS` text, normative-keyword counts, attribution findings, and `compare_generic` findings never match an expectation (REQ-004), which also keeps `## Approval` unexemptable, as `docs/00_governance/governance_01_documentation-policy.md` line 386 requires.

**Unused expectations.** Expectations are consumed across all compared files. After the comparison loop, each unconsumed expectation is appended as an ERROR on the pseudo-file `(expectations)`, following the existing `(compared set)` pseudo-file precedent (lines 444-454), so AC-2 fails the run rather than leaving a stale expectation in a future change.

**Complexity budget.** `_compare_text` is already the file's highest-complexity function (radon D (22); `radon cc -n C` lists no other function). The eligibility and matching logic goes into a new small helper (`_item_findings` or equivalent) that `_compare_text` calls, so the file's maximum complexity does not grow. The file is 18573 B against the 32768 B `tools/` size gate (`rules/tool-gates.md:22`) with no baseline entry to shrink, so it gets no split row: `not affected: 18573 B + the expected growth stays far below the 32768 B gate`.

**Documentation row budget.** `rules/tool-gates.md` is 20470 B against the 20480 B default limit (`check_skill_size.py --headroom`: headroom 10 B), and row 55 is 496 B. The measured candidate rewrite of row 55 that both keeps the existing meaning and adds the option clause is 490 B (net -6 B), by compressing "An added attribution is a WARNING, a changed or removed one an ERROR" into the enumeration the detail row already uses. The implementation must re-run `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md` before and after the edit; `not affected: pinned counts` for `tests/tools/test_run_validation_gates.py`, which compares the Run cell's checker ids and the gate's empty `patterns` and is not sensitive to the description cell. `tools/TOOL_DESCRIPTIONS.md` is not covered by the size gate (measured), and `tests/tools/test_check_tool_descriptions_sync.py::test_the_weak_verb_prose_count_matches_the_dict` is `not affected: no tool is added and `WEAK_VERB_TOOLS` is unchanged`. Generated blocks: `not affected: no generated-reference domain is touched` (no `generate_reference_table.py --check` input changes).

**Validation baseline.** `radon cc tools/check_adr_preservation.py -s`: max D (22) at `_compare_text`, all other functions A; `vulture tools/check_adr_preservation.py --min-confidence 80`: exit 0, no finding; `bandit -q -r tools/check_adr_preservation.py -c pyproject.toml`: exit 0, no finding (the file was scanned: the commands targeted an existing 18573 B file). Scoped coverage: `uv run pytest tests/tools/test_check_adr_preservation.py -q --cov=tools.check_adr_preservation --cov-report=term` reports 78% (235 statements, 51 missed) with `main()` lines 412-460 uncovered — the exact region Phase 1 grows, so the Plan requires the new `main()` and helper lines to be covered by T-1 through T-7 and the file to reach at least the 90% threshold of `rules/toolchain.md` section 7 on the changed lines. The documented full sequence (`uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, then `coverage xml`, then `uv run diff-cover coverage.xml --compare-branch=master` without `--fail-under`) ran at HEAD `125121392` in 329.60 s: 19454 passed, 4 failed, 1 skipped, and diff-cover reported "No lines with coverage information in this diff" — the baseline number for this Plan is therefore the scoped 78%, and diff-cover cannot see this change because CI measures `--cov=scripts` only while the change is under `tools/`.

**Live smoke.** AC-7 compares the tool against the real change that motivated the Issue. Because the tool compares working-tree files with a ref, the run happens in a temporary linked worktree at commit `8394ad7d79afb9f55fd38e5f5ca89dc94c242bbb` with `--base HEAD^`, the same run-at-a-ref technique the `testref001` and `testhost001` Plans use, and the worktree is removed afterwards. The expected before-state is recorded in `plans/done/20261211-090640_adrstat001_audit-writer-status-drift.md` line 122: ERROR for exactly the ADR-018 `Implementation References` item and the ADR-001 and ADR-012 `Related ADRs` items, plus the ADR-012 `## Data Ownership and Persistence` WARNING. Running the tool on those three files against `8394ad7d7^` from today's tree instead reports far more findings (measured: ADR-012 `INV-05` and `INV-07` text changes, `Approval` text change, and nine attribution WARNINGs), which is why the smoke run must use the historical worktree rather than the current tree.

## Implementation steps
1. **Phase 1: expectation model, eligible-finding downgrade, and CLI wiring** (row 1)
   - [ ] Add the `Expectation` dataclass, the `EXPECTED` severity constant, and `parse_expectations()` in `tools/check_adr_preservation.py` (REQ-001, REQ-002).
   - [ ] Route the `Related ADRs` / `Implementation References` item findings through a new helper that downgrades a prefix-matched finding to `EXPECTED` and keeps the unmatched side of a changed item as ERROR, without changing any other finding class (REQ-001, REQ-004).
   - [ ] Add `--expect-change` and `--reason` as repeatable options to `main()` in `tools/check_adr_preservation.py`, print `EXPECTED` findings with their reason in `main()`, append an ERROR for each unconsumed expectation, and keep `report_and_exit` for the ERROR and WARNING findings only (REQ-002, REQ-003, REQ-005).
2. **Phase 2: tests** (row 2)
   - [ ] Add T-1 through T-8 in `tests/tools/test_check_adr_preservation.py`, then run the three mutation checks named in `Tests` (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005).
3. **Phase 3: gate row** (row 3)
   - [ ] Replace `rules/tool-gates.md` row 55 with the compressed wording that adds the option clause within the measured 10 B headroom, and re-measure with `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md` before and after (REQ-006).
4. **Phase 4: tool-description rows and validation** (row 4)
   - [ ] Update the `check_adr_preservation.py` summary row and detail-table row in `tools/TOOL_DESCRIPTIONS.md` to describe `--expect-change`, `--reason`, and the `EXPECTED` class (REQ-007).
   - [ ] Run the `routing.md` "Adding a new tool" sequence on `tools/check_adr_preservation.py`: `uv run ruff format`, `uv run ruff check --fix` then a clean confirm, `uv run mypy`, `uv run bandit`, and the AC-7 worktree smoke run; record each command and exit code (REQ-008).
   - [ ] Run `uv run pytest tests/tools/test_check_adr_preservation.py`, then `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md`, and `uv run python tools/run_validation_gates.py` for the changed files; no deploy step: `scripts/` and `config/` are not touched, so there is nothing for `skills/deploy/SKILL.md` to sync.

### Release units
N/A: no release unit — each phase passes validation alone: Phase 1 changes only behavior that is inert without the new options, Phase 2 adds tests that pass against Phase 1, and Phases 3 and 4 are documentation rows that no gate cross-checks against the code.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_adr_preservation.py` | Unit + live smoke | `uv run ruff format tools/check_adr_preservation.py`; `uv run ruff check tools/check_adr_preservation.py --fix`; `uv run ruff check tools/check_adr_preservation.py`; `uv run mypy tools/check_adr_preservation.py`; `uv run bandit tools/check_adr_preservation.py` | exit 0 each; no new finding; `radon cc tools/check_adr_preservation.py -s -n C` still lists at most `_compare_text` D (22) |
| `tools/check_adr_preservation.py` | Integration (real repository content at a ref, AC-7) | `git worktree add /tmp/opencode/adrpres-smoke 8394ad7d79afb9f55fd38e5f5ca89dc94c242bbb`, then `uv run python tools/check_adr_preservation.py --base HEAD^` inside it, then the same run with three `--expect-change` / `--reason` pairs; `git worktree remove /tmp/opencode/adrpres-smoke` | before: exactly three item ERRORs and the ADR-012 section WARNING, exit 1; after: three `EXPECTED` findings with reasons, the same WARNING, exit 0 |
| `tools/check_adr_preservation.py` | Coverage | `uv run pytest tests/tools/test_check_adr_preservation.py -q --cov=tools.check_adr_preservation --cov-report=term` | file coverage rises from the measured 78% (235 statements, 51 missed) and the new `main()` and helper lines are covered; `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` records its result and the Plan notes that CI measures `--cov=scripts` only, so the 90% threshold is enforced on the scoped run |
| `tests/tools/test_check_adr_preservation.py` | Unit | `uv run pytest tests/tools/test_check_adr_preservation.py -v` | the existing 31 tests plus T-1 through T-8 pass; each new test fails when its Phase 1 change is reverted (mutation check) |
| `rules/tool-gates.md` | Consistency | `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md`; `uv run python tools/run_validation_gates.py` (drift mode) | file stays at or below 20480 B with the compressed row (measured candidate 490 B vs 496 B); drift check reports no unmapped Run cell; `uv run pytest tests/tools/test_run_validation_gates.py -q` exits 0 |
| `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_tool_descriptions_sync.py`; `uv run pytest tests/tools/test_check_tool_descriptions_sync.py -q` | both exit 0, including the pinned weak-verb prose count test |
| All four rows | Gate | `uv run python tools/run_validation_gates.py` after `git add -N` for any new file (none is new) | every applicable gate for the changed paths exits 0 |
| `tests/tools/` baseline | Regression guard | `uv run pytest tests/tools/ -q` before and after | the four pre-existing `tests/tools/test_legacy_memory_surface_inventory.py` failures are identical before and after (recorded as pre-existing at HEAD `125121392`); no new failure |

## Risks
- **Risk**: `rules/tool-gates.md` has only 10 B of headroom (20470 B, ceiling 20480 B), so an uncompressed addition to row 55 breaks the size gate → **Mitigation**: use the measured compressed replacement (row 55: 496 B to 490 B, net -6 B) and re-measure with `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md` before and after; if no compliant wording fits, stop and report for owner approval of a baselined per-file exception (`docs/00_governance/governance_04_documentation-checks.md` line 147: file size limits, per-file exceptions are owner-approved) instead of exceeding the limit silently.
- **Risk**: `EXPECTED` could be used to wave away real content loss → **Mitigation**: a reason is mandatory (AC-4), `EXPECTED` findings are always printed with their reason and counted in the report, an unmatched expectation is an ERROR (AC-2), only the two item-finding classes are eligible (AC-5), and both sides of a changed item must match (REQ-001).
- **Risk**: `tests/tools/` already has four failing tests at HEAD `125121392` (`tests/tools/test_legacy_memory_surface_inventory.py`: the enumerated legacy memory modules, routes, config keys, and DDL elements no longer exist in `scripts/`), which can be mistaken for a regression of this change → **Mitigation**: record them as a pre-existing baseline in the Validation plan, gate this Plan on `tests/tools/test_check_adr_preservation.py` and the full-suite count comparison, and leave the inventory fence failure to a separate Issue (out of scope here).
- **Risk**: `tools/TOOL_DESCRIPTIONS.md` is the highest-churn file in the Plan (142 commits in 30 days) and several other active Plans target it → **Mitigation**: re-read the two `check_adr_preservation.py` rows immediately before editing, and judge the Step 8b post-freeze overlap report row by row before implementation.
- **Risk**: adding the matching logic inside `_compare_text` (already radon D (22)) would push the file's complexity up → **Mitigation**: put eligibility and matching in a new helper and re-run `radon cc tools/check_adr_preservation.py -s -n C`, which must report no function above D (22).
- **Risk**: passing `EXPECTED` findings to `tools/_docs_consistency_lib.report_and_exit` would print `Found .` and hide the count → **Mitigation**: `main()` partitions the findings and passes only ERROR and WARNING findings to the shared reporter (Design: severity class); `tools/_docs_consistency_lib.py` stays unmodified, so the 18 modules that import it are unaffected.
- **Risk**: `tools/check_adr_preservation.py` has no coverage today for `main()` (lines 412-460), and CI diff-cover measures `--cov=scripts` only, so a broken CLI path could pass CI → **Mitigation**: test the pairing helper and the finding partitioning directly (T-5, T-6), require the scoped coverage of the changed lines to meet the `rules/toolchain.md` section 7 threshold, and prove the CLI end to end with the AC-7 worktree smoke run.
- **Risk**: the Issue's cited line range (285-330) does not match the current file, so a procedure written from the Issue text could edit the wrong lines → **Mitigation**: the Design records the measured locations (301-307 for the item ERRORs, 316-318 for the `Known Deviations` and `Approval` section ERRORs, 326-332 for the normative WARNINGs) and `audit_plan_target_paths.py` plus `finalize_plan.py` re-verify the target paths before the freeze.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Expectation model, eligible-finding downgrade, and CLI wiring in `tools/check_adr_preservation.py` | Completed | — | 20261213-170211 | REQ-001, REQ-002, REQ-003, REQ-004, REQ-005 |
| 2 | Tests T-1 through T-8 and the three mutation checks in `tests/tools/test_check_adr_preservation.py` | Completed | — | 20261213-170211 | REQ-001, REQ-002, REQ-003, REQ-004, REQ-005 |
| 3 | Compressed `rules/tool-gates.md` row 55 with headroom re-measurement | Completed | — | 20261213-170211 | REQ-006 |
| 4 | `tools/TOOL_DESCRIPTIONS.md` rows plus the new-tool validation sequence | Completed | — | 20261213-170211 | REQ-007, REQ-008 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-125113_01_tools_check_adr_preservation.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261213-125113_02_tests_tools_test_check_adr_preservation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-125113_03_rules_tool-gates.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-125113_04_tools_TOOL_DESCRIPTIONS.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261211-104230_adrpres001_adr-preservation-mode.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-004519
- **Evidence revision**: a0fe39b217d2c6f08319cd505456d06d2ace5539
- **Related target files**: `tools/check_adr_preservation.py`, `tests/tools/test_check_adr_preservation.py`, `rules/tool-gates.md`, `tools/TOOL_DESCRIPTIONS.md` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Implementation Intent`; item ERROR logic `tools/check_adr_preservation.py:301-307` (verified in Step 2) | `tools/check_adr_preservation.py` | 1, 4 | AC-1 | T-1, T-2, T-3, T-4; Validation plan row 2 (worktree smoke run) | Confirmed by repository evidence |
| REQ-002 | Issue `Implementation Intent` ("each with a required `--reason`") | `tools/check_adr_preservation.py` | 1 | AC-4 | T-6 | Explicit in issue |
| REQ-003 | Issue `Implementation Intent` and `Acceptance Criteria` ("An unused `--expect-change` fails") | `tools/check_adr_preservation.py` | 1 | AC-2 | T-5 | Explicit in issue |
| REQ-004 | Issue `Constraints` ("The option never applies to `## Approval`, invariants, or decisions") | `tools/check_adr_preservation.py` | 1 | AC-5 | T-7 | Explicit in issue |
| REQ-005 | Issue `Constraints` ("Default behavior and exit codes stay unchanged") | `tools/check_adr_preservation.py` | 1 | AC-1 | T-8 | Explicit in issue |
| REQ-001 | Issue `Problem`; the three hand-accepted item ERRORs in `plans/done/20261211-090640_adrstat001_audit-writer-status-drift.md:122` | `tests/tools/test_check_adr_preservation.py` | 2 | AC-1 | T-1, T-2, T-3, T-4 | Confirmed by repository evidence |
| REQ-002 | Issue `Implementation Intent` ("each with a required `--reason`") | `tests/tools/test_check_adr_preservation.py` | 2 | AC-4 | T-6 | Explicit in issue |
| REQ-003 | Issue `Acceptance Criteria` ("An unused `--expect-change` fails") | `tests/tools/test_check_adr_preservation.py` | 2 | AC-2 | T-5 | Explicit in issue |
| REQ-004 | Issue `Constraints` (protected sections stay protected) | `tests/tools/test_check_adr_preservation.py` | 2 | AC-5 | T-7 | Explicit in issue |
| REQ-005 | Issue `Constraints` ("Default behavior and exit codes stay unchanged") | `tests/tools/test_check_adr_preservation.py` | 2 | AC-1 | T-8 | Explicit in issue |
| REQ-006 | Issue `Background` and `Acceptance Criteria` ("The tool-gates row documents the option"); `rules/tool-gates.md:55` (verified in Step 2) | `rules/tool-gates.md` | 3 | AC-3 | Validation plan row 5 (`check_skill_size.py --headroom`, `test_run_validation_gates.py`) | Confirmed by repository evidence |
| REQ-007 | Issue `Required Changes` ("Update the tool-gates row and the `tools/TOOL_DESCRIPTIONS.md` row"); rows 120 and 289 (verified in Step 3) | `tools/TOOL_DESCRIPTIONS.md` | 4 | AC-6 | Validation plan row 6 (`check_tool_descriptions_sync.py`) | Confirmed by repository evidence |
| REQ-008 | Issue `Testing Expectations` (the `routing.md` "Adding a new tool" sequence and the mutation check) | `tools/check_adr_preservation.py` | 4 | AC-7 | Validation plan rows 1, 2, 3 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-125113 -->
