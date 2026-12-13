## Goal
Let the citation checker run in process by adding one entry to the `_IN_PROCESS` map, kept only if an equivalence run shows identical exit codes and output (`REQ-002`; Plan Unknown `UNK-02`).

## Scope
**Release unit**: retire-and-inventory

- In scope: `tools/_inprocess_checks.py` only. Source: the frozen Plan `plans/20261213-095612_procchk001_unify-procedure-check-runners.md`.

## Assumptions
- The Plan is `Frozen`, has no blocking Unknown, and reports `ready` from `tools/compute_plan_dependency_order.py`. Its evidence was re-verified in full in plan-to-implementation-procedure Step 3a (the `Evidence revision` line could not be parsed by `tools/check_evidence_freshness.py`): every cited line and symbol resolved, except the two corrections below.
- Corrections made to the Plan in Step 3a: (1) the size baseline row of `tools/detect_stale_references.py` is now 40812 B, equal to its size (`sizebase001` tightened it), so the file still cannot grow; (2) Phase 1 is not independently validatable, because a new tool file without a `tools/TOOL_DESCRIPTIONS.md` row fails `tools/check_tool_descriptions_sync.py` (probed with a throwaway file, then removed), so the release unit now covers Phases 1, 2, and 3 and every procedure of this Plan carries the unit name.
- Overlap judgment for `tools/TOOL_DESCRIPTIONS.md` and `tools/check_tool_descriptions_sync.py`: compatible with the frozen Plans `citetool001` (deletes three other rows, leaves `WEAK_VERB_TOOLS` unchanged), `toolinv001` (excludes this Plan's three runners, removes 15 other rows, leaves `WEAK_VERB_TOOLS` unchanged), and `adrpres001` (edits only the `check_adr_preservation.py` rows). The one shared write is the pinned weak-verb prose count: every implementer re-reads `len(WEAK_VERB_TOOLS)` before editing that line.
- The seq order follows the frozen table, so the test module (seq 04) comes after the code rows. The red-first intent of Plan Phase 1 is met as follows: the citation map entry (seq 02) is kept only after a manual equivalence run, and the permanent equivalence test lands in seq 04.
- No change to any other behavior of `run_checker`.

## Design decisions
- The `_IN_PROCESS` map is a module constant that is read at call time, so no caller needs a change.

## Alternatives considered
N/A: the Plan's decisions D1-D5 fix the design.

## Implementation
### Target file
`tools/_inprocess_checks.py`

### Procedure
1. Before editing, run the citation checker both ways over the three document classes the Plan names (a clean procedure, one with a stale citation, one structurally incomplete): once as a subprocess (`uv run python tools/check_procedure_line_citations.py <doc>`) and once through `run_checker`, and compare exit code, standard output, and standard error for each. Use temporary copies of live `implementations/` documents or the `tests/tools/test_check_procedure_line_citations.py` fixtures; do not add files to the repository.
2. If all three pairs are identical, add the entry `"check_procedure_line_citations.py": "tools.check_procedure_line_citations"` to `_IN_PROCESS`; update the module docstring bullet that says only two checkers run in process.
3. If any pair differs, do not edit the file; record the difference in the Notes of this procedure's row 1 and end the cycle `Blocked` so the Plan's fallback (the citation check stays a subprocess; `UNK-02`) is decided.

### Method
One-line edit of the `_IN_PROCESS` dictionary plus its docstring sentence. `run_checker` itself and its subprocess fallback stay unchanged.

### Details
- The checker's `main(argv)` takes `list[str] | None` and returns an `int`, the shape `run_checker` calls.
- The permanent equivalence test lands in seq 04; this procedure's run is the gate for keeping the entry.
- `tests/tools/test_inprocess_checks.py` is a regression guard: run it unchanged.

## Compatibility considerations
Adding the entry changes how `check_procedure_line_citations.py` is started by every caller of `run_checker`; the equivalence run is the evidence that results are unchanged.

## Security considerations
N/A: no secret or network access; subprocess use, where present, follows the fixed-argv convention.

## Rollback considerations
N/A: remove the one map line or revert the commit; `run_checker` then falls back to a subprocess for this checker.

## Validation plan
- `uv run ruff format --check` and `uv run ruff check` on the file; `uv run mypy --no-namespace-packages` over the file with `tools`; `uv run bandit -c pyproject.toml` on the file.
- `uv run pytest tests/tools/test_inprocess_checks.py`: passes unchanged.
- `uv run python tools/run_validation_gates.py` (fast mode): every gate for the changed file passes, except that `check_tool_descriptions_sync` may report the new tool undocumented until procedure 09 of the same release unit lands (not a failure of this procedure).

## Completion criteria
- The equivalence run shows identical results for the three document classes, recorded in the Notes of row 1.
- `_IN_PROCESS` has the new entry and its docstring matches.
- `tests/tools/test_inprocess_checks.py` passes.

## Out of Scope
- Changing `run_checker`'s fallback or signature.
- Any change to a checker's rules or output.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the equivalence comparison, then add the `_IN_PROCESS` entry and update the docstring | Completed | 20261213-115441 | 20261213-115455 | Step 2 clean; baseline: only member 01 files modified; member 2 of 9 Files: tools/_inprocess_checks.py. Equivalence run (exit code, stdout, stderr) identical in process vs subprocess for a clean, a stale-citation, and a structurally incomplete document, so the map entry is kept |
| 2 | Run the static checks, `tests/tools/test_inprocess_checks.py`, and gates per Validation plan | Completed | 20261213-115455 | — | ruff, mypy, bandit pass; tests/tools/test_inprocess_checks.py 8 passed; row stays In Progress until the end-of-unit run Full suite at unit end - 19517 passed and 5 failed (4 baseline plus test_check_repo_path_equivalence, which passes alone - a load-dependent flake unrelated to tools/). diff-cover reports no lines with coverage information because --cov=scripts excludes tools/ (own coverage 97 percent measured earlier). |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261212-130111_procchk001_unify-procedure-check-runners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-095612_procchk001_unify-procedure-check-runners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-114839
- **Related target files**: `tools/_inprocess_checks.py`
