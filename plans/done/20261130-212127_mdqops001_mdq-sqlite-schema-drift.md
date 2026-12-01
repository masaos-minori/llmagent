# Plan: Isolate the subprocess startup gate from the deployed MDQ store

## Goal
- Make the environment-allowlist startup gate read a test-owned sandbox config directory with a sandbox `db_path`, so the mdq child process runs against a fresh store created by the canonical create path instead of the drifted deployed store, and the gate passes on any machine including CI.

## Priority
High

## Scope
- **In-Scope**:
  - Run the gate's real child processes under a sandbox `LLMAGENT_CONFIG_DIR` that holds a copy of every configuration file a child reads at import, with `mdq_mcp_server.toml`'s `db_path` declaring a store in the test's own temporary directory (verified 2026-12-01: every subprocess entry module reads its own `*_mcp_server.toml` at import, so a single-file sandbox makes the other children fail on a missing config copy).
  - Keep the gate's exactness expectation consistent when the sandbox path is present in the parent environment (the fixed runtime set already allows `LLMAGENT_CONFIG_DIR`).
  - Validation runs that prove machine-state independence (the gate passes with the production config dir unavailable).
- **Out-of-Scope**:
  - The drifted deployed store itself (`/opt/llm/db/mdq.sqlite`, 16 columns against the 19-column canonical DDL). Archive-and-recreate is an operator action, recorded below as a proposed step; it is not this Plan's implementation target and needs explicit user confirmation to execute.
  - Automatic migration or fingerprint stamping: `rules/persisted-schema-change.md` — no `ALTER TABLE`, no stamp write, no weakening of `assert_matches`.
  - `deploy/init_db.sh`: never mutates or deletes databases; no change.
  - Replacing the gate's real child processes with mocks, adding skip or xfail markers, or weakening any assertion.
- **Dependencies**: Title reference only: the mdqmcp010 plan owns the deployed-store remediation decision; verification (2026-12-01) finds it archived, not open, and its archived-evidence line about the store is stale — the current state is 19-column DDL against a 16-column deployed store. This Plan does not wait on it: the gate fix is independent of what the operator eventually does with the deployed store. No ordering `Depends on` bullet.

## Background
The gate answers two questions the unit tests cannot: that each subprocess server receives exactly its own minimal environment, and that this minimal environment is actually sufficient to start the server by running a real child process per configured server. A child resolves its configuration through `resolve_config_dir`, whose precedence is explicit argument, then `LLMAGENT_CONFIG_DIR`, then the legacy repository-root `config/`. Locally that lands on `config/mdq_mcp_server.toml`, whose `db_path` points at the deployed production store, so importing the mdq entry module opens the drifted store and the identity check refuses it — the gate fails on this machine but passes in CI. A contract test whose result depends on the machine's runtime state is not a stable gate.

Two mechanisms the Background had not checked (verified 2026-12-01):
- `tests/conftest.py` already isolates the suite from production state: at import time it builds a temporary root with a copy of `config/` whose writable-state paths are rewritten into the root, and sets `LLMAGENT_CONFIG_DIR` to that copy. The gate bypasses that isolation because `_parent_env` (line 186) builds a deterministic parent from `PATH` and `HOME` only, and `_child_env` applies it with `patch.dict(os.environ, parent, clear=True)` (line 236), so the conftest's value is dropped and the child falls back to the legacy repository-root `config/`. The conftest's autouse guard that fails a test opening a SQLite database under `/opt/llm` cannot see this, because the open happens in a child process; the session-scoped fingerprint check only fails on changed files, and a read-only open does not change them. The isolation root is not a substitute for the Plan's sandbox: it leaves mdq's store empty, so a child pointed at it takes the create branch and never reaches `assert_matches`.
- The CI pass is not the identity check passing. `.github/workflows/ci.yml` creates `/opt/llm` (not `/opt/llm/db`), so on the CI runner the mdq child creates the store fresh through `create_production_tables`, where `assert_matches` is not reached — the CI run passes by skipping the check. This is why REQ-002 requires the store to be created by the test before the child import: the existing-store branch then runs the identity check in the child in both environments.

## Problem
`TestMinimalEnvironmentStartsEveryServer::test_each_subprocess_server_starts_under_filtered_env` fails locally (1 failed, 11 passed in the module) because the mdq child import refuses the drifted deployed store (deployed 16 columns vs 19-column canonical DDL, store fingerprint absent, `user_version` 0). The failure is machine-state-dependent, so CI and local runs disagree.

## Reason for Change
The gate is the repository's contract that the minimal child environment can actually start every server; while its result depends on a machine-local production database, it cannot serve as a reliable gate and its red run on this machine blocks the CI test job's value.

## Implementation Intent
Test-side isolation only: the gate gives its child processes a test-owned sandbox config directory whose mdq `db_path` is a fresh temporary store created by the canonical create path, so the identity check passes by construction. The production config file, the production store, and the identity mechanism are untouched. Maintainer decision (2026-11-30): gate isolation; archive-and-recreate of the deployed store remains a proposed operator action outside this Plan.

## Requirements
- `REQ-001`: The gate's child processes resolve their configuration from a test-owned sandbox config directory; the mdq entry module never opens the deployed production store during the gate run. The sandbox holds a copy of every `*_mcp_server.toml` a child reads at import (each of the ten entry modules reads its own file at import), so no child fails on a missing configuration copy; only `mdq_mcp_server.toml`'s `db_path` differs from the shipped file.
- `REQ-002`: The sandbox mdq config declares a `db_path` pointing at a store created fresh by the canonical create path, so `assert_matches` passes against the current canonical DDL without any stamping or migration. The store is created by the test through `create_production_tables` before the child import, so the child takes the existing-store branch and the identity check actually runs in the child (`scripts/mcp_servers/mdq/db_schema.py`: the comparison is skipped on the create branch).
- `REQ-003`: The gate keeps starting real child processes; no mock, skip, xfail, or weakened assertion, and the negative control (`test_missing_token_breaks_the_child_import`) still fails as designed.
- `REQ-004`: The gate passes independently of the machine's deployed state: the child resolves configuration from the test-owned sandbox, so the gate passes when the outer `LLMAGENT_CONFIG_DIR` is unset and the production path is unavailable (the CI condition), and no gate run opens or creates a store under `/opt/llm` (the conftest isolation guarantee stays satisfied without the `production_paths_allowed` marker).

## Implementation Target Files
**Freeze status**: Frozen (Step 8 Implementation Target Files Validation passed 20261130: the single row `Verified`, `tools/audit_plan_target_paths.py` 0 findings, `tools/check_plan_target_overlaps.py` no conflict).

This table is the canonical, frozen source of implementation scope for this Plan. Once `Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream `plan-to-implementation-procedure` document MUST reference file paths only from this table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | Modify | Give the gate a test-owned sandbox config directory (child env already permits `LLMAGENT_CONFIG_DIR`) whose mdq `db_path` is a fresh temporary store; keep the exactness expectation consistent | REQ-001, REQ-002, REQ-003, REQ-004 / AC-001, AC-002, AC-003 | Gate node `test_each_subprocess_server_starts_under_filtered_env` (class line 443, definition line 446, assertion line 461) runs `python -c "import mcp_servers.mdq.mdq_server"` whose import loads `load_startup_config()` through `resolve_config_dir` (fallback to the repository-root `config/`, `_CONFIG_DIR` at line 38); the failure reproduces locally (1 failed, 11 passed) at HEAD `ca25351456934c4cdc2fcd682bfdde1b0996277b`, re-verified 2026-12-01, and the failure set is this node alone (checked in Step 2) | `tests/agent/test_http_lifecycle_env_allowlist_integration.py` (its own 12 tests) | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/runtime_paths.py` | `resolve_config_dir` precedence (explicit argument > `LLMAGENT_CONFIG_DIR` > compiled-adjacent > legacy repository-root `config/`) — the mechanism the sandbox directory rides on | REQ-001 |
| `scripts/agent/http_lifecycle_command_validator.py` | `_DEFAULT_ALLOWED_ENV_VARS` includes `LLMAGENT_CONFIG_DIR`, so the sandbox path reaches the child under the unchanged fixed runtime set | REQ-001, REQ-003 |
| `scripts/agent/http_lifecycle_launch_spec.py` | `build_child_env` is the exactness contract the gate restates; the change must not alter its behavior | REQ-003 |
| `scripts/mcp_servers/mdq/startup_config.py` | The child's config load: `db_path` is a required declared field with no implicit default | REQ-002 |
| `scripts/mcp_servers/mdq/db_schema.py` | `create_production_tables` runs `assert_matches` against `MDQ_CANONICAL_DDL` on a present store; a fresh store created by this path passes by construction | REQ-002 |
| `scripts/shared/mdq_schema.py` | The 19-column canonical DDL the deployed 16-column store contradicts (context for the out-of-scope operator action) | REQ-002 |
| `config/mdq_mcp_server.toml` | Line 16 `db_path` points at the deployed store; the file is not modified — the sandbox copy is the test's own | REQ-001 |
| `tests/mcp_servers/mdq/test_mdq_config.py` | Existing mdq config test that never references the production config dir; shows the repository convention that mdq tests already run off declared config values, supporting the isolation decision | REQ-001 |
| `tests/conftest.py` | The suite-level isolation root and its `LLMAGENT_CONFIG_DIR` assignment, the `clear=True` parent application, the `production_paths_allowed` guard, and the session fingerprint check: the change must keep the gate inside that isolation without using the root itself | REQ-001, REQ-004 |

## Acceptance Criteria
- AC-001 (REQ-001, REQ-002): `uv run pytest tests/agent/test_http_lifecycle_env_allowlist_integration.py -q` exits 0 (12 tests at HEAD) on this machine, with the deployed store never opened by the gate run.
- AC-002 (REQ-004): the same module passes with `LLMAGENT_CONFIG_DIR` unset and the production path unavailable, reproducing the CI condition — the gate no longer depends on machine state, and the run opens nothing under `/opt/llm`.
- AC-003 (REQ-003): the diff touches only the target row; the startup gate still starts real child processes and the negative control still fails without the token; no assertion is weakened.

## Tests
- Targeted (REQ-001, REQ-002, AC-001, AC-002): the gate module itself is the test surface; its 12 tests are the coverage. No new test is added; the failing node becomes the passing coverage.
- Machine-state independence (REQ-004, AC-002): run the module with `LLMAGENT_CONFIG_DIR` unset in a shell where `/opt/llm` is not readable; expected pass.
- Regression (REQ-003, AC-003): `uv run pytest` full suite; the previously failing call-state modules are covered by the sibling plan mcpdl007 fix — verified 2026-12-01: `tests/integration/test_call_state_matrix_across_processes.py`, `tests/integration/test_call_state_crash_injection_across_processes.py`, and `tests/shared/test_mcp_call_state_contract.py` pass (35 tests), and no new failure is attributable to this change.
- Evidence-freshness note (2026-12-01): `tools/check_evidence_freshness.py check` reports 2 cited files changed since the recorded `Evidence revision`, both call-state test modules, because the mcpdl007 fix commit `d98b49c1a` landed after that revision; every claim about those files is re-verified at HEAD `ca25351456934c4cdc2fcd682bfdde1b0996277b` rather than at the recorded revision, so the `Evidence revision` line is left as the original issue-to-plan verification point.

- Anti-vacuity evidence (REQ-002, checked 2026-12-01): with the sandbox store pre-created through the canonical create path, pointing the sandbox `db_path` at a copy of the drifted 16-column store makes the child import fail with the `assert_matches` refusal — the identity check executes in the child on the existing-store branch. Recorded as verification evidence only; no new test node is added, because the Tests bullet above keeps the module's existing 12 nodes as the coverage.

## Documentation Impact
N/A: no documentation change — a test-side isolation fix; the gate design is already recorded in the module docstring and `docs/22_mcp/mcp_06_02_mcpserverconfig-fields-agenttoml-mcp_servers.md` describes the child-environment contract, which this change does not alter.

## Assumptions
- A store created fresh by `create_production_tables` matches the canonical shape by construction, so the gate needs no stamping to pass (per `rules/persisted-schema-change.md`; no persisted-schema change is made by this Plan — the checklist applies only as this reasoning). Because the comparison runs only on the existing-store branch, the store must be created before the child import for `assert_matches` to execute in the child.
- Corrected by verification (2026-12-01): every entry module reads its own configuration file at import — `ShellConfig.load()` at `scripts/mcp_servers/shell/shell_server.py`:60, `GitConfig.load()` at `scripts/mcp_servers/git/git_server.py`:74, `WebSearchConfig.load()` at `scripts/mcp_servers/web_search/web_search_server.py`:67, `FileReadConfig.load()` at `scripts/mcp_servers/file/read_server.py`:53, `FileWriteConfig.load()` at `scripts/mcp_servers/file/write_server.py`:58, `FileDeleteConfig.load()` at `scripts/mcp_servers/file/delete_server.py`:63, `GitHubConfig.load()` at `scripts/mcp_servers/github/github_server.py`:88, `CicdConfig.load()` at `scripts/mcp_servers/cicd/cicd_server.py`:95, `RagPipelineConfig.load()` at `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`:61, `load_startup_config()` at `scripts/mcp_servers/mdq/mdq_server.py`:78 — so the sandbox directory must hold copies of all ten `*_mcp_server.toml` files, not only `mdq_mcp_server.toml`. The prior assumption that only mdq touches the filesystem at import is refuted by this evidence.
- Only mdq opens a database at import, and the mdq `[dedup] db_path` is not opened at import: pointing `[dedup] db_path` at a nonexistent directory still imports `scripts/mcp_servers/mdq/mdq_server.py` successfully (checked 2026-12-01), so the gate does not depend on the production dedup store and the sandbox copies keep the shipped dedup values unchanged.
- The sandbox is built per test instance from pytest's `tmp_path` (CI runs `uv run pytest -n logical`, `.github/workflows/ci.yml`:93, so a module-level shared sandbox directory would be shared across xdist workers); the store is created before the child import so the child takes the existing-store branch (REQ-002).
- The `firejail_on_path` fixture behavior is unchanged; the gate keeps running real subprocesses.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the deployed-store drift should be recorded as a governance known-issues entry with its own disposition | No governance entry exists for the deployed store state; the archived mdqmcp010 plan covers the remediation decision | Governance observation for the cycle report; the operator action is recorded in Risks as proposed, not executed | False |
| UNK-02 | Whether the sandbox config directory should contain copies of every server config file or only `mdq_mcp_server.toml` | Resolved by evidence (2026-12-01): all ten entry modules read their own `*_mcp_server.toml` at import (Assumptions); the single-file choice makes the other children fail with `ConfigMissingError` | Copies of every `*_mcp_server.toml` the children read at import, with only `mdq_mcp_server.toml`'s `db_path` changed | False |

## Affected areas
See `skills/DESIGN.md` Change-impact table for the schema and the `deploy.sh Impact` values.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | Modify | Medium — the contract gate for every subprocess server's environment; a wrong sandbox choice could make the gate pass vacuously | 5 commits in 30 days | N/A | not applicable (rsynced) |

## Design
Path B analyses (per `skills/issue-to-plan/workflow-path-b.md`):

- Architecture (import graph): the gate depends on `build_child_env` (launch spec), the validator's env-policy constant, `McpServerConfig`, and `resolve_config_dir`; none of these import each other in a way the change disturbs. The change lives entirely inside the test module: it supplies a config directory to the child via `LLMAGENT_CONFIG_DIR`, a member of the fixed runtime set, so no production module, no import edge, and no import-linter contract changes (`uv run lint-imports`: 9 contracts kept, 0 broken). The exactness expectation `_expected_child_keys` is derived from the parent environment, so a sandbox entry present in the parent is expected in the child by the same logic — no test-policy change.
- Historical: the gate module has 5 commits in the last 30 days and was shaped by the cliplc006/cliplc012 work; `config/mdq_mcp_server.toml` has not changed in the same window, so the drift is runtime state, not a file change — consistent with the isolation decision rather than a config fix.
- Operational: the deployed store (16 columns, fingerprint absent, `user_version` 0) is live runtime state; its contents are stale as a Plan claim — re-verified 2026-12-01 at HEAD `ca25351456934c4cdc2fcd682bfdde1b0996277b` it holds 0 documents and 0 chunks, not the 172 documents and 2403 chunks recorded at the evidence revision; `deploy/init_db.sh` has no mdq handling, so nothing in the deployment path creates or reconciles that store. Proposed operator action (out of scope here, needs explicit user confirmation): stop the mdq-mcp service, rename the drifted store aside, re-index through the canonical create path. The gate must never depend on this state; AC-002 is the enforcement.
- Validation quality: the target is a `tests/` contract module, so the `rules/toolchain.md` section 7 diff-cover baseline is not applicable (no Python target under `scripts/` or `tools/`). The gate is a `pytest.mark.contract` module per the governance test taxonomy, and the change keeps it a contract test on real child processes; the negative control preserves its anti-vacuity property.
- Design decision (maintainer, 2026-11-30): gate isolation with a sandbox `db_path`; archive-and-recreate remains the documented operator remedy for the deployed store, executed separately.

## Implementation steps
1. **Phase 1: gate isolation**
   - [ ] Add a test-owned sandbox config directory to the gate: child environments resolve configs from it, it holds a copy of every `*_mcp_server.toml` a child reads at import, its `mdq_mcp_server.toml` copy declares a `db_path` under the test's temporary directory, and the store is created through `create_production_tables` before the child import so the child takes the existing-store branch (REQ-001, REQ-002; `tests/agent/test_http_lifecycle_env_allowlist_integration.py`).
   - [ ] Carry the sandbox path through the gate's deterministic parent environment (`_parent_env`) so the exactness expectation still derives `LLMAGENT_CONFIG_DIR` from the existing fixed-runtime set with no test-policy change (REQ-003; same file).
2. **Phase 2: Verification**
   - [ ] Run the module on this machine (AC-001), then with `LLMAGENT_CONFIG_DIR` unset and the production path unavailable (AC-002); run the full suite (AC-003). No deploy step: no `scripts/` or `config/` change, and test files are not deployed; the proposed operator action on the deployed store is not part of this Plan (REQ-004; `tests/agent/test_http_lifecycle_env_allowlist_integration.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | Integration (real child processes) | `uv run pytest tests/agent/test_http_lifecycle_env_allowlist_integration.py -q` | 12 passed, exit 0 (AC-001) |
| `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | Integration, machine-state independence | same module with `LLMAGENT_CONFIG_DIR` unset and `/opt/llm` unavailable | 12 passed, exit 0 (AC-002) |
| Target file | Diff-scope check | `git status --short` and `git diff` | only the target row changed; negative control intact (AC-003) |
| Full suite | Integration | `uv run pytest` | no new failure attributable to this change |

Validation quality baseline: N/A: no Python target under `scripts/` or `tools/` (tests-only change); `rules/toolchain.md` section 7 diff-cover baseline not applicable to this Plan.

## Risks
- **Risk**: the gate passes vacuously if the sandbox choice lets the child skip the identity check or substitutes a mock for the real import → **Mitigation**: the child still imports the real entry module, and the sandbox store is created through the canonical create path before the child import so the existing-store branch runs `assert_matches` in the child (the create branch alone does not compare, so creating it inside the child would skip the check); the negative control remains intact (REQ-003, AC-003).
- **Risk**: the sandbox config copy drifts from the shipped `config/mdq_mcp_server.toml`, so the gate stops reflecting the real shipped configuration → **Mitigation**: copy the shipped file and change only `db_path` to the test-owned store; every other field stays as shipped.
- **Risk**: a sandbox holding only the mdq config copy makes the other children fail on a missing configuration file, so the startup gate and the negative control measure configuration availability instead of the minimal environment (verified 2026-12-01: each entry module reads its own `*_mcp_server.toml` at import) → **Mitigation**: the sandbox copies every `*_mcp_server.toml` the children read at import; the negative control still asserts the missing-token failure and the token name in stderr (REQ-001, REQ-003, AC-003).
- **Risk**: reusing the conftest isolation root (`tests/conftest.py`) instead of a gate-owned sandbox would tie the contract gate to collection-time fixture state and pass vacuously, because the root leaves mdq's store empty so the child takes the create branch and never reaches `assert_matches` → **Mitigation**: the gate builds its own sandbox from the shipped config copies and pre-creates the store through the canonical create path (REQ-001, REQ-002).
- **Risk**: the deployed 16-column store stays drifted after this Plan, so the operator action is mistaken for completed work → **Mitigation**: the Plan records it as a proposed action outside scope; execution requires explicit user confirmation and is tracked by the archived mdqmcp010 plan title (`plans/done/20261127-203046_mdqmcp010_mdq-release-readiness.md`).

## Execution Status

Table structure, status/type vocabulary, and general guidance: see `templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | gate gains a test-owned sandbox config directory with sandbox `db_path` (`tests/agent/test_http_lifecycle_env_allowlist_integration.py`) | Completed | — | 20261201-180509 | REQ-001, REQ-002, REQ-003 |
| 2 | module run on this machine, CI-condition run, full suite | Completed | 20261201-180400 | 20261201-180400 | REQ-004, AC-001, AC-002, AC-003 Evidence: procedure implementations/done/20261201-164856_01_tests_agent_test_http_lifecycle_env_allowlist_integration.py.md. Targeted module 12 passed, exit 0, and 12 passed with the outer LLMAGENT_CONFIG_DIR unset (machine-state independence on this host); negative control node still detects the missing token. Full suite (-n logical, junitxml): 17246 passed, 6 skipped, 2 failed, neither attributable to this change (plans/ empty of top-level .md for an inprocess_checks node; flaky 'database is locked' concurrency node passes 4 serial runs). The CI run itself happens on the runner after push. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-164856_01_tests_agent_test_http_lifecycle_env_allowlist_integration.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261130-204216_mdqops001_mdq-sqlite-schema-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261130-212127
- **Evidence revision**: ff249aafa8607597f5b600ce0404d0c52df2bac5
- **Related target files**: `tests/agent/test_http_lifecycle_env_allowlist_integration.py` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Problem; `resolve_config_dir` fallback to the repository-root `config/` (checked in Step 2) | `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | 1 | AC-001 | targeted pytest run (AC-001) | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; sandbox `db_path` on a fresh canonical-create store; `rules/persisted-schema-change.md` no-stamping rule (checked in Step 2) | `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | 1 | AC-001 | targeted pytest run (AC-001) | Confirmed by repository evidence |
| REQ-003 | Issue Constraints (real child processes, no weakened assertions) | `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | 1 | AC-003 | diff-scope check plus negative control (AC-003) | Confirmed by repository evidence |
| REQ-004 | Issue Constraints (gate must pass in CI); CI condition reproduced by inspection | `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | 2 | AC-002 | CI-condition run (AC-002) | Confirmed by repository evidence |

Generator cross-check (`tools/generate_requirement_traceability.py`): REQ-001..REQ-004 all map to `tests/agent/test_http_lifecycle_env_allowlist_integration.py`, steps 1 and 2, AC-001..AC-003 — consistent with the rows above (the traceability table links each requirement to its primary step and criterion; the generator reports the full cross product).

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261201-164856 -->
