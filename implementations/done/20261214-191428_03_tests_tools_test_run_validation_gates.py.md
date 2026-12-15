## Goal

- Add the unit nodes for the CI-parity option to `tests/tools/test_run_validation_gates.py` (Plan
  `plans/20261214-012117_ciparity001_ci-parity-full-run.md` row 3, Phase 3): the usage nodes, the adaptation nodes,
  and the summary node, keeping every existing function byte-identical (`REQ-001` to `REQ-003`, `REQ-005`,
  `REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- Plan row 3, companion of rows 1 and 2: no node today builds the pytest gate command, asserts a usage error for an
  option combination, or reads the summary under the option.
- New nodes only; no existing node is edited.

## Assumptions
- Measured at HEAD `1a78c38db`: 1,384 lines, 51,378 B, no size gate covers `tests/`.
- The CI-parity section is at `tests/tools/test_run_validation_gates.py:907-981` with `CI_LINT_EXCEPTIONS` at
  `:912-917`, the CI command node at `:948`, and the full-mode-only node at `:976`; the new nodes go beside it.
- Marker correction (Plan, Step 3a finding): the module carries no pytest markers at HEAD, so it runs inside the CI
  full run; the 0-collected premise of the Issue's constraint holds because a selection naming only this module
  collects nothing through the changed-file mapping.
- `test_default_summary_text_is_pinned` at `:1235-1252` drives the default invocation only, so a summary node under
  the option must capture output without changing the pinned bytes.
- The `SystemExit` style the usage nodes reuse is pinned at `tests/tools/test_run_validation_gates.py:755-758`.

## Design decisions
- Assert tokens, not whole command strings, so the assertion does not duplicate the table it is checking (Plan D1,
  the byte-identical table it must stay green against).
- The usage node asserts `SystemExit` code 2 through the parser, matching the shape the existing option-rejection
  node pins at `tests/tools/test_run_validation_gates.py:755-758` (Plan D4).
- The summary node patches out the gate runner and reads the mode string the report prints, matching Plan D5.
- Results come from an injected runner rather than a module-level mock patch target, as the module's docstring
  states, so the mock-patch-targets checker has nothing to flag (Plan, Reference Files).

## Alternatives considered
- Editing an existing node to cover the option — rejected: the Plan pins every existing function byte-identical, and
  no size gate covers `tests/`, so the module can grow without touching a baseline (Plan, Assumptions).
- Comparing the whole rebuilt command tuple — rejected: it re-states the table and breaks when the table's literal
  becomes a constant (Plan D1).

## Implementation
### Target file
`tests/tools/test_run_validation_gates.py`

### Procedure
- Phase 3 of the Plan, in the order: usage nodes, adaptation nodes, the summary node.

### Method
- Add the parse-success node, the `SystemExit` code-2 node for `--ci-parity` alone, and the node asserting the usage
  message names `--full` (`REQ-001`).
- Add the adaptation nodes: the table unchanged when the flag is off, and the token-level assertions when it is on,
  including the dropped second command and the untouched other gates (`REQ-002`).
- Add the summary node with the gate runner patched out, asserting the header names the CI-parity selection while
  the default header keeps its bytes (`REQ-003`).

### Details
- Every existing function stays byte-identical, including `CI_LINT_EXCEPTIONS` at
  `tests/tools/test_run_validation_gates.py:912-917` and the three CI-parity and pinned-summary nodes named in
  Assumptions (`REQ-005`, AC-3, AC-5).
- The new nodes carry no markers; the module is not a `repo_scan` or `contract` module today, and adding markers
  would change what CI runs, which this Plan does not do.
- Keep the module under its current shape: no import of `tools/` beyond the existing one at line 31 (Plan, consumer
  scan).

## Compatibility considerations
- The module is the only importer of the two Python targets (Plan, consumer scan), so the new nodes do not reach
  any other file.
- `tools/test_taxonomy_baseline.txt` is untouched because no marker or citation changes (Plan, Predictable fallout
  check).
- Documentation impact: N/A, no `docs/*.md` change; the tool's inventory rows are row 5's scope.

## Security considerations
- N/A: unit nodes over in-process functions; no network, database, or subprocess execution.

## Rollback considerations
- Remove the added nodes; the existing suite is byte-identical, so a revert returns the module to HEAD exactly
  (AC-3, AC-6).

## Validation plan
- `uv run pytest tests/tools/test_run_validation_gates.py -q -p no:randomly` exits 0 with the existing CI-parity,
  gate-table, pinned-summary, and size-cap nodes unchanged (T-006, AC-3, AC-5, AC-6).
- The adaptation nodes also cover row 1's behavior and the usage contract covers row 2 (Plan, Validation plan rows
  for rows 1 and 2).
- Gates for the changed test file: `uv run ruff format --check`, `uv run ruff check`,
  `uv run mypy --no-namespace-packages`, and `uv run python tools/check_test_taxonomy.py` (Plan, T-006 and
  `rules/toolchain.md` section 6).

## Completion criteria
- Each new node covers one stated contract: parse success, exit 2 with `--full` named in the usage message, the
  unchanged table, the CI-parity command tokens, the dropped second command, and the summary wording (AC-1 to AC-3).
- The suite is green with `-p no:randomly` and no existing function changed (AC-5, AC-6).

## Out of Scope
- The implementation nodes themselves (rows 1 and 2), `rules/toolchain.md` (row 4),
  `tools/TOOL_DESCRIPTIONS.md` (row 5).
- Test markers, the taxonomy baseline, and the CI workflow, which this Plan must not change (Issue Constraints).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 3: usage, adaptation, and summary nodes | Completed | 20261215-112900 | 20261215-112900 | REQ-001 to REQ-003 nodes added in the Plan order: usage, adaptation, summary, in a new section after the CI-parity section. Deviation recorded: the failure nodes call the tool helper parse_args rather than build_parser().parse_args, because Plan T-001 pins that parse_args(["--ci-parity"]) raises SystemExit with code 2 while procedure _02 placed the rejection in main, which the test cannot reach without running gates; tools/run_validation_gates.py now has parse_args as a parse-and-validate helper and main calls it, so the contract is testable. The parse-success node still uses build_parser().parse_args as T-001 states. Adaptation nodes assert tokens, not whole command tuples, per D1, including the dropped second command and the untouched other gates, plus the table not being mutated. The summary node patches out _changed_files and run_gates, reads the printed header through capsys, and asserts the option wording, the unchanged default full header, and the unchanged fast header |
| 2 | Add or update tests per Validation plan | Completed | 20261215-112900 | 20261215-112900 | this document is the test row this document is the test row: the added nodes are the tests, 7 functions and 10 node ids with the parametrized usage case; 127 passed with -p no:randomly, of which the 117 existing nodes pass unchanged, including test_default_summary_text_is_pinned and the three CI-parity nodes |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-112900 | 20261215-112900 | T-004, T-006 ruff format/check on the test file and the tool, mypy (the 3 findings in this module are pre-existing, identical to HEAD at shifted lines 1314/1351/1362 to 1420/1457/1468), check_test_taxonomy no findings, check_docstrings no new violations, check_mock_patch_targets no findings (the summary node uses monkeypatch on the module, matching the existing style), check_tool_descriptions_sync and the tools size gate pass, and the fast gates pass. The full -n logical run with the integration-included marker expression reported 1 failed, 19815 passed, 10 skipped in 336.07 s: tests/mcp_servers/test_mcp_dispatch_concurrency.py::TestLeaseHeartbeat::test_lease_renewed_while_the_handler_runs failed and compare_test_baseline.py --rerun-alone labelled it passes alone, so it is recorded as the fifth node in issues/20261215-064740_flaky001_flaky-full-suite-nodes.md, single occurrence, and no node was added to tools/known_test_failures_baseline.txt |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261215-112900 | — | N/A the procedure records Documentation impact as N/A, no docs/*.md change; the tool description rows are Plan row 5, procedure 20261214-191428_05 |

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
- **Requirement ID**: `REQ-001` (usage nodes), `REQ-002` (adaptation nodes), `REQ-003` (the summary node),
  `REQ-005` (unchanged contracts), `REQ-006` (the records)
- **Source issue**: `issues/20261213-172913_ciparity001_ci-parity-full-run.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-012117_ciparity001_ci-parity-full-run.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191428
- **Related target files**: `tests/tools/test_run_validation_gates.py`
