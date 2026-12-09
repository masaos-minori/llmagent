## Goal
- Make the two `TestRagPipelineServerHealth` cases assert against a rag-pipeline configuration that the test supplies, so the result no longer depends on the isolated config copy or on the real reachability of its `embed_url` (`REQ-002`: replace the post-import `ConfigLoader.load` patch; `REQ-003`: keep both expectations).
- Record the reproduction evidence of the host dependence (`REQ-001`) and keep production code unchanged (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the helper and the two cases in `tests/mcp_servers/cicd/test_mcp_server_health_status.py` (class `TestRagPipelineServerHealth`, currently lines 280-337).
- Not in scope: every other case in the file, any file under `scripts/`, and `tests/conftest.py`.

## Assumptions
- The ambient input is the isolated copy of `config/` made by `tests/conftest.py` (`_build_isolated_root()`), whose `embed_url` is a LAN host; the outcome depends on whether that host answers (checked in plan-to-implementation-procedure Step 3a; plan `Evidence revision` unchanged for every cited file).
- `_check_health_deps()` reads the module attribute `_cfg` at call time, so replacing `rag_pipeline_server._cfg` through `monkeypatch.setattr` takes effect. `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` already does this with `dataclasses.replace` because `RagPipelineConfig` is a frozen dataclass.
- `probe_llm_reachable` calls `probe_embed_reachable` through the module global in `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`, so replacing `probe_embed_reachable` on that module also controls the LLM probe. This resolves `UNK-01` of the plan.
- The probe results are cached for 5 seconds in `_CACHE`; `reset_cache()` clears it.
- On this host the unchanged cases pass because the configured embed host is unreachable (`_check_health_deps()` returned `{'embed_url': 'unreachable', 'llm_url': 'unreachable'}`), so the failure of the issue's host is reproduced by forcing the probe, not by the network.

## Design decisions
- One module-level helper builds the client from config overrides; both cases use it, so one mechanism covers the whole class.
- Use `monkeypatch.setattr` for `_cfg`, the probe functions and the cache, so every change is undone at test end and no `patch("...")` string target is added (`tools/check_mock_patch_targets.py` has nothing new to judge).

## Alternatives considered
- Add a configuration-injection seam to the health route: rejected, because the import-time read is the documented startup behavior and `_cfg` is already replaceable (the issue's constraint: no production change without evidence).
- Keep `patch("shared.config_loader.ConfigLoader.load")` and reload the server module: rejected, because reloading re-runs import-time side effects (posture, auth middleware) and breaks other tests that hold the module.

## Implementation
### Target file
`tests/mcp_servers/cicd/test_mcp_server_health_status.py`

### Procedure
1. Reproduce before editing (`REQ-001`): with the unchanged file, force `probe_embed_reachable` to return `reachable` and then `unreachable` and record whether `embed_url` appears in the health dependencies. Use a throwaway script in the session scratchpad that imports `tests.conftest` first (it sets up the isolated config), then `mcp_servers.rag_pipeline.rag_pipeline_server`; do not add it to the repository.
2. Add `import dataclasses` to the module imports (ruff isort order: before `from unittest.mock import patch`).
3. Add a helper `_rag_health_client` (new) with the signature `(monkeypatch, **overrides)` above `class TestRagPipelineServerHealth`.
4. Rewrite `test_degraded_when_embed_url_not_configured` and `test_ok_when_embed_url_configured` to take `monkeypatch: pytest.MonkeyPatch` and use the helper.

### Method
- Helper `_rag_health_client` (new), steps in order:
  - import `rag_pipeline_server` as `rag_server` and `rag_pipeline_health_probe` as `probe` inside the function (same inline-import style as the existing cases);
  - `cfg = dataclasses.replace(rag_server._cfg, use_mqe=False, use_rerank=False, use_refiner=False, **overrides)`;
  - `monkeypatch.setattr(rag_server, "_cfg", cfg)`;
  - `probe.reset_cache()`;
  - `monkeypatch.setattr(probe, "probe_rag_db", _db_ok)` where `_db_ok` (new) is an async function returning `"ok"`, so the isolation-root database is not read;
  - return `TestClient(rag_server.app, raise_server_exceptions=False, headers={"Authorization": f"Bearer {cfg.auth_token}"})`.
- `test_degraded_when_embed_url_not_configured`: call the helper with `embed_url=""`, `GET /health`, then keep the existing assertions (503, `ready` false, `status` `degraded`, `restart_recommended` false, `operator_action_required` true) and tighten the dependency check to `data["dependencies"]["embed_url"] == "not configured"`.
- `test_ok_when_embed_url_configured`: call the helper with `embed_url="http://localhost:11434/api/embeddings"`, and `monkeypatch.setattr(probe, "probe_embed_reachable", _reachable)` where `_reachable` is the existing async stub (move it to module level or keep it inside the case); keep the existing assertions (200, `ready` true, `status` `ok`, `liveness` true, `restart_recommended` false, `operator_action_required` false).
- Remove the `with patch("shared.config_loader.ConfigLoader.load", ...)` blocks from these two cases only. `patch` stays imported because other cases use it.

### Details
- Fields of `RagPipelineConfig` used: `embed_url`, `use_mqe`, `use_rerank`, `use_refiner`, `auth_token` (all exist in `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`).
- `probe_rag_db` and `probe_embed_reachable` are looked up on the probe module at call time (the server imports them inside `_probe_rag_db_state()` and `_embed_reachable()`), so `monkeypatch.setattr` on the module takes effect.
- Add a short comment on the helper stating the evidence label: "Confirmed by repository evidence: the outcome came from the isolated config copy and the real reachability of its embed_url, not from the patched loader." Comments are in English (`rules/coding.md`).
- Keep each line within 88 characters (`ruff format`).

## Compatibility considerations
N/A: test-only change; no public interface, schema or runtime behavior is touched.

## Security considerations
N/A: the health body assertions keep the closed vocabulary; the test adds no path, host or token to any output, and the `auth_token` is the test environment value.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Before editing: the reproduction run of Procedure step 1 (record the result in the commit message).
- `uv run pytest tests/mcp_servers/cicd/test_mcp_server_health_status.py -q`, repeated with three different `-p randomly` seeds.
- Run the two cases once with the real network probe unreachable and once with the configured host forced reachable (a temporary monkeypatch in a throwaway script) to confirm both outcomes pass.
- `uv run ruff format` and `uv run ruff check` on the file, `uv run mypy` on the file, `uv run python tools/check_mock_patch_targets.py`, `uv run python tools/run_validation_gates.py`.
- `uv run pytest` (full suite) once on this host. `diff-cover` does not apply: no `scripts/` line changes.

## Completion criteria
- Both cases pass with the configured embed host reachable and with it unreachable, without any dependence on the isolated config copy (`AC-1`, `AC-2`).
- The file passes under three random seeds and the full suite passes on this host (`AC-3`).
- The reproduction evidence and its label are recorded (`AC-4`).
- `git diff --stat` shows only this file changed (`AC-5`).

## Out of Scope
- Production code, `tests/conftest.py`, documentation, other health endpoints, the embedding probe semantics, and `tests/eventbus/test_eventbus_app_isolation.py`.
- Deploy: neither `scripts/` nor `config/` changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reproduce the host dependence with the unchanged cases by forcing the embed probe, and record the result (`REQ-001`) | Completed | 20261209-123438 | 20261209-125746 | Files: tests/mcp_servers/cicd/test_mcp_server_health_status.py. Step 2 stale check clean; REQ-001 repro: forced reachable -> degraded case fails (200 != 503), forced unreachable -> 2 passed Applied: _rag_health_client helper + two cases rewritten onto it |
| 2 | Add `_rag_health_client` (new) and rewrite the two cases onto it (`REQ-002`, `REQ-003`) | Completed | — | 20261209-125746 | Targeted: 14 passed (3 random seeds; probe forced reachable and unreachable: 2 passed each) |
| 3 | Run the validation plan: random seeds, mock-patch check, gates, ruff, mypy, full suite (`REQ-004`) | Completed | — | 20261209-125746 | ruff, mypy, bandit (B101 asserts only), run_validation_gates pass; full suite 18610 passed (earlier two runs hit /tmp tmpfs full, unrelated); diff-cover N/A: no scripts/ change |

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
- **Requirement ID**: `REQ-001` (record the host dependence), `REQ-002` (test-controlled config), `REQ-003` (keep both expectations), `REQ-004` (no production change, gates pass)
- **Source issue**: issues/20261208-172433_raghealth001_health-test-ambient-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-112548_raghealth001_health-test-ambient-config.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-114715
- **Related target files**: `tests/mcp_servers/cicd/test_mcp_server_health_status.py`
