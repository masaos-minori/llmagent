# tests/integration marker consistency

## Goal
- Bring every `tests/integration/` module into agreement with the `integration` marker definition: add the marker to the three modules that start real subprocesses, and record the nine in-process modules as intentional unmarked exceptions in `rules/toolchain.md` section 6.

## Priority
Medium

## Scope
- **In-Scope**: add one module-level `pytestmark = pytest.mark.integration` line to `tests/integration/test_agent_integration.py`, `tests/integration/test_mcp_transport_crash.py`, and `tests/integration/test_production_security_regression.py`; write one marker-boundary record in `rules/toolchain.md` section 6 naming the three marked modules and the nine kept-unmarked modules; record the collect-only deselection delta before and after.
- **Out-of-Scope**: moving files between directories (reclassification of the nine in-process modules is deferred, see `UNK-01`); the `repo_scan` marker family (owned by the open `taudit001` Plan); the `production_paths_allowed` and `security_contract` marker families; `pyproject.toml` marker-definition changes; CI workflow changes; conftest changes.
- **Dependencies**: coordinate with the open `taudit001` Plan (id `taudit001`, frozen, unexecuted) on `rules/toolchain.md` section 6; this Plan is otherwise independent.
  - **Depends on**: plans/20261224-154209_taudit001_repo-scan-marker-normalization.md | phase all | Both Plans modify `rules/toolchain.md` section 6: `taudit001` rewrites the `repo_scan` note at `rules/toolchain.md:120` and this Plan appends a separate `integration`-boundary sentence to the same section; implementing this Plan after `taudit001` completes keeps this Plan's procedure reading the section's final text and avoids a prose collision.

## Background
Measured at HEAD `7a3976450` during the 2026-12-25 whole-suite test audit (`docs/test_suite_audit_report.md`, Finding F-003; Task T-002) and re-measured at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` in this cycle with no change to any claim (checked in Step 2). The marker is defined at `pyproject.toml:149` as "integration tests that start real subprocesses (deselect with `-m 'not integration'`)". `rg -l 'pytest.mark.integration' tests/integration/test_*.py` reports 12 of 24 test modules marked; 12 carry no marker. Of the unmarked files, three use real subprocess spawning (per-file `rg -c 'subprocess|Popen'`): `tests/integration/test_agent_integration.py` (6 hits, `:83` `asyncio.create_subprocess_exec`), `tests/integration/test_mcp_transport_crash.py` (16 hits, `:29,:43,:77,:124` `asyncio.create_subprocess_exec`), `tests/integration/test_production_security_regression.py` (14 hits, `:20` `import subprocess`, `:77,:293` `asyncio.create_subprocess_exec`, `:371,:406` `subprocess.run`); they collect 17 tests (3 + 5 + 9, per-file `--collect-only -q` runs, checked in Step 2), and those 17 run in the documented filtered selection because they are unmarked. The current filtered denominator is `20634/20752 tests collected (118 deselected)` (`uv run pytest tests/ --collect-only -q -m "not integration"`, checked in Step 5). The other nine unmarked modules spawn no subprocess (`rg -l 'subprocess|Popen|multiprocessing'` returns no file among them, checked in Step 2) and collect 100 tests that behave like unit tests. CI runs everything unfiltered (`.github/workflows/ci.yml:95` `uv run pytest -v -n logical --cov=scripts --cov-report= --junitxml=report.xml tests/`), so deselecting a file locally does not remove it from CI. The frozen `taudit002` Plan's Assumptions already records the marker absence for two of the nine modules (`tests/integration/test_robustness_chaos.py`, `tests/integration/test_rag_llm_integration.py`) without changing it (`plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md` Assumptions, checked in Step 2).

## Problem
The `-m` filter is the repository's documented selection policy. A file that starts real subprocesses but is not marked makes the filter untruthful: `-m "not integration"` is documented to deselect subprocess tests, yet 17 such tests remain selected in every local filtered run (they are inside the 20634 collected of the 118-deselect filtered denominator). The unmarked subprocess-free modules blur the directory contract in the other direction: `tests/integration/` implies subprocess-boundary tests, but nine of its modules (100 defs) test in-process behavior.

## Reason for Change
The marker population is now exactly measured, and the open `taudit001` Plan (marker normalization for `repo_scan`) shows the repository is actively consolidating marker semantics; leaving the `integration` family inconsistent while normalizing `repo_scan` leaves the same policy half-true.

## Implementation Intent
Per-file measured verdicts, not a directory-wide sweep: mark the three subprocess-spawning modules with a module-level `pytestmark = pytest.mark.integration` line (the style the 12 already-marked modules use), and keep the nine subprocess-free modules unmarked with their exception named module-by-module in `rules/toolchain.md` section 6, the section that already carries the repository's only written marker-boundary policy. Record the collect-only delta before and after.

## Requirements
- `REQ-001`: Add a module-level `pytestmark = pytest.mark.integration` line to each of `tests/integration/test_agent_integration.py`, `tests/integration/test_mcp_transport_crash.py`, and `tests/integration/test_production_security_regression.py`, each backed by its per-file subprocess citation.
- `REQ-002`: At the implementation HEAD, re-measure each of the three files' subprocess use (`rg -c 'subprocess|Popen'`) and per-file collect count, and record each file with its measured verdict before adding any marker.
- `REQ-003`: Record in `rules/toolchain.md` section 6 which modules are `integration`-marked and name each of the nine kept-unmarked `tests/integration/` modules as an intentional in-process cross-layer pin.
- `REQ-004`: Record the `--collect-only -q` and `-m "not integration"` denominators before and after; the deselection delta must equal exactly the measured collect count of the newly marked defs (expected `+17`).
- `REQ-005`: Marker and documentation edits only: no `scripts/`, `config/`, `pyproject.toml`, conftest, or CI behavior change; the filtered suite and the validation gates stay green (no new failure against `tools/known_test_failures_baseline.txt`).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/integration/test_agent_integration.py` | Modify: add a module-level `pytestmark = pytest.mark.integration` line after the imports. | The module spawns real subprocesses (`:83` `asyncio.create_subprocess_exec`) but carries no `integration` marker. | `REQ-001`, `REQ-002`; `AC-1`, `AC-2`, `AC-6` | `tests/integration/test_agent_integration.py:17` "with real DB and subprocess instead of mocks", `:81-87` `test_memory_scoring_with_real_subprocess` uses `asyncio.create_subprocess_exec`; `rg -c 'subprocess\|Popen'` reports 6 (checked in Step 2) | itself | Verified |
| `tests/integration/test_mcp_transport_crash.py` | Modify: add a module-level `pytestmark = pytest.mark.integration` line after the imports. | The module starts four real subprocesses but carries no `integration` marker. | `REQ-001`, `REQ-002`; `AC-1`, `AC-2`, `AC-6` | `tests/integration/test_mcp_transport_crash.py:26-29` `_hanging_stdio_server` starts a subprocess via `asyncio.create_subprocess_exec` (`:29,:43,:77,:124`); `rg -c 'subprocess\|Popen'` reports 16 (checked in Step 2) | itself | Verified |
| `tests/integration/test_production_security_regression.py` | Modify: add a module-level `pytestmark = pytest.mark.integration` line after the imports. | The module spawns subprocesses that bind real TCP sockets but carries no `integration` marker. | `REQ-001`, `REQ-002`; `AC-1`, `AC-2`, `AC-6` | `tests/integration/test_production_security_regression.py:20` `import subprocess`, `:72-83` spawns a subprocess binding a real TCP socket via `asyncio.create_subprocess_exec`, `:371,:406` `subprocess.run`; `rg -c 'subprocess\|Popen'` reports 14 (checked in Step 2) | itself | Verified |
| `rules/toolchain.md` | Modify: append one `integration`-boundary sentence to section 6 naming the three marked modules and the nine kept-unmarked modules as in-process cross-layer pins. | Section 6 is the repository's only written marker-boundary policy home, and `REQ-003` records the exception decision there. | `REQ-003`; `AC-4` | `rules/toolchain.md:120` section 6 carries the analogous `repo_scan` boundary note; the filtered filter commands sit at `rules/toolchain.md:98` and `:139`; `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` reports 11421 B, ceiling 20480 B, headroom 9059 B (checked in Step 3) | `tests/tools/test_run_tests_isolated.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `pyproject.toml` | It defines the `integration` marker at `:149`; the Plan must not change this definition. | `REQ-001` |
| `.github/workflows/ci.yml` | It runs the suite unfiltered at `:95`, which is the evidence that local deselection loses no CI coverage. | `REQ-005` |
| `tools/select_cycle_tests.py` | `:64` `MARKER_FILTER = "not integration and not production_paths_allowed and not repo_scan"` is a consumer whose filtered selection gains 17 deselections. | `REQ-004` |
| `tools/_validation_gate_toolchain.py` | `:19` `TOOLCHAIN_MARKER` is the second marker-filter consumer with the same delta. | `REQ-004` |
| `.github/run_cited_adr_tests.py` | `:123` cites tests with `-m "not integration"` and `:139` treats an intentional integration deselection as a pass, so newly marked tests must not break cited-ADR runs. | `REQ-005` |
| `tests/integration/test_audit_capacity_roundtrip.py` | `:40` `pytestmark = pytest.mark.integration` is the module-level style precedent the added lines copy. | `REQ-001` |
| `docs/test_suite_audit_report.md` | Finding F-003 / Task T-002 hold the audit measurement this Plan re-confirms. | Background |
| `tests/tools/test_run_tests_isolated.py` | `:253-260` asserts the selection command carries the marker names but pins no marker population count, so it must stay green. | `REQ-005` |
| `plans/20261224-154209_taudit001_repo-scan-marker-normalization.md` | Its section 6 rewrite lands first under the `Depends on` bullet; this Plan's procedure must read the section's post-`taudit001` text before appending. | `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `grep -c 'pytest.mark.integration' tests/integration/test_*.py` reports a non-zero count for each of the three target modules.
- `AC-2` (`REQ-002`): the Plan's Execution Status notes record the implementation-HEAD per-file `rg -c 'subprocess|Popen'` counts and per-file collect counts before any marker line was added.
- `AC-3` (`REQ-004`): `uv run pytest tests/ --collect-only -q -m "not integration"` reports the deselected count moved by exactly the measured delta of newly marked defs (expected `118 → 135`, collected `20634 → 20617`), recorded before/after.
- `AC-4` (`REQ-003`): `rules/toolchain.md` section 6 names each of the nine kept-unmarked modules and the three marked modules.
- `AC-5` (`REQ-005`): the filtered full-suite run shows no new failure against `tools/known_test_failures_baseline.txt`.
- `AC-6` (`REQ-001`): `uv run pytest tests/integration/test_mcp_transport_crash.py -m integration --collect-only -q` (and the same command for the other two files) collects 5, 3, and 9 tests respectively instead of deselecting them.

## Tests
- `REQ-001`, `REQ-002`: no new test module; regression is per-file `--collect-only -q` runs of the three marked modules with `-m integration` to prove the marker applies.
- `REQ-004`: `uv run pytest tests/ --collect-only -q` and `uv run pytest tests/ --collect-only -q -m "not integration"` before and after, recorded as deltas.
- `REQ-005`: the filtered full-suite run (`tools/run_tests_isolated.py` or the `rules/toolchain.md` filter command) and `uv run python tools/run_validation_gates.py` stay green.

## Documentation Impact
N/A: no `docs/*.md` file requires updating; the decision record lands in `rules/toolchain.md` section 6 (Implementation Target Files row 4), a rules file outside `docs/`. The audit report `docs/test_suite_audit_report.md` already carries the Finding F-003 measurement and is not modified.

## Assumptions
- The nine subprocess-free modules stay in `tests/integration/` as unmarked cross-layer in-process pins; marking them would deselect their 100 measured defs from every local filtered run while none of them starts a subprocess, shrinking fast-gate coverage with no selection-policy gain (Design decision D2; the reclassification question stays open as `UNK-01`).
- Overlap judgment for `rules/toolchain.md` against the `taudit001` Plan (Step 8b post-Freeze check): sequencing dependency, recorded in `Scope` as a structured `Depends on` bullet; this Plan's Phase 4 reads the section after that rewrite.
- Overlap judgment for `rules/toolchain.md` against the `taudit003` Plan (Step 8b post-Freeze check): compatible. `taudit003` edits the two filter commands at `rules/toolchain.md:98` and `:139` and adds a benchmark step, while this Plan appends a separate `integration`-boundary sentence that replaces no text and shares no symbol or line with it; no ordering constraint follows.
- `pytestmark` is a pure selection change: deselecting the three modules from `-m "not integration"` runs removes 17 subprocess tests from local filtered runs and nothing else; CI coverage is unchanged (`.github/workflows/ci.yml:95` runs unfiltered).
- The two git author name variants (`Masao Sugimoto`, `Masao SUGIMOTO`) are the same author for Bus Factor purposes.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the nine kept-unmarked `tests/integration/` modules should later be reclassified into unit-test directories. | No decision or owner instruction exists for a future move; this Plan records the keep decision only. | Out of scope for this Plan; if a later audit or owner instruction revisits it, file a new Issue per `skills/issue-creator`. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/integration/test_agent_integration.py` | Modify | Low | 2 | High | not applicable (rsynced) |
| `tests/integration/test_mcp_transport_crash.py` | Modify | Low | 0 | High | not applicable (rsynced) |
| `tests/integration/test_production_security_regression.py` | Modify | Low | 1 | High | not applicable (rsynced) |
| `rules/toolchain.md` | Modify | Medium | 21 | High | not applicable (not rsynced) |

## Design
Path B classification rationale: the Plan has four modification-target files (above the Path A 3-file bound) and the change alters the selection policy consumed by `tools/select_cycle_tests.py`, `tools/_validation_gate_toolchain.py`, and `.github/run_cited_adr_tests.py`. Recorded as a change from the provisional classification.

- Design decision D1 (exception record home). Alternatives: `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 1 (known unresolved defects only — an accepted exception is not a defect) or Part 2 (unconfirmed documentation statements — the exception is a decision, not an unconfirmed statement); `rules/toolchain.md` section 6 (the repository's only written marker-boundary policy home: the `repo_scan` boundary note at `:120`, filter commands at `:98` and `:139`). Chosen: `rules/toolchain.md` section 6. Compatibility impact: none at runtime; prose only. This corrects the Issue's Related target files row that listed `governance_03` (Corrected against repository evidence, checked in Step 2).
- Design decision D2 (nine kept-unmarked modules). Measured: zero `subprocess|Popen|multiprocessing` hits and 100 collected defs across the nine modules; keeping them unmarked preserves their presence in every local filtered run. Chosen: keep unmarked, name them in section 6. Rejection cost if later reclassified: covered by `UNK-01`.
- Architecture analysis: the three target modules import only `pytest`, stdlib, test-support modules, and `scripts/` packages (`agent.memory.scoring`, `tests.shared.runtime_tool_factory`); no module imports them; `.importlinter` contracts list `source_modules` over `scripts/` packages only, so no contract covers `tests/` (checked in Step 5). `lint-imports` and the heavier graph tools (`grimp`, `pyan3`, `networkx`, `pydeps`) were not run: a 4-file marker-policy change needs no import-graph computation beyond these searches; the lightweight `rg` fallback was used per `rules/skill-runtime.md` Tool availability guard.
- Dependency graphing (consumer list built with `rg`): marker-filter consumers `tools/select_cycle_tests.py:64`, `tools/_validation_gate_toolchain.py:19`, `.github/run_cited_adr_tests.py:123,:139` all operate on marker names, not per-file populations, so they need no change row; `tools/check_test_taxonomy.py` contains no `integration` handling (empty `rg` result against the existing file, checked in Step 5); exactly four files require changes.
- Historical analysis: 30-day churn per target `2 / 0 / 1 / 21` commits (checked in Step 5); `rules/toolchain.md` is the high-churn row, so its line-number citations carry quoted content; no regression localization was needed (the Issue describes no regression). `git-fame` and `git bisect` not used (no regression, no authorship dispute).
- Operational dependency inspection: N/A: no port, socket, database, or dependency change is planned; `pip-audit` not applicable (no dependency upgrade); `ss` checks not run (no runtime target).
- Consumer scan: N/A: no persisted schema, public API, shared constant, mocked method, or symbol removal; `tools/scan_change_consumers.py` not run.
- Predictable fallout check: module size — not affected: no `scripts/` or `tools/` file gains code (tests and rules files only). Skill size — recorded: `rules/toolchain.md` 11421 B against the 20480 B ceiling, headroom 9059 B; one appended sentence fits (checked in Step 3). Pinned counts — `tests/tools/test_run_tests_isolated.py:253-260` pins the `-m` selection strings (`not integration`, `not production_paths_allowed`, `not repo_scan`) but no marker population count, so not affected; `tools/known_test_failures_baseline.txt` holds 7 entries and names none of the three target modules, so deselection cannot hide a baselined failure (checked in Step 5). Tool inventory — not affected: no `tools/*.py` added or removed. Generated blocks — not affected: `rules/toolchain.md` is not a generated-reference output.
- Validation quality analysis: N/A: no `scripts/` Python target (`rules/toolchain.md` section 7 baseline not run).

## Implementation steps
1. **Phase 1: Mark `tests/integration/test_agent_integration.py`**
   - [ ] Measure this file's subprocess use and collect count at the implementation HEAD and record both in the Execution Status Notes (`REQ-002`; `tests/integration/test_agent_integration.py`)
   - [ ] Add the module-level `pytestmark = pytest.mark.integration` line after the imports (`REQ-001`; `tests/integration/test_agent_integration.py`)
   - [ ] Run `uv run pytest tests/integration/test_agent_integration.py -m integration --collect-only -q` and confirm it collects 3 tests (`AC-6`; `tests/integration/test_agent_integration.py`)
2. **Phase 2: Mark `tests/integration/test_mcp_transport_crash.py`**
   - [ ] Measure this file's subprocess use and collect count at the implementation HEAD and record both in the Execution Status Notes (`REQ-002`; `tests/integration/test_mcp_transport_crash.py`)
   - [ ] Add the module-level `pytestmark = pytest.mark.integration` line after the imports (`REQ-001`; `tests/integration/test_mcp_transport_crash.py`)
   - [ ] Run `uv run pytest tests/integration/test_mcp_transport_crash.py -m integration --collect-only -q` and confirm it collects 5 tests (`AC-6`; `tests/integration/test_mcp_transport_crash.py`)
3. **Phase 3: Mark `tests/integration/test_production_security_regression.py`**
   - [ ] Measure this file's subprocess use and collect count at the implementation HEAD and record both in the Execution Status Notes (`REQ-002`; `tests/integration/test_production_security_regression.py`)
   - [ ] Add the module-level `pytestmark = pytest.mark.integration` line after the imports (`REQ-001`; `tests/integration/test_production_security_regression.py`)
   - [ ] Run `uv run pytest tests/integration/test_production_security_regression.py -m integration --collect-only -q` and confirm it collects 9 tests (`AC-6`; `tests/integration/test_production_security_regression.py`)
4. **Phase 4: Record the exception in `rules/toolchain.md`**
   - [ ] Read `rules/toolchain.md` section 6 after the `taudit001` rewrite has landed and record its current text (`REQ-003`; `rules/toolchain.md`)
   - [ ] Append the `integration`-boundary sentence naming the three marked modules and the nine kept-unmarked modules (`REQ-003`; `rules/toolchain.md`)
   - [ ] Run `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` and confirm the file stays under the 20480 B ceiling (`AC-4`; `rules/toolchain.md`)
5. **Phase 5: Denominators and full-suite verification**
   - [ ] Run `uv run pytest tests/ --collect-only -q` and `uv run pytest tests/ --collect-only -q -m "not integration"` and record the before/after delta (`REQ-004`; `tests/integration/test_agent_integration.py`, `tests/integration/test_mcp_transport_crash.py`, `tests/integration/test_production_security_regression.py`)
   - [ ] Run the filtered full suite and confirm no new failure against `tools/known_test_failures_baseline.txt` (`REQ-005`; `rules/toolchain.md`)
   - [ ] Run `uv run python tools/run_validation_gates.py` and confirm the gates pass (`REQ-005`; `rules/toolchain.md`)
   - [ ] Confirm no `scripts/` or `config/` file changed and record that no `skills/deploy` hand-off is required (`REQ-005`; `rules/toolchain.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/integration/test_agent_integration.py` | Regression (selection) | `uv run pytest tests/integration/test_agent_integration.py -m integration --collect-only -q` | Collects 3 tests instead of deselecting them | Not run for this file at plan time; the sibling file below shows the same unmarked pattern |
| `tests/integration/test_mcp_transport_crash.py` | Regression (selection) | `uv run pytest tests/integration/test_mcp_transport_crash.py -m integration --collect-only -q` | Collects 5 tests instead of deselecting them | `no tests collected (5 deselected)` at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |
| `tests/integration/test_production_security_regression.py` | Regression (selection) | `uv run pytest tests/integration/test_production_security_regression.py -m integration --collect-only -q` | Collects 9 tests instead of deselecting them | Not run for this file at plan time; the sibling file above shows the same unmarked pattern |
| `tests/` denominators | Regression (collect-only) | `uv run pytest tests/ --collect-only -q` and `... -m "not integration"` | Deselected `118 → 135`, filtered collected `20634 → 20617`, total unchanged | `20752 tests collected`; `20634/20752 tests collected (118 deselected)` at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |
| `tests/integration/test_*.py` marker population | Regression (text) | `grep -c 'pytest.mark.integration' tests/integration/test_*.py` | 15 marked files; the three target files non-zero | 12 marked files; the three target files report 0 (checked in Step 2) |
| Filtered full suite | Regression (no new failure) | `uv run python tools/run_tests_isolated.py` (or the `rules/toolchain.md` filtered command) | No new failure against `tools/known_test_failures_baseline.txt` | Not re-run at plan time: a full filtered run exceeds the plan-time budget; the 2026-12-25 audit run measured `20634 passed, 1 skipped` at HEAD `7a3976450` (`docs/test_suite_audit_report.md`); re-measure at implementation HEAD |

## Risks
- **Risk**: adding the marker removes 17 subprocess tests from every local filtered run (`tools/select_cycle_tests.py`, `tools/_validation_gate_toolchain.py`), reducing local coverage → **Mitigation**: CI runs the suite unfiltered (`.github/workflows/ci.yml:95`), the 17 defs are subprocess tests the filtered policy exists to exclude, and `AC-3` pins the exact deselection delta.
- **Risk**: `rules/toolchain.md` section 6 is edited by both this Plan and the open `taudit001` Plan, so prose edits can collide → **Mitigation**: structured `Depends on` bullet sequences this Plan after `taudit001`; Phase 4 re-reads the section's post-`taudit001` text before appending, and the appended sentence replaces nothing.
- **Risk**: `rules/toolchain.md` churns quickly (21 commits in 30 days), so the cited line `:120` may drift before implementation → **Mitigation**: the citations carry quoted content, and the implementation procedure re-locates section 6 by heading before editing (`tools/check_plan_citations.py --drift` reports drift at gate time).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Mark `tests/integration/test_agent_integration.py` | Completed | — | 20261225-114824 |  |
| 2 | Mark `tests/integration/test_mcp_transport_crash.py` | Completed | — | 20261225-114824 |  |
| 3 | Mark `tests/integration/test_production_security_regression.py` | Completed | — | 20261225-114824 |  |
| 4 | Record the exception in `rules/toolchain.md` section 6 | Completed | — | 20261225-114824 |  |
| 5 | Denominators and full-suite verification | Completed | 20261225-114830 | 20261225-114830 | REQ-004 at implementation HEAD: before-marker collect-only filtered denominator 20549/20667 collected, 118 deselected; after-marker 20532/20667 collected, 135 deselected; delta +17 deselected equals the measured 3+5+9 collect counts. Marked modules now 15 of 24 in tests/integration. End-of-batch full filtered suite Pass (run_validation_gates.py --full; diff-cover N/A, no scripts/ change); REQ-005: no scripts/config/pyproject/conftest/CI change (git status shows only the three test files, rules/toolchain.md and workitem files) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-102243_01_tests_integration_test_agent_integration.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261225-102243_02_tests_integration_test_mcp_transport_crash.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261225-102243_03_tests_integration_test_production_security_regression.py.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261225-102243_04_rules_toolchain.md.md | 4,5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-072351_integmark001_tests-integration-marker-consistency.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-090535
- **Evidence revision**: daebd8cdcb0e3063cbf72c5e401afc84f51b0c05
- **Related target files**: `tests/integration/test_agent_integration.py`, `tests/integration/test_mcp_transport_crash.py`, `tests/integration/test_production_security_regression.py`, `rules/toolchain.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes bullet 2; Background per-file subprocess counts | `tests/integration/test_agent_integration.py` | 1, 5 | AC-1, AC-2, AC-6 | `tests/integration/test_agent_integration.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes bullet 1; AI Implementation Instruction | `tests/integration/test_agent_integration.py` | 1, 5 | AC-1, AC-2, AC-6 | `tests/integration/test_agent_integration.py` | Explicit in issue |
| REQ-001 | Required Changes bullet 2; Background per-file subprocess counts | `tests/integration/test_mcp_transport_crash.py` | 2, 5 | AC-1, AC-2, AC-6 | `tests/integration/test_mcp_transport_crash.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes bullet 1; AI Implementation Instruction | `tests/integration/test_mcp_transport_crash.py` | 2, 5 | AC-1, AC-2, AC-6 | `tests/integration/test_mcp_transport_crash.py` | Explicit in issue |
| REQ-001 | Required Changes bullet 2; Background per-file subprocess counts | `tests/integration/test_production_security_regression.py` | 3, 5 | AC-1, AC-2, AC-6 | `tests/integration/test_production_security_regression.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes bullet 1; AI Implementation Instruction | `tests/integration/test_production_security_regression.py` | 3, 5 | AC-1, AC-2, AC-6 | `tests/integration/test_production_security_regression.py` | Explicit in issue |
| REQ-003 | Required Changes bullet 3; Constraints bullet 2 | `rules/toolchain.md` | 4, 5 | AC-4 | `tests/tools/test_run_tests_isolated.py` | Explicit in issue |
| REQ-004 | Required Changes bullet 4; Acceptance Criteria | N/A: verification only, no file row | 5 | AC-3 | Validation plan tests/ denominators row | Explicit in issue |
| REQ-005 | Constraints bullets 1 and 3 | N/A: verification only, no file row | 5 | AC-5 | Validation plan Filtered full suite row | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-102243 -->
