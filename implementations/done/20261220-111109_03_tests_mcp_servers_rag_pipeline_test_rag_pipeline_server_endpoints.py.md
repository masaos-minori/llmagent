## Goal

Extend the rag server endpoint suite with the shipped-config wiring case: the URL the `/health` handler hands to the LLM reachability probe is the value the shipped config resolves to, and a reachable probe yields `ready: true` with `llm_url` out of `dependencies` (REQ-003: shipped-config wiring regression).

## Scope
**Release unit**: N/A: not part of a release unit (Plan Phase 2 validates alone)

- In scope: one new test case added to the existing suite.
- Out of scope: every existing case in the file (AC-3 requires them unmodified), the config value itself (seq-01), the agreement test (seq-02).

## Assumptions

- `RagPipelineConfig.load` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:145`) resolves env references through `from_dict`/`get_str` at load time, so the `cfg.llm_url` the health handler reads is already resolved; the case compares the probe argument against `cfg.llm_url` and never re-reads the toml (host-agnostic per the Plan's Assumptions).
- `load` fails on unset token variables because the shipped `auth_token` keys are env references (`config/rag_pipeline_mcp_server.toml:60` and `config/rag_pipeline_mcp_server.toml:124`); the case sets both variables to dummy values with `monkeypatch.setenv` before calling `load`.
- The handler probes `llm_url` only when at least one stage flag is true (`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:180-184`), and the shipped config enables `use_mqe` and `use_rerank` (`config/rag_pipeline_mcp_server.toml:63-66`), so the probe call is expected.

## Design decisions

- The case builds the server configuration from `RagPipelineConfig.load()` instead of the suite's fake base in `_use_config` (`tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py:209-222`), which is the only way to tie the shipped file to the probe wiring.
- The assertion compares the stubbed probe's argument with `cfg.llm_url` rather than a host literal (Plan Assumptions), so the case guards the wiring, not the host, and does not pin `192.168.11.228` a second time.

## Alternatives considered

- Extending `_use_config` with a config-derived `llm_url`: rejected — its fake base stays a fake and the shipped file never reaches the assertion.
- Asserting a literal `228` host in the probe argument: rejected — duplicates the pinning the seq-02 agreement test owns.

## Implementation
### Target file
`tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`
### Procedure
Add one case `test_shipped_config_llm_url_reaches_health_probe` (new) to `TestHealthEndpoint` (`tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py:236`); write no other case and modify none of the existing ones.
### Method
Mirror the shape of `test_all_dependencies_reachable_reports_ready` (`tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py:237`):
- `monkeypatch.setenv` dummy values for `MCP_RAG_PIPELINE_AUTH_TOKEN` and `MCP_RAG_PIPELINE_CONTROL_TOKEN`.
- `cfg = RagPipelineConfig.load()`, then `monkeypatch.setattr(server, "_cfg", cfg)`.
- Stub the three probes with the file's existing helpers: `_stub_probe` (`tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py:74`, state `reachable`) for embed, `_stub_db` (`tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py:224`), `_stub_llm` (`tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py:230`).
- `GET /health` through the `client` fixture and assert `body["ready"] is True` and `body["dependencies"] == {}`.
- Assert the `_stub_llm` mock was awaited once with `cfg.llm_url` as its argument.
### Details
- Assert the probe argument via the mock's recorded call args, not by patching the handler: the probe target the stub already replaces is `rag_pipeline_health_probe.probe_llm_reachable`, which the handler calls with `_cfg.llm_url` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:200`).
- If the shipped stage flags were ever all-false, the awaited-once assertion fails loudly by design; that is the intended coupling to the shipped file.

## Compatibility considerations

- Existing cases stay byte-identical (AC-3): the diff must be a pure addition of one method.
- The file's module docstring scope already covers the `/health` dependency cases; no docstring rewrite is needed.

## Security considerations

- The case uses dummy token env values under `monkeypatch` (restored per test) and no network access: every probe is stubbed.

## Rollback considerations

- N/A: revert the commit (a single added case).

## Validation plan

| Strategy | Command | Expected outcome |
|---|---|---|
| Regression | `uv run pytest tests/mcp_servers/rag_pipeline/` | New case passes; every existing case unchanged |
| Diff check | `git diff -- tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Pure addition; no existing line removed |
| Full suite | `uv run pytest` | Green (known parallel-flaky triad isolated before classifying) |

## Completion criteria

- The new case proves the probe argument equals the loaded shipped `llm_url` and the body reports ready with an empty `dependencies`, and AC-3's unmodified-cases condition holds (pure-addition diff).

## Out of Scope

- The shipped config value (seq-01), the agreement contract test (seq-02), and any change to `rag_pipeline_server.py` or `rag_pipeline_models.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-20 | 2026-12-20 | `test_shipped_config_llm_url_reaches_health_probe` appended to `TestHealthEndpoint`; diff is a pure addition (26 insertions, 0 deletions). The tool token env is set to the value the `client` fixture authenticated with (the dummy differs from the fixture header otherwise and the swapped `_cfg` would reject the request) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-20 | 2026-12-20 | `tests/mcp_servers/rag_pipeline/` green with the agreement test and the real-file consumer (285 passed); `RagPipelineConfig.load()` resolves the shipped value and `llm.assert_awaited_once_with(cfg.llm_url)` passes; unit full suite rc=0 (20331 passed) |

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
- **Requirement ID**: REQ-003 (health wiring proven against the shipped config)
- **Source issue**: issues/20261220-094200_ragcfg001_rag-pipeline-llm-host.md (archived under issues/done/ 2026-12-20)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-105735_ragcfg001_rag-pipeline-llm-host.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-111109
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`
