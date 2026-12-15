## Goal

- Create `tools/select_cycle_tests.py` (new) as the single cycle-time scope decision the Issue asks for: read the
  change set, decide the pytest selection or the escalation, honor the trace-database freshness rule, guard against
  a 0-collected run, and delegate the chosen command (Plan
  `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md` row 1, Phase 1; `REQ-001`, `REQ-002`,
  `REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- Plan row 1, Phase 1; its companion test row (row 2) is covered by the Companion test files section here.
- Design decisions D1 (new tool, not an option of the gate orchestrator), D2 (pure decision plus thin delegation),
  D3 (escalation table), D4 (database rule), D5 (0-collected guard).

## Assumptions
- `pytest-testmon` is a dev dependency, pinned at `pyproject.toml:67`, and the trace files stay untracked per
  `.gitignore` lines 250-252, so the tool reads the database state without writing it in the decision path.
- The decision core takes trusted inputs validated only at the CLI boundary (Plan D2); the change set comes from
  `git diff --name-only` for staged and unstaged paths plus untracked files, through the shared `run_git` helper the
  nearest tool pattern uses.
- Host-dependent measurements are dev-host figures: selection 1.6-3.4 s, filtered full run 302.84 s, build
  5 min 8 s, and the acceptance bound under 60 s per cycle is stated against this host class (Plan, Assumptions).
- The plan's pinned evidence revision cannot be resolved by `git cat-file`, so every figure is a live measurement
  at HEAD `1a78c38db` (Plan, Step 3a finding).

## Design decisions
- A new tool rather than an option of `tools/run_validation_gates.py`, because the responsibility and the call site
  differ: this runs every cycle before the gates (Plan D1).
- The decision returns the chosen pytest argv plus a reason string, and the CLI delegates with `sys.executable` and
  propagates the exit code (Plan D2).
- The escalation table is conservative: the blind-input path set, the spawned-interpreter path under
  `scripts/mcp_servers/`, and any unrecognized Python path select the filtered full suite (Plan D3).
- The freshness bound is 24 h by default with `--max-age-hours`, and the guard run carries `--testmon` so it also
  rebuilds the database; the selection run is serial (Plan D4).
- A 0-collected selected run is never a pass: the tool runs the filtered full suite once and reports the fallback
  reason (Plan D5, the Issue's `Constraints` row 2).
- The entry point follows the repository convention: `main(argv)` with exit codes 0 pass, 1 findings, 2 usage error,
  as `tools/TOOL_DESCRIPTIONS.md:17` states.

## Alternatives considered
- An option on the gate orchestrator — rejected: it couples cycle speed to the gate table (Plan D1).
- Running the selection with `-n logical` — rejected: xdist is verified for testmon only in the build path, and
  selections are seconds (Plan D4).
- Treating an empty selection as success — rejected: tool output must be verified before relying on it, and the
  Issue's constraint forbids an empty-selection pass (Plan D5).
- Keeping the freshness decision inside the CLI — rejected: the unit tests need the rule as a pure function over
  the database age (Plan D2).

## Implementation
### Target file
`tools/select_cycle_tests.py` (new)

### Procedure
- Phase 1 of the Plan: the change-set reader, the pure decision core, the escalation table, the freshness rule, the
  guard, and the CLI delegation.

### Method
- Add the change-set reader: staged plus unstaged plus untracked paths, no shell, argv built from the shared git
  helper.
- Add the decision core returning the argv list and the reason, with the three rule groups: the blind-input set, the
  spawned-interpreter set, and the unknown-path default (Plan D3).
- Add the freshness rule over the database age, the rebuild-carrying command, and the 0-collected fallback (Plan D4,
  D5).
- Add the CLI: options for the base, the age bound, and the dry-run print of the decision, then delegate to pytest
  and return its exit code.

### Details
- Keep the `-m` filter identical to the documented filtered full suite, so the decision never redefines the filter
  the database was built with; the probes showed selection counts depend on the build filter (Plan D4).
- The reason string is printed for every choice, including the escalation, so the cycle record names the scope the
  tool chose (AC-1).
- Stay under the 32,768 B tools gate, so no row in `tools/check_module_size_tools_baseline.txt` is needed (Plan,
  Predictable fallout check).
- Use `subprocess` with fixed argv only, matching the pattern of the other tools that delegate a command.

### Companion test files
- `tests/tools/test_select_cycle_tests.py` (new)
  - Procedure: unit nodes for each escalation rule with a stand-in for the testmon call and the database age
    (T-001), the freshness rule over the three age states and the rebuild-carrying command (T-002), the 0-collected
    guard (T-003), and the `integration`-marked measurement regression that builds its own database in an isolated
    run directory (T-005).
  - Validation: `uv run pytest tests/tools/test_select_cycle_tests.py -v` exits 0; the integration node runs
    isolated or is recorded skipped with UNK-03's reason.

## Compatibility considerations
- The tool is not a validation gate, so the gate-table shape pins in
  `tests/tools/test_run_validation_gates.py` are unaffected (Plan, Assumptions).
- `rules/toolchain.md` section 6 gains the cycle scope command in the sibling procedure document, and
  `tools/TOOL_DESCRIPTIONS.md` gains the row in another row's document; the naming rule needs the `select` verb,
  which the plan amended as row 10 for this Plan (`ALLOWED_VERBS` at `tools/check_tool_descriptions_sync.py:46-53`).
- The CI safety net is unchanged: CI runs every test, so a narrow cycle selection never hides a failure from the
  repository (Plan, Reference Files).
- Documentation impact: N/A, no `docs/*.md` change; `docs/00_index.md` maps the `tools/` task scope to
  `tools/TOOL_DESCRIPTIONS.md`.

## Security considerations
- N/A for network, database, or credentials: the tool reads git state, reads the trace database's age, and
  delegates one documented pytest command with fixed argv and no shell. `bandit` reports no finding on the nearest
  tool pattern (Plan, Validation quality baseline).

## Rollback considerations
- Revert the commit: a new public tool is restored or removed together with its inventory row through the revert of
  the removal commit, per the tool-lifecycle rule in `tools/TOOL_DESCRIPTIONS.md`.

## Validation plan
- Unit suite: `uv run pytest tests/tools/test_select_cycle_tests.py -v` (T-001 to T-003, T-005).
- Static gates on the new file: `uv run ruff format --check`, `uv run ruff check`,
  `uv run mypy --no-namespace-packages`, `uv run python tools/check_tool_descriptions_sync.py` (T-004).
- Size gate: `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`
  (T-004).
- Manual measurement in a scratch worktree for the three representative changes plus the `config/` escalation,
  never rebuilding the main checkout's `.testmondata` (T-006, AC-5).
- Repository gates: `uv run python tools/run_validation_gates.py` (T-004).

## Completion criteria
- A leaf `tools/` change runs its selected tests in under 60 s after a database refresh and prints the chosen scope
  with the reason (AC-1).
- A blind `config/` or `templates/` change is escalated and never left at a zero-test or one-test selection (AC-2).
- A missing or stale database runs the filtered full suite and reports that as the reason (AC-3).
- The before-and-after record for the three representative changes exists in Notes (AC-5).

## Out of Scope
- The instruction policy text (rows 4 to 7), `rules/toolchain.md` section 6 (row 8), the size baseline (row 9), and
  the inventory row (row 3).
- The `select` verb in the naming checker's allow-list, recorded as the plan's row 10 amendment.
- Deploy: nothing under `scripts/` or `config/` changes, so no deploy step applies (Plan, Phase 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: reader, decision core, escalation, freshness rule, guard, CLI | Completed | — | — | REQ-001 to REQ-003 deviation from Plan D5: the plugin remaps pytest exit 5 to 0 whenever it deselected anything, so exit 5 is unreachable after an empty selection (measured); the tool detects it with a collect-only pass and the empty-collection summary line, and the guard run keeps --testmon-forceselect because plain --testmon is deactivated by the -m marker |
| 2 | Companion tests: T-001 to T-003 and the integration node T-005 | Completed | — | — | REQ-001 to REQ-003, REQ-007 21 nodes pass (20 unit + the T-005 integration node); the integration node builds its own database in an isolated run directory through TESTMON_DATAFILE, so the main checkout's .testmondata is not touched, which satisfies UNK-03. It also verified one selection run with pytest-randomly active: the node runs with -p no:randomly, and the tool's own delegated run keeps the plugin active (UNK-04); a tracked-but-unseen Python change yields an empty selection and the guard fires, so the guard bounds that failure mode |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | T-004 static gates clean on the two files (ruff format and check, mypy, bandit with the inline nosec B603 justification); targeted module 21 nodes green; size gate exit 0. check_tool_descriptions_sync reports 2 findings, both owned by other plan rows: the missing inventory row (row 3) and the naming verb (row 10), so the inventory gate cannot pass in this cycle. Ordering decision recorded and confirmed by the owner on 2026-12-15: process row 1 alone with the gate findings recorded, then rows 3 and 10 in the listed order. T-006 measured in a scratch worktree with the database isolated by TESTMON_DATAFILE, so the main checkout's .testmondata was not rebuilt: fresh filtered build 368.11 s wall, 19,735 passed, 1 skipped (the plan's 302.84 s figure is host- and day-dependent). A leaf change to tools/amend_plan.py selected 1 recorded node plus the naming-check module and ran in 1.10 s wall, under the 60 s bound. The blind config/ change prints the escalation decision and names the path. The tool must be run from the repository root, where .gitignore is honored: caches and the venv appear as untracked paths otherwise and take the unrecognized-path rule. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | row 3's inventory row |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `select` is not an allowed verb in the naming rule, so the inventory gate fails until the plan's row 10 amendment is implemented | Yes (owner confirmed, 2026-12-14) | 2026-12-14 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (the scope decision tool), `REQ-002` (the freshness rule), `REQ-003` (the
  escalation and the 0-collected guard), `REQ-007` (the recorded measurement)
- **Source issue**: `issues/20261213-200827_testsel001_impact-selected-cycle-tests.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191435
- **Related target files**: `tools/select_cycle_tests.py`, `tests/tools/test_select_cycle_tests.py`
