## Goal

Set the rag pipeline MCP server's LLM endpoint to the base URL the Agent's own config declares, so the deployed server probes a live endpoint (REQ-001: the two config files name the same LLM base URL).

## Scope
**Release unit**: config-and-agreement

- In scope: the single `llm_url` value at `config/rag_pipeline_mcp_server.toml:7` in this document; the file's alignment with `config/agent.toml:84`.
- Out of scope: every other key in the file (the capacity keys owned by `f57033105`, the stage flags, the `auth_token` env references at `config/rag_pipeline_mcp_server.toml:60` and `config/rag_pipeline_mcp_server.toml:124`); `config/agent.toml` (read-only row in the Plan); the production deploy and restart (Plan Phase 3, approval-gated).

## Assumptions

- Plan Decision D1: the fix is the literal endpoint alignment plus a resolved-value agreement test, not an environment-indirection or shared-leaf mechanism (the Issue Constraint rules out a new resolution mechanism).
- Both files store base URLs without the chat-completions path (`scripts/shared/llm_client.py` appends it downstream), so copying the resolved string from `config/agent.toml:84` keeps the value shapes comparable.

## Design decisions

- The new value is the exact resolved string of `config/agent.toml:84` (`http://192.168.11.228:8080`), written as a literal; the agreement test (`tests/mcp_servers/test_llm_endpoint_agreement.py`, created by this Plan's seq-02 document) is what pins the pairing, not this value itself.

## Alternatives considered

- Writing the value as a `${ENV:...}` reference: rejected per Plan Decision D1 — `config/agent.toml` would have to adopt the same variable, which the Issue places out of scope.

## Implementation
### Target file
`config/rag_pipeline_mcp_server.toml`
### Procedure
Replace the quoted value on line 7 (`http://192.168.11.197:8080`) with `http://192.168.11.228:8080`. Change nothing else: the surrounding comment lines stay as they are.
### Method
One single-line edit. Immediately after, run `git diff -- config/rag_pipeline_mcp_server.toml` and confirm the diff touches exactly one line.
### Details
- Do not touch the `[dedup]`/`[control]` tables or the capacity keys the Plan attributes to `f57033105`.
- Do not add or reorder keys: the file's own comment states top-level keys must precede the `[dedup]` and `[control]` tables (`config/rag_pipeline_mcp_server.toml:21`).

## Compatibility considerations

- The Plan's consumer scan found no test pinning the `192.168.11.197` value; the real-file consumer `tests/integration/test_standard_config_integration.py:234` validates the file with `RagConfigValidator`, which pins no URL value, and must stay green.
- The value takes effect only when the server process reloads the config, which happens at the Plan Phase 3 restart; no live process reads the file mid-run.

## Security considerations

- The change redirects LLM traffic to the shared LAN host the Agent already uses; no credential key moves (`config/rag_pipeline_mcp_server.toml:60` and `config/rag_pipeline_mcp_server.toml:124` stay as env references).

## Rollback considerations

- N/A: revert the commit; the deployed copy is re-synced by `deploy/deploy.sh:166` on the next deploy.

## Validation plan

| Strategy | Command | Expected outcome |
|---|---|---|
| Agreement contract | `uv run pytest tests/mcp_servers/test_llm_endpoint_agreement.py` | All cases pass for the shipped pair |
| Drift tripwire (AC-2) | perturbation run per the Plan's Validation plan: edit only this file's `llm_url`, rerun the agreement test, then `git checkout -- config/rag_pipeline_mcp_server.toml` | The test fails naming this file; the file is byte-identical after the revert |
| Real-file consumer | `uv run pytest tests/integration/test_standard_config_integration.py` | Stays green |
| Gates and suite | `uv run python tools/run_validation_gates.py`, then `uv run pytest` | No failure (known parallel-flaky triad isolated before classifying) |

## Completion criteria

- The file's `llm_url` resolves to the same base URL as `config/agent.toml:84`, the diff is exactly one line, the agreement test and the real-file consumer pass, and the full validation sequence is green.

## Out of Scope

- The agreement test file itself (this Plan's seq-02 document), the rag-suite wiring case (seq-03), the documentation note (seq-04), and every Phase 3 production action.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-20 | 2026-12-20 | One-line edit at `config/rag_pipeline_mcp_server.toml` line 7; `git diff --numstat` showed 1 insertion / 1 deletion. The AC-2 perturbation's revert step used `git checkout --`, which restored the pre-edit HEAD value and dropped the uncommitted change; the intended value was re-applied and the second perturbation (agent.toml side) reverted without touching this file |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-20 | 2026-12-20 | `RagPipelineConfig.load()` resolves the new value in the wiring case; agreement test and `tests/integration/test_standard_config_integration.py` green (285 passed together with the rag suite); solo perturbation of this file's `llm_url` failed `test_shipped_llm_urls_agree` naming this file with both resolved values; unit full suite rc=0 (20331 passed); fast gates Pass. diff-cover N/A: no `scripts/` change in this unit |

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
- **Requirement ID**: REQ-001 (align the rag config's LLM endpoint with the Agent's)
- **Source issue**: issues/20261220-094200_ragcfg001_rag-pipeline-llm-host.md (archived under issues/done/ 2026-12-20)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-105735_ragcfg001_rag-pipeline-llm-host.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-111109
- **Related target files**: `config/rag_pipeline_mcp_server.toml`
