## Goal

- Make the pytest gate's marker filter a named constant in `tools/_validation_gate_toolchain.py` and add the
  CI-parity adaptation that rebuilds only that gate when the option is on, so the opt-in run matches the CI's
  single `tests/` command while the default gate table stays byte-identical (Plan
  `plans/20261214-012117_ciparity001_ci-parity-full-run.md` row 1, `REQ-002`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- Plan row 1, Phase 1. Design decisions D1 (adaptation, not table edit), D2 (one marker constant), D3
  (`repo_scan` included and the second gate command dropped).
- One file: `tools/_validation_gate_toolchain.py`; the option itself is row 2, the tests are row 3, the records
  are rows 4 and 5.

## Assumptions
- The pytest gate is a table entry, not a built command: `TOOLCHAIN_GATES` at `tools/_validation_gate_toolchain.py:33`
  holds the gate at `:98-123` with the marker string at `:111`, the second boundary-test command at `:113-118`,
  and `exclusive=True` at `:122`. The adaptation rebuilds a copy; nothing here mutates the tuple.
- The plan's pinned evidence revision cannot be resolved by `git cat-file`, so the sizes and counts in this
  document are live measurements at HEAD `1a78c38db` (Plan, Step 3a finding).
- The drift check reads the routing table only, so a byte-identical toolchain table keeps it green (Plan, D1).

## Design decisions
- Adapt rather than edit: `adapt_ci_parity` (new) returns the gates unchanged when the flag is off, following the
  shape `adapt_coverage` already uses, where its dataclasses replace call rebuilds one gate (Plan D1).
- One marker constant, held in this file and read by both the table and the adaptation (Plan D2); the copies in
  `tools/run_tests_isolated.py:66` and the skill files are out of scope.
- `repo_scan` stays in the CI-parity selection and the second command goes, so the 13 boundary tests run once
  inside `tests/` (Plan D3).

## Alternatives considered
- Editing the gate table's argv under a conditional — rejected: it forks the definition the drift and coupling
  checks read (Plan D1).
- A new shared module for the marker string — rejected: it would add shared-base rows to
  `tools/TOOL_DESCRIPTIONS.md` for one string (Plan D2).
- Keeping `-m "not repo_scan"`, or keeping the boundary command — rejected: both break the parity claim the Issue
  makes (Plan D3).

## Implementation
### Target file
`tools/_validation_gate_toolchain.py`

### Procedure
- Phase 1 of the Plan: lift the marker string into a module constant, then add the adaptation.

### Method
- Add `TOOLCHAIN_MARKER` (new) with the value of the marker string, and make the table entry read the constant so
  the default command stays byte-identical.
- The marker string it copies is the one at `tools/_validation_gate_toolchain.py:111`.
- Add `adapt_ci_parity` (new), taking the gate list and the flag: unchanged when the flag is off; when it is on,
  one pytest gate whose first command keeps every token except the `-m` pair and whose second command is dropped,
  and every other gate returned unchanged.

### Details
- The first command keeps `tests/`, `-n logical`, `--cov=scripts`, and `--cov-report=` as measured in the table at
  `tools/_validation_gate_toolchain.py:98-123`, so only the marker pair and the second tuple change.
- `exclusive=True` stays on the rebuilt gate, because the run is still a full suite through xdist.
- Coverage is not decided here: `--coverage auto` still drops `--cov` for a diff without a `scripts/` Python file
  (Plan D6), so the adaptation must not strip `--cov=scripts` itself.

## Compatibility considerations
- Importers are `tools/run_validation_gates.py` and its own test module (Plan, consumer scan); no `scripts/`
  module imports the table.
- `tests/tools/test_run_validation_gates.py` reads gate names and the CI exception list, so the table staying
  byte-identical is what keeps those nodes green (Plan, D1).
- Documentation impact: N/A, no `docs/*.md` change; `tools/TOOL_DESCRIPTIONS.md` is the `tools/` inventory doc and
  is row 5's scope.

## Security considerations
- N/A: no network, database, or credential access; a gate-table constant. `bandit` reports no finding on this file
  at HEAD (Plan, Validation quality baseline).

## Rollback considerations
- Revert the commit; the default gate command is byte-identical, so no run, hook, or pinned test changes behavior
  (`REQ-005`).

## Validation plan
- Adaptation unit nodes in row 3's module: unchanged table when the flag is off, the CI's single `tests/` command
  when it is on, other gates byte-identical (Plan T-001, AC-1).
- Lint and typing on this file: `uv run ruff format --check`, `uv run ruff check`,
  `uv run mypy --no-namespace-packages` (T-006).
- Size gate: 4,528 B against the 32,768 B tools gate, no baseline row
  (`uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`).
- Gates for the changed file: `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift` (T-004, AC-5).

## Completion criteria
- The default full-mode pytest gate is byte-identical to the table at HEAD, and the CI-parity gate is the CI's
  single `tests/` command with `repo_scan` included (AC-1).
- The marker string exists once in this file (AC-1, Plan D2), and the gate table stays green against the drift
  check (AC-5).

## Out of Scope
- The `--ci-parity` option, its usage rejection, the wiring, and the summary wording (row 2).
- New test nodes (row 3), `rules/toolchain.md` section 7 (row 4), `tools/TOOL_DESCRIPTIONS.md` rows (row 5).
- The other copies of the marker string in `tools/run_tests_isolated.py` and `skills/*/workflow.md` (Plan D2).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: `TOOLCHAIN_MARKER` (new) and `adapt_ci_parity` (new) | Completed | 20261215-101118 | 20261215-101118 | REQ-002 TOOLCHAIN_MARKER holds the table marker string and the table reads it, so the default command is byte-identical; adapt_ci_parity returns the gates unchanged when the flag is off, and when it is on the pytest gate keeps every token except the -m pair, drops the second mdq_rag_boundary command, and every other gate is returned unchanged; verified at runtime that the gate table is not mutated and the marker string appears once in the module source; the function has no caller yet because the option is Plan row 2, so it stays dead until that cycle; radon measures it B (6), and the vulture and radon extras apply to scripts/ only |
| 2 | Add or update tests per Validation plan | N/A | 20261215-101118 | — | row 3's module no test node is added in this cycle: the adaptation unit nodes (Plan T-001) are procedure 20261214-191428_03, which is the next memo3 row; the existing nodes of that module pass unchanged, 133 passed with tests/tools/test_validation_gate_coverage.py |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-101118 | 20261215-101118 | T-006 ruff format/check, mypy, bandit, check_docstrings, check_tool_descriptions_sync, check_module_size with the tools baseline, run_validation_gates drift and the fast gates all pass; the full -n logical run reported 19705 passed and 1 skipped with 0 known failures |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261215-101135 | — | N/A the procedure records Documentation impact as N/A, no docs/*.md change; the tool description rows are Plan row 5, procedure 20261214-191428_05 |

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
- **Requirement ID**: `REQ-002` (the CI-parity gate command), `REQ-005` (the unchanged default path)
- **Source issue**: `issues/20261213-172913_ciparity001_ci-parity-full-run.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-012117_ciparity001_ci-parity-full-run.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191428
- **Related target files**: `tools/_validation_gate_toolchain.py`
