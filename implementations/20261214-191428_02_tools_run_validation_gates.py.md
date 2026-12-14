## Goal

- Add the `--ci-parity` option to `tools/run_validation_gates.py` (Plan
  `plans/20261214-012117_ciparity001_ci-parity-full-run.md` row 2, Phase 2): the option, its full-mode-only
  usage rule, the wiring that passes the flag into the adaptation, and the summary line that names the selection,
  with the default path byte-identical (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- Plan row 2. Design decisions D4 (usage error through the parser), D5 (the summary names the selection through
  the mode string), D6 (coverage behavior inherited).
- The gate-command rebuild itself is row 1; this file only reads the flag and passes it on.

## Assumptions
- Measured at HEAD `1a78c38db`.
- `build_parser` at `tools/run_validation_gates.py:427`.
- The `--full` option is at `tools/run_validation_gates.py:439-444`.
- `--coverage` is at `tools/run_validation_gates.py:445-452`.
- `main` is at `tools/run_validation_gates.py:482-495`.
- `_run_gates` is at `tools/run_validation_gates.py:381-396`.
- The summary call prints the mode string, and `select_gates` is at `tools/run_validation_gates.py:215` before the
  coverage adaptation.
- `main(None)` does not read the caller's `sys.argv`, per the entry-point convention the tool follows, so the new
  flag arrives as an argparse attribute only.
- The plan's pinned evidence revision cannot be resolved by `git cat-file`; figures are live measurements at the
  current HEAD (Plan, Step 3a finding).

## Design decisions
- `--ci-parity` without `--full` fails through `parser.error` with exit `2`, the same shape as the existing option
  rejections such as `tools/check_evidence_freshness.py:209` (Plan D4).
- The summary names the selection by carrying the CI-parity wording in the mode string already passed to the report
  (`tools/_validation_gate_report.py:25-28`), so no new report parameter exists (Plan D5).
- Coverage stays inherited: `--coverage auto` still drops `--cov` and the diff-cover gate for a no-`scripts/` diff,
  and `--coverage always` keeps both, so this file adds no coverage logic (Plan D6).

## Alternatives considered
- A runtime `print` plus exit 1 for the option combination — rejected: it makes a usage mistake look like a gate
  failure (Plan D4).
- A new parameter on `render_summary` — rejected: it widens the shared report API for one word, and the pinned
  default summary bytes would move (Plan D5).
- Making the option force coverage — rejected: it couples two options the Issue keeps independent (Plan D6).

## Implementation
### Target file
`tools/run_validation_gates.py`

### Procedure
- Phase 2 of the Plan: parser, validation, wiring, summary wording.

### Method
- Add `--ci-parity` as a store-true option in `build_parser`, with a help line naming the CI parity and its
  full-mode-only contract. The parser builder is `tools/run_validation_gates.py:427`.
- In `main` (`tools/run_validation_gates.py:482`), reject the flag when full mode is not selected through
  `parser.error`, which exits 2.
- Pass the flag from `main` at `tools/run_validation_gates.py:482` through the runner helper into the adaptation
  after the selection and the coverage adaptation, and build the mode string that the summary prints under the
  option.
- `_run_gates` is at `tools/run_validation_gates.py:381-396`.

### Details
- The default invocation must produce the same mode string as today, so the pinned summary test keeps its bytes;
  only the option path changes the string.
- The usage message must name `--full`, because that is the contract the option help states.
- Size headroom: 17,376 B against the 24,576 B cap pinned by the tool's own test, so a roughly 25-line option fits
  without touching `tools/check_module_size_tools_baseline.txt` (Plan, Predictable fallout check).
- `run_gate` stays C (17) and `select_gates` B (9) on the radon baseline; the new nodes must not raise them.

## Compatibility considerations
- Consumers: the pre-commit `gates-hook-parity` hook and CI call the tool by name; the flag is opt-in, so both keep
  today's behavior (Plan, consumer scan).
- `tools/_validation_gate_report.py` is a Reference File: its `render_summary` at `:47-50` prints the mode string
  verbatim, so the wording change stays inside this file.
- Documentation impact: `tools/TOOL_DESCRIPTIONS.md` rows `:244` and `:406` describe this tool and are row 5's
  scope; no `docs/*.md` file changes, because `docs/00_index.md` maps the `tools/` task scope to that inventory doc.
- `deploy/deploy.sh` needs no change: it syncs `scripts/`, `registry/`, `tests/`, and `docs/` only, and this Plan
  touches `tools/`, `rules/`, `tests/` (Plan, Phase 5 deployment check).

## Security considerations
- N/A: the tool only runs documented commands; no network, credential, or database access, and `bandit` reports no
  new finding on this file (Plan, Validation quality baseline).

## Rollback considerations
- Revert the commit; the option disappears and the default path returns to the byte-identical selection and summary
  the pinned test asserts (AC-3).

## Validation plan
- Usage-error contract: `uv run python tools/run_validation_gates.py --ci-parity` prints a usage error naming
  `--full` and exits 2 (T-002, AC-2).
- Default-path characterization: the gate selection and the default summary bytes are identical before and after,
  through the pinned nodes (`tests/tools/test_run_validation_gates.py:1235-1252`) and the gate-table nodes (T-003,
  AC-1, AC-3, AC-5).
- Gate coupling: `uv run python tools/run_validation_gates.py drift` exits 0 (T-004, AC-5).
- Manual run recorded in Notes: `uv run python tools/run_validation_gates.py --full --ci-parity` once, with the
  header wording, the pytest command as run, the counts, and the wall time (AC-1, AC-3).
- Gates: `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages`, and the module
  size gate on this file (T-006).

## Completion criteria
- The option parses, rejects its invalid combination with exit 2, and reaches the adaptation (AC-1, AC-2).
- The default summary and selection are byte-identical, and the option's summary names the CI-parity selection
  (AC-3).
- Every gate that names this file passes (AC-5).

## Out of Scope
- The gate rebuild (row 1), the new test nodes (row 3), `rules/toolchain.md` (row 4),
  `tools/TOOL_DESCRIPTIONS.md` (row 5).
- The marker string copies in `tools/run_tests_isolated.py` and the skill files (Plan D2).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 2: `--ci-parity` option, `parser.error` rejection, wiring | Pending | — | — | REQ-001, REQ-002 |
| 2 | Add or update tests per Validation plan | Pending | — | — | row 3's module |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | T-004, T-006 |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | row 5's rows |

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
- **Requirement ID**: `REQ-001` (the option), `REQ-002` (its full-mode-only contract and the parity selection),
  `REQ-003` (the summary naming the selection), `REQ-005` (the unchanged default path)
- **Source issue**: `issues/20261213-172913_ciparity001_ci-parity-full-run.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-012117_ciparity001_ci-parity-full-run.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191428
- **Related target files**: `tools/run_validation_gates.py`
