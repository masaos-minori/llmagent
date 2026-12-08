## Goal

Build the posture fingerprint view from `RagPipelineConfig.non_secret_view()` instead of a second hand-built dictionary (`REQ-004`).

## Scope
**Release unit**: single-dto

`_rag_security_view` and its use in `_build_security_posture`. The health-posture test is the companion.

## Assumptions

- Plan correction 2026-12-08 (owner approval): the posture-view derivation moved from `rag_pipeline_security.py` (no change needed) to `rag_pipeline_server.py`, and the release unit `single-dto` was declared for phases 2 and 3.
- Verified: `_cfg = RagPipelineConfig.load()` is the one instance used by the view, `server_checks`, `svc.start(_cfg)` and the tool availability; `_rag_security_view` duplicates `non_secret_view()` with different keys (`*_configured` instead of `*_present`) and `web_search_server.py` already passes `cfg.non_secret_view()`.
- Behavior change (owner approval 2026-12-08): the posture fingerprint changes because the view keys change; the fingerprint is recomputed at every start, so no stored value needs migration.
- The DTO is frozen after the models procedure, so the companion test must replace `_cfg` with `dataclasses.replace(...)` instead of `monkeypatch.setattr` on the instance.
- Overlap judgment (sequencing, recorded through the Plans' `Depends on` bullets): the RAG startup-posture, pipeline-outcomes and contract-drift Plans (ragrem002, ragrem004, ragrem010) also target files of this Plan and wait for this Plan's DTO, so the edits are sequential, not competing.

## Design decisions

- Delete `_rag_security_view`; `_build_security_posture` passes `config_view=_cfg.non_secret_view()`.
- Keep `RAG_PIPELINE_OWN_CONFIG_FILE`; `non_secret_view()` carries the same own-config-file value.

## Alternatives considered

N/A: the Plan's Design section records the alternatives.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`

### Procedure
- Remove `_rag_security_view` and call `_cfg.non_secret_view()` in `_build_security_posture`.
- Remove the now unused docstring text about presence booleans if it duplicates the DTO docstring.

### Method
- Confirm `non_secret_view()` keeps `own_config_file` equal to `RAG_PIPELINE_OWN_CONFIG_FILE` (`rag_pipeline_mcp_server.toml`).

### Details
- `rg -n '_rag_security_view' scripts tests` must return only the companion test before editing.

### Companion test files
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`
  - Procedure: Update `TestFingerprintView`: use `rag_pipeline_server._cfg.non_secret_view()` and the `*_present` keys; change the fingerprint test to replace `rag_pipeline_server._cfg` with `dataclasses.replace(cfg, rag_top_k=cfg.rag_top_k + 1)` through `monkeypatch.setattr(rag_pipeline_server, "_cfg", ...)`; add a test that the posture fingerprint equals `compute_config_fingerprint(_cfg.non_secret_view())`.
  - Validation: `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`.

## Compatibility considerations

The posture fingerprint value differs after the change (recomputed at each start).

## Security considerations

The view still excludes the auth token and carries paths and URLs as presence booleans only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/mcp_servers/rag_pipeline`.

## Completion criteria

- One view source feeds the posture; the end-of-unit run passes.

## Out of Scope

- Health and readiness behavior (ragrem002).
- Security check functions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-142500 | 20261208-142500 | Fallout (reported, plan archived so amend_plan refused): tests/mcp_servers/rag_pipeline/test_rag_security_validation.py (frozen DTO assignment, owner approved), docs/40_shared/shared_02_01_types_and_protocols-core-types.md and scripts/shared/types.py (stale build_rag_cfg_adapter reference) |
| 2 | Add or update tests per Validation plan | Completed | 20261208-142500 | 20261208-142500 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-142500 | 20261208-142500 |  |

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
- **Requirement ID**: `REQ-004` (posture view from the same DTO)
- **Source issue**: issues/20261125-093146_ragrem001_rag-runtime-tool-contracts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-193117_ragrem001_rag-runtime-tool-contracts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-140526
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`
