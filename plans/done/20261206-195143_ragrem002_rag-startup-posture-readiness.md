## Goal
- Enforce the RAG MCP security-posture gate on every launch path by running it inside the FastAPI lifespan, and make `/health` readiness probe the configuration the running process actually uses with bounded probes for the dependencies it needs.

## Priority
High

## Scope
- **In-Scope**: posture gate invocation at lifespan start for all launch paths; readiness probes driven by the active process configuration DTO; bounded probes for RAG DB read plus required tables, sqlite-vec load, embedding endpoint, and conditional LLM; documented liveness/readiness semantics; non-secret runtime fingerprint in readiness details; startup-path and probe-failure tests; documentation update.
- **Out-of-Scope**: Agent-side startup validation; comparing Agent and RAG MCP database paths.
- **Dependencies**: depends on the immutable runtime configuration DTO produced by the prior plan for the RAG runtime tool contracts (conditional LLM probe and the readiness config read both consume its fields).
  - **Depends on**: plans/20261206-193117_ragrem001_rag-runtime-tool-contracts.md | phase all | the readiness probes read the runtime DTO fields (`use_mqe`, `use_rerank`, `use_refiner`) and must consume the same process configuration object that plan establishes; this plan waits for that plan.

## Background
The posture gate `_enforce_posture_gate()` currently runs only under `if __name__ == "__main__"` in `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, so an ASGI import has the posture object but never refuses to serve. `/health` re-loads the TOML on every request instead of using the process configuration, and probes only the embedding endpoint. The posture is a startup safety control; a launch path that bypasses it makes the control unreliable.

## Problem
An ASGI launch (for example `uvicorn mcp_servers.rag_pipeline.rag_pipeline_server:app`) can serve tools while the posture is failed, and health can probe a different endpoint than the live pipeline after a configuration file change. Readiness does not cover the RAG DB, sqlite-vec load, or the LLM dependency.

## Reason for Change
The posture gate is a startup safety control; a launch path that bypasses it makes the control unreliable. Production launches the server as an agent-managed subprocess of the name-dispatch binary, which honors `__main__`, but test-client and ASGI imports do not, so the enforcement is path-dependent today.

## Implementation Intent
Gate at the start of the lifespan using the existing posture object and refuse to publish tools or readiness until it validates; keep one behavior for direct, ASGI, test-client, and launcher starts. Probe from the process's immutable configuration DTO, add bounded RAG DB, sqlite-vec load, embedding, and conditional LLM probes, and carry the non-secret fingerprint in the readiness details. Do not add a new status service; reuse the existing posture object and health builder.

## Requirements
- `REQ-001`: Invoke the posture gate at the start of the lifespan and fail startup on a failed posture; no tool dispatch or readiness answer is available before the gate passes, with one behavior for direct, ASGI, test-client, and launcher starts.
- `REQ-002`: Readiness probes read the active process configuration (the runtime DTO from `REQ-001` of the dependent plan), not a per-request `ConfigLoader` reload; editing the TOML after startup does not change the endpoints probed by the running process.
- `REQ-003`: Add bounded probes: RAG DB read and required tables, sqlite-vec load (actual extension load, not path existence), the embedding endpoint, and the LLM endpoint only when MQE, rerank, or Refiner is enabled.
- `REQ-004`: Readiness fails for an unreadable DB, a missing required table, a sqlite-vec load failure, an unreachable embedding service, or a required-but-unreachable LLM service; liveness stays bounded and does not depend on external services.
- `REQ-005`: Keep `make_health_response` as the shared builder and its existing readiness derivation; document the liveness/readiness split (liveness unconditional, readiness derived from dependencies plus `validated`).
- `REQ-006`: Readiness details carry the runtime configuration fingerprint derived from the active process configuration, via the existing security block.
- `REQ-007`: No probe, log line, or readiness detail writes database paths, the extension path, internal hosts, tokens, or other secret values.
- `REQ-008`: Update the MCP startup and health documentation with the gate placement and the readiness definition.

## Implementation Target Files
**Freeze status**: Frozen (Step 8 Implementation Target Files Validation passed at 20261206; all rows `Verified`; overlap check with other Frozen Plans: no shared target row — the only tool finding (`docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, auditsql004 × ragrem001) does not involve this Plan).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | Bounded, cached probe functions for RAG DB read plus required tables, sqlite-vec load, embedding (existing), and conditional LLM | Today the module probes only the embedding endpoint; readiness must cover the other dependencies with time bounds | REQ-003, REQ-004, AC-4, AC-5 | `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` (probe_cache pattern, single consumer confirmed by consumer scan); `scripts/mcp_servers/rag_pipeline/rag_pipeline_security.py` `_sqlite_vec_check` shows path-existence-only today | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Call the existing gate at lifespan start; readiness handler uses the active process DTO instead of per-request reload; wire the probe results into the existing health response | Gate currently runs only under `if __name__ == "__main__"`; `_check_health_deps()` calls `ConfigLoader().load("rag_pipeline_mcp_server.toml")` per request | REQ-001, REQ-002, REQ-006, REQ-007, AC-1, AC-2, AC-3, AC-6 | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` end-of-file `__main__` block, `_lifespan`, `_check_health_deps()`; `scripts/mcp_servers/health_response.py` `ready` derivation | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | New unit tests for each probe, its bound, and its failure state | No test file exists for the probe module today; each probe failure must be covered | REQ-003, REQ-004, AC-4, AC-5 | Directory listing `tests/mcp_servers/rag_pipeline/` (no probe test file); existing coverage 92% with miss lines 48-50 in `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | N/A: documentation or test row | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py` | Startup-path tests: lifespan rejects a failed posture on the ASGI and test-client paths; direct `__main__` path keeps the non-zero exit | Existing file covers start/stop delegation only; no failed-posture startup test exists | REQ-001, AC-1, AC-2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py` current tests; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` `test_validated_posture_does_not_block_bind` shows gate is bind-only today | N/A: documentation or test row | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Update health-detail equality tests; add per-request config-change, probe-failure, and fingerprint-from-active-config tests | Equality tests pin the current health body; readiness details and the probe set change, and the per-request reload test (`test_config_load_failure_reports_degraded`) must be reworked to the DTO path | REQ-002, REQ-004, REQ-006, REQ-007, AC-3, AC-4, AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` current equality and degraded tests; `tests/mcp_servers/test_health_response.py` shape tests must stay green | N/A: documentation or test row | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Startup-path rejection tests for the test-client path and the no-secrets assertions for the new probe outputs | The file asserts the current bind-only gate semantics and the no-path/no-token detail view; both must extend to the lifespan gate | REQ-001, REQ-007, AC-1, AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` `test_block_carries_no_path_url_or_token`, `test_validated_posture_does_not_block_bind` | N/A: documentation or test row | Verified |
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Document the gate placement (lifespan start), the readiness definition, the probe set, and the liveness/readiness split | Documentation Impact from the issue; the current text describes the gate as a bind-time check | REQ-005, REQ-008, AC-7 | `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` current gate description | N/A: documentation row | Verified |
| `docs/00_index.md` | Add a "Document References by Task" row for the MCP startup/health task scope pointing at the MCP startup and health doc | No task row currently maps the MCP health task; `docs/00_index.md` grep confirms the doc is unregistered | REQ-008, AC-7 | `grep -F "mcp_02_02" docs/00_index.md` zero matches while `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` exists | N/A: documentation row | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/health_response.py` | Shared health builder whose `ready` derivation and unconditional `liveness: True` must stay unchanged (REQ-005); the security block already carries the posture `fingerprint` (`scripts/shared/security/posture_contract.py` `SecurityPosture`) | REQ-005, REQ-006 |
| `scripts/mcp_servers/server.py` | Base class dispatch routes; confirms no request can be served before the lifespan startup completes, so no dispatch-layer gate code is needed | REQ-001 |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | The runtime DTO whose `use_mqe`, `use_rerank`, `use_refiner` fields drive the conditional LLM probe; produced by the dependent plan | REQ-002, REQ-003 |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_security.py` | Existing posture checks (`_sqlite_vec_check`, `_llm_url_check`) show the current path-existence-only semantics that the load probe must upgrade | REQ-003 |
| `config/agent.toml` | Production launch path evidence for UNK-01: `cmd = ["/opt/llm/bin/mcp_rag_pipeline"]` launches the name-dispatch binary as an agent-managed subprocess | REQ-001, UNK-01 |
| `deploy/build_binaries.sh` | Launcher name dispatch means the production subprocess executes the module `__main__` block, so the production path already runs the gate; the implementation must keep that path's non-zero exit | REQ-001, UNK-01 |
| `scripts/agent/http_lifecycle.py` | Agent startup and health-poll behavior against a subprocess that fails startup; confirms a failed lifespan is observed as a start failure, not a runtime health flip | REQ-001, UNK-02 |
| `tests/mcp_servers/test_health_response.py` | Existing health-shape equality tests that must stay green; read to confirm no change is required | REQ-005, REQ-006 |
| `tests/mcp_servers/cicd/test_mcp_server_health_status.py` | Patches `probe_embed_reachable` by name; read to confirm the probe rename/extension does not break it | REQ-003 |
| `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` | Consumer-scan docs candidate that describes the health response; read to confirm its statement stays accurate under the new readiness rule | REQ-005 |

## Acceptance Criteria
- AC-1: Direct module start, ASGI import start, and test-client start all reject a failed posture (REQ-001).
- AC-2: No tool dispatch or readiness answer is available before the gate succeeds (REQ-001).
- AC-3: Editing the TOML after startup does not change the endpoints probed by the running process (REQ-002).
- AC-4: Readiness fails for an unreadable DB, a missing required table, a sqlite-vec load failure, an unreachable embedding service, or a required-but-unreachable LLM service (REQ-003, REQ-004).
- AC-5: Liveness stays bounded and does not depend on external services (REQ-004, REQ-005).
- AC-6: Readiness details carry the non-secret runtime fingerprint from the active process configuration, and no probe, log, or detail emits paths, hosts, or tokens (REQ-006, REQ-007).
- AC-7: The MCP startup and health documentation reflects the lifespan gate placement and the readiness definition, and `docs/00_index.md` has the task mapping row (REQ-008).

## Tests
- Unit tests for each startup path (direct `__main__`, ASGI import, test-client) rejecting a failed posture (REQ-001, AC-1, AC-2) in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py` and `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`.
- Unit tests for each probe and each probe failure state, including the time bound (REQ-003, REQ-004, AC-4, AC-5) in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py`.
- Updated existing health-detail equality tests plus a post-startup TOML-edit test proving the probed endpoints do not change (REQ-002, REQ-006, AC-3, AC-6) in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`.
- Whole-suite run and changed-path gates per `rules/toolchain.md`; `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` is omitted from the coverage configuration, so its changed lines are covered by the targeted unit tests and diff-cover, not by the omitted-file coverage report.

## Documentation Impact
Per `docs/00_index.md` "Document References by Task": no MCP health task row exists yet, so the Plan adds one pointing at the MCP startup and health document (`docs/22_mcp/mcp_02_02_startup-modes-and-health.md`), which must document the lifespan gate placement, the probe set, and the readiness definition (REQ-008, AC-7). `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` is read to confirm its health-response description stays accurate (REQ-005).

## Assumptions
- The gate failure under an ASGI server owns the process is handled by raising in the lifespan before yielding; uvicorn treats a startup exception as fatal and exits non-zero, and the TestClient raises at context entry — one observable behavior across paths without changing `scripts/mcp_servers/server.py` (judgment, falsifiable by the startup-path tests).
- The production direct-launch path keeps its current `SystemExit(1)` behavior via the `__main__` block calling the same gate function the lifespan calls.
- The fingerprint is carried by the existing security block derived from the active process configuration; no new response key is added to the shared builder, so `tests/mcp_servers/test_health_response.py` shape tests stay green (REQ-006 is satisfied through the `security` block; falsifiable by AC-6).
- The required-table set for the DB probe is derived from the public RAG DDL builder (`db.schema_sql.build_rag_schema_sql`, table names parsed from its `CREATE` statements), not a new list. Plan correction 2026-12-08 (Step 3a): the only existing constant, `scripts/db/recovery.py` `_REQUIRED_TABLE_BY_DOMAIN`, is private and lists only `documents` for `rag`, so it cannot define the search-path tables (`chunks`, `chunks_fts`, `chunks_vec`).
- The `docs/00_index.md` unregistered-doc finding is treated as a documentation gap this Plan closes; if the index is intentionally a partial key-docs list, the row decision is revisited at implementation.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | How production launches the server (generator of `/opt/llm/bin/mcp_rag_pipeline`, init scripts) — the issue left this unverified | None remaining: `config/agent.toml` `cmd = ["/opt/llm/bin/mcp_rag_pipeline"]` plus `deploy/build_binaries.sh` name-dispatch launch the `__main__` block as an agent-managed subprocess (`scripts/agent/http_lifecycle.py`) | Resolved by evidence at record revision `e1f441e4220edb2f322db9dc63819d84c816e23e`; exit-code behavior confirmed as non-zero on both paths | False |
| UNK-02 | Whether a gate failure should end the process or only fail the lifespan under an ASGI server that owns the process | Operational confirmation of the deployed uvicorn/unit behavior the issue asked for before fixing exit-code behavior | Design decision recorded in `Design` (fail the lifespan; startup exception is fatal for the owning server); confirm with the operator before the deployment step | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | Modify | Single consumer (`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`) plus two test files; no cross-server import | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify | Agent subprocess launch path, uvicorn ASGI path, TestClient tests; health consumer is the Agent lifecycle poll | 8 | High (96% single author) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | Create | Test-only | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py` | Modify | Test-only | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Modify | Test-only; pins the health body shape shared with the Agent reader contract | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Modify | Test-only | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Modify | Docs gate (`check_agent_docs`/`check_mcp_docs` consistency) | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/00_index.md` | Modify | Docs index consistency checks | 3 | High (100% single author) | not applicable (rsynced) |

## Design
Path B classification: a shared health builder's consumers span 6 MCP servers, the Agent lifecycle, and cross-server tests, and the change alters startup semantics across three launch paths.

Design decisions (Path B, `skills/python-design/SKILL.md` narrow application):
- **D1 — Gate placement**: call `_enforce_posture_gate()` at the start of `_lifespan()` before yielding; alternatives considered: middleware-level request refusal (rejected — a middleware can refuse responses but still publishes routes, violating AC-2) and keeping the `__main__`-only gate (rejected — bypassed by ASGI import, the issue's core problem). Compatibility: uvicorn treats a startup exception as fatal (non-zero exit), TestClient raises at context entry, and the direct path keeps `SystemExit(1)` through the same function; the Agent `scripts/agent/http_lifecycle.py` already treats subprocess startup failure as a start failure.
- **D2 — Probe source**: the readiness handler consumes the module-level process configuration DTO instead of `ConfigLoader().load()` per request; requires the dependent plan's DTO fields (`use_mqe`, `use_rerank`, `use_refiner`) for the conditional LLM probe. Alternatives: reload with change detection (rejected — AC-3 forbids post-startup endpoint drift).
- **D3 — Liveness/readiness**: keep `scripts/mcp_servers/health_response.py` unchanged; liveness stays unconditional `True` there, readiness remains the existing derivation (dependencies plus `validated`), with probe results flowing through the existing `deps` dict; the split is documented (issue's allowed alternative) rather than re-implemented, so the shared builder's consumers (6 servers) are unaffected.
- **D4 — Probe implementation**: new bounded, cached probe functions in `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` following the existing probe-cache pattern; sqlite-vec check becomes an actual extension load; DB probe reads the RAG store and required tables using the existing `scripts/db/` schema constants; all probes honor the existing timeout pattern and the no-secrets constraint.
- **D5 — Fingerprint**: no new response key; the fingerprint flows via the existing security block from the active-config posture (Assumptions).

Consumer scan results (`tools/scan_change_consumers.py`):
- `make_health_response`: 32 script candidates across 6 servers plus tests — `not affected: shared builder unchanged (D3)`; docs candidates in `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` (reference row) and the target doc row.
- `probe_embed_reachable`: consumers are the target server row and `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` (target row), plus `tests/mcp_servers/cicd/test_mcp_server_health_status.py` name-patch — `not affected: symbol name and signature preserved`.

Predictable fallout check:
- Module size: `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` (2814 B) and `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` (14944 B) both far below the 32768 B gate with modest planned growth — `not affected: no split row needed`.
- Skill size: no covered instruction file gains text — `not affected`.
- Pinned counts: no test pins the number of health detail keys; shape equality tests in `tests/mcp_servers/test_health_response.py` and `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` are covered as reference/target rows — `not affected: no new pinned-count row`.
- Tool inventory / generated blocks: `not affected`.

## Implementation steps
1. **Phase 1: Probe module**
   - [ ] Add bounded, cached probe functions for RAG DB read plus required tables, sqlite-vec actual load, embedding (existing, unchanged contract), and conditional LLM; conditional gate reads the DTO feature flags (REQ-003, REQ-004; `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`)
2. **Phase 2: Lifespan gate and active-config health**
   - [ ] Call the existing gate at the start of `_lifespan()` before yielding; keep the direct `__main__` path on the same function; health handler uses the process DTO instead of per-request reload (REQ-001, REQ-002; `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`)
3. **Phase 3: Tests**
   - [ ] New probe tests for each probe, its bound, and each failure state (REQ-003, REQ-004; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py`)
   - [ ] Startup-path tests for direct, ASGI, and test-client rejection of a failed posture (REQ-001; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py`)
   - [ ] Update health-detail equality tests; add post-startup TOML-edit and fingerprint-from-active-config tests (REQ-002, REQ-006; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`)
   - [ ] Extend gate-semantics and no-secrets assertions to the lifespan gate (REQ-001, REQ-007; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`)
4. **Phase 4: Documentation and deployment verification**
   - [ ] Update the MCP startup and health doc with the gate placement, probe set, and readiness definition (REQ-005, REQ-008; `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`)
   - [ ] Add the MCP startup/health task mapping row to the docs index (REQ-008; `docs/00_index.md`)
   - [ ] Run the full validation sequence per `rules/toolchain.md` for every changed path, and confirm the rebuilt `mcp_rag_pipeline` binary honors the gate on the production launch path (`config/agent.toml`, `deploy/build_binaries.sh` read-only checks; REQ-001, AC-1)

### Release units
**Unit**: readiness semantics with its tests | **Phases**: 2, 3 | **Reason**: the health handler change alters the readiness body and probe set that existing equality and gate-semantics tests pin, so Phase 2 cannot pass the suite until the Phase 3 test updates land.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | Unit, per-probe failure states and bounds | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | Pass |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Unit, three startup paths + equality tests | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Pass |
| `tests/mcp_servers/rag_pipeline/` | Changed-path gates + whole suite | `uv run pytest` | Pass; no regression in `tests/mcp_servers/test_health_response.py` or `tests/mcp_servers/cicd/test_mcp_server_health_status.py` |
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`, `docs/00_index.md` | Docs consistency gates | `uv run python tools/run_validation_gates.py` (docs checkers) | Pass |
| Whole suite + gates | Full sequence | `uv run python tools/run_validation_gates.py` (full mode) | Pass; diff-cover ≥ 90% on changed lines |

Coverage baseline (single full-suite run recorded once for this batch, per `rules/ai-execution.md` Tool Usage idempotency): whole `scripts/` total 96%; this cycle's targets — `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` 92% (miss lines 48-50), `scripts/mcp_servers/rag_pipeline/rag_pipeline_security.py` 100%; `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` is omitted from the coverage configuration (`pyproject.toml` `[tool.coverage.run]`), so its validation relies on targeted tests and diff-cover; reference files 94-99%. The run reported 17651 passed, 4 skipped, 1 failed; the failure (`tests/docs/test_command_docs_sync.py::test_memory_commands_in_registry`, `/memory` not registered) is pre-existing and unrelated to this Plan's scope. The Plan MUST raise coverage of changed lines to the `rules/toolchain.md` section 7 threshold of 90%.

## Risks
- **Risk**: A lifespan exception under uvicorn may be logged as a startup failure without a non-zero process exit in some ASGI runners, weakening the operator's signal → **Mitigation**: keep the gate function's `SystemExit(1)` semantics for the direct path; confirm exit-code behavior with the operator before the deployment step (UNK-02); the tests assert failure at context entry for the TestClient path.
- **Risk**: New DB and LLM probes add latency to `/health`, and the Agent startup health-poll has a bounded wait → **Mitigation**: bounded, cached probes following the existing probe pattern; liveness remains independent of external services (AC-5).
- **Risk**: The dependent plan's DTO fields may not exist yet, blocking the conditional LLM probe → **Mitigation**: the Scope `Depends on` bullet sequences this Plan after the dependent plan; the LLM probe reads only fields that plan guarantees.
- **Risk**: Equality tests pinning the health body shape may fail if the details dict gains keys → **Mitigation**: no new response key is added (D5); the fingerprint flows through the existing security block; equality tests are only re-run, not extended, unless a probe-derived detail is required.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Probe module | Completed | — | 20261208-150727 | `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` |
| 2 | Phase 2: Lifespan gate and active-config health | Completed | — | 20261208-150727 | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` |
| 3 | Phase 3: Tests | Completed | — | 20261208-150727 | rows 3-6 |
| 4 | Phase 4: Documentation and deployment verification | Completed | — | 20261208-150727 | rows 7-8 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261208-143304_01_scripts_mcp_servers_rag_pipeline_rag_pipeline_health_probe.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261208-143304_02_scripts_mcp_servers_rag_pipeline_rag_pipeline_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-143304_04_tests_mcp_servers_rag_pipeline_test_rag_pipeline_lifespan.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-143304_06_tests_mcp_servers_rag_pipeline_test_rag_pipeline_health_posture.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-143304_07_docs_22_mcp_mcp_02_02_startup-modes-and-health.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261208-143304_08_docs_00_index.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261125-093147_ragrem002_rag-startup-posture-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261206-195143
- **Evidence revision**: 4916c0180c9d04d9eeba098d2928722de710031d
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`, `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`, `docs/00_index.md` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Required Changes (bounded probes); `scripts/mcp_servers/rag_pipeline/rag_pipeline_security.py` `_sqlite_vec_check` confirms path-existence-only today | `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | 1 | AC-4, AC-5 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | Explicit in issue |
| REQ-004 | Acceptance Criteria + Constraints (time bounds); `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` probe-cache pattern | `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | 1 | AC-4, AC-5 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | Explicit in issue |
| REQ-001 | Background (Confirmed: gate only under `if __name__ == "__main__"`) + Required Changes | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 2 | AC-1, AC-2, AC-3, AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Explicit in issue |
| REQ-002 | Background (Confirmed: per-request `ConfigLoader().load`) + Required Changes | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 2 | AC-1, AC-2, AC-3, AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Explicit in issue |
| REQ-006 | Required Changes (non-secret fingerprint); `scripts/shared/security/posture_contract.py` `SecurityPosture.fingerprint` confirmed at import-time build | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 2 | AC-1, AC-2, AC-3, AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Explicit in issue |
| REQ-007 | Constraints (no paths/hosts in logs); confirmed by `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` `test_block_carries_no_path_url_or_token` | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 2 | AC-1, AC-2, AC-3, AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Explicit in issue |
| REQ-003 | Required Changes | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | 3 | AC-4, AC-5 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | Explicit in issue |
| REQ-004 | Acceptance Criteria | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | 3 | AC-4, AC-5 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | Explicit in issue |
| REQ-001 | Acceptance Criteria (startup paths) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py` | 3 | AC-1, AC-2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py` | Explicit in issue |
| REQ-002 | Testing Expectations | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | 3 | AC-3, AC-4, AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Explicit in issue |
| REQ-004 | Testing Expectations | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | 3 | AC-3, AC-4, AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Explicit in issue |
| REQ-006 | Testing Expectations | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | 3 | AC-3, AC-4, AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Explicit in issue |
| REQ-007 | Constraints | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | 3 | AC-3, AC-4, AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Explicit in issue |
| REQ-001 | Testing Expectations (each startup path) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | 3 | AC-1, AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Explicit in issue |
| REQ-007 | Constraints (no-secrets assertions) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | 3 | AC-1, AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Explicit in issue |
| REQ-005 | Constraints (shared builder preserved); the documented alternative in Required Changes | `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | 4 | AC-7 | N/A: documentation row | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | 4 | AC-7 | N/A: documentation row | Explicit in issue |
| REQ-008 | Repository evidence: `grep -F "mcp_02_02" docs/00_index.md` zero matches; mapping row added | `docs/00_index.md` | 4 | AC-7 | N/A: documentation row | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261208-143304 -->
