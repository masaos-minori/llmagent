## Goal

- Satisfy REQ-003: append `and not benchmark` to `MARKER_FILTER` in `tools/select_cycle_tests.py`
  so the cycle-scope tool's filter — declared "kept identical" to the documented filtered
  suite — moves with the rule text.

## Verification (adversarial, HEAD `a39a7fd9e`)

- All sites current: `:64` is `MARKER_FILTER =` (ending at `not repo_scan"`), `:62-63`
  carries the "kept identical" comment (cites the section by name, no drift), `:161`
  builds the argv, `:24` cites section 6 by name. The test pin follows the constant:
  `tests/tools/test_select_cycle_tests.py:23` (`_FILTER = sct.MARKER_FILTER`), asserted at
  `:149` and `:296`; no test pins the literal string.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The rule-text row (seq 01) lands the same exclusion in the same commit (AC-1's negative
  search requires the two to move together).
- `tests/tools/test_select_cycle_tests.py` pins only the constant's value (`_FILTER` at
  `:23`, asserted at `:149`) and needs no edit (Plan Design: test-alignment rule) — it is
  not a row of this Plan's target table.

## Design decisions

- Append ` and not benchmark` to the `MARKER_FILTER` string at `tools/select_cycle_tests.py:64`,
  keeping the constant's "kept identical" comment at `:62` accurate — no citation change is
  needed because the module already cites the section by name (`:24`, `:62`).

## Alternatives considered

N/A: one constant, one edit.

## Implementation
### Target file
`tools/select_cycle_tests.py`
### Procedure

1. Append `and not benchmark` to `MARKER_FILTER` at `tools/select_cycle_tests.py:64` so it
   reads `"not integration and not production_paths_allowed and not repo_scan and not benchmark"`.

### Method

- Text-level edit to one constant; the tool's argv construction at `:161` and its rule-file
  citations at `:24`/`:62` need no change.

### Details

- Edit site verified at HEAD `3ed3f89d0`: `:64` is the `MARKER_FILTER =` line ending at
  `not repo_scan"`; `:62` carries the "kept identical" comment; `:161` builds the argv.

## Compatibility considerations

- The cycle-scope tool deselects 45 more tests per selected run; its run scope is unchanged
  apart from the deselection (Affected areas).

## Security considerations

N/A: no trust-boundary change.

## Rollback considerations

N/A: revert the commit — one constant.

## Validation plan

- `uv run pytest tests/tools/test_select_cycle_tests.py -q` → pass (the `_FILTER` pin at
  `:23`/`:149` follows the constant) (AC-7).
- `rg -n -F 'and not benchmark' tools/` → three hits (AC-1, with seq 03/04).

## Completion criteria

- `tools/select_cycle_tests.py:64` ends at `and not benchmark"`; no other line changed.

## Out of Scope

- `tests/tools/test_select_cycle_tests.py` (not a target row; needs no edit); the other two
  constants (seq 03/04); `rules/toolchain.md` (seq 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Append the exclusion to `MARKER_FILTER` per Implementation > Procedure/Method/Details | Completed | 20261225 | 20261225 | |
| 2 | Run the validation sequence (`rules/toolchain.md` section 6/7 commands) | Completed | 20261225 | 20261225 | |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261224-111434_taudit003_benchmark-group-filter.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-143410_taudit003_benchmark-group-filter.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-175643
- **Related target files**: `tools/select_cycle_tests.py`