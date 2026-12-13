## Goal

Add the `run_tests_isolated.py` entry to `WEAK_VERB_TOOLS` in `tools/check_tool_descriptions_sync.py` with
the reason it is kept, because `run` is not an allowed verb (Plan REQ-008, AC-8).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one entry in the `WEAK_VERB_TOOLS` dict (`tools/check_tool_descriptions_sync.py:54`).
- Out of scope: `ALLOWED_VERBS` (`tools/check_tool_descriptions_sync.py:46`, unchanged by this edit because the
  entry is added inside the dict), the catalog row and the pinned prose count (procedure `20261213-075927_06`),
  and the tool itself (procedure `20261213-075927_02`).

## Assumptions

- The entry must name a tool that exists at check time, because the entry rules at
  `tools/check_tool_descriptions_sync.py:108-116` report an entry for a tool that does not exist, so this
  procedure lands in the same commit as procedure `20261213-075927_02` and runs after it in sequence order.
  `find_naming_violations` is at `tools/check_tool_descriptions_sync.py:92`.
- No new test is needed: the count-drift test already exists at `98094f3b6`
  (`tests/tools/test_check_tool_descriptions_sync.py:88,96-103`), and the entry rules already require the
  tool to exist and the reason to be non-empty.
- The pinned prose count on `tools/TOOL_DESCRIPTIONS.md:5` goes from 6 to 7 with this entry, which is the
  count procedure `20261213-075927_06` reconciles. Corrected claim: the plan recorded "7 to 8" at evidence
  revision `8284174624eb`, where the dict had seven entries; `run_procedure_cycle_checks.py` was retired by
  `3521c9bd6`, so the count test passes at HEAD with six entries and the prose reads "six", and this entry
  makes it seven. The count must be 7, not 8, and the plan's step 6 note ("count goes 7 to 8") is stale.

## Design decisions

- One dict entry only, placed after the existing `run_*` entries and keeping the grouping, with a reason
  that names the tool's job in the shape of the existing entries.

## Alternatives considered

- Renaming the tool to an allowed verb: rejected, because every workflow, hook, and doc that names the weak
  verb tools needs the maintainer's confirmation for a rename, which is why the entry route is recorded in
  REQ-008.

## Implementation
### Target file
`tools/check_tool_descriptions_sync.py`

### Procedure

Add one entry to `WEAK_VERB_TOOLS` after the last existing `run_*` entry, `run_tests_at_ref.py` (corrected:
the plan and the earlier draft named `run_procedure_cycle_checks.py`, whose entry was removed by `3521c9bd6`
when that tool was retired):

`"run_tests_isolated.py": "runs the suite with the writable-state roots empty inside its own mount namespace; ad hoc host-independence check"`

### Method

Edit only the dict block; no logic change and no change to the entry rules.

### Details

- The reason text states the tool's job, matching the existing entries.
- The verb `run` stays outside the naming-convention verb list, so this change must not add it there.
  `ALLOWED_VERBS` is at `tools/check_tool_descriptions_sync.py:46`.

## Compatibility considerations

- The module runs as the `tool-descriptions-sync` pre-commit hook and a CI `lint` step, so the entry keeps
  both green only once the tool file and the catalog row land in the same commit.

## Security considerations

N/A: data-only dict entry, no code path change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_tool_descriptions_sync.py` — exit 0 with the entry, the tool file, and the
  reconciled count.
- `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` — green; removing the entry makes the
  checker report the naming violation (AC-8 mutation check), then revert.
- `uv run ruff check tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `find_naming_violations` (`tools/check_tool_descriptions_sync.py:92`) reports no violation for
  `run_tests_isolated.py`, and the pinned count matches `len(WEAK_VERB_TOOLS)` at 7 (REQ-008, AC-8). The
  function definition is at `:92` at HEAD; the procedure recorded `:91`, which was correct at the plan's
  evidence revision and shifted by one line when this procedure added its entry to the dict above it.

## Out of Scope

- The catalog row and the prose count itself (procedure `20261213-075927_06`).
- `ALLOWED_VERBS` and the entry rules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `WEAK_VERB_TOOLS` entry per Procedure/Details | Completed | 20261213-145909 | 20261213-145909 | entry added after the last existing run_* entry, run_tests_at_ref.py; count corrected 6 to 7 at HEAD and the placement claim corrected, since run_procedure_cycle_checks.py was retired by 3521c9bd6 |
| 2 | Run the checker, the existing count test, and the validation gates | Completed | 20261213-145909 | 20261213-145909 | check_tool_descriptions_sync.py exit 0; tests/tools/test_check_tool_descriptions_sync.py 9 passed, the count test pins seven; ruff, mypy, run_validation_gates.py exit 0 |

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
- **Requirement ID**: `REQ-008` (the weak-verb entry with its reason, and the count that matches
  `len(WEAK_VERB_TOOLS)`)
- **Source issue**: `issues/done/20261211-104228_testhost001_host-independent-tests.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261212-211633_testhost001_host-independent-tests.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-075927
- **Related target files**: `tools/check_tool_descriptions_sync.py`
