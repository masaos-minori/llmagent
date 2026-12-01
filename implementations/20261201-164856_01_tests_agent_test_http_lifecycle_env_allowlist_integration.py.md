## Goal

Make the environment-allowlist startup gate read its child configuration from a gate-owned sandbox config directory whose mdq `db_path` is a test-owned store, so `test_each_subprocess_server_starts_under_filtered_env` no longer depends on the machine's deployed store (REQ-001 sandbox isolation, REQ-004 machine-state independence).

## Scope
**Release unit**: N/A: not part of a release unit

- One modification target: `tests/agent/test_http_lifecycle_env_allowlist_integration.py` — add the sandbox helpers, create the sandbox store before the child import, and carry the sandbox path through the gate's deterministic parent environment.
- No production module, no shipped configuration file, and no persisted store is changed; the identity mechanism `assert_matches` is used as it stands (REQ-002).

## Assumptions

- `LLMAGENT_CONFIG_DIR` is already a member of the gate's own fixed runtime set (`_FIXED_RUNTIME_PATTERNS`, `tests/agent/test_http_lifecycle_env_allowlist_integration.py`:56) and of the validator allowlist (`scripts/agent/http_lifecycle_command_validator.py`:49), so a sandbox path present in the parent reaches the child and is expected by `_expected_child_keys` (line 210) through the existing derivation — no test-policy change (REQ-003).
- The sandbox must hold a copy of every `*_mcp_server.toml` a child reads at import (all ten entry modules read their own file at import), otherwise the other children fail on `ConfigMissingError` and the gate measures configuration availability instead of the minimal environment (REQ-001).
- `assert_matches` runs only on the existing-store branch of `create_production_tables` (`scripts/mcp_servers/mdq/db_schema.py`:56), so the sandbox store must be created by the test before the child import for the check to execute in the child (REQ-002).
- The sandbox is built per test instance from pytest's `tmp_path`: CI runs `uv run pytest -v -n logical` (`.github/workflows/ci.yml`:93), so a module-level shared sandbox directory would be shared across xdist workers.
- Non-blocking caveat (AC-002): the CI run is where "production path unavailable" holds naturally; locally the check is that no gate code path resolves configuration or a store outside the sandbox, because unmounting or renaming /opt/llm is an operator action that needs explicit user confirmation.

## Design decisions

- Gate-owned sandbox rather than the conftest isolation root: the root leaves mdq's store empty, so a child pointed at it takes the create branch and never reaches `assert_matches`, and a contract gate must not depend on collection-time fixture state (`tests/conftest.py` sets `LLMAGENT_CONFIG_DIR` at import, which the gate's deterministic parent intentionally drops).
- The sandbox is a copy of the shipped `config/` files with only `mdq_mcp_server.toml`'s `db_path` rewritten, so the gate still measures the shipped configuration and the credential-name expectations computed from `_all_config_env_refs()` are unchanged (REQ-001).
- The store is created through `create_production_tables`, the canonical create path, so it matches the canonical shape by construction; no stamping, no migration, no weakening (REQ-002, `rules/persisted-schema-change.md`).
- The sandbox path enters the child through `_parent_env` (line 186) rather than through a special case in an assertion, so the exactness derivation stays single-sourced (REQ-003).

## Alternatives considered

- Forward `LLMAGENT_CONFIG_DIR` from `os.environ` (the conftest root): rejected — couples the contract gate to fixture state and passes vacuously through the create branch.
- Mark the failing node with skip/xfail or `production_paths_allowed`: rejected by REQ-003; the node must keep starting real child processes.
- Remediate the deployed 16-column store (archive-and-recreate): out of scope for this Plan; an operator action needing explicit user confirmation, tracked by the archived mdqmcp010 plan.

## Implementation
### Target file
`tests/agent/test_http_lifecycle_env_allowlist_integration.py`

Change responsibility: Modify — the single `Implementation Target Files` row of the source plan.

### Procedure
- Add `_sandbox_config_dir` (new): copy the `*_mcp_server.toml` files the children read at import into the test's `tmp_path` sandbox, then rewrite only `mdq_mcp_server.toml`'s `db_path` to the sandbox store path. Keep every other field as shipped.
- Add `_sandbox_store` (new): create the sandbox store before any child import through `create_production_tables`, so the child takes the existing-store branch and the identity check runs in the child.
- Extend `_parent_env` (line 186) to accept the sandbox config directory and set `LLMAGENT_CONFIG_DIR` in the returned parent when it is supplied.
- Pass the sandbox into `TestMinimalEnvironmentStartsEveryServer.test_each_subprocess_server_starts_under_filtered_env` (line 446) and into the negative control `test_missing_token_breaks_the_child_import` (line 466), so both measure the minimal environment rather than config-file availability.
- Do not add a test node: the module's existing 12 nodes remain the coverage (Plan Tests section); the failing node becomes the passing coverage.

### Method
- `resolve_config_dir` precedence (explicit argument > `LLMAGENT_CONFIG_DIR` > compiled-adjacent > legacy repository-root `config/`, `scripts/shared/runtime_paths.py`) is the mechanism the sandbox rides on; the child import resolves the sandbox copy through the environment variable it already receives.
- `_child_env` applies the parent with `patch.dict(os.environ, parent, clear=True)` (line 236), so the sandbox path must be in the parent dict for the child to see it; adding it to `_parent_env` keeps the exactness derivation consistent.
- Copy the config files from `_config_files_by_class()[0]` (the subprocess-reachable class, line 147), not from a hardcoded list, so a newly added subprocess config is covered by the same rule.

### Details
- `_CONFIG_DIR` (line 38) stays the repository `config/` for the classification node `test_every_shipped_config_is_in_exactly_one_class`; the sandbox is used only for child processes, so that node's assertion that each classified file exists under `config/` is untouched.
- The copy is a byte copy of the shipped files: `${ENV:VAR}` references stay unresolved in the sandbox, so no token value is written to disk and the negative control still fails on the missing credential with the token name in stderr (REQ-003).
- The gate keeps `pytestmark = pytest.mark.contract` (line 34), the `integration` marker (line 441), and the `firejail_on_path` fixture (line 442); only the parent environment gains the sandbox path.
- Anti-vacuity evidence recorded during planning (2026-12-01): pointing the sandbox `db_path` at a copy of the drifted 16-column store makes the child import fail with the `assert_matches` refusal, which is what proves the check executes in the child rather than being skipped by the create branch.

## Compatibility considerations

- Test-only change: no public contract, no import edge, and no import-linter contract is affected (`uv run lint-imports`: 9 kept, 0 broken).
- The child-environment contract described in `docs/22_mcp/mcp_06_02_mcpserverconfig-fields-agenttoml-mcp_servers.md` is unchanged; no documentation update (Plan Documentation Impact: N/A).
- CI effect: the gate no longer creates a store under /opt/llm/db on the runner, so the conftest session fingerprint check and the `production_paths_allowed` guard stay satisfied without a marker (REQ-004).

## Security considerations

- The child environment is not widened: the sandbox path travels through `LLMAGENT_CONFIG_DIR`, already in the fixed runtime set, and no credential, token value, or path variable is added.
- The sandbox stays inside the test's `tmp_path`, which keeps the gate out of the production-state paths the conftest guard protects.

## Rollback considerations

- N/A: revert the commit — a single test-module change with no persisted state.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Targeted (REQ-001, REQ-002, AC-001) | `uv run pytest tests/agent/test_http_lifecycle_env_allowlist_integration.py -q` | 12 passed, exit 0 on this machine |
| Machine-state independence (REQ-004, AC-002) | same module with the outer `LLMAGENT_CONFIG_DIR` unset, plus inspection that no gate path resolves config or a store outside the sandbox | 12 passed, exit 0; no /opt/llm open |
| Negative control (REQ-003, AC-003) | `uv run pytest tests/agent/test_http_lifecycle_env_allowlist_integration.py -q -k test_missing_token_breaks_the_child_import` | still fails without `MCP_SHELL_AUTH_TOKEN`, token name in stderr |
| Diff scope (AC-003) | `git status --short`, `git diff` | only the target row changed, no assertion weakened |
| Full suite (AC-003) | `uv run pytest` | no new failure attributable to this change |
| Quality gate sequence | `rules/toolchain.md` (ruff, mypy on the changed module) | clean |

## Completion criteria

- The gate's child processes resolve configuration from the sandbox, and the module's 12 nodes pass on this machine (AC-001).
- The identity check is exercised in the child, not skipped: the store is created before the child import, so a drifted shape still produces the refusal (REQ-002).
- The negative control still fails as designed and no assertion is weakened (REQ-003, AC-003).
- Nothing under /opt/llm is opened or created by the gate run, and the module passes under the CI condition (REQ-004, AC-002).

## Out of Scope

- The deployed store /opt/llm/db/mdq.sqlite (16 columns against the 19-column `MDQ_CANONICAL_DDL`): archive-and-recreate is an operator action needing explicit user confirmation.
- `config/mdq_mcp_server.toml`, `scripts/mcp_servers/mdq/db_schema.py`, `scripts/shared/runtime_paths.py`, `scripts/agent/http_lifecycle_command_validator.py`, `scripts/agent/http_lifecycle_launch_spec.py`: reference files, not modification targets.
- No stamping, migration, `ALTER TABLE`, mock, skip, or xfail.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the sandbox helpers, the pre-created store, and the `_parent_env` change (REQ-001, REQ-002, REQ-003) | Pending | — | — | |
| 2 | Run the targeted module, the CI-condition run, and the negative control (AC-001, AC-002, AC-003) | Pending | — | — | AC-002's "production path unavailable" condition is enforced by the CI run; locally the sandbox-only path is the check, pending user confirmation for any operator action on /opt/llm |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Documentation step is N/A: no `docs/` change (Plan Documentation Impact) |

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
- **Requirement ID**: REQ-001 (sandbox config isolation), REQ-002 (fresh canonical-shape store, check runs in the child), REQ-003 (real child processes, negative control intact), REQ-004 (machine-state independence)
- **Source issue**: issues/20261130-204216_mdqops001_mdq-sqlite-schema-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261130-212127_mdqops001_mdq-sqlite-schema-drift.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-164856
- **Related target files**: `tests/agent/test_http_lifecycle_env_allowlist_integration.py`
