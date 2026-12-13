## Goal
Delete this retired runner, whose behavior (the Plan-timestamp document selection for the stale check) now lives in `tools/check_procedures.py` and `tools/_procedure_checks.py` (`REQ-001` no second copy of the check table; `REQ-006` the inventory loses the name).

## Scope
**Release unit**: retire-and-inventory

- In scope: `tools/check_procedure_stale_references.py` only. Source: the frozen Plan `plans/20261213-095612_procchk001_unify-procedure-check-runners.md`.

## Assumptions
- The Plan is `Frozen`, has no blocking Unknown, and reports `ready` from `tools/compute_plan_dependency_order.py`. Its evidence was re-verified in full in plan-to-implementation-procedure Step 3a (the `Evidence revision` line could not be parsed by `tools/check_evidence_freshness.py`): every cited line and symbol resolved, except the two corrections below.
- Corrections made to the Plan in Step 3a: (1) the size baseline row of `tools/detect_stale_references.py` is now 40812 B, equal to its size (`sizebase001` tightened it), so the file still cannot grow; (2) Phase 1 is not independently validatable, because a new tool file without a `tools/TOOL_DESCRIPTIONS.md` row fails `tools/check_tool_descriptions_sync.py` (probed with a throwaway file, then removed), so the release unit now covers Phases 1, 2, and 3 and every procedure of this Plan carries the unit name.
- Overlap judgment for `tools/TOOL_DESCRIPTIONS.md` and `tools/check_tool_descriptions_sync.py`: compatible with the frozen Plans `citetool001` (deletes three other rows, leaves `WEAK_VERB_TOOLS` unchanged), `toolinv001` (excludes this Plan's three runners, removes 15 other rows, leaves `WEAK_VERB_TOOLS` unchanged), and `adrpres001` (edits only the `check_adr_preservation.py` rows). The one shared write is the pinned weak-verb prose count: every implementer re-reads `len(WEAK_VERB_TOOLS)` before editing that line.
- The seq order follows the frozen table, so the test module (seq 04) comes after the code rows. The red-first intent of Plan Phase 1 is met as follows: the citation map entry (seq 02) is kept only after a manual equivalence run, and the permanent equivalence test lands in seq 04.

## Design decisions
- Nothing outside the file changes in this procedure.

## Alternatives considered
N/A: the Plan's decisions D1-D5 fix the design.

## Implementation
### Target file
`tools/check_procedure_stale_references.py`

### Procedure
1. Confirm the replacement exists and its tests pass: `uv run pytest tests/tools/test_procedure_checks.py -q`.
2. Confirm nothing live references this file: `rg -F "check_procedure_stale_references" .` outside `plans/`, `implementations/`, `issues/`, `tools/TOOL_DESCRIPTIONS.md`, and `tools/check_tool_descriptions_sync.py` finds nothing (the two inventory files are edited in seq 08 and 09).
3. Delete `tools/check_procedure_stale_references.py` with `git rm` (a single file; no confirmation is needed under `AGENTS.md` Execution policy).

### Method
Single-file deletion. The inventory rows that name this file are removed in seq 09, and `check_tool_descriptions_sync.py` fails in between by design (release unit).

### Details
- The deletion, the inventory edits (seq 08, 09), and the unit's end-of-unit validation land together.
- Historical records (`plans/`, `implementations/done/`, commit history) keep mentioning the name; that is expected.

## Compatibility considerations
The command name stops existing; Plan Unknown `UNK-01` covers an external caller, with a thin-wrapper amendment as the fallback.

## Security considerations
N/A: no secret or network access; subprocess use, where present, follows the fixed-argv convention.

## Rollback considerations
N/A: restore the file from the commit that deleted it (`git revert`).

## Validation plan
- N/A: no code remains to validate; the checks below confirm the removal.
- `rg -F "check_procedure_stale_references" .` outside the historical records and the two inventory files: no match.
- `uv run pytest tests/tools/test_procedure_checks.py -q`: passes.
- `uv run python tools/run_validation_gates.py` (fast mode; the sync gate is expected to fail until seq 09): every gate for the changed file passes, except that `check_tool_descriptions_sync` may report the new tool undocumented until procedure 09 of the same release unit lands (not a failure of this procedure).

## Completion criteria
- `tools/check_procedure_stale_references.py` no longer exists.
- No live reference to its name remains outside the two inventory files.

## Out of Scope
- Editing the inventory files (seq 08, 09).
- Any skill or rule text (none references this tool).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the file after confirming the replacement and the absence of live references | Completed | 20261213-115703 | 20261213-115704 | Step 2 clean; reference search: only self and the two inventory files; member 7 of 9 Files: tools/check_procedure_stale_references.py (deleted with git rm) |
| 2 | Run the reference search and gates per Validation plan | Completed | 20261213-115704 | — | replacement tests pass (29 with test_inprocess_checks); sync gate red until member 09; row stays In Progress until the end-of-unit run Full suite at unit end - 19517 passed and 5 failed (4 baseline plus test_check_repo_path_equivalence, which passes alone - a load-dependent flake unrelated to tools/). diff-cover reports no lines with coverage information because --cov=scripts excludes tools/ (own coverage 97 percent measured earlier). |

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
- **Requirement ID**: `REQ-001`, `REQ-006`
- **Source issue**: issues/20261212-130111_procchk001_unify-procedure-check-runners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-095612_procchk001_unify-procedure-check-runners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-114839
- **Related target files**: `tools/check_procedure_stale_references.py`
