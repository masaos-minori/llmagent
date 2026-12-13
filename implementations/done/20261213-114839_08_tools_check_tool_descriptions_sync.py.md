## Goal
Remove the `run_procedure_cycle_checks.py` entry from `WEAK_VERB_TOOLS`, since the tool is deleted and the new command uses an allowed verb (`REQ-006`).

## Scope
**Release unit**: retire-and-inventory

- In scope: `tools/check_tool_descriptions_sync.py` only. Source: the frozen Plan `plans/20261213-095612_procchk001_unify-procedure-check-runners.md`.

## Assumptions
- The Plan is `Frozen`, has no blocking Unknown, and reports `ready` from `tools/compute_plan_dependency_order.py`. Its evidence was re-verified in full in plan-to-implementation-procedure Step 3a (the `Evidence revision` line could not be parsed by `tools/check_evidence_freshness.py`): every cited line and symbol resolved, except the two corrections below.
- Corrections made to the Plan in Step 3a: (1) the size baseline row of `tools/detect_stale_references.py` is now 40812 B, equal to its size (`sizebase001` tightened it), so the file still cannot grow; (2) Phase 1 is not independently validatable, because a new tool file without a `tools/TOOL_DESCRIPTIONS.md` row fails `tools/check_tool_descriptions_sync.py` (probed with a throwaway file, then removed), so the release unit now covers Phases 1, 2, and 3 and every procedure of this Plan carries the unit name.
- Overlap judgment for `tools/TOOL_DESCRIPTIONS.md` and `tools/check_tool_descriptions_sync.py`: compatible with the frozen Plans `citetool001` (deletes three other rows, leaves `WEAK_VERB_TOOLS` unchanged), `toolinv001` (excludes this Plan's three runners, removes 15 other rows, leaves `WEAK_VERB_TOOLS` unchanged), and `adrpres001` (edits only the `check_adr_preservation.py` rows). The one shared write is the pinned weak-verb prose count: every implementer re-reads `len(WEAK_VERB_TOOLS)` before editing that line.
- The seq order follows the frozen table, so the test module (seq 04) comes after the code rows. The red-first intent of Plan Phase 1 is met as follows: the citation map entry (seq 02) is kept only after a manual equivalence run, and the permanent equivalence test lands in seq 04.
- No other entry, constant, or function changes.

## Design decisions
- N/A: no behavior of the checker changes.

## Alternatives considered
N/A: the Plan's decisions D1-D5 fix the design.

## Implementation
### Target file
`tools/check_tool_descriptions_sync.py`

### Procedure
1. Re-read `WEAK_VERB_TOOLS` and count its entries before editing (a sibling Plan may have added or removed one).
2. Delete the `run_procedure_cycle_checks.py` entry and nothing else.
3. Record the entry count before and after in the Notes of row 1; the count after is what the prose count in `tools/TOOL_DESCRIPTIONS.md` must name (seq 09).

### Method
Single dictionary-entry deletion.

### Details
- `find_naming_violations` reports a weak-verb entry for a tool that no longer exists and a weak-verb tool without an entry, so this edit lands with the deletion (seq 05) and the inventory edit (seq 09).
- `tests/tools/test_check_tool_descriptions_sync.py` is run unchanged: the pinned prose count test passes only after seq 09.

## Compatibility considerations
N/A: see Details.

## Security considerations
N/A: no secret or network access; subprocess use, where present, follows the fixed-argv convention.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format --check` and `uv run ruff check` on the file; `uv run mypy --no-namespace-packages` over the file with `tools`; `uv run bandit -c pyproject.toml` on the file.
- `uv run pytest tests/tools/test_check_tool_descriptions_sync.py -q`: the prose count test is expected to fail until seq 09 lands; every other test passes.
- `uv run python tools/run_validation_gates.py` (fast mode; the sync gate is expected to fail until seq 09): every gate for the changed file passes, except that `check_tool_descriptions_sync` may report the new tool undocumented until procedure 09 of the same release unit lands (not a failure of this procedure).

## Completion criteria
- `WEAK_VERB_TOOLS` has no `run_procedure_cycle_checks.py` entry and every other entry is unchanged.
- The entry count after the edit is recorded.

## Out of Scope
- The prose count and the rows in `tools/TOOL_DESCRIPTIONS.md` (seq 09).
- Adding any other entry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the `run_procedure_cycle_checks.py` entry from `WEAK_VERB_TOOLS` and record the counts | Completed | 20261213-115710 | 20261213-115716 | Step 2 clean; member 8 of 9 Files: tools/check_tool_descriptions_sync.py (removed the run_procedure_cycle_checks.py entry; WEAK_VERB_TOOLS entries 7 -> 6, so the prose count word is six) |
| 2 | Run the static checks, the existing tests, and gates per Validation plan | Completed | 20261213-115716 | — | ruff, mypy pass; sync check reports only the five inventory mismatches member 09 fixes; row stays In Progress until the end-of-unit run Full suite at unit end - 19517 passed and 5 failed (4 baseline plus test_check_repo_path_equivalence, which passes alone - a load-dependent flake unrelated to tools/). diff-cover reports no lines with coverage information because --cov=scripts excludes tools/ (own coverage 97 percent measured earlier). |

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
- **Related target files**: `tools/check_tool_descriptions_sync.py`
