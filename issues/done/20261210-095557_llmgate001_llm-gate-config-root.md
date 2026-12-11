# Read the LLM readiness gate's URLs from the deployed configuration and add tests for the gate

## Priority
Medium

## Summary
`deploy/setup_services.sh` waits for the `agent-llm` and `embed-llm` services using URLs it reads from the repository checkout's `config/agent.toml`, while the Agent started by `deploy/start_agent.sh` reads the deployed configuration under `/opt/llm/config`. The two files can differ, so the gate can pass or fail for a different endpoint than the one the Agent uses. The gate's three outcomes (mandatory `agent-llm`, optional `embed-llm`, strict mode) also have no test. Align the gate with the deployed configuration and pin the gate's behavior.

## Background
- `read_llm_base` opens `"${REPO_ROOT}/config/agent.toml"` for `llm_url` and `memory_embed_url` (`deploy/setup_services.sh:106-117`). `REPO_ROOT` is the checkout the script is run from (`deploy/setup_services.sh:18`) (Explicit in code).
- The Agent runs with `LLMAGENT_CONFIG_DIR` set to the deployed configuration directory (`deploy/start_agent.sh:309`), and `deploy/deploy.sh` copies the `config/*.toml` files to it (Explicit in code). The same script already prefers `/opt/llm/config/eventbus.toml` and falls back to the repository copy for the Event Bus (`deploy/setup_services.sh:186-190`), and reads the workflow JSON from `/opt/llm/config` (`:35`), so the LLM gate is the one configuration read that uses the checkout only (Explicit in code).
- The gate's behavior: `agent-llm` not healthy aborts; `embed-llm` not healthy warns and continues unless `LLM_GATE_STRICT=1` (`deploy/setup_services.sh:126-166`) and the guide documents that contract (`docs/90_deployment/deployment_01_deployment.md:159`, `:353`) (Explicit in code and docs).
- No test covers it: `rg "LLM_GATE_STRICT|read_llm_base|HEALTH_URL_EMBED" tests` returns nothing. The existing deploy tests cover the Event Bus gate (`tests/deploy/test_setup_services_eventbus.py`) and the Audit Writer section (`tests/deploy/test_setup_services_audit_writer.py`) (Operationally observed).
- The two checked-in files carry different `llm_url` hosts (`config/agent.toml:84` and `config/rag_pipeline_mcp_server.toml:7`); which is current is an operator matter and is not part of this issue.

## Problem
The gate answers "is the LLM the Agent will call reachable" from a file the Agent does not read. After an operator edits the deployed configuration, or when the checkout is older than the deployment, the gate can wait on a stale endpoint, abort a healthy start, or pass while the Agent's real endpoint is down. Because it has no tests, a change to either branch would also go unnoticed.

## Reason for Change
`setup_services.sh` is the pre-flight gate of the production start sequence, and its documented guarantee is that the Agent's mandatory LLM is checked. Reading the wrong file defeats that guarantee silently. Nothing fails today; the exposure is a wrong readiness verdict, which is why the priority is Medium.

## Implementation Intent
Resolve the configuration file the way the Event Bus branch does: the deployed file first, the checkout as the development fallback, with an override variable for tests, and report which file was read. Keep the mandatory and optional semantics unchanged. Add tests that drive the gate against stub HTTP endpoints for each outcome.

## Target Files or Areas
- `deploy/setup_services.sh`
- `tests/deploy/test_setup_services_llm_gate.py`
- `docs/90_deployment/deployment_01_deployment.md`

## Required Changes
- Replace the repository-only path in `read_llm_base` with a resolved path (override variable, then `/opt/llm/config/agent.toml`, then `${REPO_ROOT}/config/agent.toml`) and print the path used.
- Add `tests/deploy/test_setup_services_llm_gate.py` following the stub-server pattern of the Event Bus gate test, covering: both healthy, `agent-llm` down aborts, `embed-llm` down warns and continues, `embed-llm` down with `LLM_GATE_STRICT=1` aborts, and the path precedence.
- Update the guide sentence that says the endpoints are read from `config/agent.toml` to name which file wins.

## Constraints
- The mandatory and optional semantics, the retry count and interval variables, and the exit codes stay unchanged.
- Tests use stub servers on loopback and a sandboxed config directory; no real host is contacted and `/opt/llm` is not written.
- No credential or URL of a real host is added to a test or a document.
- The scripts' Japanese echo text stays in Japanese; docs text is English and follows `skills/DESIGN.md` Docs content policy.

## Acceptance Criteria
- With a deployed configuration present, the gate probes the URLs from that file even when the checkout holds different values; without it, the checkout file is used.
- The five behaviors above are each asserted by a test that fails before the change where it concerns path resolution and passes after it.
- The guide states which configuration file the gate reads.
- `uv run pytest tests/deploy -q`, `bash -n deploy/setup_services.sh`, and the docs gates pass.

## Testing Expectations
- New script-level tests with loopback stub servers and a sandbox config directory, using the existing deploy-test helpers.
- Mutation check: restore the repository-only path and confirm the precedence test fails.
- `uv run python tools/run_validation_gates.py --full`, including the repository's shell lint gate.

## Documentation Impact
`docs/90_deployment/deployment_01_deployment.md` states the source and precedence of the LLM readiness URLs and keeps the documented mandatory and optional behavior, as boundaries and operator steps only.

## Out of Scope
- Which LLM host values are correct, and the difference between the two `llm_url` values in the checked-in files.
- Starting or provisioning the LLM services.
- The Event Bus and Audit Writer gates and the `.env` loader (`issues/20261210-095529_envsec001_env-loader-secret-leak.md`).
- Python-side configuration resolution.

## Dependencies
- N/A: none. No open issue targets `deploy/setup_services.sh`; re-verify the line numbers before editing.

## Unresolved Questions
- Whether operators edit the deployed `/opt/llm/config/agent.toml` or the checkout and redeploy (`不明`; this decides how often the two files diverge, and the issue assumes both happen).
- Whether the gate should also probe the Agent's other endpoints configured in the deployed files (`不明`; out of scope here).
- Whether the override variable name should reuse an existing one such as `LLMAGENT_CONFIG_DIR` (`Needs confirmation`; the Event Bus branch uses `EVENTBUS_CONFIG_PATH`).

## AI Implementation Instruction
Keep the diff to the three target files. Do not change retry or strictness semantics, exit codes, or any LLM host value. Use loopback stubs and a sandbox directory in tests. Run `bash -n` and the deploy tests and report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-095557
- **Related target files**: `deploy/setup_services.sh`, `tests/deploy/test_setup_services_llm_gate.py`, `docs/90_deployment/deployment_01_deployment.md`
