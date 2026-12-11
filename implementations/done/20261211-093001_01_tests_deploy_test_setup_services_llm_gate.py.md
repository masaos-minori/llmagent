## Goal
Create script-level tests of the LLM readiness gate: `REQ-004` (six behaviors with loopback stubs and a sandbox), `REQ-003` (mandatory/optional semantics and exit codes pinned). The two precedence tests fail until seq 02 lands.

## Scope
**Release unit**: llm-gate-path

- In scope: one new test module.
- Out of scope: any edit of `tests/deploy/test_setup_services_eventbus.py` or the script.

## Assumptions
- `tests/deploy/` is not a package, so helpers of `test_setup_services_eventbus.py` cannot be imported; the small helpers are copied.
- The script runs a workflow pre-flight before the LLM gate (script lines 35-89): the sandbox needs `config/workflows/default.json` and a `db/workflow.sqlite` created from `build_workflow_schema_sql()` (`from db.schema_sql import build_workflow_schema_sql`, as the Event Bus test does).
- After a passing gate the script reaches the Event Bus credential check; with `EVENTBUS_AUTH_TOKEN` unset it exits non-zero before any service starts, which is the stop point of the healthy cases.
- `/opt/llm/config/agent.toml` exists on this host, so every case sets `LLMAGENT_CONFIG_DIR` to a sandbox directory.
- Tests depend on `uv` as the existing Event Bus gate tests do.

## Design decisions
- One module with module-level helpers `_free_port`, `_start_canned`, `_make_sandbox`, `_run_setup` modeled on the Event Bus test (lines 58-170), without Event Bus seeding.
- Down endpoint = a port bound then closed (`_free_port`), so the probe fails fast with connection refused.
- `LLM_HEALTH_RETRIES=2`, `LLM_HEALTH_INTERVAL=1` (an integer; the script multiplies it in bash arithmetic).

## Alternatives considered
N/A: the Plan fixed the sandbox-copy pattern; importing the other test module is not possible (not a package).

## Implementation
### Target file
`tests/deploy/test_setup_services_llm_gate.py` (new)

### Procedure
1. Create the module with a docstring naming the gate and the sandbox approach, and the imports it needs (`http.server`, `os`, `pathlib`, `shutil`, `socket`, `sqlite3`, `subprocess`, `threading`, `pytest`, `from db.schema_sql import build_workflow_schema_sql`).
2. Add the helpers and a `_sandbox(tmp_path, checkout_ports, deployed_ports=None)` builder that copies `deploy/setup_services.sh` and `deploy/load_env.sh` into `tmp_path/deploy`, copies `config/workflows/default.json` and `config/eventbus.toml`, creates `db/` with a seeded `workflow.sqlite`, writes `config/agent.toml` (the checkout copy) with `memory_embed_url` and `llm_url` of the given ports, and, when the deployed-ports argument is given, writes `deployed/agent.toml` the same way.
3. Add the six tests below; each calls `_run_setup` with `LLMAGENT_CONFIG_DIR` set to `tmp_path/deployed` (an empty directory when no deployed file is wanted).
4. Run them against the unchanged script and confirm the two precedence tests fail.

### Method
- `test_gate_both_healthy_passes` (new): both stubs 200; stdout contains `OK: remote LLM services healthy`; stderr has no `LLM services did not become ready`.
- `test_gate_agent_llm_down_aborts` (new): `llm_url` port closed; returncode 1; stderr contains `[FATAL] LLM services did not become ready` and names `agent-llm`.
- `test_gate_embed_llm_down_warns_and_continues` (new): `memory_embed_url` port closed; stderr contains `[WARN] embed-llm unreachable`; no gate `[FATAL]` line.
- `test_gate_embed_llm_down_strict_aborts` (new): same plus `LLM_GATE_STRICT=1`; returncode 1 and the gate `[FATAL]` line.
- `test_deployed_config_wins_over_checkout` (new): deployed file points to healthy stubs, checkout file to closed ports; the gate passes and stdout names the deployed `agent.toml` path.
- `test_checkout_config_used_when_deployed_absent` (new): `LLMAGENT_CONFIG_DIR` points to a directory without `agent.toml`; the checkout file points to healthy stubs; the gate passes and stdout names the checkout path.

### Details
- New helper and test names are all (new): `_start_canned` (new), `_make_sandbox` (new), `_run_setup` (new), `test_gate_both_healthy_passes` (new), `test_gate_agent_llm_down_aborts` (new), `test_gate_embed_llm_down_warns_and_continues` (new), `test_gate_embed_llm_down_strict_aborts` (new), `test_deployed_config_wins_over_checkout` (new), `test_checkout_config_used_when_deployed_absent` (new).
- Assert on stable fragments only (`OK: remote LLM services healthy`, `[WARN] embed-llm unreachable`, `[FATAL] LLM services did not become ready`, the printed path); the printed-path line is the Japanese echo text of seq 02, so assert the path string only.
- Use `start_new_session=True` and a 180 s timeout as in the Event Bus test; stop the stub servers in a `finally` or a fixture.

## Compatibility considerations
- Additive test module; no existing test changes.

## Security considerations
- Loopback stubs and a sandbox only; no real host is contacted and nothing is written under `/opt/llm` (the sandbox sets every `DEPLOY_*` override and `WORKFLOW_JSON`, `LLMAGENT_CONFIG_DIR`, `EVENTBUS_CONFIG_PATH`).

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/deploy/test_setup_services_llm_gate.py -q`: before seq 02 the two precedence tests fail; after it all pass.
- `uv run pytest tests/deploy -q` passes after seq 02.
- `uv run ruff format` and `uv run ruff check` on the file.

## Completion criteria
- The module asserts the six behaviors of `REQ-004`; the abort and warn tests pin `REQ-003`; the two precedence tests fail against the unchanged script.

## Out of Scope
- Editing `deploy/setup_services.sh`, the Event Bus gate test, or any docs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the helpers and sandbox builder | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 2 | Add the six tests | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 3 | Run them against the unchanged script and confirm the precedence tests fail | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 4 | Run ruff format and ruff check on the file | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |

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
- **Requirement ID**: `REQ-003`, `REQ-004`
- **Source issue**: issues/20261210-095557_llmgate001_llm-gate-config-root.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-090920_llmgate001_llm-gate-config-root.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093001
- **Related target files**: `tests/deploy/test_setup_services_llm_gate.py` (new)
