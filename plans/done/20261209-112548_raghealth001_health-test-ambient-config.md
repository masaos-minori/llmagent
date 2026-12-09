## Goal
- Make the two `TestRagPipelineServerHealth` cases in `tests/mcp_servers/cicd/test_mcp_server_health_status.py` assert against a rag-pipeline configuration the test supplies, so their result no longer depends on the configuration file copy or on the network reachability of its `embed_url`.

## Priority
Medium

## Scope
- **In-Scope**: Replace the post-import `shared.config_loader.ConfigLoader.load` patch in both `TestRagPipelineServerHealth` cases with a test-controlled `rag_pipeline_server._cfg`; control every other input of `_check_health_deps()` that those two cases currently take from the environment; record the reproduction evidence.
- **Out-of-Scope**: Production behavior of `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` (the import-time read stays); the audit capacity health mapping; the flakiness of `tests/eventbus/test_eventbus_app_isolation.py`; the embedding reachability probe semantics and the other servers' health endpoints; every other case in the test file.
- **Dependencies**: N/A: none. The finding's record is the Blocker Log of the closed implementation procedure for the audit-store test client (`20261208-092056_17_tests_audit_store_test_client.py`).

## Background
The finding came from the end-of-batch full suite of the closed audit capacity health batch (18419 passed, 2 failed). Neither failure matched a member's changed-file list, so it was recorded as a standing defect outside that batch. The Issue states it reproduces at HEAD on its host.

## Problem
Both cases patch `shared.config_loader.ConfigLoader.load` after `rag_pipeline_server` was imported. `_cfg` is built once at import by `RagPipelineConfig.load()` and `_check_health_deps()` reads only `_cfg`, so the patch cannot change the outcome (checked in Step 3). The outcome comes from `tests/conftest.py`'s isolated copy of `config/`, whose `rag_pipeline_mcp_server.toml` sets `embed_url = "http://192.168.11.228:8081"`, `llm_url`, `use_mqe = true` and `use_rerank = true` (checked in Step 3).

Corrected understanding (differs from the Issue): the ambient input is not the machine's configuration file but the real reachability of that host. `test_degraded_when_embed_url_not_configured` only asserts `"embed_url" in dependencies`, so it passes when the host is unreachable (`unreachable`) and fails when it answers (no entry). In this cycle at HEAD `dc5a61f5bedeeba5ffa53fdddd5828de2470cb2e` both cases passed (2 passed) and `_check_health_deps()` returned `{'embed_url': 'unreachable', 'llm_url': 'unreachable'}`; the failure was not reproduced here.

## Reason for Change
The case is host-dependent, so it cannot serve as regression coverage for the health contract and turns the suite red on a host where the configured embedding service answers.

## Implementation Intent
Test-side fix only. Give the health route a configuration the test controls by replacing the module attribute `rag_pipeline_server._cfg` through `monkeypatch` with `dataclasses.replace(...)` (the DTO is frozen), the same pattern `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` already uses. Clear the 5 second probe cache with `reset_cache()` so a cached result from another test cannot leak. Cover both directions: empty `embed_url` gives `degraded` with `embed_url: not configured`; a configured and patched-reachable `embed_url` gives `ok`. No production seam is added because the import-time read is the documented startup behavior and the existing module attribute already allows replacement.

## Requirements
- `REQ-001`: Reproduce the host dependence before editing and record which ambient value changes the outcome (the reachability of the configured `embed_url`), in a comment or the commit message with its evidence label.
- `REQ-002`: Replace the `ConfigLoader.load` patch in both `TestRagPipelineServerHealth` cases with a test-controlled `_cfg`, applied through one shared helper, with the LLM stage flags and the RAG database probe also controlled so no assertion reads the ambient configuration.
- `REQ-003`: Keep both expectations: empty `embed_url` gives HTTP 503, `status` `degraded` and `dependencies["embed_url"] == "not configured"`; a configured, reachable `embed_url` gives HTTP 200 and `status` `ok`. The health body keeps the closed vocabulary and carries no path, host or token.
- `REQ-004`: Make no production change, keep the reachability probe patched (no real embedding service), and pass `tools/check_mock_patch_targets.py`, `tools/run_validation_gates.py` and the full suite.

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/cicd/test_mcp_server_health_status.py` | Modify: rewrite the two `TestRagPipelineServerHealth` cases (lines 280-337) onto a shared helper that replaces `rag_pipeline_server._cfg` and resets the probe cache | Both cases patch `ConfigLoader.load` after import, which cannot change `_check_health_deps()`; the outcome comes from the isolated config copy and real network reachability | REQ-001, REQ-002, REQ-003, REQ-004; AC-1, AC-2, AC-3 | `TestRagPipelineServerHealth` at lines 280-337 patches `shared.config_loader.ConfigLoader.load`; `_cfg` built at `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:67`; `_check_health_deps()` at lines 163-185 reads only `_cfg` (checked in Step 3) | `tests/mcp_servers/cicd/test_mcp_server_health_status.py` | Verified |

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
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | `_cfg` module attribute, `_check_health_deps()`, `_probe_rag_db_state()` and `health()` define what the cases can control | REQ-002, REQ-003 |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | `RagPipelineConfig` is a frozen dataclass (`dataclasses.replace` is required) and carries `embed_url`, `use_mqe`, `use_rerank`, `use_refiner` | REQ-002 |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | `probe_embed_reachable`, `probe_rag_db`, `probe_llm_reachable` and the 5 second `_CACHE` with `reset_cache()` | REQ-002 |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Existing precedent that replaces `rag_pipeline_server._cfg` with `dataclasses.replace` and `monkeypatch` | REQ-002 |
| `tests/conftest.py` | `_build_isolated_root()` copies `config/` into the test root, which is the ambient configuration the cases currently read | REQ-001 |
| `config/rag_pipeline_mcp_server.toml` | Source of the ambient `embed_url`, `llm_url` and stage flags | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-002, REQ-003): The two cases pass with a configuration that has `embed_url` and one that does not, both set inside the test, whether or not the configured embedding host is reachable.
- AC-2 (REQ-002): No assertion in `TestRagPipelineServerHealth` depends on the isolated config copy, the network, or the RAG database in the isolation root.
- AC-3 (REQ-004): `uv run pytest tests/mcp_servers/cicd/test_mcp_server_health_status.py -q` passes and the full suite passes on this host.
- AC-4 (REQ-001): The reproduction evidence and its evidence label are recorded in the case comment or the commit message.
- AC-5 (REQ-004): `git diff --stat` shows only the one target file changed, and the health body assertions keep the closed vocabulary.

## Tests
- REQ-002, REQ-003: `test_degraded_when_embed_url_not_configured` with `embed_url=""` expects 503, `degraded`, `dependencies["embed_url"] == "not configured"`, `restart_recommended` false and `operator_action_required` true.
- REQ-002, REQ-003: `test_ok_when_embed_url_configured` with a configured `embed_url` and the probes patched to reachable expects 200, `ok`, `ready` true.
- REQ-001: run both cases with the real `probe_embed_reachable` forced to `reachable` and forced to `unreachable` against the old code to show the host dependence, then confirm the rewritten cases pass in both states.
- REQ-004: run the file three times with `-p randomly` seeds to detect cache or order leakage.

## Documentation Impact
N/A: test-only change with no production behavior change. If the evidence ever forces a production-side read change, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` and `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` would need a matching statement, located through `docs/00_index.md` "Document References by Task".

## Assumptions
- The isolated config copy under `tests/conftest.py` is the same on CI and on this host, so the outcome differs only through the network reachability of `embed_url` (derived from `_build_isolated_root()` copying `config/`).
- Replacing the module attribute `_cfg` through `monkeypatch.setattr` is a supported seam, because `test_rag_pipeline_health_posture.py` already does it and `_check_health_deps()` reads `_cfg` at call time.
- Keeping the existing patch of `mcp_servers.rag_pipeline.rag_pipeline_health_probe.probe_embed_reachable` works because the server imports it inside `_embed_reachable()`, not at module level.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Why `test_ok_when_embed_url_configured` passes here although `llm_url` is probed unreachable and `use_mqe` is true | The code path that keeps `status` `ok` with `llm_url: unreachable` was not traced | Trace `make_health_response` and the LLM probe during the REQ-001 reproduction; the rewritten case controls the LLM stage flags either way | False |
| UNK-02 | Whether the Issue's host reproduces with a reachable `embed_url`, which this host could not show | A host on which `192.168.11.228:8081` answers | Force `probe_embed_reachable` to `reachable` in the REQ-001 reproduction instead of needing that host | False |
| UNK-03 | Whether CI passes only because the configured host is unreachable from CI | CI run environment | Not needed for the fix: the rewritten cases no longer depend on it | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/cicd/test_mcp_server_health_status.py` | Modify | Low: two test cases of one class; no importer (checked in Step 3) | N/A: Path A | N/A: Path A | not applicable (rsynced) |

## Design
- One module-level helper in the test file builds the client: it takes `monkeypatch` and config overrides, applies `dataclasses.replace(rag_server._cfg, **overrides)` through `monkeypatch.setattr(rag_server, "_cfg", ...)`, calls `rag_pipeline_health_probe.reset_cache()`, and returns the `TestClient`.
- Controlled inputs for both cases: `embed_url` (the variable under test); `use_mqe=False`, `use_rerank=False`, `use_refiner=False` so `llm_url` is not probed; the RAG database probe patched to `ok` so the isolation-root database is not read. The reachability probe stays patched for the configured case.
- The `Authorization` header keeps using `rag_server._cfg.auth_token`, which comes from the test environment token set by `tests/conftest.py`, not from the config file.
- A patch added for the RAG database probe targets `mcp_servers.rag_pipeline.rag_pipeline_health_probe.probe_rag_db`, the origin module, because the server imports it inside `_probe_rag_db_state()`; `tools/check_mock_patch_targets.py` verifies this.
- Consumer scan and predictable fallout check: not applicable, no schema, public API, shared constant, symbol removal, inventory or covered instruction file changes.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Reproduce the host dependence**
   - [ ] Run the two cases against the unchanged `tests/mcp_servers/cicd/test_mcp_server_health_status.py` with the probe forced to `reachable`, then `unreachable`, and record the result and the controlling value (REQ-001; `tests/mcp_servers/cicd/test_mcp_server_health_status.py`)
2. **Phase 2: Rewrite the two cases onto a controlled configuration**
   - [ ] Add the shared helper that replaces `_cfg`, resets the probe cache, disables the LLM stages and patches the RAG database probe (REQ-002; `tests/mcp_servers/cicd/test_mcp_server_health_status.py`)
   - [ ] Rewrite `test_degraded_when_embed_url_not_configured` and `test_ok_when_embed_url_configured` onto the helper, keeping their expectations, and add the evidence label comment (REQ-002, REQ-003, REQ-001; `tests/mcp_servers/cicd/test_mcp_server_health_status.py`)
3. **Phase 3: Verification (no deploy)**
   - [ ] Run the file with several random seeds, `tools/check_mock_patch_targets.py`, `tools/run_validation_gates.py`, ruff, mypy on the file, then the full suite once (REQ-004; `tests/mcp_servers/cicd/test_mcp_server_health_status.py`). No deploy step: neither `scripts/` nor `config/` changes, so `skills/deploy/SKILL.md` is not involved.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/cicd/test_mcp_server_health_status.py` | Unit: both directions of `embed_url` with controlled probes | `uv run pytest tests/mcp_servers/cicd/test_mcp_server_health_status.py -q` | 14 cases pass regardless of embed host reachability |
| `tests/mcp_servers/cicd/test_mcp_server_health_status.py` | Order independence | `uv run pytest tests/mcp_servers/cicd/test_mcp_server_health_status.py -q -p randomly` (three seeds) | No failure from probe cache or order |
| `tests/mcp_servers/cicd/test_mcp_server_health_status.py` | Patch target validity | `uv run python tools/check_mock_patch_targets.py` | Exit 0 |
| `tests/mcp_servers/cicd/test_mcp_server_health_status.py` | Format, lint, type | `uv run ruff format`, `uv run ruff check`, `uv run mypy` on the file | Clean |
| Repository | Applicable gates | `uv run python tools/run_validation_gates.py` | Pass |
| Repository | Full suite once | `uv run pytest` | All pass on this host; `diff-cover` does not apply (no `scripts/` line changes) |

## Risks
- **Risk**: A cached probe result from an earlier test leaks into these cases (5 second TTL) → **Mitigation**: the helper calls `reset_cache()` before every request; the random-seed runs in Phase 3 check order independence.
- **Risk**: The replaced `_cfg` leaks into other tests → **Mitigation**: `monkeypatch.setattr` restores it at test end, as the posture tests do.
- **Risk**: The RAG database probe or LLM probe still reads the environment and keeps the case host-dependent → **Mitigation**: the helper disables the LLM stages and patches the RAG database probe; AC-2 is checked by running with the probe forced both ways.
- **Risk**: The fix hides a real production defect if the route should read configuration per request → **Mitigation**: the Issue's rule is to change production only on evidence; the code states the import-time read is intentional (`_check_health_deps()` docstring), so stop and report if Phase 1 shows otherwise.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reproduce the host dependence of the two cases and record the controlling value in `tests/mcp_servers/cicd/test_mcp_server_health_status.py` | Completed | — | 20261209-125800 |  |
| 2 | Rewrite the two cases onto a test-controlled `_cfg` helper in `tests/mcp_servers/cicd/test_mcp_server_health_status.py` | Completed | — | 20261209-125800 |  |
| 3 | Verify with random seeds, mock-patch check, validation gates and the full suite; no deploy | Completed | — | 20261209-125800 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261209-114715_01_tests_mcp_servers_cicd_test_mcp_server_health_status.py.md | 1,2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261208-172433_raghealth001_health-test-ambient-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261209-112548
- **Evidence revision**: dc5a61f5bedeeba5ffa53fdddd5828de2470cb2e
- **Related target files**: `tests/mcp_servers/cicd/test_mcp_server_health_status.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (reproduce first); Step 3 run: 2 passed, deps `embed_url`/`llm_url` unreachable | `tests/mcp_servers/cicd/test_mcp_server_health_status.py` | 1, 2 | AC-4 | Tests: forced `reachable` / `unreachable` run on the unchanged cases | Confirmed by repository evidence |
| REQ-002 | Issue Problem and Required Changes; `rag_pipeline_server.py:67`, `:163-185` | `tests/mcp_servers/cicd/test_mcp_server_health_status.py` | 2 | AC-1, AC-2 | Validation plan: file run, random seeds, `tools/check_mock_patch_targets.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (keep both expectations); test lines 283-337 | `tests/mcp_servers/cicd/test_mcp_server_health_status.py` | 2 | AC-1 | Tests: both directions of `embed_url` | Explicit in issue |
| REQ-004 | Issue Constraints and Testing Expectations | `tests/mcp_servers/cicd/test_mcp_server_health_status.py` | 3 | AC-3, AC-5 | Validation plan: gates, ruff, mypy, full suite | Explicit in issue |
