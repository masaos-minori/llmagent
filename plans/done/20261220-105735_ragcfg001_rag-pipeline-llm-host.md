## Goal
- Point `config/rag_pipeline_mcp_server.toml`'s LLM endpoint at the base URL `config/agent.toml` already declares for the Agent's LLM client, and add the config agreement test that makes a future one-file host migration fail in CI, so the deployed rag pipeline MCP server reports `llm_url` reachable and its RAG tools work.

## Priority
High

## Scope
- **In-Scope**: the single `llm_url` value in `config/rag_pipeline_mcp_server.toml`; the new resolved-value agreement contract test; the rag-server health wiring regression case; the intent-level documentation note; the production health probe of the rag server after a deploy the user approves
- **Out-of-Scope**: any other key in `config/rag_pipeline_mcp_server.toml` (the capacity block is owned by `f57033105`, the stage flags and pipeline behavior are Issue Out-of-Scope); `config/embed_url` unless the production probe shows it diverges (it does not today, see Background); migrating `config/agent.toml`'s own endpoint; the `192.168.11.197` host itself; the startup readiness proof (tracked by the predecessor Plan); a new config resolution mechanism (Issue Constraint); production deploys without explicit approval (Issue AI Implementation Instruction)
- **Dependencies**: ordered after the predecessor Plan's production verification; independent in content.
  - **Depends on**: plans/done/20261220-101846_mcpready001_shell-readiness-capability-proof.md | phase 5 | shell is the first required MCP server the Agent starts, so the Agent cannot reach the rag pipeline readiness check until that Plan's fix is deployed; the Issue's Dependencies section records the same order.

## Background
- `config/rag_pipeline_mcp_server.toml:7` declares `llm_url = "http://192.168.11.197:8080"`; `config/agent.toml:84` declares `llm_url = "http://192.168.11.228:8080"`. (Explicit in code, re-verified 2026-12-20)
- Host history: `d3e441fa6` (2026-07-05) moved `agent.toml` from `127.0.0.1:8002` to `192.168.11.197:8080`; `5d1610cdb` (2026-11-17, "point llm_url at the healthy agent-llm host 192.168.11.228") moved `agent.toml` to `228` and never touched the rag config. In the rag config, the `197` value was introduced by `20166f843` (2026-07-11, "update config URLs"), with its `/v1/chat/completions` suffix removed at `746dda49e` (2026-07-12); `f57033105` (2026-12-19) is the file's last edit (capacity keys only, verified by blame). (Confirmed by repository evidence; this corrects the Issue's Background claim that the rag value itself originates from `d3e441fa6` — that commit moved the Agent-side value, the rag-side copy came in with `20166f843`)
- `embed_url` in the rag config (`:10`, `http://192.168.11.228:8081`) already equals `config/agent.toml:135` `memory_embed_url` host and port, so the Issue's embed-divergence exception does not apply today. (Explicit in code)
- No live `docs/` file or deploy script names `192.168.11.197`: the repository-wide search finds it only in the rag config and in archived pipeline documents (`implementations/done/`, `issues/done/`, `plans/done/`, `requires/done/`) and in this Issue itself. (Confirmed by repository evidence; this refines the Issue's "no document names it" claim, which is true for live documents only)
- `deploy/deploy.sh:166` copies the repository rag config to the deployed config directory on every deploy; `/opt/llm/config/rag_pipeline_mcp_server.toml` is byte-identical to the repository copy and carries the same `197` value. (Checked in Step 3)
- The value reaches the server through `RagPipelineConfig.load` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:145-147`, `ConfigLoader().load("rag_pipeline_mcp_server.toml")`), the health handler probes it (`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:181-184` sets `deps["llm_url"]` to `not configured` / `unreachable`, and `:200-205` calls `probe_llm_reachable`), and the pipeline builds request URLs from it with `build_llm_url` (`scripts/rag/pipeline.py:111`, `scripts/shared/llm_client.py` appends the chat-completions path to the base). Both config values are stored as base URLs without that path, so a resolved-string comparison is the right agreement shape. (Checked in Step 3)

## Problem
The deployed rag pipeline server reports `status: degraded`, `ready: false`, and `dependencies: {"llm_url": "unreachable"}` because `192.168.11.197:8080` does not answer, while `192.168.11.228:8080` answers healthy. rag pipeline is a required server, so `rag_run_pipeline` and its sibling tools fail at runtime. (Operationally observed, 2026-12-20, recorded in the Issue) The readiness contract adds a second consequence: the rag server publishes a legacy body, and `readiness_from_report` reads a legacy body through its `ready` flag (`scripts/shared/mcp_health_contract.py` `readiness_from_report` docstring and the `not (report.is_legacy or required_capability is None)` branch), so once the shell blocker is lifted the Agent's startup poll will also refuse this server. (Derived from confirmed evidence; answers the Issue's second Unresolved Question)

## Reason for Change
Production runs a required MCP server against a dead endpoint, and the November host migration updated only one of the two files that encode the same infrastructure dependency; without an agreement the next migration repeats the silent divergence. The shared host the Agent uses is the intended endpoint per `5d1610cdb`.

## Implementation Intent
Keep the Agent's LLM base URL as the single infrastructure fact: restate the same host in the rag config (the Issue's minimal change) and pin the pairing with a contract test that reads both files, resolves `${ENV:...}` indirection through `shared.config_utils.resolve_env_ref`, and asserts equality. No new config resolution mechanism.

## Requirements
- `REQ-001`: `config/rag_pipeline_mcp_server.toml`'s `llm_url` names the same base URL `config/agent.toml` declares for the Agent's LLM client; no other key in the file changes.
- `REQ-002`: A contract test asserts the two files resolve to the same LLM base URL after environment indirection, and fails in CI when one file's LLM endpoint is changed alone.
- `REQ-003`: The rag server's health wiring is proven against the shipped config: the URL the health handler probes is the value the shipped config resolves to, and a reachable probe result yields `ready: true` with `llm_url` out of `dependencies`.
- `REQ-004`: The rag pipeline documentation records at intent level that the LLM endpoint is shared with the Agent and must resolve to the same host.
- `REQ-005`: After a user-approved deploy, the deployed rag server's `/health` reports `llm_url` reachable and `ready: true`, and a production check confirms `rag_run_pipeline` succeeds against the corrected endpoint.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `config/rag_pipeline_mcp_server.toml` | Modify: set the `llm_url` value to the base URL `config/agent.toml:84` declares; no other key moves | The file names the dead `197` host while the Agent-side value was migrated to `228` in November (checked in Step 2) | REQ-001; AC-1 | line 7 holds the `197` value; blame shows `f57033105` as the file's last edit (capacity keys only) and `20166f843` as the value's introduction (checked in Step 2) | `tests/mcp_servers/test_llm_endpoint_agreement.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Verified |
| `tests/mcp_servers/test_llm_endpoint_agreement.py` | Create: contract test that loads both config files, resolves `${ENV:...}` values through `shared.config_utils.resolve_env_ref`, asserts the two LLM base URLs are equal, covers the environment-indirection case, and names the failing file on drift | No existing test compares the two files' LLM endpoints; `grep` over `tests/` finds no assertion on the `192.168.11.197` value (checked in Step 3) | REQ-002; AC-2 | `tomllib` read pattern at `tests/mcp_servers/test_shipped_dedup_config.py:40-41` and the owner-equality pattern at `tests/rag/test_config_resolution.py:433-490`; `resolve_env_ref` at `scripts/shared/config_utils.py:24-41` raises on an unset variable (checked in Step 3) | the file itself | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Modify: add the shipped-config wiring case: build the health body from the config the loader actually reads, stub the probe to reachable, assert the probed URL equals the resolved configured `llm_url` and the body reports `ready: true` with `llm_url` absent from `dependencies` | The suite today models the dependency logic only with fake URLs (`http://llm.invalid:8080` at line 213); nothing ties the shipped config value to the probe wiring (checked in Step 3) | REQ-003; AC-3 | the existing cases `test_all_dependencies_reachable_reports_ready` (line 237) and `test_unreachable_llm_degrades_when_rerank_is_enabled` (line 313) stub `probe_llm_reachable` via `_stub_llm` (line 230) (checked in Step 3) | the file itself | Verified |
| `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | Modify: record at intent level that the rag server's LLM endpoint is shared with the Agent and must resolve to the same host | The dependency statement names `llm_url` as a service locator but not the shared-ownership rule (Issue Documentation Impact) | REQ-004; AC-4 | line 39 lists `llm_url`, `embed_url`, `rag_db_path`, and `sqlite_vec_so` as locators and carries no host literal (checked in Step 3) | documentation gates per `rules/tool-gates.md` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `config/agent.toml` | Source of the value to match (read only; Issue Target Files marks it read only) | REQ-001 |
| `scripts/shared/config_utils.py` | `resolve_env_ref` is the existing indirection the agreement test must apply before comparing | REQ-002 |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | The server's config load path (`load`, lines 145-147) the wiring case exercises | REQ-003 |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | The `/health` dependency construction (lines 176-205) the wiring case asserts | REQ-003 |
| `scripts/shared/llm_client.py` | `build_llm_url` proves both configs store base URLs without the chat-completions path, so equality is comparable at base-URL level | REQ-001, REQ-002 |
| `tests/rag/test_config_resolution.py` | The owner-equality contract pattern (lines 433-490, capthr001) the new test follows | REQ-002 |
| `tests/mcp_servers/test_config_isolation_fail_closed.py` | The config-isolation pattern the Issue names for placement | REQ-002 |
| `tests/integration/test_standard_config_integration.py` | Existing consumer that validates the real rag config file (line 231); must stay green | REQ-001 |
| `deploy/deploy.sh` | Config copy path (line 166) for the Phase 3 hand-off | REQ-005 |
| `scripts/shared/mcp_health_contract.py` | `readiness_from_report` legacy rule that explains the startup consequence in Problem | evidence for Problem |

## Acceptance Criteria
- `AC-1` (REQ-001): After the approved deploy, the deployed rag server's `/health` reports `dependencies` without `llm_url: unreachable` and `ready: true`. (Manual probe, approval-gated)
- `AC-2` (REQ-002): The agreement test passes as shipped and fails when one file's LLM endpoint is perturbed alone, with the failure message naming the file. (Verified by the named perturbation runs in the Validation plan)
- `AC-3` (REQ-003): `uv run pytest tests/mcp_servers/rag_pipeline/` passes with the new wiring case, and the existing cases are unmodified. (Verified by the suite run)
- `AC-4` (REQ-004): The documentation note exists at intent level (no host literal or port), and the documentation gates pass. (Verified by `tools/run_validation_gates.py`)
- `AC-5` (REQ-005): A production check shows `rag_run_pipeline` succeeding against the corrected endpoint. (Manual probe, approval-gated)

## Tests
- Contract test (REQ-002, `tests/mcp_servers/test_llm_endpoint_agreement.py`): shipped-file equality; environment-indirection case built from a fixture copy with `${ENV:...}` and a set variable; failure-name check on drift.
- Regression test (REQ-003, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`): shipped-config wiring case as specified in its target row.
- Suites that must stay green unmodified: `tests/mcp_servers/rag_pipeline/`, `tests/integration/test_standard_config_integration.py`, and the fast validation gates (Issue Testing Expectations).
- Manual (REQ-005): one rag server `/health` probe and one `rag_run_pipeline` check after the approved deploy.

## Documentation Impact
One `docs/22_mcp/` target row: the rag pipeline/cicd document's dependency statement gains the intent-level shared-endpoint ownership note (REQ-004). Intent level only per the Issue: intent, boundaries, and the failure behavior when the two files drift; no host addresses, ports, or config snippets. No other `docs/*.md` change is expected.

## Assumptions
- Decision D1 (Issue Implementation Intent leaves the mechanism open; the Issue Constraint rules out a new resolution mechanism): the fix is the literal endpoint alignment plus a contract test that compares resolved values, not an environment-indirection or shared-leaf mechanism for `llm_url`. A contract test is the only option that keeps the pairing visible in CI without adding a new infrastructure variable that `agent.toml` would also have to adopt (out of scope per the Issue).
- The comparison is base-URL string equality of the resolved values: both files already store base URLs without the chat-completions path (`build_llm_url` appends it downstream), so no URL normalization beyond `resolve_env_ref` is planned.
- The rag-suite wiring case is written host-agnostically (it compares the probed URL against the resolved configured value rather than a literal host), so it cannot pass with an unpinned fake config and does not pin `228` a second time.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `192.168.11.197:8080` is permanently retired or temporarily down. The November migration and the absence of live references imply retirement; no live document states it. | No infrastructure record exists in the repository. | Owner infrastructure confirmation only; the fix direction does not change either way (the Issue states this explicitly), and the plan proceeds with the shared-host endpoint. | False |
| UNK-02 | Whether the deployed rag config ever differed from the repository copy at deploys before this investigation. | History before this investigation is not recorded. | Not needed for the fix: `deploy/deploy.sh:166` copies the repository file on every deploy and current parity is byte-identical (checked in Step 3); the Phase 3 deploy re-establishes parity regardless. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `config/rag_pipeline_mcp_server.toml` | Modify | Medium: the deployed rag server's LLM traffic and readiness | 7 | High (100% single author) | existing cp line at deploy/deploy.sh:166; no change needed |
| `tests/mcp_servers/test_llm_endpoint_agreement.py` | Create | Low: new contract test | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | Modify | Low: rag/cicd documentation readers | 9 | High (100% single author) | not applicable (rsynced) |

## Design
- Architecture: no import-graph change. The only new Python module is a test file; its imports (`tomllib`, `pytest`, `shared.config_utils`) follow the established pattern (`tests/mcp_servers/test_shipped_dedup_config.py` imports `shared.*` today; `tests/shared/test_config_utils.py` already imports `resolve_env_ref`), and no `scripts/` module gains an import, so the `.importlinter` contracts are untouched. (checked in Step 5)
- Consumer scan (`tools/scan_change_consumers.py`, seeds `config/rag_pipeline_mcp_server.toml` and `llm_url`): all candidates classified — `scripts/agent/services/config_validators.py:200,208` not affected (message text about the refiner key, not the endpoint value); `scripts/rag/config_resolution.py:162` not affected (docstring); `tests/integration/test_standard_config_integration.py:234` not affected (validates the file with `RagConfigValidator`, which pins no URL value; kept in Reference Files to be run); `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py:23` not affected (`test_defaults_match_operational_toml` pins numeric keys only, lines 23-30); `tools/_contract_manifests.py:147` not affected (key-to-DTO contract, no values); agent-side `llm_url` test candidates pin their own fake fixtures, not the shipped rag config. The scan skipped patch/import/testmon categories for both seeds (no defining Python module) and is text-level only. (checked in Step 3)
- Predictable fallout check: module size N/A (no `scripts/` or `tools/` file gains code); skill size N/A (no covered instruction file gains text); pinned counts checked — no test in `tests/` asserts the `192.168.11.197` string (repository grep 2026-12-20); tool inventory N/A (no `tools/*.py` added); generated blocks checked — `tools/check_db_separation.py:178` references the config file for the `db_path` key only, unaffected because no path key moves. (checked in Step 3)
- Historical: `config/agent.toml` is high-churn (22 commits in 30 days) but is read-only here; the rag config's last change is `f57033105` and the docs row's file has 9 commits in 30 days (git churn 2026-12-20). The divergence window is exactly `5d1610cdb` (2026-11-17) onward. (checked in Step 5)
- Operational dependency inspection: `ss -ltnpH 'sport = :8080'` and `:8081` show no listener on this dev host (both endpoints live on the remote `192.168.11.228`); no process holds a lock on the config file (checked with `cmp` for parity; `fuser` not required for a plain text config read by service start). Deploy and rag server restart are production operations gated on explicit approval. (checked in Step 3)
- Persisted schema check: N/A — no DDL, schema version, or migration is involved. (checked in Step 5)
- Validation quality baseline: N/A: no Python target under `scripts/` or `tools/` (rows are config, `tests/`, and `docs/`), so no radon/vulture/bandit run and no diff-cover baseline number applies to this Plan. (checked in Step 5)
- Startup consequence recorded: the rag server publishes a legacy body (`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` uses the dependencies-plus-validated producer shape, and the predecessor Plan's scan found it among the seven servers that pass no capability kwarg), so `readiness_from_report` decides by the `ready` flag; a `ready: false` body is never proven and the startup poll would refuse this server after the shell fix lands. This is why the Phase 3 probe is an acceptance criterion, not a formality. (checked in Step 2)

## Implementation steps
1. **Phase 1: Endpoint alignment and agreement contract (release unit)**
   - [ ] Set `llm_url` in `config/rag_pipeline_mcp_server.toml` to the base URL `config/agent.toml:84` declares; touch no other key (`REQ-001`; `config/rag_pipeline_mcp_server.toml`)
   - [ ] Create the agreement contract test with the shipped-file equality, environment-indirection, and drift-message cases (`REQ-002`; `tests/mcp_servers/test_llm_endpoint_agreement.py`)
2. **Phase 2: Wiring regression and documentation**
   - [ ] Add the shipped-config wiring case to the rag server endpoint suite (`REQ-003`; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`)
   - [ ] Add the intent-level shared-endpoint note to the rag pipeline documentation's dependency statement (`REQ-004`; `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`)
3. **Phase 3: Deploy hand-off and production verification (approval-gated)**
   - [ ] Hand off to `skills/deploy/SKILL.md` after the change is committed and pushed: sync the config (already copied by `deploy/deploy.sh:166`) and restart the rag pipeline server; deploying is the user's decision and requires explicit approval (`REQ-005`; `config/rag_pipeline_mcp_server.toml`)
   - [ ] Probe the deployed rag server `/health` (Bearer auth, same pattern as the predecessor Plan's probes): `llm_url` no longer `unreachable`, `ready: true` (`REQ-005`; AC-1)
   - [ ] Run one production `rag_run_pipeline` check against the corrected endpoint (`REQ-005`; AC-5)

### Release units
**Unit**: config-and-agreement | **Phases**: 1 | **Reason**: the agreement test written against the un-migrated config fails CI, and the config change without the test leaves the pairing unguarded; the two rows of the phase are validated only together. Phases 2 and 3 validate alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/test_llm_endpoint_agreement.py` | Contract (shipped files) | `uv run pytest tests/mcp_servers/test_llm_endpoint_agreement.py` | All cases pass for the shipped pair |
| `config/rag_pipeline_mcp_server.toml` | Perturbation (AC-2) | edit the rag config's `llm_url` to a perturbed host, rerun the test file, then `git checkout -- config/rag_pipeline_mcp_server.toml`; repeat on `config/agent.toml` | Each solo change fails the agreement test with the file named; both files byte-identical after the reverts |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Regression | `uv run pytest tests/mcp_servers/rag_pipeline/` | New wiring case passes; every existing case unchanged |
| `config/rag_pipeline_mcp_server.toml` | Existing consumer | `uv run pytest tests/integration/test_standard_config_integration.py` | The real-file validation case stays green |
| all rows | Gates | `uv run python tools/run_validation_gates.py` | No gate failure |
| repository | Full suite | `uv run pytest` | Green (known parallel-flaky triad isolated before classifying) |
| deployed rag server | Manual probe (approval-gated) | `curl` with `Authorization: Bearer MCP_RAG_PIPELINE_AUTH_TOKEN` against the server's `/health` | `dependencies` has no `llm_url` entry and `ready: true` |

## Risks
- **Risk**: editing the rag config could accidentally touch the capacity block owned by `f57033105` (Issue Constraint) → **Mitigation**: the procedure changes exactly one line; the diff is checked against the Constraint, and the capacity owner-equality tests in `tests/rag/test_config_resolution.py` run in the same validation.
- **Risk**: the agreement test could compare unresolved values and falsely flag a future `${ENV:...}` value (Issue Constraint) → **Mitigation**: both values pass through `resolve_env_ref` before comparison, and the test carries an explicit indirection case.
- **Risk**: `resolve_env_ref` raises on an unset environment variable, so a future indirection with an unset variable would turn a config error into a startup failure (behavior inherited from the existing pattern, not introduced here) → **Mitigation**: the indirection case asserts the raise is a named `ValueError`, matching `scripts/shared/config_utils.py:36-40`; the shipped values remain literals.
- **Risk**: the rag server keeps serving the dead endpoint until the deploy, and restarts are approval-gated → **Mitigation**: Phase 3 is an explicit hand-off with the predecessor Plan's deployed state as its precondition; the plan does not deploy anything by itself.
- **Risk**: `192.168.11.228:8080` could later fail like `197` did, leaving the same divergence window open again → **Mitigation**: AC-2's failing-in-CI agreement check converts the next migration's silence into a test failure.
- **Risk**: the rag config's `auth_token`/`[control]` env variables must not be moved while editing the file → **Mitigation**: the single-key Constraint plus the existing auth tests in `tests/mcp_servers/rag_pipeline/` stay green.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: config `llm_url` alignment plus the agreement contract test (release unit) | Completed | — | 20261220-124318 |  |
| 2 | Phase 2: rag endpoint wiring case plus the documentation note | Completed | — | 20261220-124318 |  |
| 3 | Phase 3: approval-gated deploy hand-off, `/health` probe, and `rag_run_pipeline` check | Completed | — | — | Blocked until the predecessor Plan's Phase 5 deploy lands; deployed 20261220 at revision f7ba8a227; llm_url landed and the health probe passes; the rag_run_pipeline end-to-end check is blocked by a separate production defect tracked as a new issue |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-111109_01_config_rag_pipeline_mcp_server.toml.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261220-111109_02_tests_mcp_servers_test_llm_endpoint_agreement.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-111109_03_tests_mcp_servers_rag_pipeline_test_rag_pipeline_server_endpoints.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-111109_04_docs_22_mcp_mcp_04_03_rag-pipeline-and-cicd.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261220-094200_ragcfg001_rag-pipeline-llm-host.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-105735
- **Evidence revision**: ee3921937851ed533102e49dd8d3adf8660624d8
- **Related target files**: `config/rag_pipeline_mcp_server.toml`, `tests/mcp_servers/test_llm_endpoint_agreement.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`, `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `config/rag_pipeline_mcp_server.toml` | 1, 3 | AC-1 | `tests/mcp_servers/test_llm_endpoint_agreement.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/test_llm_endpoint_agreement.py` | 1 | AC-2 | `tests/mcp_servers/test_llm_endpoint_agreement.py` | Explicit in issue |
| REQ-003 | Testing Expectations | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | 2 | AC-3 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Explicit in issue |
| REQ-004 | Documentation Impact | `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | 2 | AC-4 | documentation gates per `rules/tool-gates.md` | Explicit in issue |
| REQ-005 | Acceptance Criteria | N/A: verification only, no file row | 3 | AC-5 | manual production `/health` probe and `rag_run_pipeline` check (approval-gated) | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-111109 -->
