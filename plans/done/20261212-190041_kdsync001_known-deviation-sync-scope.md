## Goal
- Make `tools/check_known_deviation_sync.py` scan the documents outside the Known Issue ledger for dangling Known Issue IDs, which is what `GV-022` documents it as doing, by narrowing the canonical-document discovery to the ledger; make the size of that scan visible, guard the case where it covers no document, and record the findings the corrected scan produces on the live corpus as follow-up items.

## Priority
Medium

## Scope
- **In-Scope**: `tools/check_known_deviation_sync.py` — apply the existing `_CANONICAL_SUFFIX` filter to the subdirectory scan in `discover_canonical_docs()`, add a `docs_dir` parameter to `discover_canonical_docs()` and `discover_reference_docs()` so a nested fixture can be discovered, print the canonical and reference document counts in text output, and report an ERROR finding when the reference scan covers no document; `tests/tools/test_check_known_deviation_sync.py` — the fixture test that is red before the change; and the `tools/TOOL_DESCRIPTIONS.md` row for the count print and the guard; and the `GV-022` Accepted Limits entry for the excluded historical-record region, on the recommended option of UNK-01 that this Plan adopts to proceed (the alternative is recorded in Unknowns).
- **Out-of-Scope**: editing any document the corrected scan flags — the one live finding is listed, not fixed (the second finding the issue measured is already closed at HEAD, see Background); the severity levels and the exit-code contract; the `--format json` payload shape; a numeric "implausibly small" threshold beyond the empty-scan guard; `cross_check()`'s first-token-only anchor limitation (recorded as a follow-up item); the adrval001 validator gaps; the adrdev001 document fixes; the unbaselined load-flaky audit-store test.
- **Dependencies**: sequenced after the adrdev001 Plan, whose Phase 3 removed the `SHARED-009` citation the corrected scan had flagged; that Plan is archived in `plans/done/` and the citation is absent at HEAD, so the dependency is satisfied and no ordering is needed now.
  - **Depends on**: `plans/20261211-101441_adrdev001_adr008-known-deviation-drift.md` | phase all | the corrected scan reports `docs/91_security/security_01_architecture-and-trust-boundaries.md:125` as an ERROR while that citation is still present, so the gate cannot pass before that Plan's document row lands. Satisfied at HEAD `329a048b09b3db9a600515ad5f93bbbe059c33fc`: that Plan is archived in `plans/done/` and its Phase 3 removed the citation, so no live finding remains from it

## Background
Evidence labels follow `skills/DESIGN.md`. Re-verified at HEAD `329a048b09b3db9a600515ad5f93bbbe059c33fc` on 2026-12-13 (the plan's original revision was `5ea6a4b54f5287cafcf69e882ae177737ada480a`); all counts are measurements on the live tree at the re-verified revision, not the issue's figures.

- `Explicit in code`, the defect: `discover_canonical_docs()` (`tools/check_known_deviation_sync.py:155-186`) walks every `docs/` subdirectory and adds every `.md` file from `discover_md_files(subdir, prefix="")` without applying `_CANONICAL_SUFFIX`; only the root-level loop filters by the suffix. Measured at HEAD: corpus 179, canonical 177, reference 2 (`docs/00_index.md`, `docs/test_audit_report.md`). The issue's "179 files" is the corpus total, not the canonical count; the disconfirmed part is corrected here.
- `Confirmed by repository evidence`, the corrected scope: no file in the corpus matches `_CANONICAL_SUFFIX` (0 measured), so the corrected canonical set is the explicit ledger add alone — 1 document, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, which is where `parse_canonical_statuses()` actually reads entries (`#### <ID>` headings, `_CANONICAL_ID_HEADER_RE` in `tools/_known_deviation_identifiers.py:82`). The suffix scan is kept for future per-area ledger files.
- `Operationally observed`, the findings the corrected scan produces: 1 ERROR finding, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:422` (`SHARED-007`, inside `### Approval Record`, a historical record with no ledger entry). The second finding the issue measured, `docs/91_security/security_01_architecture-and-trust-boundaries.md:125` (`SHARED-009`), no longer exists: `rg "SHARED-009" docs` reports 0 hits at HEAD, because the adrdev001 Plan removed that citation. Measured at HEAD with the corrected filter: canonical 1, reference 178. The live tool reports `No issues found.` and exits 0. The remaining finding is a follow-up item per the issue's constraints, and it is the owner-decision item in UNK-01.
- `Confirmed by repository evidence`, no other coverage change: canonical ID set identical both ways (7 IDs: `AGENT-001`, `MCP-003`, `MCP-004`, `SHARED-003` to `SHARED-006`), prefix set identical (8), `parse_canonical_adr_targets()` 0 rows both ways, `collect_governance_heading_counts()` 21 identical, `find_unresolved_identifiers()` 0 findings both ways. So narrowing the canonical set changes only the input of `find_dangling_general_references()`, which `collect_issues()` already calls with `discover_reference_docs()` — the fix is confined to the discovery filter, exactly as the issue states.
- `Explicit in code`, the exit-code contract: `report_and_exit()` (`tools/_docs_consistency_lib.py:538-553`) derives the exit code from ERROR findings only; `main()` returns 1 only when an ERROR is present. A guard written as an ERROR finding preserves the contract, and the counts must be printed in text mode only so the JSON payload stays a list of findings (no consumer reads `--format json` on this tool).
- `Explicit in docs and code`, the protected-record question: the `SHARED-007` citation at `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:422` is inside `### Approval Record`, which `tools/check_adr_structure.py:42` and `tools/_adr_decision_identifier_rules.py:50` do not read, and which `docs/00_governance/governance_01_documentation-policy.md` treats as historical content a cleanup never removes; the adrdev001 Plan lists that ADR as a modification target but excludes its Approval Record from editing. The recommended option (UNK-01), adopted by this Plan to proceed, is to exclude the `### Approval Record` region from the dangling-reference scan, matching that existing convention, and record the exclusion as an Accepted Limits entry in `docs/00_governance/governance_04_documentation-checks.md`.
- `Explicit in code`, a coverage gap to record: `cross_check()` anchors only the first ID token after the `**Known Issue:**` label (`tools/check_known_deviation_sync.py:433-455`), so a parenthetical second ID inside a `## Known Deviations` bullet is never resolved, and `find_dangling_general_references()` skips `## Known Deviations` lines. The example the issue measured, the parenthetical `SHARED-009` inside the `SHARED-006` bullet at `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:379`, no longer exists at HEAD: that bullet cites only `SHARED-006` after the adrdev001 Plan removed the citation. So the gap stays undetected and has no live instance; the adrdev001 Plan's `rg SHARED-009 docs` assertion holds at HEAD (0 hits). Listed as a follow-up item, not fixed here.
- `Confirmed by repository evidence`, consumers: the pre-commit hook `known-deviation-sync` (`.pre-commit-config.yaml:92`) and the `check_known_deviation_sync` gate (`tools/_validation_gate_defs.py:624-625`) invoke the module entry point only, so a text-output change reaches the gate report but no parser; `tests/tools/test_run_validation_gates.py:183,194,198,199` assert the gate mapping, not the output. `tests/tools/test_check_known_deviation_sync.py` calls the parsing functions directly and does not import `collect_issues()`, so its return shape can change without touching other test modules.
- `Explicit in code`, testability: `DOCS_DIR` is a module-level constant, so a nested-directory fixture cannot be discovered through `discover_canonical_docs()` without either a parameter or a monkeypatch; the existing test file's pattern is a `tmp_path` fixture with direct function calls (`tests/tools/test_check_known_deviation_sync.py:31-36`). The parameter form follows `check_plan_target_overlaps.py`'s `discover_plan_documents(plans_dir=PLANS_DIR)` convention.
- Validation quality baseline: `uv run radon cc tools/check_known_deviation_sync.py -s` — max C (13) at `parse_canonical_statuses`, B (8) at `discover_canonical_docs()` and `find_dangling_general_references()`; `uv run vulture --min-confidence 80` clean; `uv run bandit -q -c pyproject.toml` clean. Target-module coverage (`--cov=tools`) is 77% on `tools/check_known_deviation_sync.py`, with the discovery functions uncovered (`:160-185,190,195-196`); the 45 tests in the three tool test modules pass at HEAD. CI coverage gate: `diff-cover --fail-under=90` (`rules/toolchain.md` section 7). Module size 24130 B against `DEFAULT_LIMIT` 32768 B (`tools/check_module_size.py:43`) with no baseline row, so the print and guard fit without a new baseline entry. `pip-audit` unchanged (no dependency change).

## Problem
The dangling-ID check cannot detect the cases it exists for: the reference scan covers 2 files because the canonical discovery takes the whole corpus, so a resolved ledger entry that is still cited in current specifications passes, and the gate reports success.

## Reason for Change
The gate reports success without checking what it claims to check, the same class of gap as the adrval001 validator hardening. Making the scan size visible also prevents the silent-pass form of the same failure when the scan covers nothing.

## Implementation Intent
Filter the subdirectory scan by the suffix the module already defines, so the canonical set is the ledger and every other document becomes a reference document. Take the docs root as a parameter on the two discovery functions so the fixture test can exercise them. Print the canonical and reference counts in text mode, and report an ERROR when the reference scan covers no document — the deterministic form of the guard, which needs no arbitrary number. Record the live-corpus findings in the change report as follow-up items instead of fixing documents. Keep severity levels, the JSON payload, and the exit-code contract unchanged.

## Requirements
- `REQ-001`: `discover_canonical_docs()` returns only the ledger documents — the files whose names end with `_CANONICAL_SUFFIX` plus the explicit `governance_03` add — so the reference set is the rest of the corpus.
- `REQ-002`: the text output states how many canonical and reference documents the scan covered; the `--format json` payload stays a list of findings.
- `REQ-003`: a scan that covers no reference document is reported as an ERROR finding, so the empty-scan case cannot pass silently.
- `REQ-004`: `discover_canonical_docs()` and `discover_reference_docs()` accept the docs root as an optional parameter defaulting to the module constant, so a nested fixture is testable without changing module state.
- `REQ-005`: a fixture test with a dangling ID in a nested directory reports the finding after the change and is red before it; a second test asserts the reference-count guard.
- `REQ-006`: the live-corpus run after the change is recorded with each finding listed as a follow-up item, including the `cross_check()` anchor gap that the corrected scan still does not detect.
- `REQ-007`: severity levels, the exit-code contract, and the existing check names are unchanged.
- `REQ-008`: `tools/TOOL_DESCRIPTIONS.md` names the printed counts and the empty-scan guard.
- `REQ-009`: implement the recommended option that this Plan adopts — `find_dangling_general_references()` excludes the `### Approval Record` region, and `docs/00_governance/governance_04_documentation-checks.md` states the exclusion as a `GV-022` Accepted Limits entry; the alternative (amending the protected record) is recorded in Unknowns and is not decided here.

## Implementation Target Files
**Freeze status**: Frozen (all four rows `Verified` per Initial validation; no duplicates between
Implementation Target Files and Reference Files; no directory, glob, component, group, or
vague-phrase rows; no citation issues or pending `--apply` wraps; row 4 implements the adopted
recommended option of UNK-01 that this Plan adopts to proceed, and the alternative is recorded in
Unknowns; recorded overlaps by title with the adrval001 Plan on
`docs/00_governance/governance_04_documentation-checks.md` and with the ovlap001 Plan on
`tools/TOOL_DESCRIPTIONS.md` — both judged compatible, see Assumptions).
Verified by `uv run python tools/finalize_plan.py plans/20261212-190041_kdsync001_known-deviation-sync-scope.md --stage post-freeze`.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_check_known_deviation_sync.py` | Modify | Add the nested-directory fixture test for a dangling ID, asserted through the discovery functions rather than a hand-built file list, and the empty-reference-scan guard test; both are red before the source change and green after it | `REQ-004`, `REQ-005`, AC-1, AC-3 | The file's `tmp_path` fixture pattern at `:31-36` and the existing dangling-reference class at `:355-385`, which passes an explicit file list and therefore never exercises discovery | this row | Verified |
| `tools/check_known_deviation_sync.py` | Modify | Apply `_CANONICAL_SUFFIX` to the subdirectory scan in `discover_canonical_docs()`; add the optional `docs_dir` parameter to both discovery functions; print the canonical and reference counts in text mode; add the empty-reference-scan ERROR guard; and exclude the `### Approval Record` region from the dangling-reference scan per `REQ-009` | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-007`, `REQ-009`, AC-1, AC-2, AC-4 | `:155-186` (unfiltered subdirectory scan), `:193-201` (reference set), `:533-558` (`collect_issues()`), `:582-611` (`main()`), `:79-82` (`_CANONICAL_SUFFIX`, `_GOVERNANCE_KNOWN_ISSUES_PATH`); `report_and_exit` derives the exit code from ERROR findings | `tests/tools/test_check_known_deviation_sync.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Extend the `check_known_deviation_sync.py` catalog rows to name the printed canonical and reference counts, the empty-scan guard, and the `### Approval Record` exclusion | `REQ-008`, `REQ-009`, AC-5 | Row 276 already documents the whole-corpus ERROR scan the code does not perform, so the corrected code matches it; the counts and the guard are not documented | `uv run python tools/check_tool_descriptions_sync.py` | Verified |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Implement the adopted recommended option: exclude the `### Approval Record` region from the dangling-reference scan and state the exclusion as a `GV-022` Accepted Limits entry | `REQ-009`, AC-5 | `:198` and `:352` state the Error-level dangling-ID rule with no exclusion; `:362-370` is the Accepted Limits section; the live finding `SHARED-007` at `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:422` is inside `### Approval Record` | `uv run python tools/check_docs_quality.py`, `uv run python tools/run_validation_gates.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_docs_markdown.py` | `discover_md_files()` is the scanner the filtered subdirectory loop wraps; read to confirm the suffix filter does not change its contract | `REQ-001` |
| `tools/_known_deviation_identifiers.py` | `_CANONICAL_ID_HEADER_RE` defines the heading form the ledger parser reads, which is what decides that the ledger is the canonical set | `REQ-001` |
| `tools/_docs_consistency_lib.py` | `report_and_exit()` is the exit-code contract the guard must preserve | `REQ-003`, `REQ-007` |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | The ledger itself: its `#### <ID>` entries and its ID-prefix convention are the input of the corrected scan | `REQ-001`, `REQ-002` |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Read, never edited: `:422` is the flagged historical record and `:379` is the parenthetical citation the corrected scan still cannot see | `REQ-006`, `REQ-009` |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Read, never edited: `:125` held the flagged `SHARED-009` citation, which the adrdev001 Plan removed; at HEAD the line states the audit boundary with no `SHARED-009` reference | `REQ-006` |
| `docs/00_governance/governance_01_documentation-policy.md` | The Current-Specification-Only Policy's treatment of historical content and `## Approval`, which grounds the recommended exclusion in row 4 | `REQ-009` |
| `.pre-commit-config.yaml` | The `known-deviation-sync` hook is the consumer whose behavior changes when the scan covers the corpus | `REQ-001`, `REQ-003` |
| `tests/tools/test_run_validation_gates.py` | Asserts the gate mapping for this tool; read to confirm the output change does not break it | `REQ-002`, `REQ-007` |
| `plans/20261211-101441_adrdev001_adr008-known-deviation-drift.md` | The ordering dependency and the source of the follow-up items for the `SHARED-009` citations | `REQ-006` |

## Acceptance Criteria
- AC-1: the nested-directory fixture test reports the dangling ID after the change and does not report it with the unfixed tool (recorded with the command and exit code).
- AC-2: the text output states the reference-document count, and on the live tree that count is near the corpus size (178 against a 179-file corpus at the measured revision).
- AC-3: an empty reference scan is reported as an ERROR and the run exits 1; a non-empty scan keeps today's exit codes.
- AC-4: the live-corpus run after the change is recorded with each finding listed as a follow-up item, and no document is edited in this change.
- AC-5: `uv run python tools/check_tool_descriptions_sync.py` passes, and `docs/00_governance/governance_04_documentation-checks.md` states the scan scope and the `### Approval Record` exclusion as the corrected tool implements them.
- AC-6: severity levels, the `--format json` payload shape, and the exit-code contract are unchanged; the targeted test modules and the mutation check pass.

## Tests
- `uv run pytest tests/tools/test_check_known_deviation_sync.py` — the two new tests are red before the source change and green after it (`REQ-005`, AC-1, AC-3), plus the `### Approval Record` exclusion test, which reports the finding before the exclusion lands and stops reporting it after (`REQ-009`).
- Mutation check: revert the `_CANONICAL_SUFFIX` filter in the subdirectory scan and confirm the fixture test fails; revert the guard and confirm the guard test fails (`REQ-001`, `REQ-003`, AC-6).
- Deterministic runtime: the fixture tests use `tmp_path` only and no live `docs/` state, so they do not depend on the corpus contents beyond their own fixture (`REQ-005`).
- Tool validation sequence of `routing.md` "Adding a new tool": `uv run ruff format tools/check_known_deviation_sync.py`, `uv run ruff check tools/check_known_deviation_sync.py --fix`, `uv run mypy tools/check_known_deviation_sync.py`, `uv run bandit tools/check_known_deviation_sync.py`, and a smoke run on live data (`REQ-008`, AC-5).
- Coverage: `uv run pytest tests/tools/test_check_known_deviation_sync.py --cov=tools --cov-report=term` and `uv run diff-cover coverage.xml --compare-branch=HEAD --fail-under=90`; the discovery functions move from uncovered to covered (`REQ-001`, AC-6).
- Live-corpus measurement recorded in the change report with commands and exit codes (`REQ-006`, AC-4).

## Documentation Impact
Two documentation targets. `docs/00_governance/governance_04_documentation-checks.md` is the governance target: its `GV-022` row already attributes the whole-corpus dangling-ID ERROR scan to this tool, which the corrected code now matches, and the Accepted Limits section gains the entry stating that the `### Approval Record` region is a historical record excluded from that scan (`REQ-009`). `tools/TOOL_DESCRIPTIONS.md` names the printed counts, the guard, and the excluded region (`REQ-008`). No document the corrected scan flags is edited in this change.

## Assumptions
- The ledger is the only canonical document the parser can read entries from, because no file in the corpus matches `_CANONICAL_SUFFIX` at HEAD; the suffix scan is kept so a future per-area ledger is picked up without another change.
- The guard fires on an empty scan rather than on a numeric threshold, because a fixed threshold value depends on corpus size and is not supported by repository evidence; the numeric form stays an owner decision (UNK-02).
- The counts are printed in text mode only; no consumer parses the tool's output, so this does not break the gate report.
- `report_and_exit()`'s ERROR-derived exit code is the contract to preserve, so the guard is written as an ERROR finding and no severity level changes.
- The live finding is recorded as a follow-up item and is not fixed in this change; the `SHARED-009` finding the issue measured is already closed at HEAD, because the adrdev001 Plan removed its citation, so the corrected scan reports only the `SHARED-007` finding before the exclusion lands.
- The `### Approval Record` exclusion is the recommended option (UNK-01) that this Plan adopts in order to proceed; the alternative — amending the protected record — needs an owner approval with an `AAL-` entry, so the plan records the decision as unresolved and asks the owner to confirm. If the owner chooses the alternative, row 4 becomes a document-fix row instead.
- Overlap with the adrval001 Plan on `docs/00_governance/governance_04_documentation-checks.md` is judged compatible: that Plan describes the matrix parser, the link check, and the narrowed quality-rule exemptions, while this Plan adds the `GV-022` Accepted Limits entry for the excluded scan region. The two write different sections of the same document and neither contradicts the other, so no ordering is required; both edit the same file, so whichever lands second must re-read the file.
- Overlap with the ovlap001 Plan on `tools/TOOL_DESCRIPTIONS.md` is judged compatible: that Plan extends the catalog rows for `check_plan_target_overlaps.py`, `finalize_plan.py`, and `target_rows()`, while this Plan extends the `check_known_deviation_sync.py` row. Different rows of the same catalog, so no design conflict; both edit the same file, so whichever lands second must re-read it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the corrected dangling-reference scan excludes the `### Approval Record` region, or whether the `SHARED-007` citation inside the historical record must be amended instead | No owner decision; the current gate does not read Approval bodies (`tools/check_adr_structure.py:42`, `tools/_adr_decision_identifier_rules.py:50`) but `find_dangling_general_references()` reads whole files, and `docs/00_governance/governance_01_documentation-policy.md` forbids rewriting historical content | Recommended option adopted by this Plan (row 4): exclude the `### Approval Record` region and record the exclusion as an Accepted Limits entry, matching the existing convention. Alternative: amend the ADR record, which needs an owner approval with an `AAL-` entry and contradicts the adrdev001 Plan's out-of-scope line. Report to the owner for confirmation; execution is not blocked because the recommended option is adopted | False |
| UNK-02 | The numeric threshold for an "implausibly small" reference scan, if the owner wants one beyond the empty-scan guard | No evidence that a fixed number is meaningful; the corpus is 179 files today and the count changes with every document split | Recommended option: implement the empty-scan ERROR guard only. If the owner wants a numeric floor, the recommended default is a `--min-reference-docs` option with a documented value, reported as a WARNING so the exit-code contract stays unchanged | False |
| UNK-03 | Whether the reference count must appear in `--format json` output | No consumer reads the tool's JSON output; the payload is currently a list of findings | Recommended option: keep JSON unchanged and print the counts in text mode only; the owner confirms if a machine-readable count is required | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_known_deviation_sync.py` | Modify | Medium: a pre-commit hook and a CI workflow gate; the corrected scan activates a previously silent ERROR class | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_check_known_deviation_sync.py` | Modify | Low, test-only | 4 | High (100% single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low, catalog text; `check_tool_descriptions_sync.py` compares the catalog against the live directory | 140 | Medium (2 authors) | not applicable (rsynced) |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Low, governance rule text read by the docs quality and content-policy checkers; the `GV-022` row's stated scan scope becomes true | 18 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (4 target files; a report-only gate's observable behavior changes, which is runtime-facing for the pre-commit hook and the CI workflow), decided in Step 3 and recorded here.
- Architecture: no new module and no new responsibility. `discover_canonical_docs()` keeps sole ownership of the canonical set; `discover_reference_docs()` keeps the derivation "corpus minus canonical", so the fix is one filter, not a second scanner. `collect_issues()` is unchanged in shape except that the counts and the guard finding are exposed, so `main()` can print them; the guard is an `Issue` like every other finding, which keeps `report_and_exit()` and the JSON renderer untouched.
- Contract: `discover_canonical_docs(docs_dir: Path = DOCS_DIR)` and `discover_reference_docs(docs_dir: Path = DOCS_DIR)`; the default keeps the zero-argument call sites and the pre-commit entry point unchanged. The module-level `_GOVERNANCE_KNOWN_ISSUES_PATH` constant is derived from the parameter inside the function, so a fixture root resolves the ledger path correctly.
- Output: text mode prints `Canonical documents: {n}. Reference documents scanned: {m}.` before the findings; the guard appends an ERROR Issue when `m == 0`. JSON output stays a list of findings. No existing test asserts this tool's text output, so the print is additive.
- Predictable fallout check: module size stays under `DEFAULT_LIMIT` 32768 B (24130 B at HEAD, no baseline row); no skill, prompt, template, or routing file changes; no pinned count changes; `tools/check_tool_descriptions_sync.py` needs the catalog row extended for the guard; the generated blocks are untouched.
- Consumer scan (`tools/scan_change_consumers.py --seed discover_canonical_docs --seed find_dangling_general_references --seed check_known_deviation_sync.py`): 2 docs candidates — `docs/00_governance/governance_04_documentation-checks.md:194,352`, which is the governance target row because `GV-022` states the Error-level scan the corrected tool implements and the `### Approval Record` exclusion must be recorded there; 30 test candidates — 23 in `tests/tools/test_check_known_deviation_sync.py` (the test target row), 4 in `tests/tools/test_run_validation_gates.py` (gate mapping, not affected), 3 mentioning the test file's pattern in other test modules (not affected), `skills/` and `rules/` reads the tool by name only.
- Operational dependency inspection: no service, port, configuration key, or database surface changes; the tool is run by a pre-commit hook and a CI workflow, both unchanged.

## Implementation steps
1. **Phase 1: failing fixture**
   - [ ] Add the nested-directory fixture test that a dangling ID in a document under a subdirectory is reported through the discovery functions, and the empty-reference-scan guard test; run them against the unfixed tool and record the red results (REQ-004, REQ-005, REQ-003, AC-1, AC-3; `tests/tools/test_check_known_deviation_sync.py`)
2. **Phase 2: discovery fix**
   - [ ] Apply the `_CANONICAL_SUFFIX` filter to the subdirectory scan, add the optional `docs_dir` parameter to both discovery functions, print the canonical and reference counts in text mode, and add the empty-reference-scan ERROR guard (REQ-001, REQ-002, REQ-003, REQ-004, REQ-007; `tools/check_known_deviation_sync.py`)
3. **Phase 3: live-corpus measurement and follow-up record**
   - [ ] Run the corrected check on the live tree, record each finding with its command and exit code as a follow-up item, and confirm that no document outside the two target rows is edited (REQ-006, AC-4; `tools/check_known_deviation_sync.py`); apply the `### Approval Record` exclusion and write the matching `GV-022` Accepted Limits entry (REQ-009, AC-5; `docs/00_governance/governance_04_documentation-checks.md`), then re-run the live check and record that the excluded finding no longer appears
4. **Phase 4: validation**
   - [ ] Run the tool validation sequence — ruff format and check, mypy on the file, bandit, the targeted test modules, the mutation check, diff-cover, and `uv run python tools/check_tool_descriptions_sync.py` — and extend the catalog row for the counts, the guard, and the excluded region (REQ-005, REQ-008, REQ-009, AC-5, AC-6; `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Run `uv run python tools/run_validation_gates.py` and record the result, noting that the gate reports the live-corpus findings this Plan lists rather than fixes (all requirements; `tools/check_known_deviation_sync.py`)

### Release units
**Unit**: red fixture and fix | **Phases**: 1, 2 | **Reason**: the two new tests are red until the discovery filter and the guard land, so Phase 1 cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_check_known_deviation_sync.py` | Unit, fixture-first | `uv run pytest tests/tools/test_check_known_deviation_sync.py` | Red before Phase 2; green after it; the nested fixture reports the dangling ID and the guard test reports the empty-scan ERROR |
| `tools/check_known_deviation_sync.py` | Tool sequence | `uv run ruff format tools/check_known_deviation_sync.py`, `uv run ruff check tools/check_known_deviation_sync.py`, `uv run mypy tools/check_known_deviation_sync.py`, `uv run bandit tools/check_known_deviation_sync.py` | Clean, no new finding |
| `tools/check_known_deviation_sync.py` | Mutation check | revert the suffix filter, then `uv run pytest tests/tools/test_check_known_deviation_sync.py` | The nested fixture test fails; revert the guard, then the guard test fails |
| `tools/check_known_deviation_sync.py` | Live data smoke run | `uv run python -m tools.check_known_deviation_sync` | Counts printed (canonical 1, reference 178 against the 179-file corpus at HEAD); `SHARED-007` at `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:422` is the only ERROR the corrected scan reports before the `### Approval Record` exclusion lands, and no finding remains after it lands; recorded as a follow-up item; exit 1 while an ERROR finding exists, 0 when none remains |
| `docs/00_governance/governance_04_documentation-checks.md` | Documentation consistency | `uv run python tools/check_docs_quality.py`, `uv run python tools/run_validation_gates.py` | Passes with the `GV-022` Accepted Limits entry stating the excluded region |
| `tools/TOOL_DESCRIPTIONS.md` | Documentation consistency | `uv run python tools/check_tool_descriptions_sync.py` | Passes with the extended row |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py`, plus `uv run diff-cover coverage.xml --compare-branch=HEAD --fail-under=90` | Lint, type, security, and coverage gates pass; the discovery functions are covered |

## Risks
- **Risk**: narrowing the canonical set activates an ERROR class the gate has never reported, so the corrected scan fails on the live tree at implementation time → **Mitigation**: the plan lists the findings instead of fixing documents, sequences the work after the adrdev001 Plan, and reports UNK-01 to the owner with the recommended option this Plan adopts; the measurement at HEAD is recorded in Background as the expected outcome.
- **Risk**: narrowing the canonical inputs also narrows `parse_canonical_statuses()`, `parse_canonical_adr_targets()`, `collect_governance_heading_counts()`, and `discover_known_issue_prefixes()`, which read the canonical set → **Mitigation**: measured at HEAD that all four produce identical results under the corrected set, so only the dangling-reference scan changes; a regression test asserts the canonical set equals the ledger.
- **Risk**: the guard turns a silent pass into a failure when the tool is run from a directory without `docs/` → **Mitigation**: the guard is the intended behavior; the CI workflow and the hook run from the repository root, and the ERROR message names the count so a wrong root is visible.
- **Risk**: the adopted recommended option in UNK-01 is still pending owner confirmation, so row 4 can change if the owner prefers amending the protected record instead → **Mitigation**: the plan records the recommended option as adopted to proceed and names the alternative in Unknowns; the alternative replaces row 4 through `tools/amend_plan.py`, and the plan does not edit any protected `### Approval Record` content either way.
- **Risk**: the `cross_check()` first-token-only anchor leaves the `SHARED-006` bullet's parenthetical citation undetected even after the scope fix, so the issue's premise that the corrected check catches every dangling citation is only partly true → **Mitigation**: recorded as a follow-up item in Background and Assumptions; not fixed in this change, and a separate issue is filed if the owner wants the anchor generalized.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see `templates/execution-status.md`. Default rows for a freshly generated Plan (replace with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the failing fixture tests (`tests/tools/test_check_known_deviation_sync.py`) | Completed | — | 2026-12-13 | procedure document generated; red-before results recorded at revision 329a048 implemented 2026-12-13; live run canonical 1 reference 178 exit 0 |
| 2 | Discovery fix: suffix filter, `docs_dir` parameter, count print, empty-scan guard (`tools/check_known_deviation_sync.py`) | Completed | — | 2026-12-13 | procedure document generated implemented 2026-12-13; live run canonical 1 reference 178 exit 0 |
| 3 | Live-corpus measurement and follow-up record; `### Approval Record` exclusion and the `GV-022` Accepted Limits entry (`tools/check_known_deviation_sync.py`, `docs/00_governance/governance_04_documentation-checks.md`) | Completed | — | 2026-12-13 | procedure documents generated; UNK-01 recommended option adopted, live finding SHARED-007 recorded as follow-up item implemented 2026-12-13; live run canonical 1 reference 178 exit 0 |
| 4 | Validation sequence and the catalog row (`tools/TOOL_DESCRIPTIONS.md`) | Completed | — | 2026-12-13 | procedure document generated; gates pass at revision 329a048 implemented 2026-12-13; live run canonical 1 reference 178 exit 0 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-015324_01_tests_tools_test_check_known_deviation_sync.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-015324_02_tools_check_known_deviation_sync.py.md | 2,3,4 | Procedure | Completed | — | — |
| implementations/20261213-015324_03_tools_TOOL_DESCRIPTIONS.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261213-015324_04_docs_00_governance_governance_04_documentation-checks.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261211-104221_kdsync001_known-deviation-sync-scope.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261212-190041
- **Evidence revision**: 329a048b09b3db9a600515ad5f93bbbe059c33fc
- **Related target files**: `tests/tools/test_check_known_deviation_sync.py`, `tools/check_known_deviation_sync.py`, `tools/TOOL_DESCRIPTIONS.md` — the full list of `File Path` values from `Implementation Target Files` above

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem and Required Changes; `tools/check_known_deviation_sync.py:155-186` measured 177/2 | `tools/check_known_deviation_sync.py` | Phase 2 | AC-2 | `uv run ruff check`, mypy, bandit, mutation check | Confirmed by repository evidence |
| REQ-002 | Required Changes and AC-2; `main()` text mode at `:582-611` | `tools/check_known_deviation_sync.py` | Phase 2 | AC-2 | live smoke run, JSON payload unchanged | Confirmed by repository evidence |
| REQ-003 | Required Changes ("add a guard for an empty or tiny scan"); `report_and_exit` at `tools/_docs_consistency_lib.py:538-553` | `tools/check_known_deviation_sync.py` | Phase 2, Phase 4 | AC-3 | guard test, live run | Confirmed by repository evidence |
| REQ-004 | Required Changes and the test-file fixture pattern at `tests/tools/test_check_known_deviation_sync.py:31-36` | `tools/check_known_deviation_sync.py` | Phase 2 | AC-1 | fixture test | Confirmed by repository evidence |
| REQ-004 | Same evidence, test side | `tests/tools/test_check_known_deviation_sync.py` | Phase 1 | AC-1 | red-before/green-after run | Confirmed by repository evidence |
| REQ-005 | Required Changes and AC-1 | `tests/tools/test_check_known_deviation_sync.py` | Phase 1 | AC-1, AC-6 | targeted pytest run, mutation check | Explicit in issue |
| REQ-006 | Required Changes and AC-3; findings measured at HEAD | `tools/check_known_deviation_sync.py` | Phase 3 | AC-4 | live-corpus run recorded with exit codes | Confirmed by repository evidence |
| REQ-007 | Constraints | `tools/check_known_deviation_sync.py` | Phase 2 | AC-6 | exit-code comparison before and after | Explicit in issue |
| REQ-008 | Testing Expectations (documentation consistency) | `tools/TOOL_DESCRIPTIONS.md` | Phase 4 | AC-5 | `uv run python tools/check_tool_descriptions_sync.py` | Explicit in issue |
| REQ-009 | Background's protected-record finding; `docs/00_governance/governance_01_documentation-policy.md` historical-content rule | `tools/check_known_deviation_sync.py` | Phase 2, Phase 3 | AC-5 | exclusion test with an `### Approval Record` fixture | Needs confirmation |
| REQ-009 | Same evidence, governance rule side | `docs/00_governance/governance_04_documentation-checks.md` | Phase 3 | AC-5 | `uv run python tools/check_docs_quality.py` | Needs confirmation |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-015324 -->
