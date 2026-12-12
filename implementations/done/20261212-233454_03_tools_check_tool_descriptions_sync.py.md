## Goal

Add the `run_tests_at_ref.py` entry to `WEAK_VERB_TOOLS` in `tools/check_tool_descriptions_sync.py`
(Plan REQ-007: weak-verb exception with a reason, because `run` is not an allowed verb) and add
the count-drift test to its companion test module.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The entry must name a tool that exists at check time (`tools/check_tool_descriptions_sync.py:91`
  reports an entry for a tool that does not exist), so this procedure lands together with sibling
  procedure `20261212-233454_02` in `seq` order in one commit.
- Overlap with `plans/20261212-211633_testhost001_host-independent-tests.md` on this file is
  compatible: that Plan adds a second entry (`run_tests_isolated.py`) after this Plan lands.
- The companion count test compares `len(WEAK_VERB_TOOLS)` with the weak-verb prose count in the
  naming-convention line at `tools/TOOL_DESCRIPTIONS.md:5`. Sibling procedure
  `20261212-233454_04` reconciles that number; run the companion test only after 04 lands (the
  Plan's `Phases` 1, 2 note).

## Design decisions

- One dict entry only: `"run_tests_at_ref.py"` with the reason naming why it is kept (ad hoc
  test-at-ref runner); the checker rules at `tools/check_tool_descriptions_sync.py:91` then
  require the tool to exist and the reason to be non-empty.
- The count test reads the prose line from `DESCRIPTIONS_DOC` and compares it with
  `len(WEAK_VERB_TOOLS)` in the companion module, so this Plan's own count update cannot drift
  again (Fallout row of the Plan).

## Alternatives considered

N/A: single-dict-entry change with no public-contract, persistence, or security impact (the
Plan's Fallout note records the minimum alternative of updating the prose number only).

## Implementation
### Target file
`tools/check_tool_descriptions_sync.py`

### Procedure

Add one entry to the `WEAK_VERB_TOOLS` dict (after `run_procedure_cycle_checks.py`, keeping the
grouping): `"run_tests_at_ref.py": "runs named test node IDs in a temporary worktree at a ref; ad hoc baseline check"`.

### Method

Edit only the dict block (`WEAK_VERB_TOOLS` in `tools/check_tool_descriptions_sync.py`); no logic
change.

### Details

- The reason text must state the tool's job (the existing entries follow this shape).
- The `run` verb stays outside `ALLOWED_VERBS` (the frozenset in
  `tools/check_tool_descriptions_sync.py`); this change must not add it there.

### Companion test files
- `tests/tools/test_check_tool_descriptions_sync.py`
  - Procedure: add one test that the pinned weak-verb count prose on `tools/TOOL_DESCRIPTIONS.md:5`
    equals `len(WEAK_VERB_TOOLS)`; it fails when the two disagree (the AC-8 condition).
  - Validation: `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` green after 04
    reconciles the prose number; `uv run python tools/check_tool_descriptions_sync.py` exit 0.

## Compatibility considerations

- The module runs as the `tool-descriptions-sync` pre-commit hook and a CI `lint` step; the added
  entry keeps both green once 02 and 04 land in the same commit.

## Security considerations

N/A: data-only dict entry, no code path change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_tool_descriptions_sync.py` — exit 0 with the entry, the tool, and the
  reconciled catalog.
- `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` — green; deliberately changing
  the prose number without the entry count makes the new test fail (AC-8 mutation check), then
  reverted.
- `uv run ruff check tools/check_tool_descriptions_sync.py` and the validation gates.

## Completion criteria

- `find_naming_violations` reports no violation for `run_tests_at_ref.py` (REQ-007, AC-8).
- The count test passes at the reconciled number and fails on an artificial drift.

## Out of Scope

- The catalog row and prose count themselves (owned by procedure `20261212-233454_04`).
- The `run_tests_isolated.py` entry of the testhost001 Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `WEAK_VERB_TOOLS` entry per Procedure/Details | Completed | 20261213-001633 | 20261213-001633 | land with 02 and 04 in one commit |
| 2 | Add the count-drift test in the companion module | Completed | 20261213-001633 | 20261213-001633 | verify after 04 lands |
| 3 | Run the checker, the companion module, and the validation gates | Completed | 20261213-001633 | 20261213-001633 | end-of-batch run: uv run pytest -n logical -m 'not repo_scan' = 4 failed (the 4 baseline-registered reds), 19554 passed, 11 skipped; compare_test_baseline.py exit 0 (known failures: 4); diff-cover 96% (fail-under 90) on --cov=tools run |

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
- **Requirement ID**: `REQ-007` (weak-verb entry and reconciled count)
- **Source issue**: `issues/done/20261211-104227_testref001_run-tests-at-ref.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261212-203059_testref001_run-tests-at-ref.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261212-233454
- **Related target files**: `tools/check_tool_descriptions_sync.py`, `tests/tools/test_check_tool_descriptions_sync.py`
