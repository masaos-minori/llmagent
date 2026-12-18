## Goal
- `REQ-001`..`REQ-003` (hook-scoped traceability check, unchanged other behavior, hook audit): make `tools/finalize_procedures.py` run the same per-document check that the `workitem-traceability` hook gates on, so a target-file mismatch fails at acceptance and not at commit time.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the added check in `run`, its helper and constant, and the module docstring (check list and hook audit). The companion `tests/tools/test_finalize_procedures.py` is covered below.
- Not in scope: `tools/check_workitem_traceability.py`, the hook configuration, and `skills/plan-to-implementation-procedure/workflow.md` (unchanged on purpose, see Plan Design).

## Assumptions
- The hook gates on exactly `missing-source-file` and `target-file-mismatch` (the `gating_categories` literal in `main` of `tools/check_workitem_traceability.py`); a finding's `file` equals the document's repository-relative path.
- `tools/TOOL_DESCRIPTIONS.md` is also edited by the sibling Plans of wfimp003 and wfimp004 on different rows: compatible, no ordering needed.
- One extra repository-wide checker run costs about 4 s per finalize run; accepted (Plan UNK-01).

## Design decisions
- One `run_check(root, "check_workitem_traceability.py", "--active-only", "--format", "json")` after the per-document loop; findings are filtered by the Plan's active procedure paths and by `GATING_CATEGORIES` (new); the checker takes no file arguments, so the scope is applied to its output.
- The constant is duplicated, not imported, so that no fourth file changes; a drift-guard test (companion) compares it with the checker's literal.
- The new code goes into a helper so that `run` stays at its current complexity B (9).

## Alternatives considered
- Per-document checker runs: about 4 s per document. In-process import of `find_target_file_mismatches`: fixes the repository root, so `--root` and test roots would check the wrong tree. Exporting the set from the checker: adds a fourth target file.

## Implementation
### Target file
`tools/finalize_procedures.py`

### Procedure
1. Add the module constant `GATING_CATEGORIES` (new) = `("missing-source-file", "target-file-mismatch")` after `ACTIONS`, with a one-line comment naming the checker literal it mirrors.
2. Add `import json` and the helper `_report_traceability` (new) that takes `root` and the list of active procedure paths and returns the number of failing rows (see Method).
3. In `run`, after the per-document loop and before the release-unit block, add `failures += _report_traceability(root, procedures)` guarded by `if not include_done:`: with `--include-done` the list holds archived procedures, which `--active-only` never reports, so the call would add nothing.
4. Update the module docstring: add the traceability run to the list of checks and add a short "Hook audit" paragraph (see Details).

### Method
- `_report_traceability(root, procedures)` (new) returns the number of failing rows it printed:
  - call `run_check(root, "check_workitem_traceability.py", "--active-only", "--format", "json")` once;
  - an exit code other than 0 or 1, text that `json.loads` rejects, or a result that is not a list: print one failing row through `_print_failures` (document name the checker's name, `CheckResult` exit code 1, output the raw text) and return 1, so an unreadable run is never a pass;
  - build the set of repository-relative paths of `procedures` with `relative_to(root).as_posix()`;
  - keep entries that are dicts whose `file` is in that set and whose `category` is in `GATING_CATEGORIES` (new);
  - for each document in the order of `procedures` that has kept entries, call `_print_failures(doc.name, [CheckResult(tool, path, 1, output)])` where `output` has one `category: detail` line per finding, and add the returned count.
- A clean run returns 0, so a Plan that passes still prints exactly one `OK:` line with the unchanged text.

### Details
- Do not change `CheckResult`, `run_check`, `find_procedures`, or the OK line: `tools/finalize_plan.py` imports `CheckResult` and `run_check`, and `tools/manage_workitem_stage.py` imports `find_procedures`.
- Docstring hook audit, one line each: `workitem-structure` covered (per-procedure structure check); `workitem-traceability` covered by this check for the gating categories; `plan-target-overlaps` acts on Plans and is run by `finalize_plan.py --stage post-freeze`; `archived-procedure-status` acts on archived documents only; `metadata-field-policy` is warning-only; `docs-consistency` scans `docs/` only; `gates-hook-parity` excludes these directories.
- Keep the file under the module-size gate (11804 B now, gate 32768 B, no baseline row).

### Companion test files
- `tests/tools/test_finalize_procedures.py`
  - Procedure: give `Recorder` a JSON default (`[]`) for the `check_workitem_traceability.py` call whose last argument is `json`, change the two `len(rec.calls) == 5` assertions (lines 198 and 212) to 6, and add tests: a `target-file-mismatch` finding names the document and exits 1; an all-pass Plan prints one `OK:` line and calls the checker once; a finding for another document, a finding of a non-gating category, and a finding under `--include-done` leave the result unchanged; unparseable output is one failing row; a drift guard compares `GATING_CATEGORIES` (new) with the `gating_categories` set literal in the source of `main` of `tools/check_workitem_traceability.py` (parse with `ast`).
  - Validation: `uv run pytest tests/tools/test_finalize_procedures.py tests/tools/test_finalize_plan.py -v`; temporarily remove the new call and confirm the new tests fail.

## Compatibility considerations
- Output format of failing rows and the `OK:` line is unchanged; exit codes unchanged; a Plan whose documents have a gating finding now exits 1 where it exited 0, which is the intended stricter result.

## Security considerations
- N/A: runs a repository checker as a subprocess through the existing `run_check`; no new input source.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_finalize_procedures.py tests/tools/test_finalize_plan.py -v`
- `uv run ruff format` and `uv run ruff check` on both files, `uv run mypy tools/finalize_procedures.py`, `uv run bandit tools/finalize_procedures.py`, `uv run radon cc tools/finalize_procedures.py -s` (`run` not above B (9)).
- Smoke on live data: create a temporary procedure for this Plan whose `Related target files` disagrees with its body, run `uv run python tools/finalize_procedures.py plans/20261218-100617_wfimp002_finalize-hook-parity.md` (or its `plans/done/` path), expect a `target-file-mismatch` row and exit 1, then delete the temporary file and confirm `git status --short` is clean.

## Completion criteria
- `AC-1`..`AC-3`, `AC-5` of the Plan hold; the new tests fail without the added call; `run` is not more complex than B (9); the OK line is unchanged for a passing Plan.

## Out of Scope
- Changing any checker, the hook configuration, `skills/plan-to-implementation-procedure/workflow.md`, or moving the checker into `tools/_inprocess_checks.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the constant, helper, call and docstring in `tools/finalize_procedures.py` | Completed | 20261218-103935 | 20261218-103935 | Files: tools/finalize_procedures.py, tests/tools/test_finalize_procedures.py; stale check clean; call placed in the existing include_done guard so run stays B (9) |
| 2 | Update and add tests in the companion file | Completed | 20261218-103742 | 20261218-103935 | 10 new test cases (6 test functions, parametrized); 8 failed before the change; 131 passed in the targeted run |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the smoke run | Completed | 20261218-103935 | 20261218-113720 | ruff, mypy, bandit clean; radon run B (9); smoke run printed the target-file-mismatch row; full suite pending (plan batch end) Full suite once for all three plan batches: 19957 passed, 1 failed (tests/eventbus test_two_clients_different_db: passes alone, flaky under -n logical, no tools/ import; not caused by this change); gates pass |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261217-195113_wfimp002_finalize-hook-parity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-100617_wfimp002_finalize-hook-parity.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-102624
- **Related target files**: `tools/finalize_procedures.py`, `tests/tools/test_finalize_procedures.py`
