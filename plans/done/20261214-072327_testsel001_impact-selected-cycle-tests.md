## Goal
- Make impact-based test selection real for an implementation cycle: one tool decides the cycle's test scope from a fresh testmon database, escalates when the change touches inputs testmon cannot see, and falls back to the full suite when the database is missing or stale. State the resulting policy in the two skills that own it: a cycle runs the selected tests and the gates; the full suite runs at the end of a plan batch or release unit and in CI.

## Priority
Medium

## Scope
- **In-Scope**: a new scope-decision tool under `tools/` with its test module and `tools/TOOL_DESCRIPTIONS.md` row; the missing/stale-database rule and its fallback; the escalation rules for testmon-invisible inputs; the per-cycle and end-of-batch policy statements in `skills/code-implementation/` and `skills/python-test-and-fix/` within their size baselines; the section-6 update of `rules/toolchain.md` (section 7 unchanged, per `REQ-005`; corrected 2026-12-14, this Plan's Scope row read "section-6/7 update"); a recorded before-and-after measurement for three representative changes.
- **Out-of-Scope**: `.github/workflows/ci.yml` and any CI change (constraint carried from the Issue), the marker filters, the coverage choice (owned by the sibling full-mode work), the number of xdist workers, making individual slow tests faster, the host-specific firejail failures, and replacing testmon with another selection tool.
- **Dependencies**: N/A: none. The Issue's compatibility note holds against the current queue: at HEAD `1a78c38db` the only active Plan that edits a file this Plan also edits is `ciparity001` on `rules/toolchain.md` and `tools/TOOL_DESCRIPTIONS.md`, a compatible overlap judged in Design, not an ordering dependency; `basecmp001` and the Plans the first pass counted as holding tool rows are archived under `plans/done/`; no Plan here must wait for another Plan or Issue. Order within this batch follows `tools/compute_plan_dependency_order.py`, which recommends `ciparity001` first: its gate-argv change is the behavior the toolchain section-7 record describes, while this Plan adds a separate section-6 command.

## Background
- Why: the test run is the longest wait of an implementation cycle and the flow repeats it; the documented impact selection is not effective today (stale data, blind to non-Python inputs), so every cycle pays for a near-full run.
- Evidence (confirmed, repository): `skills/code-implementation/workflow.md:399` sets the targeted scope with `uv run pytest --testmon-forceselect -m "not integration and not production_paths_allowed and not repo_scan" tests/`, and `skills/code-implementation/workflow.md:413` runs the full suite exactly once per run unit (a single procedure's cycle, or the end of a plan batch or release unit); a batch member's Step 4 already ends at its targeted tests. `skills/python-test-and-fix/workflow.md:298-299` and its Step 10 notes carry the same rule, including that plain `--testmon` is deactivated when `-m` is given and must be paired with `--testmon-forceselect` (`skills/python-test-and-fix/workflow.md:318-321`; corrected 2026-12-14 at HEAD `1a78c38db`, where the run-unit bullet is at `:413` and the note at `:318-321`; this Plan's first pass read the note at `:316-321`, which is now a different line). `.gitignore` lines 250-252 keep `.testmondata` and `.testmondata-*` untracked; `pyproject.toml:67` pins `pytest-testmon>=2.1` (installed: 2.2.0). The 0-collected rule is the Issue's own constraint, stated in its `Constraints` row 2 (no empty-selection success); `rules/ai-execution.md` Repository Tool Usage #8 (`:205`) is the general rule that tool output must be verified before relying on it, which the guard applies but does not state, so the guard's source is the Issue, not that rule.
- Evidence (measured, 2026-12-14, dev host, this Plan's verification in a scratch worktree at the pushed HEAD; the main checkout's database was not rebuilt): the filtered full run takes 302.84 s (`-n logical`, 19,636 passed, 1 skipped); `tests/` collects 19,785 tests in 44.9 s serial. The main checkout's `.testmondata` was last written 2026-12-12 (15.2 MB): with it, a filtered collect-only `--testmon-forceselect` selected 2,848 of 8,317 — stale selection is unpredictable, not near-full, in the filtered view. (checked in Step 2)
- Evidence (re-measured 2026-12-14 at HEAD `1a78c38db`): `tests/` collects 19,825 tests, 149 of them deselected by the section-7 filter (110 `integration`, 38 `repo_scan`, 1 `production_paths_allowed`), in 8.46 s serial with `-p no:randomly`; the 44.9 s figure included the plugin set active with `pytest-randomly`. The main checkout's `.testmondata` is 22,888,448 B, last written 2026-12-13 08:42 — still older than the 24 h bound, so the freshness rule fires on this checkout today; its selection was not re-measured because reading it through `--testmon-forceselect` would write the database, which the Plan forbids as a side effect.
- Evidence (measured, scratch worktree, fresh database built with the cycle filter, 11.7 MB): a leaf change to `tools/amend_plan.py` selects 15 tests (1.6 s wall), a shared-base change to `tools/_workitem_markdown.py` selects 27 (2.0 s), `scripts/mcp_servers/shell/subprocess_runner.py` selects 25 (3.4 s), `scripts/mcp_servers/git/git_server.py` selects 21 (collect-only, 1.8 s), a new single test file selects 1 (1.3 s), no change selects 0 (correct). A comment-only change to `config/git_mcp_server.toml` selects 0 tests: testmon is blind to it, and the run would end 0-collected. After earlier probes were reverted, the plugin still reported `changed files: 29` and one probe kept 11 residual selections: revert history leaves stale-ish selection state in the database. (checked in Step 2)
- Evidence (measured, scratch worktree): the Issue's selection counts (44, 599, 104, 16, and a stale-database 19,589/19,732) came from a database built by a differently filtered build run; the selection a cycle gets depends on the filter used to build the database, so the build command and the cycle selection command must use the same filter (recorded as decision D4). `tests/mcp_servers/test_config_isolation_import.py` was not selected by a change to `scripts/mcp_servers/git/git_server.py`: the fresh-interpreter import path it spawns is outside testmon's tracking, which answers the Issue's first Unresolved Question (tracked: no). CI keeps running every test (`.github/workflows/ci.yml`, unchanged here).
- Step 3a findings recorded at HEAD `1a78c38db` (2026-12-14): the recorded `Evidence revision` `53375c7dd0d1e219a2b39bb1cfaf165c74dfefc5` is not a commit of this repository, so `tools/check_evidence_freshness.py check` exits 2 and every claim was verified against the current source instead; `tools/check_plan_citations.py` reports no finding after the line-number corrections applied here. Churn in `Affected areas` re-measured over the last 30 days at this HEAD (`rules/toolchain.md` 17, `tools/TOOL_DESCRIPTIONS.md` 150). Live size gate: `rules/toolchain.md` 17,914 B / headroom 2,566 B, `skills/code-implementation/workflow.md` 41,459 B / headroom 12 B, `skills/code-implementation/workflow-edge.md` 16,059 B / headroom 4,421 B, `skills/python-test-and-fix/workflow.md` 27,812 B / headroom 0 B. `tests/` mirrors `scripts/` per `rules/toolchain.md:122`, so the `tests/tools/` placement is an observed convention. The `.testmondata` freshness rule fires on this checkout today, and reading the selection would write the database, so it was not re-measured. Marker check: `tests/tools/test_check_skill_size.py` carries `repo_scan` on one test (`:189`) rather than a module-level `pytestmark`, and `tests/tools/test_check_tool_descriptions_sync.py` carries none, so both modules are inside the CI full run, which is what REQ-007 needs. Traceability: the source issue is now `issues/done/20261213-200827_testsel001_impact-selected-cycle-tests.md`, so `tools/check_workitem_traceability.py` reports `source_missing` for the recorded value; the frozen line is left as recorded.

## Problem
- A cycle that changes one leaf module still runs a near-full suite, and the repeat costs minutes per cycle.
- The documented testmon selection is not reliable as written: the local database is stale and its selections unpredictable, testmon is blind to config files, templates, and other non-Python inputs a test reads (a blind change yields a 0-collected run), and it does not track code tests execute in a spawned subprocess.
- There is no stated rule for when the selection must widen or fall back to the full suite, so a cycle could report success on a selection that saw nothing.

## Reason for Change
The flow repeats the largest test cost even when the measured selection for the common case (a leaf module or a test file) is seconds. A stated policy plus escalation and fallback rules keep the cases testmon cannot see on the full-suite path. Nothing makes it urgent beyond the repeated cost.

## Implementation Intent
- One command decides the cycle's test scope instead of prose rules: it reports the scope it chose and why, selects from a fresh testmon database, escalates to the filtered full suite when the change touches a path testmon cannot see, and runs the full suite (which also refreshes the database) when the database is missing or older than a stated bound.
- State the policy where it is owned: a cycle runs the selected tests and the gates; the full suite runs at the end of a plan batch or release unit and in CI; an escalated change runs the wider scope in the cycle.
- Keep CI and the full-suite gates unchanged; keep every instruction-file edit inside its size baseline by moving detail to the edge files.

## Requirements
- `REQ-001`: `tools/select_cycle_tests.py` decides a cycle's test scope from the working-tree change set and prints the chosen command and the reason (selected run, escalated run, or fallback full run).
- `REQ-002`: The tool applies a database-freshness rule: with `.testmondata` missing or older than the bound (default 24 h), it runs the filtered full suite with `--testmon` so the run both guards the cycle and rebuilds the database, and says so.
- `REQ-003`: The tool escalates to the filtered full suite when a changed path is invisible to testmon (non-Python test inputs such as `config/`, `templates/`, `schemas/`, `deploy/`, `docs/`, `skills/`, `rules/`, `prompts/`, `*.toml`, `*.md`, `*.json`, `*.sql`, `pyproject.toml`, `uv.lock`) or is code a test can run in a spawned subprocess (`scripts/mcp_servers/`), and a selection that collects zero tests triggers the same full-suite fallback automatically.
- `REQ-004`: The two owning skills state the policy — cycle = selected tests plus gates; full suite = end of a plan batch or release unit, and CI — and the testmon detail moves to edge files so `tools/check_skill_size.py` still passes.
- `REQ-005`: `rules/toolchain.md` section 6 names the cycle scope command and its fallback; section 7 (coverage) is unchanged.
- `REQ-006`: The tool gets its `tools/TOOL_DESCRIPTIONS.md` row; no gate is added to the gate table (the scope decision stays out of `run_validation_gates.py`).
- `REQ-007`: A before-and-after measurement is recorded for three representative changes (a leaf `tools/` module, a shared `tools/` base module, a `scripts/` module with its tests), including the escalation behavior for a `config/` change.

## Implementation Target Files
**Freeze status**: Frozen (`rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze) — Initial validation ran on every row at Step 8b; the pre-freeze checks
(`tools/finalize_plan.py --apply`) passed 3 checks, and the overlap report
(`tools/check_plan_target_overlaps.py`: 3 findings at the first pass — `rules/toolchain.md` shared with the `ciparity001`
Plan, `skills/code-implementation/workflow.md` shared with the `basecmp001` Plan, and
`tools/TOOL_DESCRIPTIONS.md` shared with the four frozen Plans holding tool rows, all judged
compatible in `Assumptions` and `Risks`. Re-run 2026-12-14 at HEAD `1a78c38db`, it names this Plan in two
findings — `rules/toolchain.md` and `tools/TOOL_DESCRIPTIONS.md`, each shared only with
`plans/20261214-012117_ciparity001_ci-parity-full-run.md`; every row is `Verified` after the Step 3a corrections).
Amended 2026-12-14 (fallout): added tools/check_tool_descriptions_sync.py — The plan's new public tool must pass the naming rule this checker enforces, and its first verb is not in its allow-list.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/select_cycle_tests.py` | Create | New file. The single scope-decision command the Issue asks for: change-set reading, escalation table, database-freshness rule, 0-collected guard, and delegation of the chosen pytest command | `REQ-001`, `REQ-002`, `REQ-003`; AC-1, AC-2, AC-3 | `pytest-testmon 2.2.0` is installed (`pyproject.toml:67`); probes measured selection, blindness, and residual state (checked in Step 2) | `tests/tools/test_select_cycle_tests.py` | Verified |
| `tests/tools/test_select_cycle_tests.py` | Create | New file. Unit coverage of the decision rules with a stand-in for the testmon call and the database age, plus the recorded measurement regression | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-007`; AC-1, AC-2, AC-3, AC-5 | `tests/tools/` holds the sibling gate-tool test modules named after their `tools/` subject by repository convention; the documented rule is that `tests/` mirrors `scripts/` (`rules/toolchain.md:122`, section 6), so the `tests/tools/` placement follows the observed convention, not a rule (correction recorded 2026-12-14) | `itself` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | A new public tool needs its row, enforced by `check_tool_descriptions_sync.py` | `REQ-006` | `tools/` rows already exist for the tools this Plan's cross-plan overlaps name, and this Plan adds one new row for `select_cycle_tests.py`; the sync checker compares the row set with `tools/*.py`, so an added row is compatible (checked in Step 5; the four frozen Plans the first pass named are archived under `plans/done/`, leaving only `ciparity001` active on this file) | `tests/tools/test_check_tool_descriptions_sync.py` | Verified |
| `skills/code-implementation/workflow.md` | Modify | Step 4's targeted-scope bullet names the new command and the run-unit policy states the cycle/end-of-batch split; the file has only 12 B of headroom, so growth moves to the edge file | `REQ-004`; AC-4 | `check_skill_size.py --headroom`: 41,459 B against the 41,471 B baseline (re-measured 2026-12-14 at HEAD `1a78c38db`, checked in Step 3) | `tests/tools/test_check_skill_size.py` | Verified |
| `skills/code-implementation/workflow-edge.md` | Modify | Receives the cycle-scope detail moved out of `workflow.md`: the escalation table, the freshness rule, and the fallback behavior | `REQ-004`; AC-4 | `check_skill_size.py --headroom`: 16,059 B against the 20,480 B limit, headroom 4,421 B (re-measured 2026-12-14 at HEAD `1a78c38db`, checked in Step 3) | `tests/tools/test_check_skill_size.py` | Verified |
| `skills/python-test-and-fix/workflow.md` | Modify | Step 10's iteration guidance points at the new tool instead of restating prose rules; the file is at its baseline with 0 B of headroom, so the testmon detail moves out | `REQ-004`; AC-4 | `check_skill_size.py --headroom`: 27,812 B equals the 27,812 B baseline (re-measured 2026-12-14 at HEAD `1a78c38db`, checked in Step 3) | `tests/tools/test_check_skill_size.py` | Verified |
| `skills/python-test-and-fix/workflow-edge.md` | Create | The edge file this skill lacks: receives the Step 10 testmon notes moved out of `workflow.md` (same pattern as `skills/code-implementation/workflow-edge.md`) | `REQ-004`; AC-4 | `ls skills/python-test-and-fix/` shows only `SKILL.md` and `workflow.md`; the sibling skill's edge file is the pattern (checked in Step 3) | `tests/tools/test_check_skill_size.py` | Verified |
| `rules/toolchain.md` | Modify | Section 6 gains the cycle scope command and its fallback note; section 7 stays as written | `REQ-005` | `check_skill_size.py --headroom`: 17,914 B against the 20,480 B limit, headroom 2,566 B (re-measured 2026-12-14 at HEAD `1a78c38db`; this Plan's first pass recorded 15,512 B and 4,968 B), checked in Step 3; `ciparity001` plans its ci-parity note in section 7, not section 6, so the two edits do not touch the same lines (checked in Step 5) | `tests/tools/test_check_skill_size.py` | Verified |
| `tools/check_skill_size_baseline.txt` | Modify | The two skill baselines re-record after the text moves, per the file's own stage-note format | `REQ-004`; AC-4 | `tools/check_skill_size_baseline.txt:11` holds the `skills/code-implementation/workflow.md` row at 41,471 B and `:30` the `skills/python-test-and-fix/workflow.md` row at 27,812 B (verified 2026-12-14 at HEAD `1a78c38db`); the file records stage moves with before/after byte counts, checked in Step 3 | `tests/tools/test_check_skill_size.py` | Verified |
| `tools/check_tool_descriptions_sync.py` | Modify | The plan's new public tool must pass the naming rule this checker enforces, and its first verb is not in its allow-list. | REQ-006 / AC-6 | ALLOWED_VERBS at tools/check_tool_descriptions_sync.py:46-53 has no select verb; find_naming_violations({'select_cycle_tests.py'}) reports the finding at HEAD 1a78c38db. | N/A: no test change needed, the verb set is not pinned by a node | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.github/workflows/ci.yml` | The CI full-suite safety net this Plan must not change (its line 95 region runs every test) | REQ-001 scope boundary (Issue Constraint) |
| `tests/mcp_servers/test_config_isolation_import.py` | Concrete proof that a spawned-interpreter import path is outside testmon's tracking (not selected by a `git_server.py` change) | `tools/select_cycle_tests.py`; REQ-003 |
| `rules/ai-execution.md` | Repository Tool Usage #8 at `:205`: tool output must be verified before relying on it, so empty standard output alone is not proof of success; the 0-collected rule the tool enforces is the Issue's own constraint, not this rule's wording (correction recorded 2026-12-14) | `tools/select_cycle_tests.py`; REQ-003 |
| `tools/run_validation_gates.py` | The nearest existing CLI/tool pattern for the new tool and the baseline scan subject; its gate table is not extended here | `tools/select_cycle_tests.py`; REQ-001, REQ-006 |
| `tools/check_skill_size.py` | The size gate and `--headroom` usage the instruction edits must satisfy | REQ-004 |
| `tools/known_test_failures_baseline.txt` | How a baselined failure surfacing in a selected run is classified (0 entries at HEAD; the sibling classification work names the options) | `skills/code-implementation/workflow.md`; REQ-004 |

## Acceptance Criteria
- AC-1 (`REQ-001`, `REQ-002`): after a database refresh, a change to a leaf `tools/` module runs its selected tests in under 60 s in total, and the tool prints the scope it chose and why.
- AC-2 (`REQ-003`): a change to `config/*.toml` or `templates/*.md` is escalated by the documented rule and never left at a zero-test or one-test selection.
- AC-3 (`REQ-002`): with a missing or stale database the tool runs the filtered full suite and reports that as the reason.
- AC-4 (`REQ-004`): both workflow files state the per-cycle and end-of-batch policy, and `uv run python tools/check_skill_size.py` passes.
- AC-5 (`REQ-007`): a recorded before-and-after for the three representative changes shows the per-cycle test time and the escalation behavior.
- AC-6 (`REQ-005`, `REQ-006`): `rules/toolchain.md` section 6 names the cycle scope command with its fallback, `tools/TOOL_DESCRIPTIONS.md` carries the tool's row, and both inventory and size gates pass.

## Tests
- `T-001` unit (`REQ-001`, `REQ-003`): each escalation rule against a stand-in for the testmon call — blind-path sets, the subprocess path set, the unknown-path default to full suite, and the reason string printed for each choice.
- `T-002` unit (`REQ-002`): the freshness rule with a stand-in database age — missing file, age above the bound, age within the bound — and the rebuild-carrying fallback command it builds.
- `T-003` unit (`REQ-003`): the 0-collected guard converts a selected run that collected nothing into the full-suite fallback with one reported reason.
- `T-004` gates (`REQ-004`, `REQ-005`, `REQ-006`): `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages`, `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/check_skill_size.py`, `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`, and `uv run python tools/run_validation_gates.py`.
- `T-005` integration, `integration` marker (`REQ-001`, `REQ-007`): the measurement regression — build a small testmon database in an isolated directory, apply a leaf change, assert the selection is narrow and the blind-config change selects nothing and triggers escalation. Skipped when it cannot isolate its own database (recorded in Design D6).
- `T-006` manual measurement in a scratch worktree (`REQ-007`): the before-and-after runs for the three representative changes and the `config/` escalation probe, never rebuilding the main checkout's `.testmondata`.

## Documentation Impact
N/A: no `docs/*.md` file documents testmon or the cycle scope today (`rg -l testmon docs/` finds none, checked in Step 5), and this Plan changes only `skills/`, `rules/`, and `tools/` files. The policy statements live in the two skills and `rules/toolchain.md`, which this Plan edits directly.

## Assumptions
- The measured seconds (selection 1.6-3.4 s, full filtered run 302.84 s, build 5 min 8 s) are host-dependent dev-host numbers; the acceptance bound (under 60 s per cycle) is stated against this host class, as the Issue does.
- testmon 2.2.0's behavior (blindness to non-Python inputs, non-tracking of spawned interpreters, residual state after reverts) is verified only on this repository's current dev dependency set.
- The overlap report's findings are compatible. Re-run 2026-12-14 at HEAD `1a78c38db`, it names this Plan in two findings: `rules/toolchain.md` and `tools/TOOL_DESCRIPTIONS.md`, each shared only with `plans/20261214-012117_ciparity001_ci-parity-full-run.md`; the `skills/code-implementation/workflow.md` finding the first pass recorded with `basecmp001` is gone because that Plan is archived under `plans/done/` and its procedure document exists under `implementations/`. The four frozen Plans the first pass named on the tool table are archived, so only `ciparity001` remains active there; this Plan adds one new row and edits no other Plan's row, `ciparity001` writes its ci-parity note in `rules/toolchain.md` section 7 while this Plan writes section 6, so the two do not touch the same lines.
- The gate table is not extended: the scope decision is a cycle-time tool run, not a validation gate, so the gate-table count pins in `tests/tools/test_run_validation_gates.py` are unaffected (checked in Step 3's predictable fallout check).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The right database age bound and refresh trigger (recommended: 24 h, refreshed by the fallback full run carrying `--testmon` and on demand via the tool) | No repository-wide policy names an age bound | Recorded as decision D4 with the recommended default; the owner can change the bound without moving a file or symbol | False |
| UNK-02 | Whether the scope decision belongs in a new tool or as an option of `tools/run_validation_gates.py` (recommended: new tool) | None — a design choice the Issue leaves open | Recorded as decision D1 with the alternative and its cost; the owner can veto the shape | False |
| UNK-03 | Whether the integration measurement test can build an isolated testmon database inside `tests/` without touching the checkout's own `.testmondata` on a CI runner | Not probed; testmon writes its database relative to the run's rootdir | Implementation verifies an isolated run directory; if isolation is unsafe, keep the measurement to the scratch-worktree run only and drop the integration test row | False |
| UNK-04 | Whether `pytest-randomly` (active by plugin default) interacts with a testmon selection run | The probes ran with `-p no:randomly`; the cycle command as written keeps the plugin active | Implementation verifies one selection run with the plugin active; the collected-count guard already bounds the failure mode | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/select_cycle_tests.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tests/tools/test_select_cycle_tests.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Medium | 150 (re-measured 2026-12-14 at HEAD `1a78c38db`; 149 at the first pass) | High (100% single author) | not applicable (not rsynced) |
| `skills/code-implementation/workflow.md` | Modify | Medium | 26 | High (99% single author) | not applicable (not rsynced) |
| `skills/code-implementation/workflow-edge.md` | Modify | Medium | 6 | High (100% single author) | not applicable (not rsynced) |
| `skills/python-test-and-fix/workflow.md` | Modify | Low | 4 | High (93% single author) | not applicable (not rsynced) |
| `skills/python-test-and-fix/workflow-edge.md` | Create | Low | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `rules/toolchain.md` | Modify | Medium | 15 | High (98% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Medium | 11 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_tool_descriptions_sync.py` | Modify | Low (one verb token; the existing rule node covers the behavior) | N/A | N/A | not applicable (not rsynced) |

## Design
- `D1` — New tool `tools/select_cycle_tests.py` rather than an option of `tools/run_validation_gates.py` (UNK-02 resolved as a recommendation). The gates file orchestrates static checks and its mode surface is already growing through the sibling ci-parity work; a cycle-time test-scope decision is a different responsibility and a different call site (every cycle, before the gates). Alternative kept on record: an option there would reuse the mode plumbing but would couple cycle speed to the gate orchestrator.
- `D2` — The tool separates a pure decision from execution: a decision over (changed paths, database state) returns the chosen pytest argv plus a reason string; the CLI delegates to that argv with `sys.executable` and propagates its exit code. Unit tests stand in for the testmon invocation and for the database age; the delegation itself is one thin call. Signatures stay typed; the decision core takes trusted inputs (validated only at the CLI boundary).
- `D3` — Escalation table (decision, conservative per the Issue's instruction): a changed path matching the blind-input set (directories `config/`, `templates/`, `schemas/`, `deploy/`, `docs/`, `skills/`, `rules/`, `prompts/`, `.github/` or extensions `.toml`, `.md`, `.json`, `.sql`, plus `pyproject.toml`, `uv.lock`) selects the filtered full suite; a changed path under `scripts/mcp_servers/` selects it too, because a spawned-interpreter test there is provably untracked (`test_config_isolation_import.py` was not selected by a `git_server.py` change, measured); an unrecognized Python path defaults to the filtered full suite. "Full" here is the filtered full suite of `rules/toolchain.md` section 6 (`-n logical -m "not integration and not production_paths_allowed and not repo_scan"`), not the CI set.
- `D4` — Database rule: age bound 24 h by default (`--max-age-hours` overridable); missing or too-old database runs the filtered full suite with `--testmon` added, so the guard run also rebuilds the trace database. The rebuild run and the selection run must use the same `-m` filter: the probes showed selection counts depend on the filter the database was built with (the Issue's 599-test shared-base selection came from a differently filtered build; this Plan's filtered build selects 27). A selection run is serial (no `-n`): selections are seconds and xdist is verified for testmon only in the build path (probe: build under `-n logical` wrote the database; xdist plus forceselect was not probed).
- `D5` — 0-collected guard: when a selected run collects nothing (the blind-config case), the tool immediately runs the filtered full suite once and reports the fallback reason; a 0-collected selected run is never a pass (the Issue's `Constraints` row 2, read together with `rules/ai-execution.md` Repository Tool Usage #8 at `:205`, which requires tool output to be verified before relying on it rather than stating the 0-collected case itself).
- `D6` — Policy placement and the integration test: the cycle/end-of-batch sentence lives once in `skills/code-implementation/workflow.md` Step 4 and once in `skills/python-test-and-fix/workflow.md` Step 10, each short; the escalation table, freshness rule, and fallback text move to the edge files (`workflow.md` files stay within their baselines: 12 B and 0 B of headroom measured). The measurement regression test builds its own database in an isolated run directory; if isolation cannot be proven safe on a CI runner (UNK-03), that test stays scratch-only and the Integration row above is recorded as skipped-by-design.
- Predictable fallout check (Step 3): module size — a new `tools/` file kept well under the 32,768 B gate, baseline entry not needed while under it (`rules/tool-gates.md` row 22); skill size — headroom recorded above for all four instruction files, growth routes to the edge files; pinned counts — `tests/tools/test_run_validation_gates.py` pins gate-table shape, unaffected because no gate is added; tool inventory — the `tools/TOOL_DESCRIPTIONS.md` row is a target row; generated blocks — not affected (no reference-domain change).
- Validation quality baseline (measured at HEAD): `radon cc -s` on the nearest existing tool file `tools/run_validation_gates.py` — `run_gate` C (17), `select_gates` B (9), `_glob_to_regex` B (8); `vulture tools/run_validation_gates.py tools/_validation_gate_toolchain.py --min-confidence 80` — no findings; the `vulture scripts/ --min-confidence 80` scan finds only pre-existing unused names (`scripts/rag/ingestion/document_manager.py` variables); `bandit -c pyproject.toml` — `scripts/`: Low 43 / Medium 0 / High 0, `tools/run_validation_gates.py`: Low 3 / Medium 0 / High 0, all pre-existing; `uv run coverage xml` then `uv run diff-cover coverage.xml --compare-branch=master`: "No lines with coverage information in this diff" — no `scripts/` Python file changes here, so the 90 % threshold path measures nothing and stays N/A for this Plan (`rules/toolchain.md` section 7).

## Implementation steps
1. **Phase 1: Scope-decision tool**
   - [ ] Implement `tools/select_cycle_tests.py`: change-set reader (`git diff --name-only` for staged and unstaged plus untracked), the pure decision core returning pytest argv plus reason, the escalation table D3, the freshness rule D4, the 0-collected fallback D5, and the CLI delegation (REQ-001, REQ-002, REQ-003; `tools/select_cycle_tests.py`)
2. **Phase 2: Tests**
   - [ ] Write `tests/tools/test_select_cycle_tests.py`: unit tests with stand-ins for the testmon call and database age covering every D3/D4/D5 rule and reason string, plus the integration-marked measurement regression under D6's isolation condition (REQ-001, REQ-002, REQ-003, REQ-007; `tests/tools/test_select_cycle_tests.py`)
3. **Phase 3: Tool inventory**
   - [ ] Add the tool's row to `tools/TOOL_DESCRIPTIONS.md` and pass `check_tool_descriptions_sync.py` (REQ-006; `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Modify (REQ-006; `tools/check_tool_descriptions_sync.py`) — amendment 2026-12-14
4. **Phase 4: Toolchain section**
   - [ ] Add the cycle scope command and the fallback note to `rules/toolchain.md` section 6, leave section 7 unchanged, and keep the file under its 20,480 B limit (REQ-005; `rules/toolchain.md`)
5. **Phase 5: code-implementation policy text**
   - [ ] Rewrite Step 4's targeted-scope and run-unit bullets to the new policy (cycle = selected tests plus the tool's scope decision; full suite = end of a plan batch or release unit, and CI), moving the escalation, freshness, and fallback detail into `skills/code-implementation/workflow-edge.md`; re-check `--headroom` after the sibling `basecmp001` edit ordering (REQ-004; `skills/code-implementation/workflow.md`, `skills/code-implementation/workflow-edge.md`)
6. **Phase 6: python-test-and-fix policy text**
   - [ ] Replace Step 10's prose scope rules with the tool reference and move the testmon notes into the new `skills/python-test-and-fix/workflow-edge.md`, shrinking `workflow.md` to at or below its baseline, then re-record both baselines and the `tools/check_skill_size_baseline.txt` stage note (REQ-004; `skills/python-test-and-fix/workflow.md`, `skills/python-test-and-fix/workflow-edge.md`, `tools/check_skill_size_baseline.txt`)
7. **Phase 7: Measurements and gates**
   - [ ] Record the before-and-after for the three representative changes (leaf `tools/` module, shared `tools/` base module, `scripts/` module with its tests) plus the `config/` escalation in a scratch worktree, never rebuilding the main checkout's `.testmondata` as a side effect, and run the full gate list from the Tests section (REQ-007; `tools/select_cycle_tests.py`)
8. **Phase 8: Hand-off verification**
   - [ ] No `scripts/` or `config/` file changes in this Plan, so no deploy step applies; the deploy hand-off is `N/A: nothing under scripts/ or config/ changed (rules/skill-runtime.md Change-impact table)` (REQ-005 boundary; `rules/toolchain.md`)

### Release units
N/A: no release unit (each phase validates alone: the tool and its tests before the instruction text references them, the instruction edits after the tool exists).

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/select_cycle_tests.py` | Unit + static | `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages` | Clean on the new tool file |
| `tests/tools/test_select_cycle_tests.py` | Unit + integration marker | `uv run pytest tests/tools/test_select_cycle_tests.py -v` | All unit rules pass; the integration test runs isolated or is recorded skipped with UNK-03's reason |
| `tools/select_cycle_tests.py` | Size gate | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | Passes under 32,768 B with no baseline entry needed |
| `tools/TOOL_DESCRIPTIONS.md` | Inventory sync | `uv run python tools/check_tool_descriptions_sync.py` | Row matches the tool's parser exactly |
| Instruction files | Size gate | `uv run python tools/check_skill_size.py --headroom skills/code-implementation/workflow.md skills/code-implementation/workflow-edge.md skills/python-test-and-fix/workflow.md skills/python-test-and-fix/workflow-edge.md rules/toolchain.md` then `uv run python tools/check_skill_size.py` | Every headroom non-negative; baselines re-recorded for the two moved files |
| Cycle behavior | Manual measurement in a scratch worktree | `uv run python tools/select_cycle_tests.py` after each of the three representative changes plus a `config/` probe | Leaf run under 60 s total with the reason printed; `config/` change escalates; a forced-stale database runs the full suite and says so |
| Repository | Gates | `uv run python tools/run_validation_gates.py` | All applicable gates pass |

## Risks
- **Risk**: `skills/code-implementation/workflow.md` has 12 B of headroom measured at HEAD `1a78c38db` and the `basecmp001` Plan's procedure edits its Step 4 block too, so the two plans' growth together could break the size gate. → **Mitigation**: this Plan's growth routes to the edge file by design; re-measure `--headroom` after the `basecmp001` ordering is known, and shrink wording if needed (gate: `check_skill_size.py`).
- **Risk**: `rules/toolchain.md` is also edited by the `ciparity001` Plan; two edits in one file can read as contradictory guidance. → **Mitigation**: the two write different sections — this Plan adds one command line plus one note about the cycle scope in section 6, `ciparity001` adds its ci-parity note in section 7 — the overlap report names the file as shared and the procedures' cross-file conflict check orders the edits.
- **Risk**: testmon keeps residual selection state after changes are reverted (measured: `changed files: 29` after reverts, 11 residual selections in one probe), so a "selected" run could include tests unrelated to the current change. → **Mitigation**: the extra seconds are bounded by the narrow selections; the age bound and the rebuild path keep the database honest, and a selection run is never the correctness gate — the batch-end full suite and CI are.
- **Risk**: selection quality depends on the filter the database was built with (Issue numbers came from a differently filtered build). → **Mitigation**: decision D4 requires build, selection, and fallback runs to share the same `-m` filter, and the unit tests pin the command the tool builds.
- **Risk**: the subprocess blind spot is proven for one file pair, not for every spawned path under `scripts/mcp_servers/`. → **Mitigation**: D3 escalates every `scripts/mcp_servers/` change to the filtered full suite (conservative per the Issue's instruction), so an unproven path cannot be hidden by a narrow selection.
- **Risk**: `tools/TOOL_DESCRIPTIONS.md` is the highest-churn file here (150 commits in 30 days re-measured at HEAD `1a78c38db`) and one other active Plan, `ciparity001`, holds rows in it. → **Mitigation**: this Plan adds a new row only; `check_tool_descriptions_sync.py` plus the cross-file conflict check surface any collision before merge.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement `tools/select_cycle_tests.py` (decision core, escalation, freshness, fallback, CLI) | Completed | — | — | REQ-001, REQ-002, REQ-003 |
| 2 | Write `tests/tools/test_select_cycle_tests.py` | Completed | — | — | REQ-001..003, REQ-007 |
| 3 | Add the `tools/TOOL_DESCRIPTIONS.md` row | Completed | — | — | REQ-006 |
| 4 | Update `rules/toolchain.md` section 6 | Completed | — | 20261215-131114 | REQ-005 |
| 5 | Rewrite `skills/code-implementation/workflow.md` Step 4 and move detail to its edge file | Completed | — | 20261215-130429 | REQ-004 row 4 landed: the targeted-scope bullet names the tool and cites the filter through rules/toolchain.md section 6, and the run-unit bullet states the cycle/end-of-batch split plus CI; row 5 still has to create the Cycle scope section that the pointer names, and must use that heading name |
| 6 | Update `skills/python-test-and-fix/workflow.md` Step 10, create its edge file, re-record baselines | Completed | — | 20261215-131436 | REQ-004 rows 6 and 7 landed in one commit because row 6's pointer needs row 7's file; row 9 still has to re-record the two baseline rows, which are now below their recorded figures (41,462 B and 27,804 B) |
| 7 | Record the three representative measurements plus the config escalation in a scratch worktree; run the gates | In Progress | — | — | REQ-007 row 1's procedure recorded the before-and-after measurements (leaf tools/ module and the config/ escalation, 1.10 s against the 60 s bound); the shared tools/ base module and the scripts/ module with its tests are not recorded yet, and the gate list cannot go green until rows 3 and 10 land the gate list is green on the combined state (rows 1, 3, and 10); the remaining measurements are the shared tools/ base module and the scripts/ module with its tests |
| 8 | Hand-off verification: no deploy step applies (no `scripts/` or `config/` change) | Completed | — | — | N/A row; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-191435_01_tools_select_cycle_tests.py.md | 1,7 | Procedure | Completed | — | — |
| implementations/20261214-191435_03_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261214-191435_04_skills_code-implementation_workflow.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261214-191435_05_skills_code-implementation_workflow-edge.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261214-191435_06_skills_python-test-and-fix_workflow.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261214-191435_07_skills_python-test-and-fix_workflow-edge.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261214-191435_08_rules_toolchain.md.md | 4,8 | Procedure | Completed | — | — |
| implementations/20261214-191435_09_tools_check_skill_size_baseline.txt.md | 6 | Procedure | Completed | — | — |
| implementations/20261214-191435_10_tools_check_tool_descriptions_sync.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261213-200827_testsel001_impact-selected-cycle-tests.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261214-072327
- **Evidence revision**: 53375c7dd0d1e219a2b39bb1cfaf165c74dfefc5
- **Related target files**: `tools/select_cycle_tests.py`, `tests/tools/test_select_cycle_tests.py`, `tools/TOOL_DESCRIPTIONS.md`, `skills/code-implementation/workflow.md`, `skills/code-implementation/workflow-edge.md`, `skills/python-test-and-fix/workflow.md`, `skills/python-test-and-fix/workflow-edge.md`, `rules/toolchain.md`, `tools/check_skill_size_baseline.txt`, `tools/check_tool_descriptions_sync.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Implementation Intent` row 1 and `Required Changes` row 2; the measured fresh-database selections (15, 27, 25, 21, 1 tests) from the scratch probes | `tools/select_cycle_tests.py` | 1 | AC-1 | T-001, Validation plan row 1 | Confirmed by repository evidence |
| REQ-001 | Issue `Testing Expectations` row 1 (stand-in for the testmon call) | `tests/tools/test_select_cycle_tests.py` | 2 | AC-1 | T-001 | Explicit in issue |
| REQ-002 | Issue `Required Changes` row 1 and `Acceptance Criteria` row 3; the main-checkout database state (15.2 MB, 2026-12-12) and its unpredictable filtered selection (2,848 of 8,317) | `tools/select_cycle_tests.py` | 1 | AC-3 | T-002, Validation plan row 6 | Confirmed by repository evidence |
| REQ-002 | Issue `Testing Expectations` row 1 (stand-in for the database age) | `tests/tools/test_select_cycle_tests.py` | 2 | AC-3 | T-002 | Explicit in issue |
| REQ-003 | Issue `Required Changes` row 2 and `Acceptance Criteria` row 2; the measured 0-test selection for a `config/git_mcp_server.toml` change and the untracked `test_config_isolation_import.py` path | `tools/select_cycle_tests.py` | 1 | AC-2 | T-001, T-003 | Confirmed by repository evidence |
| REQ-003 | Issue `Testing Expectations` row 1 (each escalation rule) and `Constraints` row 2 (no empty-selection success) | `tests/tools/test_select_cycle_tests.py` | 2 | AC-2 | T-003 | Explicit in issue |
| REQ-004 | Issue `Implementation Intent` row 2, `Required Changes` row 3, `Acceptance Criteria` row 4; the 12 B headroom measured on `skills/code-implementation/workflow.md` | `skills/code-implementation/workflow.md` | 5 | AC-4 | T-004, Validation plan row 5 | Explicit in issue |
| REQ-004 | Issue `Documentation Impact` (escalation paths and fallback as edge-file boundaries); 4,421 B headroom measured | `skills/code-implementation/workflow-edge.md` | 5 | AC-4 | T-004, Validation plan row 5 | Explicit in issue |
| REQ-004 | Issue `Target Files` row 3 (the existing testmon guidance) and `Constraints` row 4; the 0 B headroom measured | `skills/python-test-and-fix/workflow.md` | 6 | AC-4 | T-004, Validation plan row 5 | Explicit in issue |
| REQ-004 | the measured 0 B headroom forces the Step 10 detail out of the file; the sibling skill's edge file is the pattern | `skills/python-test-and-fix/workflow-edge.md` | 6 | AC-4 | T-004, Validation plan row 5 | Derived from confirmed evidence |
| REQ-004 | the baseline mechanism of `tools/check_skill_size.py` re-records a baseline after a size-changing move (file's stage notes) | `tools/check_skill_size_baseline.txt` | 6 | AC-4 | T-004, Validation plan row 5 | Derived from confirmed evidence |
| REQ-005 | Issue `Required Changes` row 3 and `Documentation Impact` (sections 6 and 7); 2,566 B headroom measured on the file at HEAD `1a78c38db` (4,968 B at the first pass) | `rules/toolchain.md` | 4 | AC-6 | T-004, Validation plan row 5 | Confirmed by repository evidence |
| REQ-006 | Issue `Target Files` row 6 (`tools/TOOL_DESCRIPTIONS.md`); the sync gate owns the row pair | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-6 | T-004, Validation plan row 4 | Explicit in issue |
| REQ-007 | Issue `Required Changes` row 4 and `Acceptance Criteria` row 5; the scratch-worktree instruction under `AI Implementation Instruction` | `tests/tools/test_select_cycle_tests.py` | 2, 7 | AC-5 | T-005, T-006, Validation plan row 6 | Explicit in issue |
| REQ-006 | Amendment 2026-12-14: The plan's new public tool must pass the naming rule this checker enforces, and its first verb is not in its allow-list. | tools/check_tool_descriptions_sync.py | Phase 3 | AC-6 | N/A: no test change needed, the verb set is not pinned by a node | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-191435 -->
