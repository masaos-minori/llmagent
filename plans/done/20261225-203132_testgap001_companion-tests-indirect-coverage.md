## Goal
- Give each of the 11 `scripts/` modules that today are exercised only through parent tests a same-named companion test module that imports it directly and pins its public boundary, so renames and local behavior changes are caught at the module itself.

## Priority
Medium

## Scope
- **In-Scope**: 11 new companion test modules under `tests/agent/commands/`, `tests/agent/services/`, `tests/agent/`, `tests/mcp_servers/`, `tests/mcp_servers/github/`, `tests/shared/`; taxonomy markers (`characterization`/`contract`) on each new module; mutation proofs for the two dedup-layer companions; domain-suite, full-suite, taxonomy, and coverage re-runs.
- **Out-of-Scope**: any change to the 11 `scripts/` modules (read-only; a suspected defect is reported as a finding, not fixed); adding `tools/` to coverage measurement (owned by the toolcov002 Issue); consolidating duplicated tests (owned by the testdup001 Plan); `tests/integration/` changes.
- **Dependencies**: N/A: none. The toolcov001 precedent is archived in `plans/done/` and needs no ordering (checked in Step 1b: no active Plan references this Issue).

## Background
Found by the 2026-12-25 whole-suite analysis (import/patch-string/subprocess-name mapping of all 790 test files against the 457 `scripts/` modules, cross-checked with the `coverage.xml` of the `run_validation_gates.py --full` run of 2026-12-25). All of these modules show high line coverage because parent tests execute them, yet no test file references them (Explicit in code, confidence High):

- `agent/commands/cmd_config_display.py`, `agent/commands/cmd_config_stats.py`, `agent/commands/mixin_base.py` — 100% coverage only via `cmd_config` and command-dispatch tests.
- `agent/services/mcp_tool_discovery_fetch.py` (348 lines, 11 public defs) — 100% only via `mcp_tool_discovery_registry` tests.
- `agent/tool_call_identity.py` — 100% only via `tool_runner` / `tool_state_rows` tests.
- `mcp_servers/dedup_gate.py` — 95% (124/131 lines; uncovered 116, 420, 426, 447, 448, 451, 452) via `dispatch.py` tests.
- `shared/mcp_dedup_claim.py` — 94% (94/100; uncovered 93, 94, 95, 146, 147, 148) via `mcp_dedup_ledger` tests.
- `mcp_servers/github/github_service_file.py`, `github_service_issues.py`, `github_service_pull_requests.py`, `github_service_repository.py` — 100% only via the composed `github_service` tests.

The companion-test pattern is established in this repository (`taudit001`, `taudit002`, and the tools-side `toolcov001`).

Verification update (re-verified in this cycle's Step 2 against the same `coverage.xml`, run 2026-12-25 16:27, 466 classes; corrected numbers supersede the Issue's Background):

- The zero-reference claim holds for all 11 modules: a stem scan over all test files finds 0 hits for `cmd_config_display`, `cmd_config_stats`, `mixin_base`, `mcp_tool_discovery_fetch`, `tool_call_identity`, `dedup_gate`, `mcp_dedup_claim`, `github_service_file`, `github_service_issues`, `github_service_pull_requests`, `github_service_repository` (checked in Step 2).
- Refuted: the partial-coverage and uncovered-line claims. In the cited `coverage.xml`, `mcp_servers/dedup_gate.py` measures 131/131 statements (100%, no missing lines) and `shared/mcp_dedup_claim.py` 100/100 (100%); the Issue's "uncovered 116, 420, 426, 447-448, 451-452" and "93-95, 146-148" match nothing (the `dedup_gate` numbers are partly beyond its 131-statement span), and the file records no branch data (`branch-rate="0"`). All 11 modules are 100% line-covered with zero missing lines (checked in Step 2).
- Refuted: `mcp_tool_discovery_fetch.py` has 348 lines and 11 defs, but all 11 defs are private (`_`-prefixed); its public surface is the `ValidatedToolEntry` class. Coverage measures it at 130 statements, 100% (checked in Step 2).
- No `scripts/` module listed here changed since the coverage run (`git log --since 2026-12-25 16:00` on the 11 paths returns nothing), so the coverage figures remain current (checked in Step 2).
- Precedent files exist: `issues/done/20261225-072843_toolcov001_four-untested-tools-lack.md` and `plans/done/20261225-095249_toolcov001_four-untested-tools-lack.md` (checked in Step 2); the same-named-companion idiom and mutation-proof practice come from that Plan.

## Problem
With no direct pin, a rename or a local behavior change in these modules is caught indirectly, if at all. Coverage percentage is not a pin: all 11 modules are 100% line-covered through parent tests, yet zero test files name them, so the module-level contract has no owner test.

## Reason for Change
The config display/stats output and the dedup layers are actively changing surfaces; the direct-reference scan just located the exact gap — recording the pins now is cheap, later is not. (Correction: the Issue's "located the exact uncovered branches" is refuted above; the gap is the absent direct pins, not measured uncovered lines.)

## Implementation Intent
One companion test module per `scripts/` module, named `test_<module stem>.py` in the mirrored test directory (the `toolcov001` same-name idiom), importing the module in-process and pinning its public boundary: display/stats output shape for the `cmd_config_*` commands, the mixin contract for `mixin_base`, the fetch/registry interaction for `mcp_tool_discovery_fetch`, identity derivation for `tool_call_identity`, the gate decision branches of `dedup_gate`, claim acquisition/failure semantics of `mcp_dedup_claim`, and each `github_service_*` mixin's tool surface. Default marker `characterization`; `contract` only where a requirement citation exists (e.g. `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` for `dedup_gate`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` for `mcp_dedup_claim`). Mutation-proof at least the two dedup companions per the `toolcov001` precedent. No production file changes.

## Requirements
- `REQ-001`: Add `tests/mcp_servers/test_dedup_gate.py` importing `scripts/mcp_servers/dedup_gate.py` directly and pinning the gate decision branches (allow/deny/refusal paths around the code regions the Issue named), with a mutation proof recorded in Execution Status.
- `REQ-002`: Add `tests/shared/test_mcp_dedup_claim.py` importing `scripts/shared/mcp_dedup_claim.py` directly and pinning claim acquisition, contention, and failure semantics (the regions the Issue named), with a mutation proof recorded in Execution Status.
- `REQ-003`: Add `tests/agent/commands/test_cmd_config_display.py` and `tests/agent/commands/test_cmd_config_stats.py` pinning each command's display/stats output shape through its public entry point.
- `REQ-004`: Add `tests/agent/commands/test_mixin_base.py` pinning the `mixin_base` contract that the command mixins depend on.
- `REQ-005`: Add `tests/agent/services/test_mcp_tool_discovery_fetch.py` pinning `ValidatedToolEntry` and the fetch path the registry drives.
- `REQ-006`: Add `tests/agent/test_tool_call_identity.py` pinning identity derivation inputs/outputs.
- `REQ-007`: Add `tests/mcp_servers/github/test_github_service_file.py`, `test_github_service_issues.py`, `test_github_service_pull_requests.py`, `test_github_service_repository.py` pinning each mixin's exposed tool surface.
- `REQ-008`: Every new module carries a taxonomy marker in `pytestmark` — `characterization` by default, `contract` only with a requirement citation — because `tests/agent` and `tests/shared` are classified areas where an unmarked new module is a finding; `tools/check_test_taxonomy.py` stays clean.
- `REQ-009`: The domain suites, full suite, taxonomy gate, and a fresh coverage run stay green with no per-module coverage regression for the 11 modules.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/test_dedup_gate.py` | Create companion test module | Zero test references to `dedup_gate`; exercised only via `dispatch.py` tests | `REQ-001` / `AC-1`, `AC-2` | 0 stem hits in tests (checked in Step 2); 131/131 statements 100% in `coverage.xml` (checked in Step 2) | `itself` | Verified |
| `tests/shared/test_mcp_dedup_claim.py` | Create companion test module | Zero test references to `mcp_dedup_claim`; exercised only via `mcp_dedup_ledger` tests | `REQ-002` / `AC-1`, `AC-2` | 0 stem hits (checked in Step 2); 100/100 statements 100% in `coverage.xml` (checked in Step 2) | `itself` | Verified |
| `tests/agent/commands/test_cmd_config_display.py` | Create companion test module | Zero test references; exercised only via `cmd_config` tests | `REQ-003` / `AC-1` | 0 stem hits (checked in Step 2); 93/93 statements 100% (checked in Step 2) | `itself` | Verified |
| `tests/agent/commands/test_cmd_config_stats.py` | Create companion test module | Zero test references; exercised only via `cmd_config` tests | `REQ-003` / `AC-1` | 0 stem hits (checked in Step 2); 71/71 statements 100% (checked in Step 2) | `itself` | Verified |
| `tests/agent/commands/test_mixin_base.py` | Create companion test module | Zero test references; mixin contract unpinned | `REQ-004` / `AC-1` | 0 stem hits (checked in Step 2); 6/6 statements 100% (checked in Step 2) | `itself` | Verified |
| `tests/agent/services/test_mcp_tool_discovery_fetch.py` | Create companion test module | Zero test references; exercised only via registry tests | `REQ-005` / `AC-1` | 0 stem hits (checked in Step 2); 348-line module, 130 statements 100%, public surface `ValidatedToolEntry` (checked in Step 2) | `itself` | Verified |
| `tests/agent/test_tool_call_identity.py` | Create companion test module | Zero test references; exercised only via `tool_runner` / `tool_state_rows` tests | `REQ-006` / `AC-1` | 0 stem hits (checked in Step 2); 11/11 statements 100% (checked in Step 2) | `itself` | Verified |
| `tests/mcp_servers/github/test_github_service_file.py` | Create companion test module | Zero test references to the mixin; exercised only via composed `github_service` tests | `REQ-007` / `AC-1` | 0 stem hits (checked in Step 2); 78/78 statements 100% (checked in Step 2) | `itself` | Verified |
| `tests/mcp_servers/github/test_github_service_issues.py` | Create companion test module | Same indirect-only coverage pattern | `REQ-007` / `AC-1` | 0 stem hits (checked in Step 2); 49/49 statements 100% (checked in Step 2) | `itself` | Verified |
| `tests/mcp_servers/github/test_github_service_pull_requests.py` | Create companion test module | Same indirect-only coverage pattern | `REQ-007` / `AC-1` | 0 stem hits (checked in Step 2); 83/83 statements 100% (checked in Step 2) | `itself` | Verified |
| `tests/mcp_servers/github/test_github_service_repository.py` | Create companion test module | Same indirect-only coverage pattern | `REQ-007` / `AC-1` | 0 stem hits (checked in Step 2); 55/55 statements 100% (checked in Step 2) | `itself` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/dedup_gate.py` | Module under pin; gate decision regions and public API | `tests/mcp_servers/test_dedup_gate.py`, `REQ-001` |
| `scripts/shared/mcp_dedup_claim.py` | Module under pin; claim/failure semantics | `tests/shared/test_mcp_dedup_claim.py`, `REQ-002` |
| `scripts/agent/commands/cmd_config.py` | Parent that composes the display/stats commands; shows the public entry the companion pins | `REQ-003` |
| `scripts/agent/commands/mixin_base.py` | Mixin contract under pin | `tests/agent/commands/test_mixin_base.py`, `REQ-004` |
| `scripts/agent/services/mcp_tool_discovery_registry.py` | Registry that drives the fetch module; defines the interaction boundary | `tests/agent/services/test_mcp_tool_discovery_fetch.py`, `REQ-005` |
| `scripts/agent/tool_call_identity.py` | Identity derivation under pin | `tests/agent/test_tool_call_identity.py`, `REQ-006` |
| `scripts/mcp_servers/github/github_service.py` | Composition point of the four mixins | `REQ-007` |
| `tests/agent/commands/test_agent_cmd_config.py` | Existing parent test; fixture and naming convention to mirror | `REQ-003` |
| `tests/mcp_servers/test_mcp_dispatch.py` | Existing parent test exercising `dedup_gate` | `REQ-001` |
| `tests/shared/test_mcp_dedup.py` | Existing test for the sibling dedup ledger module | `REQ-002` |
| `tests/mcp_servers/github/test_github_mcp_service.py` | Existing composed github test | `REQ-007` |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Requirement source that can justify a `contract` marker for `dedup_gate` pins | `REQ-001`, `REQ-008` |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Requirement source for `mcp_dedup_claim` semantics | `REQ-002`, `REQ-008` |
| `plans/done/20261225-095249_toolcov001_four-untested-tools-lack.md` | Companion-module and mutation-proof precedent | `REQ-001`, `REQ-002` |
| `tools/check_test_taxonomy.py` | Marker rules the new modules must satisfy | `REQ-008` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-007`): after implementation, a stem scan (`rg -l "<module stem>" tests/`) returns at least one hit for each of the 11 module stems named in Background; each hit is the same-named companion in the mirrored test directory. (At plan time all 11 stems return 0 hits — the detector fails before the fix, as required.)
- `AC-2` (`REQ-001`, `REQ-002`): each dedup companion includes pins of the gate-decision and claim/failure regions the Issue names, each verified by one mutation run that fails the matching defs, reverted afterwards, recorded in Execution Status Notes.
- `AC-3` (`REQ-008`): `uv run python tools/check_test_taxonomy.py` prints `test taxonomy: no findings` with the 11 new modules present; every `tests/agent/**` and `tests/shared/` new module carries exactly one `pytestmark` kind; no `contract` module lacks a citation.
- `AC-4` (`REQ-009`): `uv run pytest tests/agent/commands tests/agent/services tests/mcp_servers/github tests/shared -q` and the full `uv run pytest -q` show no new failure against the plan-time baselines; a fresh `--cov` run leaves every one of the 11 modules at 100% line coverage.

## Tests
- The 11 new companion modules are the tests; each design branch they pin is one pinned case: allow/deny/refusal per gate decision (`REQ-001`), claim acquire/contend/fail (`REQ-002`), display and stats output shapes (`REQ-003`), mixin registration contract (`REQ-004`), fetch validation and `ValidatedToolEntry` construction (`REQ-005`), identity derivation equality/difference cases (`REQ-006`), per-mixin tool-surface inventory (`REQ-007`).
- Mutation proofs for `REQ-001`/`REQ-002` per the `toolcov001` precedent: perturb the pinned branch in the module, confirm the companion fails, revert.

## Documentation Impact
N/A: no `docs/` change required — the pins live in tests and the audit report has no finding row for this scripts-module gap (its F-004 row covers `tools/` only, checked in Step 3).

## Assumptions
- Owner decision from the Issue's Unresolved Questions is proceeded with the recommended option per this cycle's instruction: all 11 modules get companions rather than declaring the `cmd_config_*` pair covered-by-parent; the dedup pair is implemented first (falsifiable: owner can later replace a companion with a `no test: <reason>` triage row).
- The same-named-companion convention (`test_<module stem>.py` in the mirrored directory) applies, per the `toolcov001` precedent; all 11 target filenames are collision-free (checked in Step 3).
- `scripts/` module contents are unchanged since the 16:27 coverage run, so its per-module statement counts are the current evidence (checked in Step 2).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which exact assertion set best pins the `dedup_gate` gate decisions and `mcp_dedup_claim` failure semantics named by the Issue (the Issue's line numbers are refuted, so the regions must be re-identified in current source) | Per-branch reading of `scripts/mcp_servers/dedup_gate.py` and `scripts/shared/mcp_dedup_claim.py` | Phase 1 step: read the two modules, enumerate decision branches, pin each with one case; report any branch whose behavior looks wrong instead of pinning it | False |
| UNK-02 | Whether owner prefers `contract` markers (cited to `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` / `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`) or `characterization` for the two dedup companions | Owner preference; the doc rows' status as requirement sources | Proceed with `characterization` where the pin only records observed output, `contract` only where a doc row states the required behavior; each new module's `Repository Evidence` records the chosen basis | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/test_dedup_gate.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/shared/test_mcp_dedup_claim.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_config_display.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_config_stats.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/commands/test_mixin_base.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/services/test_mcp_tool_discovery_fetch.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/test_tool_call_identity.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/mcp_servers/github/test_github_service_file.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/mcp_servers/github/test_github_service_issues.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/mcp_servers/github/test_github_service_pull_requests.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/mcp_servers/github/test_github_service_repository.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |

## Design
- Architecture: each companion imports its `scripts/` module in-process (module-namespace import, the idiom established by in-process companions such as `tests/tools/test_check_adr_preservation.py`) and pins the public boundary; no subprocess harness is needed because these are library modules, not CLI tools. New test files add no `scripts/`/`tools/` code, so the import-layer contract and module-size gate are untouched.
- Order: dedup pair first (`dedup_gate`, `mcp_dedup_claim`) — they are the two modules whose parent tests exercise but never name them and whose docs state required behavior; then agent-side modules; then the four github mixins last (their composed test file already pins most surface, so the companions stay thin).
- Marker policy (`REQ-008`): `tests/agent` and `tests/agent/commands`, `tests/agent/services`, `tests/shared` are classified areas where an unmarked new module is an unclassified-module finding (`tools/check_test_taxonomy.py:18-19`, checked in Step 3); `tests/mcp_servers/**` is unclassified but gets markers for consistency. `characterization` is the default; `contract` only with a requirement citation to a doc row stating the behavior (candidates: `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, checked in Step 3).
- Predictable fallout check (results):
  - Module size gate: not affected — no `scripts/` or `tools/` file gains code; `ALL OK` baseline recorded in Step 5.
  - Taxonomy: the 11 new modules are a direct hit on the classified-area rule; handled as `REQ-008`, not as post-hoc fallout; no baseline entry needed when markers are present.
  - Known-failure baseline: not affected — `tools/known_test_failures_baseline.txt` contains none of the 11 module names (checked in Step 3).
  - Pinned counts / doc pins: not affected — the 11 modules' names appear in `docs/` reference tables (e.g. `docs/23_agent/agent_14_reference-api-subpackages-generated.md`) as source-side references only; no test-count or inventory pin (checked in Step 3).
  - Consumer scan: no file consumes test modules; new companions cannot break existing importers (checked in Step 3).
- Historical analysis: `tools/fill_affected_areas.py` fills `Churn (30d)`/`Bus Factor` (all 11 targets are new files, `N/A (new)`; checked in Step 5); the 11 `scripts/` modules recorded zero commits since the coverage run (checked in Step 2), so no churn hotspot ordering adjustment applies.
- Operational dependency inspection: N/A — no dependency additions; companion imports are already-installed packages (`pytest` only expected).

## Implementation steps
1. **Phase 1: Dedup-layer companions (priority pair)**
   - [ ] Add `tests/mcp_servers/test_dedup_gate.py` pinning each gate decision branch of `scripts/mcp_servers/dedup_gate.py` after enumerating them (marker per UNK-02), run `uv run pytest tests/mcp_servers -q` (`REQ-001`)
   - [ ] Add `tests/shared/test_mcp_dedup_claim.py` pinning the claim/failure semantics of `scripts/shared/mcp_dedup_claim.py` after enumerating them, run `uv run pytest tests/shared -q` (`REQ-002`)
   - [ ] Mutation-proof each dedup companion (perturb the pinned branch, confirm failure, revert), record in Execution Status Notes (`REQ-001`, `REQ-002`)
2. **Phase 2: Agent-side companions**
   - [ ] Add `tests/agent/commands/test_cmd_config_display.py`, `tests/agent/commands/test_cmd_config_stats.py`, `tests/agent/commands/test_mixin_base.py` pinning output shapes and the mixin contract, run `uv run pytest tests/agent/commands -q` (`REQ-003`, `REQ-004`)
   - [ ] Add `tests/agent/services/test_mcp_tool_discovery_fetch.py` pinning `ValidatedToolEntry` and the fetch path, run `uv run pytest tests/agent/services -q` (`REQ-005`)
   - [ ] Add `tests/agent/test_tool_call_identity.py` pinning identity derivation, run `uv run pytest tests/agent -q` (`REQ-006`)
3. **Phase 3: Github mixin companions & verification**
   - [ ] Add `tests/mcp_servers/github/test_github_service_file.py`, `tests/mcp_servers/github/test_github_service_issues.py`, `tests/mcp_servers/github/test_github_service_pull_requests.py`, `tests/mcp_servers/github/test_github_service_repository.py` pinning each mixin's tool surface, run `uv run pytest tests/mcp_servers/github -q` (`REQ-007`)
   - [ ] Run the taxonomy check, the domain suites, the full suite against the known-failure baseline, and a fresh `--cov` run confirming no coverage regression on the 11 modules; no `scripts/`/`config/` change exists, so no deploy step applies, verified via `uv run python tools/run_validation_gates.py` (`REQ-008`, `REQ-009`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| The 11 new companion modules | Unit | `uv run pytest tests/mcp_servers tests/shared tests/agent/commands tests/agent/services tests/agent tests/mcp_servers/github -q` | All pass | 4077 passed in 75.75 s for `tests/agent/commands tests/agent/services tests/mcp_servers/github tests/shared` (2026-12-25 targeted run at plan time) |
| Whole suite | Integration | `uv run pytest -q` | No new failure against `tools/known_test_failures_baseline.txt` | 20850 passed, 12 skipped in 1191.64 s (2026-12-25 full run at plan time; baseline holds no entry for these modules) |
| Direct-reference detector | Static check | `rg -l "<module stem>" tests/` per module stem | ≥1 hit per stem after implementation | 0 hits for all 11 stems (checked in Step 2) — the detector fails before the fix |
| Taxonomy of new modules | Static check | `uv run python tools/check_test_taxonomy.py` | `test taxonomy: no findings` | `test taxonomy: no findings` (2026-12-25) |
| Module size gate (regression guard) | Static check | `uv run python tools/check_module_size.py` | `ALL OK` unchanged | `ALL OK - every scripts/ module is at most 32768 B.` (2026-12-25) |
| Coverage of the 11 modules | Coverage run | `uv run python tools/run_validation_gates.py --full` coverage section, then `coverage.xml` class rows | Each module ≥ plan-time statement coverage (all currently 100%) | `coverage.xml` 2026-12-25 16:27: 11/11 modules at 100% (statement counts in Background) |

## Risks
- **Risk**: a companion exposes a suspected defect in a pinned branch (e.g. an unreachable or contradictory gate branch) → **Mitigation**: per the Issue's constraint, report it as a finding (candidate follow-up Issue) instead of editing production code; pin only the measured current behavior as `characterization` until triaged.
- **Risk**: companions over-pin implementation detail and freeze future refactors → **Mitigation**: pin only the public boundary (module docstring contracts and doc-cited behaviors); `characterization` markers make replaceability explicit, mirroring the `toolcov001` companion style.
- **Risk**: new modules in classified areas trip `unclassified-module` or `contract-without-citation` findings → **Mitigation**: `REQ-008` markers decided per module at write time; taxonomy gate run after each phase.
- **Risk**: a companion accidentally touches real `/opt/llm` production paths (dedup ledger and config commands have production-facing defaults) → **Mitigation**: fixture-built `tmp_path` roots and monkeypatched config loaders only; no `production_paths_allowed` marker; per-module suite run after each step catches leakage.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Dedup-layer companions + mutation proofs | Completed | — | 20261226-040532 | Phase 1 |
| 2 | Agent-side companions | Completed | — | 20261226-040532 | Phase 2 |
| 3 | Github mixin companions & verification runs | Completed | — | 20261226-040532 | Phase 3 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-233655_01_tests_mcp_servers_test_dedup_gate.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-233655_02_tests_shared_test_mcp_dedup_claim.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-233655_03_tests_agent_commands_test_cmd_config_display.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-233655_04_tests_agent_commands_test_cmd_config_stats.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-233655_05_tests_agent_commands_test_mixin_base.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-233655_06_tests_agent_services_test_mcp_tool_discovery_fetch.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-233655_07_tests_agent_test_tool_call_identity.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-233655_08_tests_mcp_servers_github_test_github_service_file.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-233655_09_tests_mcp_servers_github_test_github_service_issues.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-233655_10_tests_mcp_servers_github_test_github_service_pull_requests.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-233655_11_tests_mcp_servers_github_test_github_service_repository.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-194708_testgap001_companion-tests-indirect-coverage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25 20:31
- **Evidence revision**: c8da4c121a4cde5e7052ee0f775a40045579324a
- **Related target files**: `tests/mcp_servers/test_dedup_gate.py`, `tests/shared/test_mcp_dedup_claim.py`, `tests/agent/commands/test_cmd_config_display.py`, `tests/agent/commands/test_cmd_config_stats.py`, `tests/agent/commands/test_mixin_base.py`, `tests/agent/services/test_mcp_tool_discovery_fetch.py`, `tests/agent/test_tool_call_identity.py`, `tests/mcp_servers/github/test_github_service_file.py`, `tests/mcp_servers/github/test_github_service_issues.py`, `tests/mcp_servers/github/test_github_service_pull_requests.py`, `tests/mcp_servers/github/test_github_service_repository.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background (bullet 4, corrected in this Plan); Required Changes | `tests/mcp_servers/test_dedup_gate.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_dedup_gate.py` | Explicit in issue |
| REQ-002 | Background (bullet 5, corrected in this Plan); Required Changes | `tests/shared/test_mcp_dedup_claim.py` | 1 | AC-1, AC-2 | `tests/shared/test_mcp_dedup_claim.py` | Explicit in issue |
| REQ-003 | Background (bullet 1); Required Changes | `tests/agent/commands/test_cmd_config_display.py` | 2 | AC-1 | `tests/agent/commands/test_cmd_config_display.py` | Explicit in issue |
| REQ-003 | Background (bullet 1); Required Changes | `tests/agent/commands/test_cmd_config_stats.py` | 2 | AC-1 | `tests/agent/commands/test_cmd_config_stats.py` | Explicit in issue |
| REQ-004 | Background (bullet 1); Required Changes | `tests/agent/commands/test_mixin_base.py` | 2 | AC-1 | `tests/agent/commands/test_mixin_base.py` | Explicit in issue |
| REQ-005 | Background (bullet 2, corrected in this Plan); Required Changes | `tests/agent/services/test_mcp_tool_discovery_fetch.py` | 2 | AC-1 | `tests/agent/services/test_mcp_tool_discovery_fetch.py` | Explicit in issue |
| REQ-006 | Background (bullet 3); Required Changes | `tests/agent/test_tool_call_identity.py` | 2 | AC-1 | `tests/agent/test_tool_call_identity.py` | Explicit in issue |
| REQ-007 | Background (bullet 6); Required Changes | `tests/mcp_servers/github/test_github_service_file.py` | 3 | AC-1 | `tests/mcp_servers/github/test_github_service_file.py` | Explicit in issue |
| REQ-007 | Background (bullet 6); Required Changes | `tests/mcp_servers/github/test_github_service_issues.py` | 3 | AC-1 | `tests/mcp_servers/github/test_github_service_issues.py` | Explicit in issue |
| REQ-007 | Background (bullet 6); Required Changes | `tests/mcp_servers/github/test_github_service_pull_requests.py` | 3 | AC-1 | `tests/mcp_servers/github/test_github_service_pull_requests.py` | Explicit in issue |
| REQ-007 | Background (bullet 6); Required Changes | `tests/mcp_servers/github/test_github_service_repository.py` | 3 | AC-1 | `tests/mcp_servers/github/test_github_service_repository.py` | Explicit in issue |
| REQ-008 | Required Changes (third bullet); Constraints | N/A: verification only, no file row | 3 | AC-3 | tools/check_test_taxonomy.py | Explicit in issue |
| REQ-009 | Acceptance Criteria (third bullet); Testing Expectations | N/A: verification only, no file row | 3 | AC-4 | domain suites; uv run pytest -q; coverage.xml class rows | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-233655 -->
