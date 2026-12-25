## Goal

- Satisfy REQ-003 and REQ-006 for `tools/run_tests_isolated.py`: append `and not benchmark`
  to `MARKER_EXPRESSION` at `:66` so the isolated runner keeps running exactly the set the
  documented filtered suite selects, and re-point the two numeric rule-file citations
  (`rules/toolchain.md:138` in the module docstring at `:4` and in the `build_pytest_argv`
  docstring at `:108`) to the section name so the lines this Plan inserts into the rule file
  cannot make them stale.

## Verification (adversarial, HEAD `a39a7fd9e`)

- All tool-file sites current: `:4` and `:108` still carry the stale
  `rules/toolchain.md:138` citation (the section 7 fence moved to `:140-144`, command to
  `:141` — the citation is stale, which is exactly what this row fixes by section-name
  citation); `:66` is `MARKER_EXPRESSION =`; `:119` embeds the constant.
- The doc's own rule-file citations drift by two lines: heading `:134` → `:136`, fence
  `:138` → `:140`, command `:139` → `:141` (corrected in Design decisions/Details below).
- Companion test current: the marker-name tuple sits at `:254-259` (names `:255-257`)
  inside `test_pytest_argv_carries_the_documented_selection` at `:236`; the `MARKER` pin
  at `:29` follows the constant. The test passes without the edit (the three names remain
  substrings of the longer string); the edit adds the fourth name so the pin proves the
  new exclusion too (Plan target-row 12 rationale).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The rule-text row (seq 01) lands the same exclusion in the same commit (AC-1's negative
  search requires the two to move together; REQ-003 constraint).
- The companion test edit for `tests/tools/test_run_tests_isolated.py` (Plan target-row 12)
  is carried by this document's `### Companion test files` section: the Plan's companion
  rule covers that row here, and no separate document is generated for it
  (`tools/check_plan_target_rows.py`: "companion: seq 12 ... <- row 4").
- The `:119` reference (`MARKER_EXPRESSION` as the `-m` pair value) needs no change — it
  references the constant, not the string's content.

## Design decisions

- Append ` and not benchmark` to `MARKER_EXPRESSION` at `:66`; the child process receives
  the longer string as one argv token, so no argv construction changes.
- Replace both `rules/toolchain.md:138` citations with a section citation to section 7
  (`### 7. Diff-scoped coverage (diff-cover)`, the subsection whose code fence at `:140`
  holds the command the docstrings describe): the citation already lands on the code fence
  above the section 7 command, and numeric citations drift when the Plan inserts lines into
  the rule file; section citations cannot (Plan Design: constant-and-citation coupling
  rule).
- `tools/select_cycle_tests.py` already cites the section by name and needs no citation
  change (seq 05); this row's citation work is limited to the two sites in this module.

## Alternatives considered

- Keeping the numeric citation and updating it to the new line number: rejected — the Plan's
  Design names the coupling problem ("a citation that already lands on the code fence
  above the section 7 command and that this Plan's inserted lines would shift further") and
  prescribes section citations "so the drift cannot recur".
- Citing section 6 instead of section 7: rejected — both docstrings describe the selection
  documented at `:140`, which sits in section 7's code fence; the Plan's rationale names
  "the section 7 command".

## Implementation
### Target file
`tools/run_tests_isolated.py`
### Procedure

1. Append `and not benchmark` to `MARKER_EXPRESSION` at
   `tools/run_tests_isolated.py:66` so it reads
   `"not integration and not production_paths_allowed and not repo_scan and not benchmark"`.
2. In the module docstring at `:4`, replace `rules/toolchain.md:138` with the section
   citation (section 7 of `rules/toolchain.md`), keeping the sentence's structure.
3. In the `build_pytest_argv` docstring at `:108`, replace `rules/toolchain.md:138` with
   the same section citation, keeping "with the fixed random order".

### Method

- Text-level edits to one constant and two docstring citations; the `:119` reference and
  the argv construction need no change.

### Details

- Edit sites verified at HEAD `3ed3f89d0`: `:4` ("runs the selection documented in
  `rules/toolchain.md:138`"), `:66` (`MARKER_EXPRESSION =` line ending at `not repo_scan"`),
  `:108` ("The documented local selection of rules/toolchain.md:138, with the fixed random
  order"), `:119` (`MARKER_EXPRESSION` inserted as the `-m` pair value).
- `rules/toolchain.md:138` was the ```` ```bash ```` fence of section 7's command block at
  the Plan's HEAD; at `a39a7fd9e` the fence is `:140-144`
  (`### 7. Diff-scoped coverage (diff-cover)` at `:136`, command at `:141`) — the tool's
  numeric citation is stale by two lines, and the section-name replacement removes the
  drift class; the rule-text row edits the command inside the fence, not the fence line.

### Companion test files

- `tests/tools/test_run_tests_isolated.py`
  - Procedure: add `not benchmark` to the marker-name list the selection assertion checks
    (Plan target-row 12, REQ-006, AC-7): the tuple
    `("not integration", "not production_paths_allowed", "not repo_scan")` inside the name
    loop at `tests/tools/test_run_tests_isolated.py:254-259` (the three names at `:255-257`,
    inside `test_pytest_argv_carries_the_documented_selection` at `:236`) gains
    `"not benchmark"`. The `MARKER` pin at `:29` (`MARKER = rti.MARKER_EXPRESSION`) follows
    the constant automatically and needs no edit.
  - Validation: `uv run pytest tests/tools/test_run_tests_isolated.py -q` → pass with the
    new name asserted (AC-7); without the added name the pin no longer proves the exclusion
    (Plan target-row 12 rationale).

## Compatibility considerations

- The isolated runner deselects 45 more tests per run; its random ordering, its `-p
  no:randomly` pair, and its `--junitxml` behavior are unchanged (Affected areas).
- No production module imports `run_tests_isolated.py`; the only importer of the constant
  is its own test (Plan: dependency graphing).

## Security considerations

N/A: no trust-boundary change; a test-selection string and two docstring citations.

## Rollback considerations

- Revert the commit: the constant, both citations, and the companion test's name list
  return to their pre-change forms together (same commit).

## Validation plan

- `uv run pytest tests/tools/test_run_tests_isolated.py -q` → pass with the new marker name
  asserted in the companion edit (AC-7).
- `rg -n -F 'and not benchmark' tools/` → three hits (AC-1, with seq 03/05).
- `rg -n 'rules/toolchain.md:138' tools/run_tests_isolated.py` → no match (REQ-006: the
  numeric citations are gone).

## Completion criteria

- `tools/run_tests_isolated.py:66` ends at `and not benchmark"`; both docstrings cite
  section 7 by name and no longer cite `:138`; the companion test's name list carries the
  fourth name; no other line changed.

## Out of Scope

- `tools/_validation_gate_toolchain.py` and `tools/select_cycle_tests.py` (seq 03/05);
  the rest of `tests/tools/test_run_tests_isolated.py` (only the name list changes);
  `rules/toolchain.md` (seq 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the constant and the two docstring citations per Implementation > Procedure/Method/Details | Completed | 20261225 | 20261225 | |
| 2 | Edit the companion test's marker-name list (Companion test files) | Completed | 20261225 | 20261225 | |
| 3 | Run the validation sequence (`rules/toolchain.md` section 6/7 commands) | Completed | 20261225 | 20261225 | |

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
- **Requirement ID**: REQ-003, REQ-006
- **Source issue**: issues/20261224-111434_taudit003_benchmark-group-filter.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-143410_taudit003_benchmark-group-filter.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-175643
- **Related target files**: `tools/run_tests_isolated.py`, `tests/tools/test_run_tests_isolated.py`