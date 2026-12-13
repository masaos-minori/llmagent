## Goal
Create the private helper that owns the single check table and the per-document check loop, so the structure, citation, and stale checks are defined once and run through `run_checker` (`REQ-001` one table; `REQ-002` in-process runs; `REQ-003` the selection and note behavior the public command needs).

## Scope
**Release unit**: retire-and-inventory

- In scope: `tools/_procedure_checks.py` only. Source: the frozen Plan `plans/20261213-095612_procchk001_unify-procedure-check-runners.md`.

## Assumptions
- The Plan is `Frozen`, has no blocking Unknown, and reports `ready` from `tools/compute_plan_dependency_order.py`. Its evidence was re-verified in full in plan-to-implementation-procedure Step 3a (the `Evidence revision` line could not be parsed by `tools/check_evidence_freshness.py`): every cited line and symbol resolved, except the two corrections below.
- Corrections made to the Plan in Step 3a: (1) the size baseline row of `tools/detect_stale_references.py` is now 40812 B, equal to its size (`sizebase001` tightened it), so the file still cannot grow; (2) Phase 1 is not independently validatable, because a new tool file without a `tools/TOOL_DESCRIPTIONS.md` row fails `tools/check_tool_descriptions_sync.py` (probed with a throwaway file, then removed), so the release unit now covers Phases 1, 2, and 3 and every procedure of this Plan carries the unit name.
- Overlap judgment for `tools/TOOL_DESCRIPTIONS.md` and `tools/check_tool_descriptions_sync.py`: compatible with the frozen Plans `citetool001` (deletes three other rows, leaves `WEAK_VERB_TOOLS` unchanged), `toolinv001` (excludes this Plan's three runners, removes 15 other rows, leaves `WEAK_VERB_TOOLS` unchanged), and `adrpres001` (edits only the `check_adr_preservation.py` rows). The one shared write is the pinned weak-verb prose count: every implementer re-reads `len(WEAK_VERB_TOOLS)` before editing that line.
- The seq order follows the frozen table, so the test module (seq 04) comes after the code rows. The red-first intent of Plan Phase 1 is met as follows: the citation map entry (seq 02) is kept only after a manual equivalence run, and the permanent equivalence test lands in seq 04.
- The module is created before its public command and its tests; until then nothing imports it.

## Design decisions
- The module is new, so a stale-check run reports its own symbols only through the `(new)` marks above.

## Alternatives considered
N/A: the Plan's decisions D1-D5 fix the design.

## Implementation
### Target file
`tools/_procedure_checks.py` (new)

### Procedure
1. Create the module with a docstring that names its one-way dependency (the public command calls it; it calls `run_checker`; the checkers are unchanged).
2. Define the single check table `CHECKS` (new): an ordered tuple of `(name, tool file, fixed arguments)` for `structure` (`check_workitem_structure.py`, `--file`), `citations` (`check_procedure_line_citations.py`), and `stale` (`detect_stale_references.py`), and `CHECK_NAMES` (new) derived from it.
3. Define `own_target_file` (new): return the backticked path on the line after the `### Target file` heading of a procedure document, as `run_procedure_cycle_checks.py` does today.
4. Define `check_document` (new): for one procedure path and an optional `--only` name, run each selected check through `run_checker` in table order and return one result per check: name, exit code, captured output, and a note. A `new_target_exists` finding whose file equals the document's own target and exists on disk gets the note this cycle's own created target; pre-execution check passed, and is still counted as a finding exactly as today.
5. Define `select_documents` (new): from a Plan path and an optional glob, return the open procedure documents (not under `done/`) sorted by file name, using the pass timestamp marker (`timestamp: YYYYMMDD-HHMMSS -->` in the Plan) as `check_procedure_stale_references.py` reads it; raise `SelectionError` (new) when there is neither a marker nor a glob. The function only reads the Plan and never writes a marker.
6. Define `format_results` (new) returning the printable lines for `D2`: `<check>: pass` or `<check>: exit N` (plus the note and the checker output) per check; with quiet set, only checks with findings are listed and a document clean across the executed checks yields one `clean: <path>` line.

### Method
Write the module with the standard library and `from tools._inprocess_checks import run_checker` after the `sys.path` guard that sibling tools use. Keep every function small and typed; no checker is imported directly. Call checkers without their own `--quiet` option and print their output only on a non-zero exit, which equals the cycle runner's visible behavior.

### Details
- Output model and exit semantics are Plan decision `D2`; this module returns results and the public command (seq 03) computes the exit code.
- Call `run_checker` with `root` set to the repository root and the document path relative to it, so an in-process run and a subprocess run see the same working directory.
- Do not write a pass timestamp marker anywhere; the only Plan access is a read.
- Keep the file well under the 32768 B module size gate.

## Compatibility considerations
N/A: a new private module; nothing imports it until seq 03.

## Security considerations
N/A: no secret or network access; subprocess use, where present, follows the fixed-argv convention.

## Rollback considerations
N/A: delete the new file or revert the commit.

## Validation plan
- `uv run ruff format --check` and `uv run ruff check` on the file; `uv run mypy --no-namespace-packages` over the file with `tools`; `uv run bandit -c pyproject.toml` on the file.
- `uv run python tools/run_validation_gates.py` (fast mode): every gate for the changed file passes, except that `check_tool_descriptions_sync` may report the new tool undocumented until procedure 09 of the same release unit lands (not a failure of this procedure).

## Completion criteria
- `tools/_procedure_checks.py` exists with exactly one check table and no subprocess call of its own.
- The functions above exist with typed signatures and pass ruff, mypy, and bandit.
- No other file changed.

## Out of Scope
- The `_IN_PROCESS` entry (seq 02), the public command (seq 03), the tests (seq 04), and the retirements (seq 05-09).
- Any change to a checker.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `tools/_procedure_checks.py` with the check table and helper functions | Completed | 20261213-115403 | 20261213-115421 | Step 2 clean; baseline git status clean; release unit retire-and-inventory batch member 1 of 9 Files: tools/_procedure_checks.py (new); smoke run on a live document OK |
| 2 | Run the static checks and gates per Validation plan | Completed | 20261213-115421 | — | ruff, mypy, bandit pass; sync gate expected red until member 09 gates: check_tool_descriptions_sync red (new tool undocumented until member 09, release unit) and detect_stale_references red on this document (new_target_exists: the created target exists, the expected state); all other gates pass. Row stays In Progress until the end-of-unit run Full suite at unit end - 19517 passed and 5 failed (4 baseline plus test_check_repo_path_equivalence, which passes alone - a load-dependent flake unrelated to tools/). diff-cover reports no lines with coverage information because --cov=scripts excludes tools/ (own coverage 97 percent measured earlier). |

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
- **Source issue**: issues/20261212-130111_procchk001_unify-procedure-check-runners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-095612_procchk001_unify-procedure-check-runners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-114839
- **Related target files**: `tools/_procedure_checks.py`
