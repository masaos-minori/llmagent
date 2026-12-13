## Goal
Bring the tool inventory in line with the new set: delete the three retired rows, add rows for `check_procedures.py` and the private helper, and make the pinned weak-verb prose count equal `len(WEAK_VERB_TOOLS)` (`REQ-006`; closes the release unit).

## Scope
**Release unit**: retire-and-inventory

- In scope: `tools/TOOL_DESCRIPTIONS.md` only. Source: the frozen Plan `plans/20261213-095612_procchk001_unify-procedure-check-runners.md`.

## Assumptions
- The Plan is `Frozen`, has no blocking Unknown, and reports `ready` from `tools/compute_plan_dependency_order.py`. Its evidence was re-verified in full in plan-to-implementation-procedure Step 3a (the `Evidence revision` line could not be parsed by `tools/check_evidence_freshness.py`): every cited line and symbol resolved, except the two corrections below.
- Corrections made to the Plan in Step 3a: (1) the size baseline row of `tools/detect_stale_references.py` is now 40812 B, equal to its size (`sizebase001` tightened it), so the file still cannot grow; (2) Phase 1 is not independently validatable, because a new tool file without a `tools/TOOL_DESCRIPTIONS.md` row fails `tools/check_tool_descriptions_sync.py` (probed with a throwaway file, then removed), so the release unit now covers Phases 1, 2, and 3 and every procedure of this Plan carries the unit name.
- Overlap judgment for `tools/TOOL_DESCRIPTIONS.md` and `tools/check_tool_descriptions_sync.py`: compatible with the frozen Plans `citetool001` (deletes three other rows, leaves `WEAK_VERB_TOOLS` unchanged), `toolinv001` (excludes this Plan's three runners, removes 15 other rows, leaves `WEAK_VERB_TOOLS` unchanged), and `adrpres001` (edits only the `check_adr_preservation.py` rows). The one shared write is the pinned weak-verb prose count: every implementer re-reads `len(WEAK_VERB_TOOLS)` before editing that line.
- The seq order follows the frozen table, so the test module (seq 04) comes after the code rows. The red-first intent of Plan Phase 1 is met as follows: the citation map entry (seq 02) is kept only after a manual equivalence run, and the permanent equivalence test lands in seq 04.
- No other tool row changes.

## Design decisions
- N/A: documentation of tools.

## Alternatives considered
N/A: the Plan's decisions D1-D5 fix the design.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Delete the rows for `run_procedure_cycle_checks.py`, `check_procedure_batch.py`, and `check_procedure_stale_references.py` (each appears in more than one table; remove every row that names them, and any prose mention).
2. Add a row for `check_procedures.py` in the same style and table as the retired checkers (category, purpose in one sentence: paths or a Plan selector, `--only`, `--quiet`, `--gates`, exit codes), and a `Shared base` row for `_procedure_checks.py` (private modules need a row; `_EXEMPT` covers only `__init__.py`). Keep descriptions to the contract, not implementation detail.
3. Re-read `len(WEAK_VERB_TOOLS)` from `tools/check_tool_descriptions_sync.py` and set the count word in the naming-convention sentence (`the seven tools that start with `manage` or `run``) to match; it is expected to read six after seq 08.
4. Run `uv run python tools/check_tool_descriptions_sync.py`: it must report no finding; this is the validation that closes the release unit.

### Method
Edit the Markdown tables in place with Edit; keep the existing column structure and style.

### Details
- Other Plans edit other rows of this file; touch only the rows named above and the count word.
- The description file is not size-gated, but keep each added row to one sentence (`skills/DESIGN.md` Avoid implementation-reference duplication).
- After this procedure, the end-of-unit validation runs the full suite and the gates once for the whole release unit.

## Compatibility considerations
N/A: see Details.

## Security considerations
N/A: no secret or network access; subprocess use, where present, follows the fixed-argv convention.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`: no finding.
- `uv run pytest tests/tools/test_check_tool_descriptions_sync.py -q`: all pass, including the prose count test.
- `uv run python tools/run_validation_gates.py` (fast mode; every gate passes now that the unit is complete): every gate for the changed file passes, except that `check_tool_descriptions_sync` may report the new tool undocumented until procedure 09 of the same release unit lands (not a failure of this procedure).
- `rg -F -e run_procedure_cycle_checks -e check_procedure_batch -e check_procedure_stale_references .` outside `plans/`, `implementations/`, and `issues/`: no match.

## Completion criteria
- The three retired names are gone from the inventory and the two new rows exist.
- The prose count equals `len(WEAK_VERB_TOOLS)` and the sync checker passes.

## Out of Scope
- Rows of tools that other Plans change.
- Any `docs/` file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the inventory rows and the prose count | Completed | 20261213-115716 | 20261213-115740 | Step 2 clean; member 9 of 9 Files: tools/TOOL_DESCRIPTIONS.md (three retired rows removed, check_procedures.py and _procedure_checks.py rows added, the _inprocess_checks.py row updated, prose count seven -> six). check_tool_descriptions_sync passes; tests/tools/test_check_tool_descriptions_sync.py 9 passed; no live reference to the three retired names |
| 2 | Run the sync check, the existing tests, the reference search, and gates per Validation plan | Completed | 20261213-115740 | — | unit complete; row stays In Progress until the end-of-unit run Full suite at unit end - 19517 passed and 5 failed (4 baseline plus test_check_repo_path_equivalence, which passes alone - a load-dependent flake unrelated to tools/). diff-cover reports no lines with coverage information because --cov=scripts excludes tools/ (own coverage 97 percent measured earlier). |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261212-130111_procchk001_unify-procedure-check-runners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-095612_procchk001_unify-procedure-check-runners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-114839
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
