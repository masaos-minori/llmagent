---
title: "Test Suite Audit Report — Whole-Suite Audit of 2026-12-25"
area: overview
tags:
  - test-audit
  - test-quality
  - coverage
  - test-hygiene
related:
  - test_audit_report.md
  - governance_04_documentation-checks.md
  - governance_03_issue-and-uncertainty-management.md
status: draft
class: Note
---

# Test Suite Audit Report — Whole-Suite Audit of 2026-12-25

## Keywords

- test audit
- test quality
- coverage
- test hygiene

Scope: the whole `tests/` suite and `tools/` companion coverage. This report supplements
`docs/test_audit_report.md` (a harness- and config-scope partial audit at `7b09b5caf`);
the two do not overlap in subject.

## 1. Overall Findings

- Audited revision: `7a3976450`; working tree clean at audit start. The coverage run's
  test tree is identical to parent `7ce2f29e5` (`7a3976450` touched only
  `docs/10_adr/`); every cited test-side line number was re-verified at `7a3976450`.
- Suite health is strong: `20634 passed, 1 skipped` in the filtered full-suite run, `scripts/`
  line coverage 98% (877 missed of 35825 statements), no failing test anywhere in the audit.
- Strongest areas: config modules, MCP-server contract suites, and DB schema/fingerprint
  pins; zero md5-identical test files (no copy-paste duplication of whole files).
- Weakest areas (new findings, filed as Issues): the `scripts/agent/workflow/validate.py`
  CLI at 43% coverage; 1036 unclosed-sqlite ResourceWarnings; `tests/integration/`
  marker inconsistency; four untested `tools/` modules with no recorded status cell.
- Already-planned weaknesses are not re-reported as new: placeholder/weak-assertion defs
  (frozen `plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md`), benchmark/xdist
  warnings (`taudit003`), suppression policy (`taudit005`), checker companion tests
  (`toolcheck001`), CHECK-constraint pins (`ddlcheck001`), MCP-server suite consolidation
  (`mcpsrv001`-`mcpsrv007`).
- Duplication is structural, not accidental: per-server MCP contract suites repeat a shared
  template body across up to 10 files, and 383 test-def names recur across files; bodies
  differ per server, so this is a consolidation candidate, not waste.
- 252 test defs carry no assertion after mock-assertion exclusion; most are
  "does-not-raise" smoke pins (a legitimate pattern); the weak tail is already inside
  `taudit002`'s population.

## 2. Executed Tests / Validation Commands

- `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" -q --cov=scripts --cov-report=term-missing` — full filtered suite with coverage. Pass: `20634 passed, 1 skipped, 1080 warnings in 314.57s`; `TOTAL 35825 stmts, 877 miss, 98%`. Output retained as the source of every coverage row and warning count cited below.
- `uv run pytest tests/ --collect-only -q` — collection denominators. Pass: 20786 collected; filtered selection 20625 (161 deselected).
- `uv run pytest tests/integration/test_agent_integration.py tests/integration/test_mcp_transport_crash.py tests/integration/test_production_security_regression.py --collect-only -q` — unmarked-subprocess population size. Pass: `17 tests collected`.
- `uv run ruff check tests/` — Pass: `All checks passed!`.
- `uv run ruff format --check tests/` — Pass: `799 files already formatted`.
- `uv run python tools/check_conftest_integrity.py` — Pass: `No findings.`
- AST/text scans (scratch scripts under the session temp dir): 774 test files, 17006 `test_*` defs, 4 conftests; assertion-free def scan, fixture-name census, `CREATE TABLE` literal census, md5 file identity scan, per-file subprocess census for `tests/integration/`. Pass (measurements reported in # 4).

## 3. Existing Test Failures

- None. No test failed in any command run in this audit.

## 4. Missing or Inconsistent Test Cases

- **F-001** (Coverage gap) — `scripts/agent/workflow/validate.py`: suite-lowest coverage at 43% (`30 stmts, 17 miss, lines 30-55, 59`). Why insufficient: the `main()` CLI contract (exit 0 `OK:` line, exit 1 `FATAL` path, `--print-metadata`) is invoked as a validation gate by `deploy/deploy.sh:27`, `deploy/deploy.sh:36`, `deploy/setup_services.sh:54`, `deploy/start_agent.sh:202` yet pinned by no test; only `validate_path` is exercised (`tests/agent/workflow/test_workflow_loader.py` preflight def). Uncovered risk: a deploy-time gate regression caught only by running a deploy. Confirmed.
- **F-002** (Resource hygiene) — 1036 `ResourceWarning: unclosed database in <sqlite3.Connection>` lines in the filtered run (`grep -c ResourceWarning` on the retained output). Top contributors: `tests/mcp_servers/test_mcp_dispatch.py` 96, `tests/agent/test_agent_session.py` 73, `tests/agent/test_session_message_repo.py` 70, `tests/db/test_rag_consistency.py` 57, `tests/rag/ingestion/test_ingester.py` 49; example site `tests/mcp_servers/test_mcp_dispatch.py:97`. `pyproject.toml` carries no `filterwarnings` setting, so warnings are surfaced, not hidden. Confirmed.
- **F-003** (Marker inconsistency) — 12 of 24 `tests/integration/` modules carry no `integration` marker (`grep -c 'pytest.mark.integration'` zero-count), against the marker definition at `pyproject.toml:149` ("integration tests that start real subprocesses"). Three unmarked files start real subprocesses (`test_agent_integration.py` 6 spawn sites, `test_mcp_transport_crash.py` 16, `test_production_security_regression.py` 14; 17 defs collected), so they run inside every documented filtered local run; the other nine unmarked files spawn nothing. CI runs unfiltered (`.github/workflows/ci.yml:95`), so CI coverage is unaffected. Confirmed.
- **F-004** (Companion-test gap) — four public `tools/` modules are neither tested nor given a `no test: <reason>` cell: `compare_worktree_with_remote.py` (`tools/TOOL_DESCRIPTIONS.md:252`), `fix_rebase_notes_union.py` (`:260`), `generate_mcp_inventory.py` (`:224`), `scan_legacy_test_references.py` (`:207`); per-name `rg tests/` reports zero references. The other 14 zero-companion modules are accounted: 8 carry `no test` triage cells, 2 are planned by the frozen `toolcheck001` Plan, 3 proved tested under other test-file names. Confirmed.
- **F-005** (Weak assertions — already planned) — 3 `pass  # Placeholder` defs at `tests/db/test_create_schema.py:962,968,972`; sole-`assert True`, bare-`is not None`, and pass-only-`except` populations; 1 assertion-free chaos def. All inside the frozen `taudit002` Plan, unimplemented as of this audit; not re-scoped here. Confirmed, planned.
- **F-006** (Template duplication) — 383 test-def names recurred across files at audit time (pre-consolidation measure); largest cluster was the per-server `tests/mcp_servers/*/test_*_health_posture.py` / `test_*_security_validation.py` suites (`test_validated_posture_does_not_block_bind` in 10 files, `test_gate_refuses_bind_and_logs_reason_codes` 10, `test_never_raises_for a policy violation` 9). Bodies differed only in the server handle. Consolidated by the frozen `testdup001` Plan: the posture/auth suites delegate their shared assertion tails to `tests/mcp_servers/_health_posture_contract.py` and `tests/mcp_servers/_server_auth_contract.py` (12 driver files, per-server pins kept in place), and 46 duplicate test defs were removed (`tests/shared/test_tool_routing_validation.py` 23 absorbed into `tests/shared/test_runtime_tool_registry.py`, `tests/agent/test_tool_policy_comprehensive.py` 19 subsumed by `tests/agent/test_tool_policy.py`, startup config-error copies 3, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` 1). The `mcpsrv001`-`mcpsrv007` Plans are closed. Confirmed, consolidated.
- **F-007** (Fixture duplication) — local fixtures redefined across files: `client` in 57 files, `service` 48, `audit` 34; in `tests/eventbus/` the `make_eventbus_client` helper and inline `EventBusConfig` construction coexist. Needs confirmation (promotion to conftest changes fixture visibility scope; not filed as an Issue in this pass).
- **F-008** (DDL literal duplication) — 101 `CREATE TABLE` literals across 10 test files (`tests/db/test_create_schema.py` 19, `tests/db/test_db_maintenance.py` 18, `tests/shared/test_schema_fingerprint.py` 13, `tests/mcp_servers/test_mcp_dispatch.py` 10). Fingerprint/variant-copy uses are intentional; a subset duplicates production schema DDL and could call `db.schema_sql` builders instead. Needs confirmation per file.
- **F-009** (Assertion-free defs) — 252 defs with no assertion after mock-assertion exclusion (of 17006), mostly does-not-raise smoke pins (`tests/mcp_servers/github/test_github_request_validation.py` 12, `tests/agent/test_config_dataclasses.py` 11, `tests/rag/test_rerank_validation.py` 11). Note: the 42 literal `assert True` occurrences are 30 fixture-source strings inside `tests/tools/test_check_test_taxonomy.py` — false positives, no action. Not filed: population overlaps the scope of the frozen `taudit002` Plan, whose classification bullets govern the residual set. Confirmed.
- **F-010** (Environment-conditional skips) — skip populations in `tests/shared/test_shell_firejail_isolation.py` (firejail binary absent) and vec0-gated tests are legitimate environment guards, not defects; recorded so their absence from local runs is visible. Confirmed, no task.

## 5. Implementation Task List

### P1 (Critical)

| Task ID | Addresses | Effort | Goal | Actions | Acceptance Criteria | Affected Files | Depends On |
|---|---|---|---|---|---|---|---|
| — | — | — | none: no failure, security, or data-integrity finding | — | — | — | — |

### P2 (Important)

| Task ID | Addresses | Effort | Goal | Actions | Acceptance Criteria | Affected Files | Depends On |
|---|---|---|---|---|---|---|---|
| T-001 | F-002 | M | Remove test-side sqlite connection leaks in the five top modules | Close leaked connections in fixture teardown; re-count warnings | Five modules contribute 0 ResourceWarning lines; suite-wide count drops ≥345; suite green | `tests/mcp_servers/test_mcp_dispatch.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_session_message_repo.py`, `tests/db/test_rag_consistency.py`, `tests/rag/ingestion/test_ingester.py` | Issue `issues/20261225-072351_sqlres001_test-fixtures-leak-sqlite.md` |
| T-002 | F-003 | S | Make the `integration` marker true for every subprocess-starting `tests/integration/` module | Mark the three subprocess files; record exceptions for the nine | Every subprocess-starting file marked; collect-only deselection delta recorded (+17 expected); exceptions recorded in a governance home | three `tests/integration/` modules, `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Issue `issues/20261225-072351_integmark001_tests-integration-marker-consistency.md`; coordinate with frozen `taudit001` if the record lands in `rules/toolchain.md` |
| T-003 | F-001 | S | Pin the workflow-validate CLI contract used by four deploy scripts | Add CLI pins (valid, invalid, missing file, `--print-metadata`); prove by mutation | `validate.py` ≥90% coverage; four pinned conditions mutation-failing | `tests/agent/workflow/` | Issue `issues/20261225-072351_wfval001_workflow-validate-cli-entry.md` |
| T-004 | F-004 | S | Give the four unaccounted tools a companion test or a recorded status cell | Re-verify zero references; write companions or triage cells | Each tool tested or `no test: <reason>` cell; `check_tool_descriptions_sync.py` and `check_test_taxonomy.py` clean | four `tools/` modules, `tests/tools/`, `tools/TOOL_DESCRIPTIONS.md` | Issue `issues/20261225-072843_toolcov001_four-untested-tools-lack.md`; avoid `toolcheck001`'s two targets |

### P3 (Nice to have)

| Task ID | Addresses | Effort | Goal | Actions | Acceptance Criteria | Affected Files | Depends On |
|---|---|---|---|---|---|---|---|
| T-005 | F-007 | M | Consolidate repeated local fixtures | Promote repeated same-shape fixtures (`client`/`service`/`audit` clusters) to nearest conftest where shapes agree; unify eventbus client construction | Redefinition counts drop for the audited clusters without behavior change | `tests/eventbus/`, `tests/mcp_servers/`, `tests/db/` conftests | Open item 2; no Issue filed |
| T-006 | F-008 | M | Replace duplicative test-side DDL with production builders | Classify each of the 101 literals: intentional variant copy vs production duplicate; replace the latter | Residual literal count recorded with per-file reasons | `tests/db/`, `tests/shared/test_schema_fingerprint.py`, `tests/mcp_servers/test_mcp_dispatch.py` | Open item 3; overlaps `ddlcheck001` pins — sequence after it |
| T-007 | F-006 | L | Parameterize the per-server MCP contract templates | Executed by the frozen `testdup001` Plan: shared contract helpers (`tests/mcp_servers/_health_posture_contract.py`, `_server_auth_contract.py`) carry the assertion tails; non-subsumed endpoint/registry/policy/startup duplicate defs removed | Met: 46 duplicate defs removed, per-server settings still pinned in the driver defs | `tests/mcp_servers/*/test_*_health_posture.py`, `test_*_security_validation.py` | Done; the `mcpsrv001`-`mcpsrv007` Plans closed before the `testdup001` Plan executed |

## 6. Test Cases to Add or Update

- TC-001 / T-003 / F-001 — `scripts/agent/workflow/validate.py` `main()`: valid shipped workflow JSON → exit 0 and `OK:` stdout line; invalid definition → exit 1 with `OutputTag.FATAL` stderr; missing file → measured actual behavior; `--print-metadata` → metadata lines. Unit pins driving `main()`; necessary because four deploy scripts branch on exactly these values. Unit.
- TC-002 / T-004 / F-004 — `tests/tools/test_compare_worktree_with_remote.py`: scratch git repo fixture, report shape for uncommitted paths vs `--ref`. Unit.
- TC-003 / T-004 / F-004 — `tests/tools/test_fix_rebase_notes_union.py`: fixture conflict blocks — row-union resolution, status-mismatch refusal, multi-line refusal. Unit.
- TC-004 / T-004 / F-004 — `tests/tools/test_generate_mcp_inventory.py`: fixture agent config → JSON/CSV output shape (or a recorded `no test` cell instead). Unit.
- TC-005 / T-004 / F-004 — `tests/tools/test_scan_legacy_test_references.py`: fixture markdown/code — executable reference vs docstring homonym counted separately. Unit.
- No new test modules for T-001/T-002: both are test-code and marker edits whose regression is the filtered full-suite run and the recorded denominators.

## 7. Traceability

| Finding ID | Category | Severity | Task ID(s) | Test Case ID(s) | Status |
|---|---|---|---|---|---|
| F-001 | Coverage gap | Medium | T-003 | TC-001 | Filed: `issues/20261225-072351_wfval001_workflow-validate-cli-entry.md` |
| F-002 | Resource hygiene | Medium | T-001 | — | Filed: `issues/20261225-072351_sqlres001_test-fixtures-leak-sqlite.md` |
| F-003 | Marker inconsistency | Medium | T-002 | — | Filed: `issues/20261225-072351_integmark001_tests-integration-marker-consistency.md` |
| F-004 | Companion-test gap | Low | T-004 | TC-002–TC-005 | Filed: `issues/20261225-072843_toolcov001_four-untested-tools-lack.md` |
| F-005 | Weak assertions | Medium | — | — | Planned: frozen `taudit002` (not re-filed) |
| F-006 | Template duplication | Low | T-007 | — | Consolidated: `testdup001` implemented; the `mcpsrv001`-`mcpsrv007` Plans closed |
| F-007 | Fixture duplication | Low | T-005 | — | Open item 2; no Issue |
| F-008 | DDL literal duplication | Low | T-006 | — | Open item 3; no Issue |
| F-009 | Assertion-free defs | Low | — | — | Planned: covered by the frozen `taudit002` Plan |
| F-010 | Environment-conditional skips | Info | — | — | Accepted as legitimate; no task |

## 8. Recommended Execution Order

1. T-003 — smallest, self-contained, closes the only production-gate coverage gap.
2. T-004 — small, closes the `tools/` policy gap; must avoid `toolcheck001`'s target files.
3. T-002 — small, but coordinate the decision-record home with frozen `taudit001` before editing `rules/toolchain.md`.
4. T-001 — largest of the filed four; independent of the others, safe to interleave.
5. T-006 — after `ddlcheck001` executes, so builder-replacement targets are stable.
6. T-005 — after per-directory fixture shapes are surveyed (open item 2).
7. T-007 — closed by the frozen `testdup001` Plan after the `mcpsrv001`-`mcpsrv007` Plans archived; the two `tests/mcp_servers/_*contract.py` helpers are now the home of the MCP posture/auth surface.

## 9. Additional Confirmation Items Needed

- Open item 1 (from F-002): whether to add `filterwarnings = error::ResourceWarning` (scoped) as a CI gate after T-001 cleanup. Owner decision; suppression policy belongs to frozen `taudit005`.
- Open item 2 (from F-007): which repeated fixtures to promote to conftest; promotion changes fixture visibility scope and can shadow local fixtures, so per-cluster owner confirmation is required.
- Open item 3 (from F-008): per-file confirmation of which `CREATE TABLE` literals are intentional variant copies (fingerprint tests) and which are replaceable duplicates of production DDL.
- Open item 4 (from F-003): whether the nine subprocess-free `tests/integration/` modules stay unmarked cross-layer pins or are reclassified in a later cycle.
- Audit limits: flaky detection covers only tests that failed during the audit — none failed, so no flaky classification exists for this pass; `run_validation_gates.py --full` exceeds the foreground window and was not run as a single command in this audit (its individual checkers relevant to `tests/` were run, per # 2); integration and `repo_scan` selections were excluded from the coverage run by design (`-m` filter) and measured only by collect-only counts; no isolated-production writes were performed; no tests were excluded for port collisions.
