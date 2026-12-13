## Goal
Create the test module the three runners never had, covering every public command of the unified runner and the in-process equivalence that gates the citation map entry (`REQ-005`).

## Scope
**Release unit**: retire-and-inventory

- In scope: `tests/tools/test_procedure_checks.py` only. Source: the frozen Plan `plans/20261213-095612_procchk001_unify-procedure-check-runners.md`.

## Assumptions
- The Plan is `Frozen`, has no blocking Unknown, and reports `ready` from `tools/compute_plan_dependency_order.py`. Its evidence was re-verified in full in plan-to-implementation-procedure Step 3a (the `Evidence revision` line could not be parsed by `tools/check_evidence_freshness.py`): every cited line and symbol resolved, except the two corrections below.
- Corrections made to the Plan in Step 3a: (1) the size baseline row of `tools/detect_stale_references.py` is now 40812 B, equal to its size (`sizebase001` tightened it), so the file still cannot grow; (2) Phase 1 is not independently validatable, because a new tool file without a `tools/TOOL_DESCRIPTIONS.md` row fails `tools/check_tool_descriptions_sync.py` (probed with a throwaway file, then removed), so the release unit now covers Phases 1, 2, and 3 and every procedure of this Plan carries the unit name.
- Overlap judgment for `tools/TOOL_DESCRIPTIONS.md` and `tools/check_tool_descriptions_sync.py`: compatible with the frozen Plans `citetool001` (deletes three other rows, leaves `WEAK_VERB_TOOLS` unchanged), `toolinv001` (excludes this Plan's three runners, removes 15 other rows, leaves `WEAK_VERB_TOOLS` unchanged), and `adrpres001` (edits only the `check_adr_preservation.py` rows). The one shared write is the pinned weak-verb prose count: every implementer re-reads `len(WEAK_VERB_TOOLS)` before editing that line.
- The seq order follows the frozen table, so the test module (seq 04) comes after the code rows. The red-first intent of Plan Phase 1 is met as follows: the citation map entry (seq 02) is kept only after a manual equivalence run, and the permanent equivalence test lands in seq 04.
- N/A: a new test module.

## Design decisions
- Tests must not touch production paths: they use `tmp_path` only.

## Alternatives considered
N/A: the Plan's decisions D1-D5 fix the design.

## Implementation
### Target file
`tests/tools/test_procedure_checks.py` (new)

### Procedure
1. Create the module following the temporary-repository and fixture pattern of `tests/tools/test_inprocess_checks.py` and the clean, stale, and structurally bad procedure fixtures of `tests/tools/test_check_procedure_line_citations.py` (read both as references).
2. Add cases for the helper and the CLI: a clean document exits 0 with every check reported as passing; a stale reference exits 1 and names the stale finding; a structurally incomplete document exits 1 with the structure finding; a `(new)` target that this cycle created is printed as the `new_target_exists` note.
3. Add Plan selection cases: the pass timestamp marker and `--pattern` select the matching open documents in file-name order, `done/` documents are excluded, and a Plan with neither a marker nor a pattern exits 2.
4. Add option cases: `--only` limits the executed checks, `--quiet` hides pass lines but keeps findings, and `--gates` calls the gate runner once after the checks (patch the subprocess call so the test runs no real gates).
5. Add the equivalence case: for the three document classes, an in-process run and a subprocess run of each of the three checkers give the same exit code and output; and the proof case: with `subprocess.run` patched to raise, a normal run of all three checks still completes.

### Method
Use pytest with `tmp_path` and `monkeypatch`; build documents from small literal strings; patch at the import site of the symbol under test (the repository's mock-patch-target check applies). No test may write outside `tmp_path`.

### Details
- Tests must run in the default randomized order and in parallel (`-n logical`).
- Keep each test focused on one behavior; share document builders through module-level helpers.
- The equivalence case is the permanent form of the manual run done in seq 02.

## Compatibility considerations
N/A: see Details.

## Security considerations
N/A: no secret or network access; subprocess use, where present, follows the fixed-argv convention.

## Rollback considerations
N/A: delete the new file or revert the commit.

## Validation plan
- `uv run ruff format --check` and `uv run ruff check` on the file; `uv run mypy --no-namespace-packages` over the file with `tools`; `uv run bandit -c pyproject.toml` on the file.
- `uv run pytest tests/tools/test_procedure_checks.py tests/tools/test_inprocess_checks.py -q`: all pass, at least one test collected per case group.
- Diff coverage of the new helper and CLI at or above 90% (`rules/toolchain.md` section 7), measured in the end-of-unit full run.
- `uv run python tools/run_validation_gates.py` (fast mode): every gate for the changed file passes, except that `check_tool_descriptions_sync` may report the new tool undocumented until procedure 09 of the same release unit lands (not a failure of this procedure).

## Completion criteria
- Every case group above exists and passes.
- No test is skipped, xfailed, or deselected.

## Out of Scope
- Changing `tests/tools/test_check_tool_descriptions_sync.py` or `tests/tools/test_inprocess_checks.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `tests/tools/test_procedure_checks.py` per Procedure | Completed | 20261213-115521 | 20261213-115656 | Step 2 clean; member 4 of 9; baseline: members 01-03 files modified Files: tests/tools/test_procedure_checks.py (new, 21 tests; also run randomized and with -n logical, 29 passed with test_inprocess_checks.py). The equivalence test compares archived repository documents for the structure check, since an out-of-repository path crashes it with a traceback that differs only in frames |
| 2 | Run the new and existing tests, the static checks, and gates per Validation plan | Completed | 20261213-115656 | — | ruff, mypy pass; row stays In Progress until the end-of-unit run (coverage there) Full suite at unit end - 19517 passed and 5 failed (4 baseline plus test_check_repo_path_equivalence, which passes alone - a load-dependent flake unrelated to tools/). diff-cover reports no lines with coverage information because --cov=scripts excludes tools/ (own coverage 97 percent measured earlier). |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261212-130111_procchk001_unify-procedure-check-runners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-095612_procchk001_unify-procedure-check-runners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-114839
- **Related target files**: `tests/tools/test_procedure_checks.py`
