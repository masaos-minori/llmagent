---
title: "Test Audit Report — Test Harness and Config Test Modules"
area: overview
tags:
  - test-audit
  - test-quality
  - test-harness
  - coverage
related:
  - governance_04_documentation-checks.md
  - governance_01_documentation-policy.md
status: draft
class: Note
---

# Test Audit Report — Test Harness and Config Test Modules

## 1. Overall Findings

- Audited revision: `7b09b5caf`; working tree modified (25 paths, including `tests/rag/ingestion/`, `scripts/rag/ingestion/`, `plans/`, `implementations/`).
- Amended 2026-12-25: `F-002`, `T-002`, and `TC-003` were re-measured at HEAD `9d31185f6` and updated to the implemented state; every other finding is unchanged and was not re-examined.
- Scope of this pass: the test-harness execution and isolation mechanisms (`tests/conftest.py`, `tests/test_production_isolation.py`, `tools/check_conftest_integrity.py`, `tools/check_test_taxonomy.py`) and the config test modules (`tests/shared/`, `tests/db/test_db_config.py`), plus the crawler network-policy test files. The whole suite was not re-run in this pass.
- No test failed in any command run in this pass. The single flaky failure recorded in earlier session notes could not be reproduced and is withdrawn (see # 9).
- Strongest area: the config modules measure 100% line coverage from their own test modules (`scripts/shared/config_loader.py`, `scripts/shared/config_field_types.py`), and the production-isolation mechanism carries 26 pins including the xdist worker root and the session fingerprint.
- Weakest area: the guard that exists to catch silent harness regressions does not cover two of the six autouse fixtures it names as required (F-001), and, at the audited revision, three pins carried an unconditional skip (F-002; implemented on 2026-12-10, see the amendment above).
- The documented execution policy is parallel execution with `-n logical` and one isolation root per worker; serial mode is reserved for flaky investigation and mutation runs (`rules/toolchain.md`, section 6). No documented rule requires a per-module isolation fixture beyond what `tests/conftest.py` centralizes.

## 2. Executed Tests / Validation Commands

- `uv run pytest tests/shared tests/db/test_db_config.py tests/rag/test_config_resolution.py -q -m "not repo_scan" --cov=scripts/shared --cov-report=term-missing` — purpose: measure coverage of the config test modules. Result: Pass. 1943-item directory run plus the two files, `TOTAL 4352 statements / 169 missing (96%)`; `config_loader.py` 100%, `config_field_types.py` 100%, `config_errors.py` 90% (line 56 missing).
- `uv run coverage run --source=scripts/shared -m pytest tests/shared/test_config_loader.py -q`, and the same run over `tests/shared/test_config_loader.py tests/shared/test_config_field_types.py tests/db/test_db_config.py` — purpose: measure `scripts/shared/config_errors.py` against the module that references it and against the config test set. Result: 90% in both, line 56 missing (`ConfigLoadError`'s `cause is None` path); no test module named for `config_errors.py` exists. The earlier 60% figure (lines 51-57) came from a run against that nonexistent module and is withdrawn.
- `uv run pytest tests/shared -n logical -q` (three runs) — purpose: check order dependency and parallel safety in the config test modules. Result: Pass, 1943 passed in each of three runs; no flakiness observed.
- `uv run pytest tests/mcp_servers/test_config_isolation_import.py tests/tools/test_check_adr_reference.py tests/shared/test_config_loader.py tests/agent/test_context.py tests/mcp_servers/test_posture_gate_start_path.py tests/mcp_servers/test_mcp_launcher.py -p no:xdist -q` — purpose: test cross-file leakage of `ConfigLoader` class-level state. Result: Pass (157 passed, 1 skipped). No leakage: `tests/conftest.py:518` centralizes the reset.
- `uv run python tools/check_conftest_integrity.py` — purpose: harness guard. Result: Pass (`No findings`), but the manifest it reads is incomplete (F-001).
- `uv run pytest tests/shared/test_config_loader.py tests/shared/test_shared_settings.py -n logical -q` — purpose: reproduce the failure recorded in the earlier session notes. Result: Not available — `tests/shared/test_shared_settings.py` does not exist.
- Not executed in this pass: the full-suite run, the diff-cover run, the pre-commit gate, bandit, ruff, mypy, and the import-contract check. Their documented commands are `rules/toolchain.md` sections 2-8.

## 3. Existing Test Failures

- None observed in this pass. The failure recorded in the earlier session notes (`tests/shared/test_config_loader.py:321`, five pins, attributed to shared settings state) is withdrawn: the cited companion file does not exist, line 321 is a JSON-parser pin, and three runs of the plausible pair (`test_config_field_types.py` + `test_config_loader.py`) under `-n logical` passed. Cause: an unverified session note, not an observed failure.

## 4. Missing or Inconsistent Test Cases

- **F-001** / harness-guard coverage gap / `tools/check_conftest_integrity.py` / the checker's `REQUIRED_AUTOUSE_FIXTURES` manifest (lines 66-71) names four fixtures, while `tests/conftest.py` defines six autouse fixtures. `_reset_db_write_gate` (`tests/conftest.py:399`) and `_reset_config_loader_state` (`tests/conftest.py:518`) are not in the manifest, so removing or de-autousing either one produces no finding, which is the exact failure class the tool exists to catch (its docstring, lines 28-34). Uncovered risk: silent harness regression, the incident class that produced about 130 order-dependent failures in the motivating incident. Evidence: the manifest block, the fixture definitions, and a clean `No findings` run. Coverage figure: not measured (the tool is a checker, not a measured module). Confirmed.
- **F-002** / test-to-documentation mismatch / `tests/agent/test_startup_memory_failures.py` / at the audited revision two pins carried an unconditional `@pytest.mark.skip` with reason `Feature not implemented: memory_embed_dim validation` (lines 102, 115), while `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:52` states that embedding dimension mismatches are treated as startup failures. The audit recorded that no implementation existed (`memory_embed_dim` appeared in no file under `scripts/`, `config/`, or `docs/`, and `embedding_dimensions` nowhere in `scripts/`) and that the class docstring cited the document with an ellipsis, which is not a resolvable path. Uncovered risk: a documented data-corruption protection (startup failure before vector search) has no live verification. `tools/check_adr_invariant_matrix.py` reports a skip-family marker only on a test node cited by an invariant-matrix row when that row records no `Exception: <id>` reference (lines 106 and 243-256), so neither this module nor `tests/agent/test_context.py` produces a finding; `tools/check_test_taxonomy.py` had no skip rule at that revision. The audit recorded a third unconditional skip in `tests/agent/test_context.py:22`, a `skipif` with a literal true condition and the reason "Requires real `config/agent.toml`", also outside the matrix. Matches at `tests/tools/test_check_adr_invariant_matrix.py:615,620` and `tests/tools/test_run_cited_adr_tests.py:149` are string literals holding module source used as checker input, not markers on real tests, so they are not counted. Coverage figure: not measured. Confirmed (audit). **Implemented on 2026-12-10** (commit `0191819d7`; re-measured at HEAD `9d31185f6` on 2026-12-25): `config/agent.toml` sets `memory_embed_dim` (line 152); `scripts/agent/startup_validation.py` `_check_embedding_dimensions` (line 152) is called from `check_services()` (line 336) with source `embedding_dimensions`; `tests/agent/test_startup_memory_failures.py` carries no skip marker and its class docstring cites the full document path (line 93); the `tests/agent/test_context.py` decorator is now the conditional `skipif` at line 28; and `tools/check_test_taxonomy.py` has the `unconditional-skip` rule (line 27).
- **F-003** / duplicated test scaffolding / `tests/conftest.py` and the crawler test files / the root conftest has no resolver or transport stub: it defines six autouse fixtures (F-001) and three named non-autouse fixtures (`firejail_on_path`, `isolated_subprocess_env`, `audit_client_fixture`). The resolver-stub pattern, one fixture named `stub_dns`, is defined once per crawler test file in five modules, each patching `asyncio.base_events.BaseEventLoop.getaddrinfo`, and the copies differ only in docstring wording. Pins that take the fixture: 9 of 19 in `tests/rag/ingestion/test_crawler_redirects.py`, 22 of 24 in `test_crawler_network_policy.py`, 17 of 30 in `test_crawler_integration.py`, 8 of 10 in `test_crawler_retry_boundary.py`, 17 of 30 in `test_robots.py`. Uncovered risk: a policy change to the stub must be applied five times and one module's copy can drift from the others with no check; the pattern returns no call record, so today a pin that asserts the resolver is not called does it by patching a stub that raises (`tests/rag/ingestion/test_crawler_redirects.py:188`) or by a locally counting variant (`test_crawler_network_policy.py:286`), not by the shared shape. Evidence: `grep -c getaddrinfo` per file (7, 6, 2, 3, 3), the fixture list of `tests/conftest.py`, and an AST count of test definitions and fixture parameters per module. Coverage figure: not measured. Confirmed.
- **F-004** / coverage gap / `scripts/shared/config_errors.py` / `ConfigLoadError`'s `cause is None` path (line 56) is the only uncovered statement in the audited config modules: measured 90% both from `tests/shared/test_config_loader.py` alone and from the config test set. The chained-cause path (lines 51-54) is exercised. The uncovered branch is unreachable through the public API: the only construction in `scripts/` is `scripts/agent/config_builders.py:132`, which always passes a cause, so no production path can reach line 56. Uncovered risk: the message a caller gets when the class is constructed without a cause is asserted by no pin, and the branch is either defensive by design or dead. No test module named for `config_errors.py` exists; its coverage comes from other modules' pins. Evidence: the two coverage runs in # 2, the construction site, and the class docstring. Confirmed; the decision is recorded in # 9 (2026-12-09): a defensive branch, no pin added.

## 5. Implementation Task List

### P1 (Critical)

| Task ID | Addresses | Effort | Goal | Actions | Acceptance Criteria | Affected Files | Depends On |
|---|---|---|---|---|---|---|---|
| — | — | — | — | — | — | — | — |

### P2 (Important)

| Task ID | Addresses | Effort | Goal | Actions | Acceptance Criteria | Affected Files | Depends On |
|---|---|---|---|---|---|---|---|
| T-001 | F-001 | S | Make the harness guard cover every autouse fixture in the root conftest. | Register `_reset_db_write_gate` and `_reset_config_loader_state` in `REQUIRED_AUTOUSE_FIXTURES`; add the conftest-to-manifest comparison, reusing `extract_autouse_fixture_names` (`tools/check_conftest_integrity.py:104-133`), so an autouse fixture absent from the manifest is reported. | `check_conftest_integrity.py` reports a finding when a registered-name fixture is removed and when a conftest autouse fixture is not in the manifest; the real repository conftest reports no finding after registration; new pins run in `tests/tools/test_check_conftest_integrity.py` and the existing pins keep passing. | `tools/check_conftest_integrity.py`, `tests/tools/test_check_conftest_integrity.py`, `tools/TOOL_DESCRIPTIONS.md` | the maintainer decision of 2026-12-09 |
| T-002 | F-002 | M | Close the gap between the documented embedding-dimension startup failure and the code. | Implemented on 2026-12-10 (commit `0191819d7`, the test002 procedures): added the dimension key to the Memory section of `config/agent.toml`, recorded the check in `check_services()` under source `embedding_dimensions` with `FATAL` on mismatch, un-skipped the two pins, and fixed the unresolvable doc citation in the class docstring. | Met at HEAD `9d31185f6`: the two pins run and pass; no unconditional skip remains in the module; the citation resolves to a real file. | `config/agent.toml`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_field_registry.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/startup_validation.py`, `tests/agent/test_startup_memory_failures.py`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/21_rag/rag_05_01-configuration-reference.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | the maintainer decision of 2026-12-09 |
| T-003 | F-003 | M | Put the resolver stub behind one shared fixture and point the crawler pins at it. | Add a non-autouse shared fixture to `tests/conftest.py`; convert the five crawler test files to use it, keeping each pin's asserted behavior unchanged. Non-autouse is the maintainer's decision, so no manifest registration is required (T-001); the transport mock stays per-module. | The five files no longer define their own resolver stub; the pins pass under `-n logical`; the pins that assert the resolver is not called still fail when the code resolves, proving the stub still takes effect. | `tests/conftest.py`, `tests/rag/ingestion/test_crawler_redirects.py`, `test_crawler_network_policy.py`, `test_crawler_integration.py`, `test_crawler_retry_boundary.py`, `tests/rag/ingestion/test_robots.py` | T-001's rule; the fixture is non-autouse so it needs no registration |
| T-004 | F-004 | S | Give `ConfigLoadError`'s no-cause message a pin, or record the branch as unreachable by design. | Decide: add a pin that constructs the class without a cause and asserts the message equals the argument, or record that no production path constructs it without a cause and the branch stays untested. Fix nothing in the class. | The decision is recorded; either `config_errors.py` measures 100% from a pin in `tests/shared/`, or the branch is recorded as defensive-by-design with the gap stated. | `tests/shared/`, `scripts/shared/config_errors.py` (no code change expected), `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | the owner decision |

### P3 (Nice to have)

| Task ID | Addresses | Effort | Goal | Actions | Acceptance Criteria | Affected Files | Depends On |
|---|---|---|---|---|---|---|---|
| — | — | — | — | — | — | — | — |

## 6. Test Cases to Add or Update

- TC-001 / T-001 / F-001 / `tools/check_conftest_integrity.py` — a fixture name present in `tests/conftest.py` as `@pytest.fixture(autouse=True)` but absent from the manifest is reported. Setup: a conftest file containing one autouse fixture not in the manifest. Expected: one finding naming the fixture. Necessary because the manifest is the only thing the checker reads, and it is currently incomplete. Type: unit.
- TC-002 / T-001 / F-001 / `tools/check_conftest_integrity.py` — the real repository conftest has no finding, and every autouse fixture in it appears in the manifest. Type: regression.
- TC-003 / T-002 / F-002 / `tests/agent/test_startup_memory_failures.py` — the two skipped pins run against the implemented check: mismatch records `FATAL` for source `embedding_dimensions`, match records `OK`. Type: unit. Implemented on 2026-12-10: both pins exist in `tests/agent/test_startup_memory_failures.py` (`test_embedding_dimensions_fatal_when_mismatch`, `test_embedding_dimensions_ok_when_match`) and pass.
- TC-004 / T-003 / F-003 / `tests/conftest.py` — the shared fixture supplies a resolver stub that records whether it was called, so a pin can assert the resolver is not called for a host-less hop. Setup: shared fixture only, no per-file helper. Expected: the five files' pins pass and the pins that assert the resolver is not called still fail when the code resolves. Type: unit.
- TC-005 / T-003 / F-003 / regression pin that the shared fixture is non-autouse, so `tools/check_conftest_integrity.py` reports nothing for it and the manifest is unchanged. Type: regression.
- TC-006 / T-004 / F-004 / `scripts/shared/config_errors.py` — no pin is added per the decision; the existing pins that assert the cause form (`tests/agent/test_config_builders.py:746`) stay the regression set, and a re-measurement confirms line 56 remains uncovered. Type: regression, no new pin.

## 7. Traceability

| Finding ID | Category | Severity | Task ID(s) | Test Case ID(s) | Status |
|---|---|---|---|---|---|
| F-001 | harness-guard coverage gap | Medium | T-001 | TC-001, TC-002 | Confirmed |
| F-002 | documentation/test mismatch | Medium | T-002 | TC-003 | Confirmed; decision recorded 2026-12-09; implemented on 2026-12-10 |
| F-003 | duplicated test scaffolding | Medium | T-003 | TC-004, TC-005 | Confirmed |
| F-004 | coverage gap | Low | T-004 | TC-006 | Confirmed |

## 8. Recommended Execution Order

1. T-001 — smallest change, and it defines the registration rule the other harness work follows; it also makes the guard able to catch the fixture it is being asked to protect.
2. The skip-marker rule (`issues/20261209-180645_test003_skip-marker-rule-scope.md`) — run before the pins are un-skipped, so the rule does not report pins that are about to become executable.
3. T-004 — independent, small, and a record only; it closes the only measured coverage gap in the audited modules.
4. T-003 — its pins were already written by the crawl-scope plan, so the conversion is a refactor, not new behavior; the fixture is non-autouse, so it needs no manifest registration.
5. T-002 — the largest change: a configuration key, the startup check, and the documentation that must agree with it, so it is last. Executed last, as ordered. Implemented on 2026-12-10 and completed.

## 9. Additional Confirmation Items Needed

- Decision: whether the documented embedding-dimension startup failure (F-002) is to be implemented or the documented claim withdrawn. Resolved by the maintainer on 2026-12-09: it is a requirement, the dimension source is `config/agent.toml`, and the pins become executable — `issues/20261209-180644_test002_embedding-dimension-pins.md`.
- Decision: whether the shared resolver fixture in `tests/conftest.py` should be autouse, which requires registering its name in `tools/check_conftest_integrity.py`'s manifest, or non-autouse, which does not. Resolved by the maintainer on 2026-12-09: non-autouse, one fixture supplying the resolver stub and its call record, transport mock stays per-module — `issues/20261209-180646_test004_shared-stub-fixture.md`.
- Decision: whether the skip-family rule should reach permanently skipped pins outside the invariant matrix. Resolved by the maintainer on 2026-12-09: `tools/check_test_taxonomy.py` owns it and gains the AST-read rule for unconditional `skip` and `skipif(True)`; `tools/check_adr_invariant_matrix.py` keeps only citation-based reporting for matrix-cited nodes; `tests/agent/test_context.py:22` becomes a satisfiable condition gate rather than a permanently unrunnable pin — `issues/20261209-180645_test003_skip-marker-rule-scope.md`. Whether the new finding blocks or is report-only is still open.
- Decision: whether `ConfigLoadError` constructed without a cause is a supported path that needs a pin, or a defensive branch no production caller can reach and is recorded as such (F-004). Resolved by the maintainer on 2026-12-09: a defensive branch recorded as unreachable, no pin added — `issues/20261209-180647_test005_config-errors-cause-pins.md`.
- Decision: whether the harness guard owns manifest completeness (F-001). Resolved by the maintainer on 2026-12-09: it owns completeness, so it compares the root conftest's autouse fixtures against the manifest; the docstring's recorded trade-off is what this decision replaces — `issues/20261209-180340_test001_conftest-manifest-coverage.md`.
- Claims not supported by current source: `tests/shared/test_shared_settings.py`, `tests/shared/test_env_config.py`, `tests/shared/test_config_errors.py`, `scripts/shared/env_config.py`, `docs/03_reference/toolchain.md`, `tools/check_config_drift.py`, `tools/check_command_docs_sync.py`, `tools/check_toolchain_test_consistency.py` do not exist; `ConfigLoader` defines no `validate_config`, `resolve_value`, or `get_config_snapshot`, so the real API is `restrict_to`, `load`, `load_all`; the recorded flaky failure is not reproducible; `tests/` is a target path of three gates (`rules/tool-gates.md` rows for `check_mock_patch_targets.py`, `check_conftest_integrity.py`, `check_test_taxonomy.py`); CI has no total-coverage threshold, only `diff-cover --fail-under=90`, and a characterization failure is report-only while a contract failure blocks (`rules/toolchain.md` section 6, `.github/workflows/ci.yml` test job); the conftest isolation behavior is pinned by `tests/test_production_isolation.py`; a checker does flag skip-family markers, `tools/check_adr_invariant_matrix.py` for matrix-cited nodes, and the skip matches in `tests/tools/test_check_adr_invariant_matrix.py` and `tests/tools/test_run_cited_adr_tests.py` are string literals of checker input, not markers on real tests.
- Audit limits: this pass did not re-run the whole suite or the diff-cover gate, so flaky detection covers only the tests that were executed here; the isolation mechanism covers SQLite opens and `FileHandler` objects, not other writes; no test was excluded for a port collision; `repo_scan` pins were not run in the audited subset (`-m "not repo_scan"`).
- The report destination is `docs/test_audit_report.md`, chosen by the user; the repository defines no report directory. The report structure is adapted to the docs gates: Front Matter, one H1, and a `## Keywords` section, so the template's numbered sections are `##` headings.

## Keywords

- test-audit
- test-harness
- conftest-integrity
- autouse-fixture-manifest
- skipped-pins
- coverage-gap
- shared-stub-fixture
