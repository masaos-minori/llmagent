## Goal
- Narrow the canonical-document discovery to the ledger, expose the scan size, guard an empty reference scan, and
  exclude the `### Approval Record` region from the dangling-reference scan, so the check performs what `GV-022`
  states it performs (REQ-001, REQ-002, REQ-003, REQ-004, REQ-007, REQ-009; AC-1, AC-2, AC-4).

## Scope
**Release unit**: red fixture and fix

- In scope: the subdirectory loop of `discover_canonical_docs()` (lines 155-186), the reference set of
  `discover_reference_docs()` (lines 193-201), the text-mode output and the exit path of `main()` (lines 582-608),
  the region skipped by `find_dangling_general_references()` (lines 494-530), and the two discovery functions' docs
  root parameter.
- Out of scope: severity levels and the exit-code contract (`report_and_exit()` in `tools/_docs_consistency_lib.py`
  664-679, read only), the `--format json` payload shape, the existing check names, a numeric scan-size threshold, and
  `cross_check()`'s first-token-only anchor (lines 433-453, recorded as a follow-up item, not fixed).

## Assumptions
- No file in the live corpus matches `_CANONICAL_SUFFIX` (0 measured at revision `329a048b09b3db9a600515ad5f93bbbe059c33fc`),
  so the corrected canonical set is the explicit ledger add alone: canonical 1, reference 178 against the 179-file
  corpus. The suffix scan is kept so a future per-area ledger is picked up without another change. Re-verified at HEAD `fab008110` (2026-12-13): the same 0 suffix
  matches and the same corrected set (canonical 1, reference 178 of 179); the unfiltered code today scans
  canonical 177 and reference 2 (`docs/00_index.md` and `docs/test_audit_report.md`), the vacuous state this
  change fixes.
- `parse_canonical_statuses()`, `parse_canonical_adr_targets()`, `collect_governance_heading_counts()`, and
  `discover_known_issue_prefixes()` produce identical results under the corrected set (measured at the revision), so
  only the input of `find_dangling_general_references()` changes.
- `tests/tools/test_check_known_deviation_sync.py` calls the parsing functions directly and does not call
  `collect_issues()`, so no test module needs a signature change; the parameter form follows the
  `discover_plan_documents(plans_dir=PLANS_DIR)` convention of `tools/check_plan_target_overlaps.py`.
- Module size is 24130 B against `DEFAULT_LIMIT` 32768 B (`tools/check_module_size.py` line 43) with no baseline row,
  so the print and the guard fit without a new baseline entry.
- Overlap with the ovlap001 Plan on `tools/TOOL_DESCRIPTIONS.md` is compatible: different catalog rows, and the row
  this change extends is read again before editing.

## Design decisions
- The guard is an `Issue` like every other finding, so `report_and_exit()` and the JSON renderer stay untouched and the
  exit code stays derived from ERROR findings only.
- The counts are printed in text mode only, before the findings, because no consumer parses this tool's output and the
  JSON payload must stay a list of findings.
- The `### Approval Record` region is skipped inside `find_dangling_general_references()` using the existing
  `_section_body()` helper, matching the convention that `tools/check_adr_structure.py` and
  `tools/_adr_decision_identifier_rules.py` do not read approval bodies.

## Alternatives considered
- A numeric "implausibly small" threshold: rejected, its value depends on corpus size and has no repository evidence;
  the empty-scan guard is the deterministic form (the Plan's UNK-02 keeps the numeric form as an owner decision).
- Amending the `SHARED-007` citation inside the historical record instead of excluding the region: rejected here, it
  needs an owner approval with an `AAL-` entry and contradicts the adrdev001 Plan's out-of-scope line; the Plan adopts
  the exclusion and reports the alternative to the owner.

## Implementation
### Target file
`tools/check_known_deviation_sync.py`

### Procedure
- In `discover_canonical_docs()`, add the `docs_dir` parameter defaulting to `DOCS_DIR`, and inside the subdirectory
  loop keep only the files whose names end with `_CANONICAL_SUFFIX`; the root-level loop and the explicit ledger add
  stay as they are.
- Derive the ledger path from the parameter inside the function instead of the module-level
  `_GOVERNANCE_KNOWN_ISSUES_PATH`, so a fixture root resolves the ledger file; keep the module constant for the
  zero-argument call sites.
- Add the same optional parameter to `discover_reference_docs()` and scan the corpus under the parameter.
- In `find_dangling_general_references()`, skip the lines of the `### Approval Record` section body, computed with
  `_section_body()` at heading level 3, in addition to the `## Known Deviations` lines it already skips.
- In `main()`, print one line stating the canonical and the reference document counts in text mode only, before the
  findings; the `--format json` branch prints only the findings.
- Append an ERROR finding when the reference scan covers no document, naming both counts, and keep the exit codes as
  `report_and_exit()` derives them. The guard is exposed as `empty_scan_guard_issues(canonical_count, reference_count)`,
  called from `main()` after `collect_issues()`, so the counts come from the two discovery calls in `main()` and the
  guard test can exercise it with counts instead of a fixture corpus.

### Method
- One filter in the existing scanner rather than a second scanner; `discover_canonical_docs()` keeps sole ownership of
  the canonical set and `discover_reference_docs()` keeps the derivation "corpus minus canonical".
- `collect_issues()` keeps its return shape; the counts come from the two discovery calls, and the guard is an ordinary
  `Issue`.
- The guard message names the counts so a wrong docs root is visible in the gate report.

### Details
- The guard wording states that the scan covered no reference document, since an empty scan is the case the guard
  exists for; a non-empty scan keeps today's behavior.
- The print goes to standard output through `print()`, the same as the JSON branch, so the gate report captures it.
- Existing severity vocabulary is unchanged: the guard uses `ERROR` only.

## Compatibility considerations
- The pre-commit hook `known-deviation-sync` (`.pre-commit-config.yaml` line 90) and the
  `check_known_deviation_sync` gate (`tools/_validation_gate_defs.py` 624-625) invoke the entry point only, so the
  added text line reaches the gate report and no parser.
- `tests/tools/test_run_validation_gates.py` asserts the gate mapping, not the output, so it is unaffected.
- The corrected scan activates a previously silent ERROR class; at the recorded revision the live run reports one
  ERROR for `SHARED-007` before the exclusion lands and no finding after it, recorded as a follow-up item, not fixed.
- `tools/TOOL_DESCRIPTIONS.md` rows 126 and 277 must be extended in the same change (row 3 of this Plan).

## Security considerations
- N/A: a read-only docs checker; no path, service, or configuration surface changes. `bandit` stays clean.

## Rollback considerations
- Revert the commit; the reverted tool reports `No issues found.` on the live corpus again, which is the failure mode
  this change fixes, so the docs gates and the live smoke run must be re-run after a revert.

## Validation plan
- `uv run ruff format tools/check_known_deviation_sync.py`, `uv run ruff check tools/check_known_deviation_sync.py --fix`,
  `uv run mypy tools/check_known_deviation_sync.py`, `uv run bandit tools/check_known_deviation_sync.py`
- `uv run pytest tests/tools/test_check_known_deviation_sync.py` — the new tests are red before this change and green
  after it
- Mutation check: revert the `_CANONICAL_SUFFIX` filter and confirm the nested fixture test fails; revert the guard and
  confirm the guard test fails
- Coverage: `uv run pytest tests/tools/test_check_known_deviation_sync.py --cov=tools --cov-report=term` (the discovery
  functions move from uncovered to covered, 77% before the change) and
  `uv run diff-cover coverage.xml --compare-branch=HEAD --fail-under=90`
- Live smoke run: `uv run python -m tools.check_known_deviation_sync` — counts printed (canonical 1, reference 178);
  exit 1 while the `SHARED-007` ERROR exists before the exclusion lands, 0 after it; recorded with the command and the
  exit code
- `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py`

## Completion criteria
- The canonical set is the ledger alone, the text output states both counts, an empty reference scan reports an ERROR
  and exits 1, the `### Approval Record` region is skipped, the JSON payload and the severity and exit-code contract are
  unchanged, and the new tests pass.

## Out of Scope
- Fixing any document the corrected scan flags, and generalizing `cross_check()`'s anchor.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Filter the subdirectory scan and add the `docs_dir` parameter to both discovery functions | Completed | 2026-12-13 | 2026-12-13 | Nested fixture test green |
| 2 | Add the text-mode count print and the empty-reference-scan ERROR guard | Completed | 2026-12-13 | 2026-12-13 | Guard exposed as `empty_scan_guard_issues()`; guard and wiring tests green |
| 3 | Skip the `### Approval Record` region in the dangling-reference scan | Completed | 2026-12-13 | 2026-12-13 | Exclusion test green |
| 4 | Run the tool validation sequence, the mutation check, coverage, and the live smoke run | Completed | 2026-12-13 | 2026-12-13 | ruff/mypy/bandit clean; mutations confirmed; module 82%, diff-cover 100%; live smoke: "Scanned 1 canonical and 178 reference documents.", exit 0; JSON payload `[]` |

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
- **Requirement ID**: `REQ-001` (canonical set narrowed to the ledger), `REQ-002` (counts in text output), `REQ-003` (empty-scan ERROR guard), `REQ-004` (docs root parameter), `REQ-007` (severity and exit-code contract unchanged), `REQ-009` (`### Approval Record` exclusion)
- **Source issue**: issues/20261211-104221_kdsync001_known-deviation-sync-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-190041_kdsync001_known-deviation-sync-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-015324
- **Related target files**: `tools/check_known_deviation_sync.py`
