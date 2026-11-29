## Goal
- Add the ADR-002 INV-04 payload key-ownership contract test to `tests/agent/test_config_builders.py`: one test-owned 16-name key-set literal and one test class asserting that every server section of the `agent_config_payload` MCP payload carries exactly the connection-owned keys, plus the temporary mutation proof that shows the test fails on an injected server-owned key.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the test additions in the Target file (REQ-001 the new class and method, REQ-002 the test-owned literal, REQ-005 the ADR-002 INV-04 citation and name-only assertions); the temporary mutation proof and its revert (REQ-003); the validation sequence and single-file commit (REQ-004).
- Out of scope for this document: everything in the Plan's `Out-of-Scope` section.

## Assumptions
- Inherited from the Plan: the ADR-002 INV-04 matrix row stays `Partial` after this test lands; the maintainer decides any citation separately (`UNK-01`).
- `McpServerConfig` has no `fields` attribute in current source (measured 2026-11-30), so the mutation uses `top_k_search` from `config/rag_pipeline_mcp_server.toml:40`, not the issue's `fields` example.
- Measured baseline: `uv run pytest tests/agent/test_config_builders.py -q` -> 107 passed at HEAD `3b857064ee57`; expected 108 after this change.

## Design decisions
- The expected key set is a module-level literal, never `set(_MCP_SERVER_KEYS)`: both rebuild guards read the same source set the payload is built from, so only a literal fails when `_MCP_SERVER_KEYS` widens (REQ-002, Plan Design).
- Assertions compare key names only, never values, so enum and container rendering (`TransportType.HTTP`, tuple, list) cannot make the test brittle (REQ-005).

## Alternatives considered
N/A: the Plan's Design section fixes the expected-set form (literal per REQ-002) and the mutation name (`top_k_search` per REQ-003); the stronger `dataclasses.asdict` mutation stays available as the Plan's secondary mutation if the primary is inconclusive.

## Implementation
### Target file
`tests/agent/test_config_builders.py`

### Procedure
1. Add `agent_config_payload` to the existing `from agent.config_builders import (...)` block (`:17-21`).
2. Append a new `# ── ... ──` section, the module-level literal `CONNECTION_OWNED_SERVER_KEYS` (new), and class `TestMcpPayloadConnectionOnlyKeys` (new) after the last class (`TestStartupRunsRegistryValidators`, ends at `:949`).
3. Run the new test and the whole file; record the pass counts.
4. Mutation proof (temporary, never committed): inject `"top_k_search": 20` into the per-server payload comprehension at `scripts/agent/config_builders.py:265`, run the new test, record the failure output, then `git checkout -- scripts/agent/config_builders.py` and re-run.
5. Run the Validation plan; commit only the target file.

### Method
- Expected set: the 16 connection-owned names as a literal `frozenset` — `transport`, `url`, `startup_mode`, `cmd`, `env`, `credential_env`, `call_timeout_sec`, `health_timeout`, `startup_timeout_sec`, `startup_stagger_delay_sec`, `max_stderr_log_size_mb`, `max_stderr_log_files`, `auth_token`, `control_auth_token`, `role`, `required` (measured equal to `_MCP_SERVER_KEYS` at HEAD; the file must not import or reference `_MCP_SERVER_KEYS`, REQ-002).
- Fixture: a two-server `mcp_servers` mapping built on top of `_MIN_CFG` (`:44-55`) whose servers differ in `role`, `env`, `credential_env`, and `required`, so a payload that dropped per-server values or merged servers would also be caught.
- Assertions: `set(payload["mcp_servers"])` equals the two server keys; per server, symmetric difference against `CONNECTION_OWNED_SERVER_KEYS` (new) is empty, with failure messages naming the server key and the extra/missing key names.

### Details
- Import block becomes `from agent.config_builders import (ConfigLoadError, agent_config_payload, build_agent_config, load_config)`; if ruff isort orders the names differently, let `uv run ruff check --fix` settle the order.
- Section comment and class, appended at file end, following the file's section style (`:660`, `:801`, `:931`):

```python
# ── MCP payload key ownership (ADR-002 INV-04) ─────────────────────────────────

# Test-owned copy of the Agent-side connection MCP key set. Deliberately not
# derived from scripts/shared/mcp_config.py: widening the source set must fail
# this test rather than widen the expectation with it (REQ-002).
CONNECTION_OWNED_SERVER_KEYS = frozenset(
    {
        "transport", "url", "startup_mode", "cmd", "env", "credential_env",
        "call_timeout_sec", "health_timeout", "startup_timeout_sec",
        "startup_stagger_delay_sec", "max_stderr_log_size_mb",
        "max_stderr_log_files", "auth_token", "control_auth_token",
        "role", "required",
    }
)


class TestMcpPayloadConnectionOnlyKeys:
    """ADR-002 INV-04: the Agent-side MCP payload carries no server-owned
    setting; each server section holds only the connection-owned keys."""

    def test_payload_server_sections_carry_only_connection_owned_keys(self) -> None:
        cfg_dict = {
            **_MIN_CFG,
            "mcp_servers": {
                "test-server": {
                    "transport": "http",
                    "url": "http://127.0.0.1:9999",
                    "auth_token": "test-token",
                },
                "second-server": {
                    "transport": "http",
                    "url": "http://127.0.0.1:9998",
                    "auth_token": "second-token",
                    "role": "search",
                    "env": {"SECOND": "value"},
                    "credential_env": ("SECOND_TOKEN",),
                    "required": False,
                },
            },
        }
        payload = agent_config_payload(build_agent_config(cfg_dict))
        servers = payload["mcp_servers"]
        assert set(servers) == {"test-server", "second-server"}
        for server_key, section in servers.items():
            extra = sorted(set(section) - CONNECTION_OWNED_SERVER_KEYS)
            missing = sorted(CONNECTION_OWNED_SERVER_KEYS - set(section))
            assert not extra, f"{server_key}: unexpected keys {extra}"
            assert not missing, f"{server_key}: missing keys {missing}"
```

- No new pytest marker: the module already carries `pytestmark = pytest.mark.contract` (`:38`); a per-test `characterization` marker would fire `tools/check_test_taxonomy.py` rule 6 (REQ-004). The docstring carries the ADR-002 INV-04 citation rule 2 requires.
- Mutation edit (step 4): line `server_key: {name: getattr(server, name) for name in _MCP_SERVER_KEYS}` becomes `server_key: {**{name: getattr(server, name) for name in _MCP_SERVER_KEYS}, "top_k_search": 20}`. Expected: the new test fails naming `top_k_search`, and `TestCandidateBuildEntry::test_renderer_roundtrip_rebuilds_the_same_config` (`:903`) fails too because `reject_unknown_keys` (`scripts/shared/mcp_config.py:410`) then rejects the payload on rebuild — record both as mutation artifacts, not regressions. Revert is `git checkout -- scripts/agent/config_builders.py` (single-target revert, permitted by `AGENTS.md` Execution Policy) before any staging.

## Compatibility considerations
N/A: test-only change; no shipped behavior, fixture, or existing test is modified (REQ-004).

## Security considerations
The test is the Agent-side behavioral enforcement of ADR-002 INV-04 (no MCP-server-owned settings in the Agent configuration); the mutation proof demonstrates it actually fails on a violation (REQ-003).

## Rollback considerations
N/A: revert the commit; the mutation proof leaves no committed change behind.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run pytest tests/agent/test_config_builders.py -q -k TestMcpPayloadConnectionOnlyKeys` | 1 passed on unmodified source (AC-001) |
| Mutation run: edit `scripts/agent/config_builders.py:265`, `uv run pytest tests/agent/test_config_builders.py -q -k test_payload_server_sections_carry_only_connection_owned_keys` | 1 failed naming `top_k_search`; collateral `:903` failure recorded as expected (AC-003) |
| `git checkout -- scripts/agent/config_builders.py`, re-run the same command | 1 passed; `git status --short` lists only `tests/agent/test_config_builders.py` under tracked Python files (AC-003, AC-007) |
| `uv run pytest tests/agent/test_config_builders.py -q` | 108 passed, 0 failed, 0 skipped (AC-002) |
| `grep -n "_MCP_SERVER_KEYS" tests/agent/test_config_builders.py` | empty (AC-004) |
| `uv run python tools/check_test_taxonomy.py` | "test taxonomy: no findings" (AC-005) |
| `uv run python tools/check_mock_patch_targets.py` | exit 0 |
| `uv run ruff format --check tests/agent/test_config_builders.py` and `uv run ruff check tests/agent/test_config_builders.py` | clean |
| `uv run python tools/run_validation_gates.py` | every selected gate Pass (AC-006) |
| `uv run pytest tests/test_run_cited_adr_tests.py -q` | all pass; pinned cited-node count stays 110 (AC-006) |
| `uv run pytest tests/ -m "not integration and not production_paths_allowed and not repo_scan" -q` | no new failures against the recorded baseline |

## Completion criteria
- The new test passes at HEAD and the file reports 108 passed (AC-001, AC-002).
- The mutation proof shows a failure naming `top_k_search` and the reverted re-run passes; the commit touches only `tests/agent/test_config_builders.py` (AC-003, AC-007).
- The expected set is a literal with no `_MCP_SERVER_KEYS` reference, and the taxonomy gate reports no findings (AC-004, AC-005).

## Out of Scope
- Any committed change to `scripts/`, `config/`, `docs/`, `registry/`, `tools/`, or other test files; the Plan's `Out-of-Scope` list applies unchanged (ADR matrix row, ADR citation, Approval Ledger, `_MCP_SERVER_KEYS`).
- Documentation step: none. `Documentation Impact` in the Plan is `N/A`, so the Execution Status table drops the documentation-update step.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import, literal, section, and test class (REQ-001, REQ-002, REQ-005) | Completed | 20261130-064154 | 20261130-064248 | Files: tests/agent/test_config_builders.py; 1 passed -k, 108 whole file |
| 2 | Mutation proof with `top_k_search`, revert with `git checkout -- scripts/agent/config_builders.py`, record outputs (REQ-003) | Completed | — | 20261130-064248 | mutation: AssertionError test-server: unexpected keys ['top_k_search']; collateral ConfigFieldTypeError on test_renderer_roundtrip_rebuilds_the_same_config (mutation artifact); reverted via git checkout, 2 passed after |
| 3 | Run the Validation plan and commit only the target file (REQ-004) | Completed | — | 20261130-064654 | ruff/taxonomy/mock/gates Pass; testmon 108 selected passed; full suite 16717 passed 4 skipped (baseline 16716 + new test); diff-cover 'No lines with coverage information in this diff' exit 0; cited-ADR 11 passed, pin 110 unchanged; N/A: no docs/00_index.md task-scope mapping for tests/agent/test_config_builders.py |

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
- **Requirement ID**: `REQ-001` (payload key-ownership test), `REQ-002` (test-owned literal), `REQ-003` (mutation proof), `REQ-004` (single-file diff, no markers), `REQ-005` (ADR citation, name-only assertions)
- **Source issue**: issues/20261129-180723_adrr016_adr002-inv04-payload-test.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261130-062812_adrr016_adr002-inv04-payload-test.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-063607
- **Related target files**: `tests/agent/test_config_builders.py`