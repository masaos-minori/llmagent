# adrr007 procedure 01: Agent-side ADR-002 INV-04 boundary tests

## Goal

Add the two Agent-side boundary tests that close the `ADR-002 INV-04` evidence gap
(`REQ-001`: the Agent configuration holds only connection-owned keys; `REQ-002`: an
enabled server whose secret substitution resolves to an empty value aborts startup), and
classify this module `contract` so it stops relying on the taxonomy baseline.

## Scope
**Release unit**: N/A: not part of a release unit

Single-file change in Phase 1 of the plan. The companion removal of this module's
baseline line is its own procedure (`20261129-154534_02_tools_test_taxonomy_baseline.txt.md`),
because `tools/test_taxonomy_baseline.txt` is a plan target row, not a test companion.

## Assumptions

- The plan is `Frozen` and its row 1 is the only document that edits a test module. Rows 3
  to 5 (matrix row, ceiling, manifest) land in a later commit; nothing in this file depends
  on them.
- Overlap note (plan Assumptions): adrr004, adrr005, and adrr008 also touch
  `docs/10_adr/adr_01_index.md`, `registry/manifests/invariant_coverage.yaml`, and
  `tools/_docs_size_exceptions.py`. **Compatible**: they touch ADR-006, ADR-009, and ADR-012
  rows; none of them touches this module or `tools/test_taxonomy_baseline.txt`.
- The assertion for `REQ-001` holds on the current tree (verified 2026-11-29): the 10
  `[mcp_servers.*]` tables in `config/agent.toml` contain no key outside the declared
  connection set, so the new test passes without a production-code change.
- `tools/check_test_taxonomy.py` reads markers and citations from the module AST and source
  text only, so adding `pytestmark` (new) and a `docs/10_adr/adr_02_*.md` citation is enough
  to classify the module; the citation forms it accepts are listed at
  `tools/check_test_taxonomy.py:28-36`.
- `ADR-002 INV-04` is registered in the matrix only in row 3, and the new tests are not
  cited there; this document therefore adds evidence without registering a citation.

## Design decisions

- Extend this module instead of creating one: it already holds the Agent-side ADR-002
  boundary tests, so no new taxonomy baseline entry appears, and the baseline shrinks by one.
- Keep `REQ-001` static: read `config/agent.toml` and the declared key tuple, no runtime
  Agent code, which preserves the module's existing static-scan character.
- Drive `REQ-002` through the real fail-closed path (`StartupValidationPipeline.check_config`)
  rather than a mock of the outcome, mirroring the ADR-017-cited cases in
  `tests/agent/test_startup_validation.py` without importing or editing that module.

## Alternatives considered

- New module `tests/agent/test_config_isolation_tokens.py`: rejected, it would add a
  taxonomy baseline entry, the opposite of `REQ-003`.
- Importing `_run_check_config` from `tests/agent/test_startup_validation.py`: rejected, a
  cross-test-module import couples two ADR-cited modules and is not a pattern in this repo.

## Implementation
### Target file
`tests/agent/test_security_audit_config_isolation.py`

### Procedure

1. Add the module-level taxonomy marker `pytestmark = [pytest.mark.contract]` (new) and the
   `pytest` import.
2. Add `docs/10_adr/adr_02_01_002_platform-config-isolation.md` to the module docstring as
   the requirement citation, naming `INV-04`, `REQ-001`, `REQ-002`, `REQ-003`.
3. Add `test_agent_config_holds_only_connection_keys` (new) for `REQ-001`.
4. Add `test_enabled_server_with_empty_auth_token_is_fatal` (new) for `REQ-002`.
5. Add `test_empty_control_auth_token_closes_control_paths_without_abort` (new) for the
   documented non-abort half of `REQ-002`.

### Method

- `REQ-001` test: parse `config/agent.toml` with `tomllib`, iterate the `[mcp_servers.*]`
  tables, and assert every table key is in the declared connection set imported as
  `from shared.mcp_config import _MCP_SERVER_KEYS`; assert the secret-bearing keys appear
  only as `${ENV:...}` references (`scripts/shared/config_utils.py:24-40`), so no literal
  credential value lives in Agent-owned configuration.
- `REQ-002` test: build a module-local helper that patches the two module-level config checks
  `check_config` runs besides its inline `mcp_auth` check (`agent.startup_validation.check_routing_safety_tiers`,
  `agent.startup_validation._check_component_mandatoriness`, the same pair the existing helper
  `_run_check_config` patches; correction from Step 3a verification 2026-11-29) and runs
  `StartupValidationPipeline(ctx, MagicMock()).check_config()`
  with `ctx.cfg.mcp.mcp_servers` set to an enabled offender
  (`MagicMock(auth_token="", is_disabled=False)`), the same shape
  `tests/agent/test_startup_validation.py` uses at line 411; assert the `mcp_auth` outcome is
  `FATAL` and names the server key. Also assert the construction-time rejection
  (`scripts/shared/mcp_config.py:209-217`) for an enabled `McpServerConfig` whose
  `auth_token` is empty, and the `ValueError` that an unset referenced variable raises
  (`scripts/shared/config_utils.py:24-40`).
- Non-abort test: keep a non-empty `auth_token`, set `control_auth_token=""` (the value
  `scripts/shared/mcp_call_state_contract.py:111-124` maps an unset control variable to),
  and assert `mcp_auth` reports `OK`: the control paths close, startup does not abort.

### Details

- Module-local helper `_run_config_stage` (new); keep it synchronous because
  `check_config` is synchronous.
- Keep each new test docstring in the `ADR-002 INV-04: ...` shape the module already uses at
  lines 17 and 36, so the ADR anchor stays readable.
- Do not change the two existing tests; their names are stable citation anchors.

## Compatibility considerations

- `pytest -m contract` gains two tests; the contract suite blocks in CI, so a failure here
  is intentional fail-closed behavior, not noise.
- `tests/agent/test_startup_validation.py` and `tests/shared/test_mcp_config.py` stay
  unchanged, so no existing ADR-cited test id moves or disappears.

## Security considerations

- The tests assert the fail-closed direction (empty secret is fatal) and pin the documented
  exception (empty control token is not fatal) so a later relaxation shows up as a failure.
- No credential value is written into a test file; only variable names appear.

## Rollback considerations

`N/A: revert the commit`; the baseline line is restored by the same revert.

## Validation plan

1. `uv run pytest tests/agent/test_security_audit_config_isolation.py -v` -> 5 passing tests.
2. Prove each new assertion can fail (`AC-1`): temporarily add a key outside the declared
   set to a copied TOML fixture path, temporarily give the offender a non-empty token, and
   temporarily treat an empty `control_auth_token` as fatal; record each failing run, then
   restore the file with `git checkout -- tests/agent/test_security_audit_config_isolation.py`.
3. `uv run python tools/check_test_taxonomy.py` -> exit 0 after procedure 02 removes the
   baseline line (run it again after that procedure; a finding 4 is expected in between).
4. `uv run ruff format --check` and `uv run ruff check` on the changed test file, then
   `uv run pytest -m contract tests/agent -q`.

## Completion criteria

- The module carries a `contract` marker with an ADR-002 requirement citation.
- Three new tests pass, and each was observed to fail under its temporary violation.
- The two pre-existing tests still pass unchanged.

## Out of Scope

- `docs/10_adr/adr_01_index.md`, `tools/_docs_size_exceptions.py`, and
  `registry/manifests/invariant_coverage.yaml` (procedures 03, 04, 05).
- `tools/test_taxonomy_baseline.txt` (procedure 02).
- `scripts/` production code: this row adds evidence for behavior that already exists.
- `tests/agent/test_startup_validation.py` and `tests/shared/test_mcp_config.py`: reference
  only.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `pytestmark` (new), the requirement citation, and the three tests per Procedure/Method/Details | Completed | 20261129-162938 | 20261129-164010 | Step 3b correction applied: helper patches the two module-level config checks besides inline mcp_auth. Files: tests/agent/test_security_audit_config_isolation.py 3 new tests + pytestmark + citation applied incident log: git checkout -- restore after mutation wiped the uncommitted implementation; recovered by rewriting the file; mutations 2-3 reverted by targeted edits instead |
| 2 | Prove each new assertion fails under a temporary violation and restore the file (`AC-1`) | Completed | 20261129-164010 | 20261129-164910 | AC-1 proven: M1 foreign key in TOML copy -> foreign_keys FAIL; M2 non-empty offender token -> OK-vs-FATAL FAIL; M3 injected fatal for empty control token -> OK assertion FAIL; all restored. Unrelated pre-existing failure: test_http_lifecycle_env_allowlist_integration.py::TestMinimalEnvironmentStartsEveryServer::test_each_subprocess_server_starts_under_filtered_env reproduces on HEAD with changes stashed (local mdq.sqlite schema drift), integration-marked, deselected by the full-suite -m filter end-of-batch run passed: 16683 passed / 4 skipped, 0 new failures vs baseline (compare_test_baseline), diff-cover >=90 pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261129-164010 | 20261129-164910 | ruff format+check pass; lint-imports 6 kept; check_mock_patch_targets clean; check_test_taxonomy reports expected finding 4 until procedure 02; mypy not applicable (tests/agent outside mypy files set) step5/6 N/A: no docs/00_index.md task-scope mapping for tests/agent/test_security_audit_config_isolation.py; module tests 5 passed; contract selection includes the module end-of-batch full-suite run passed (16683 passed, 4 skipped); run_validation_gates fast all Pass |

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
- **Requirement ID**: `REQ-001` (connection-only Agent configuration), `REQ-002` (fail-closed
  empty secret), `REQ-003` (contract classification of this module)
- **Source issue**: issues/20261125-103313_adrr007_adr002-inv04-coverage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-200358_adrr007_adr002-inv04-coverage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-154534
- **Related target files**: `tests/agent/test_security_audit_config_isolation.py`