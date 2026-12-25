## Goal

- Satisfy REQ-003 for the gate machinery: append `and not benchmark` to `TOOLCHAIN_MARKER`
  at `tools/_validation_gate_toolchain.py:19` (the constant that feeds the `pytest` gate's
  own command at `:109-133`) and extend the `adapt_ci_parity` docstring at `:184-191` so it
  names `benchmark` among the markers whose `-m` pair is removed in CI-parity mode.

## Verification (adversarial, HEAD `a39a7fd9e`)

- All edit-site citations current: `:19` (`TOOLCHAIN_MARKER =`), `:109-133` (the `pytest`
  gate; the constant is embedded at `:121`), `:184-191` (the `adapt_ci_parity` docstring,
  marker list at `:188`), removal code at `:197-200` (the doc's `:196-201` range covers
  it; stays byte-identical).
- The CI-parity test range `:1117-1153` drifted: the four adaptation tests sit at
  `:1117`, `:1123`, `:1130`, `:1148` (block `:1117-1159`), plus the summary test at
  `:1161`. The generic token assertion (`test_ci_parity_adaptation_keeps_the_table_tokens_except_the_marker_pair`,
  `:1130-1139`) reads the marker from the table (`tokens[tokens.index("-m") + 1]`), so it
  follows the longer constant automatically; `rg` confirms no test pins the literal string.
  The "no edit needed" claim holds.
- The Validation plan's `--full` → "no failure" claim is stale: at `a39a7fd9e` eight
  `tests/deploy/` tests fail deterministically (isolated re-runs fail too; three commits
  touching `tests/deploy/`/`scripts/deploy/` landed between the Plan's HEAD and this one —
  `a091e9b42`, `fb87250b3`, `302788c58`). The failures are outside taudit003's scope
  (record-only, see the seq 01 Verification), so the full-mode gate cannot pass at this
  HEAD; this row's validation is the gate's own tests plus the string searches.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The rule-text row (seq 01), the `cov` row (seq 02), and the two other tool constants
  (seq 04/05) land in the same commit: AC-1's negative search over the repository only
  passes when every consumer of the documented string moves together (REQ-003 constraint).
- `tests/tools/test_run_validation_gates.py` needs no edit: its CI-parity tests
  (`:1117-1153`) assert the removal of the `-m` pair generically, so they pass unchanged
  and are the evidence for AC-5 (Plan Design: test-alignment rule).

## Design decisions

- Append ` and not benchmark` to the `TOOLCHAIN_MARKER` string at `:19`; the constant is
  the gate's own pytest command source, so the `pytest` gate and the CI-parity adaptation
  read the new string with no other edit.
- Extend the `adapt_ci_parity` docstring's marker list at `:188` — currently "`integration`,
  `production_paths_allowed` and `repo_scan` tests run as CI runs them" — to name
  `benchmark` among them, because with the flag on the `-m` pair is removed entirely and
  all four markers' tests run as CI runs them; leaving the list at three names makes the
  docstring a stale claim (Plan target-row rationale).
- The `adapt_ci_parity` code path itself (`:196-201`) does not change: it removes the `-m`
  pair by value against the constant, so the longer string is stripped as one token
  automatically (Design: dependency graphing, compatibility).

## Alternatives considered

- Editing the `pytest` gate's command tuple (`:109-133`) separately: rejected — the command
  embeds `TOOLCHAIN_MARKER` as its `-m` value, so the constant edit reaches it; a second
  edit would duplicate the string.
- Extracting the marker string into a shared module: rejected — the Plan's constraint
  explicitly keeps the three constants per-consumer ("no shared module for the string").

## Implementation
### Target file
`tools/_validation_gate_toolchain.py`
### Procedure

1. Append `and not benchmark` to `TOOLCHAIN_MARKER` at
   `tools/_validation_gate_toolchain.py:19` so it reads
   `"not integration and not production_paths_allowed and not repo_scan and not benchmark"`.
2. Extend the `adapt_ci_parity` docstring marker list at `:188` to include `benchmark`
   among the named markers (four names instead of three); do not change the code at
   `:192-201`.

### Method

- Text-level edits to two sites in one module; the `pytest` gate command at `:109-133`
  needs no edit — it embeds the constant.

### Details

- Edit sites verified at HEAD `3ed3f89d0`: `:19` is the `TOOLCHAIN_MARKER =` line ending
  at `not repo_scan"`; `:109-133` is the `pytest` gate whose first command's `-m` value is
  `TOOLCHAIN_MARKER` (the Plan's evidence for "the constant is the gate's own pytest
  command"); `:184-191` is the docstring, with the marker list at `:188`; `:196-201` is
  the removal code that stays byte-identical.
- The Plan's target-row evidence cites "the docstring at `:187-190`" and "the removal at
  `:196-201`"; both ranges match the file at HEAD.

## Compatibility considerations

- The `pytest` gate selects 45 fewer tests per full run; `--full --ci-parity` still removes
  the `-m` pair entirely, so CI-parity selection is unchanged (UNK-02).
- The CI-parity tests assert the removal generically (`:1117-1153`), so they pass with the
  longer constant and the extended docstring.

## Security considerations

N/A: no trust-boundary change; a test-selection string and a docstring.

## Rollback considerations

- Revert the commit: the constant and the docstring return to their pre-change forms
  together, so no intermediate state diverges.

## Validation plan

- `uv run pytest tests/tools/test_run_validation_gates.py -q` → pass unchanged, the
  evidence for AC-5 (CI-parity tests at `:1117-1159`).
- `rg -n -F 'and not benchmark' tools/` → three hits (AC-1, with seq 04/05).
- `uv run python tools/run_validation_gates.py --full` → NOT expected to pass at
  `a39a7fd9e`: the full-mode pytest gate inherits the eight pre-existing `tests/deploy/`
  failures recorded in the Verification section (out of scope, record-only). This row's
  gate-machinery evidence is the two lines above plus the unchanged removal code.

## Completion criteria

- The constant at `:19` ends at `and not benchmark"`; the docstring names four markers;
  the code at `:192-201` is byte-identical; no other line changed.

## Out of Scope

- `tools/run_tests_isolated.py` and `tools/select_cycle_tests.py` (seq 04/05);
  `tests/tools/test_run_validation_gates.py` (no edit needed); `rules/toolchain.md` (seq 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the two sites per Implementation > Procedure/Method/Details | Completed | 20261225 | 20261225 | |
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
- **Related target files**: `tools/_validation_gate_toolchain.py`