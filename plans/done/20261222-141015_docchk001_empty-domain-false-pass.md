## Goal
- Make `tools/check_docs_consistency.py` exit non-zero when the selected domain folder contains no Markdown files, so a renamed or emptied domain folder can no longer pass the consistency gate silently.

## Priority
Low

## Scope
- **In-Scope**: change the empty-corpus branch of `main()` from exit 0 to a non-zero exit with a message that names the folder; add regression tests for the empty folder, the missing subfolder, and the populated folder.
- **Out-of-Scope**: `tools/check_contract_drift.py` behavior (not inspected); any new policy on semantic coverage; which checks each domain runs; changes to `docs/00_governance/governance_04_documentation-checks.md` (no unqualified complete-coverage claim was found, see UNK-01); the memo items that are owner decisions in the governance ledger.
- **Dependencies**: the overview004 Overview and WAL accuracy plan runs this checker for the `overview` domain in its validation; no ordering is required.

## Background
- `main()` in `tools/check_docs_consistency.py` resolves `DOMAIN_SUBFOLDERS[args.domain]` and calls `discover_md_files`. When the result is empty it prints `No *.md files found in docs/{subfolder}/.` to stderr and returns 0 (`tools/check_docs_consistency.py` `main`, the `if not files:` branch). A missing docs directory already returns 1 (checked in Step 3).
- `DOMAIN_SUBFOLDERS` is a hard-coded literal map; a folder rename leaves a stale entry. `test_domain_tables_have_identical_keys_and_existing_folders` only asserts that the three `_NEW_DOMAINS` folders exist, so it does not cover the other five domains (checked in Step 3).
- No test in `tests/tools/test_check_docs_consistency_checks.py` calls `cdc.main` with an empty or missing domain folder (checked in Step 3).

## Problem
A required input that is missing is reported as success, so the gate cannot detect a stale domain mapping or an emptied folder.

## Reason for Change
Low risk today because all eight domain folders are non-empty and every domain exits 0 on the current tree (verified in Step 3 by running each `--domain`). The failure would be silent, so it is cheap to close now. Not time-sensitive.

## Implementation Intent
Treat an empty domain corpus as an error: print an `ERROR:` line that names `docs/{subfolder}/` to stderr and return 1, in line with the existing docs-directory-missing branch. Leave every other branch and the per-domain check selection unchanged. Cover the new branch with unit tests that use `tmp_path` and the existing `_docs_tree` helper style, appended at the end of the test file.

## Requirements
- `REQ-001`: `main()` exits 1 and names the folder when the selected domain folder has no `*.md` file, including when the folder does not exist under `--docs-dir`.
- `REQ-002`: Every domain with a populated folder keeps its current result; all eight domains still exit 0 on the current tree, and the docs-directory-missing branch still exits 1.
- `REQ-003`: Regression tests fail on the old behavior and pass on the new for the empty-folder and missing-subfolder cases, and pin the populated-folder result.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_docs_consistency.py` | Modify the empty-corpus branch of `main` to print an `ERROR:` line naming `docs/{subfolder}/` and return 1. | The branch currently returns 0, which hides a missing required input. | `REQ-001`, `REQ-002`; AC-1, AC-2 | `tools/check_docs_consistency.py` `main`: `files = discover_md_files(docs_dir / subfolder, prefix="")`, `if not files:` prints `No *.md files found` and `return 0`; `discover_md_files` in `tools/_docs_markdown.py` uses `rglob`, so a missing folder also yields an empty list (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `tests/tools/test_check_docs_consistency_checks.py` | Modify: add tests for the empty folder, the missing subfolder, and the populated folder using `cdc.main` and `tmp_path`. | No test covers the empty-corpus branch. | `REQ-003`; AC-3 | `tests/tools/test_check_docs_consistency_checks.py`: `_docs_tree`, `test_new_domain_valid_reference_is_clean` and `test_domain_tables_have_identical_keys_and_existing_folders` are the nearest tests and none uses an empty folder (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_docs_markdown.py` | `discover_md_files` returns an empty list for an empty or missing folder, which decides the new branch's inputs. | `REQ-001` |
| `tools/TOOL_DESCRIPTIONS.md` | The `check_docs_consistency.py` rows do not state exit codes, so no row needs to change (checked in Step 3); `tools/run_validation_gates.py` flags drift. | `REQ-002` |
| `tools/_validation_gate_defs.py` | The `check_docs_consistency` gate runs `--domain <domain>` for changed `docs/**`, so the new exit code affects that gate. | `REQ-002` |

## Acceptance Criteria
- AC-1 (`REQ-001`): running `main` on a domain whose folder is empty or absent exits 1 and the stderr message names `docs/{subfolder}/`.
- AC-2 (`REQ-002`): `uv run python tools/check_docs_consistency.py --domain <d>` exits 0 for each of `agent`, `mcp`, `rag`, `deployment`, `overview`, `eventbus`, `shared`, and `db` on the current tree; a missing `--docs-dir` still exits 1.
- AC-3 (`REQ-003`): the new tests fail when the branch returns 0 and pass with the change.
- AC-4 (`REQ-001`, `REQ-002`): `uv run python tools/run_validation_gates.py` reports no new `Fail`.

## Tests
- `REQ-003`: empty domain folder under `tmp_path` exits 1 with the folder name in stderr.
- `REQ-003`: `--docs-dir` without the domain subfolder exits 1.
- `REQ-003`: populated folder still exits 0 (the existing `test_new_domain_valid_reference_is_clean` already pins this and stays unchanged).

## Documentation Impact
N/A: no `docs/*.md` update is required. `tools/TOOL_DESCRIPTIONS.md` does not state the exit codes of this tool, and no unqualified complete-coverage statement was found in `docs/00_governance/governance_04_documentation-checks.md` (UNK-01).

## Assumptions
- An empty domain folder is an error for every domain, because all eight folders are non-empty today (verified by running each domain in Step 3).
- Exit code 1 matches the existing docs-directory-missing branch, so no new exit code is introduced.
- Overlap judgment (Step 8b): the overview002 plan also edits `tests/tools/test_check_docs_consistency_checks.py`, but only the pinned governance line number in `_PROTECTED_DOCS_LINES`; this Plan only adds new test functions. The two are compatible. To keep that pin's cited location stable, append the new tests at the end of the file instead of inserting them above `_PROTECTED_DOCS_LINES`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `docs/00_governance/governance_04_documentation-checks.md` (GV-014, GV-023, GV-026 rows) overstates the checker's coverage. | No unqualified complete-coverage claim was found in the rows read; the issue's wording was a conditional correction. | Re-read the rows during implementation; if a claim is found, file a follow-up issue instead of editing the document in this Plan. | False |
| UNK-02 | Whether `tools/check_contract_drift.py` reports success for an unmapped required pair. | The tool was not inspected. | Out of scope here; file a separate issue if the question is still open after this Plan. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_docs_consistency.py` | Modify | Low: only the `check_docs_consistency` gate and the per-domain docs-consistency workflows call it; all domains pass today | N/A | N/A | not applicable (rsynced) |
| `tests/tools/test_check_docs_consistency_checks.py` | Modify | Low: test-only | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: two target files, no public or runtime interface, no schema change.
- The branch becomes: `print(f"ERROR: no *.md files found in docs/{subfolder}/.", file=sys.stderr)` followed by `return 1`, placed where the current `return 0` is. The docs-directory-missing branch above it is the model.
- Consumer scan: the exit code is read by the `check_docs_consistency` gate in `tools/_validation_gate_defs.py` and by the per-domain GitHub workflows; both treat non-zero as failure, and every domain exits 0 today, so no consumer changes (checked in Step 3).
- Predictable fallout: no new file, no tool added or removed, no inventory or size change expected.

## Implementation steps
1. **Phase 1: Core change**
   - [ ] Change the empty-corpus branch of `main` to report an error and return 1 (`REQ-001`, `REQ-002`; `tools/check_docs_consistency.py`)
2. **Phase 2: Regression tests**
   - [ ] Add the empty-folder and missing-subfolder tests and keep the populated-folder test as the pin (`REQ-003`; `tests/tools/test_check_docs_consistency_checks.py`)
3. **Phase 3: Verification (no deploy)**
   - [ ] Run all eight domains, the targeted tests, ruff, mypy, and `uv run python tools/run_validation_gates.py`; there is no `scripts/` or `config/` change, so no deploy hand-off is needed (`REQ-001`, `REQ-002`, `REQ-003`; `tools/check_docs_consistency.py`, `tests/tools/test_check_docs_consistency_checks.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_docs_consistency.py` | Unit: empty and missing folder; integration: each real domain | `uv run pytest tests/tools/test_check_docs_consistency_checks.py -q`; `uv run python tools/check_docs_consistency.py --domain <d>` for the eight domains | New tests pass; all domains exit 0 |
| `tests/tools/test_check_docs_consistency_checks.py` | Unit | `uv run pytest tests/tools -q -k docs_consistency` | Pass |
| both files | Lint, type, gates | `uv run ruff format --check tools tests/tools`; `uv run ruff check tools tests/tools`; `uv run python tools/run_validation_gates.py` | No new finding |
| both files | Coverage baseline | N/A: no `scripts/` Python target, so `rules/toolchain.md` section 7 does not apply | N/A |

## Risks
- **Risk**: A domain folder that is legitimately empty in a future branch would now fail its gate. → **Mitigation**: all eight folders are non-empty today; the failing message names the folder so the cause is clear, and the Assumption records the decision.
- **Risk**: A caller that relies on exit 0 for a missing subfolder under a custom `--docs-dir` breaks. → **Mitigation**: the existing tests that pass `--docs-dir` all create the subfolder with a file (checked in Step 3); run the whole `tests/tools` docs-consistency selection after the change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change the empty-corpus branch of `main` to report an error and return 1 | Completed | — | 20261222-193944 |  |
| 2 | Add regression tests for the empty folder, the missing subfolder, and the populated folder | Completed | — | 20261222-193944 |  |
| 3 | Verify all domains, tests, lint, type, and validation gates (no deploy) | In Progress | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-141459_01_tools_check_docs_consistency.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-121817_docchk001_empty-domain-false-pass.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-141015
- **Evidence revision**: 3790fdddf9fac1135be185336476bce7797acc44
- **Related target files**: `tools/check_docs_consistency.py`, `tests/tools/test_check_docs_consistency_checks.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (non-zero exit on empty domain); `tools/check_docs_consistency.py` `main` `if not files:` branch | `tools/check_docs_consistency.py` | 1, 3 | AC-1, AC-2 | `tests/tools/test_check_docs_consistency_checks.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints (no domain starts failing); all eight domains exit 0 on the current tree | `tools/check_docs_consistency.py` | 1, 3 | AC-1, AC-2 | `tests/tools/test_check_docs_consistency_checks.py` | Confirmed by repository evidence |
| REQ-003 | Issue Testing Expectations (empty and populated cases); no existing test covers the empty branch | `tests/tools/test_check_docs_consistency_checks.py` | 2, 3 | AC-3 | `tests/tools/test_check_docs_consistency_checks.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-141459 -->
