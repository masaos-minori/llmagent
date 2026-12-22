## Goal

Add the two tests that pin the new ordering: a gate-refusal test proving no store file or installation marker is created when the posture fails, and the paired eager-bootstrap test proving the store still opens at bootstrap when the posture validates (REQ-004, the assertion exists; REQ-002, eager initialization preserved).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The ordering move lands first (document 01, same pass, earlier `seq`): the file-absence assertion fails against the pre-move order, which is the point of the pin.
- The per-test record-clearing autouse fixture `clear_gate_record` already exists in this module from plan 001's procedure (`implementations/20261222-101000_13_tests_mcp_servers_test_posture_gate_start_path.py.md`, Method: the autouse fixture clearing `startup_flow._POSTURE_GATE_RUNS`); the new tests rely on it, matching the coordination point recorded in both Plans.
- The new tests inject their own `[dedup]` config under pytest `tmp_path` instead of relying on the isolation-root config copy (`tests/conftest.py:66-81`), so the file-absence assertion is deterministic under pytest-xdist (Plan Assumptions).

## Design decisions

- Injection route: patch `shared.config_loader.ConfigLoader.load` to return a config whose `[dedup]` table sets `db_path` under `tmp_path` (all other fields keep their validated defaults, `scripts/shared/mcp_dedup_config.py:70-80`), alongside the existing `patch("shared.config_loader.ConfigLoader.restrict_to")` used by the current pins — this is the exact value `run_http` reads in the config-isolation block the gate now follows (`scripts/mcp_servers/server.py:345-358`).
- Refusal test shape mirrors `test_failed_posture_exits_before_binding` (`tests/mcp_servers/test_posture_gate_start_path.py:36-48`): failed posture, `patch("uvicorn.Config", side_effect=AssertionError(...))`, `pytest.raises(SystemExit)`, then assert neither the store file nor a `.mcp_dedup_installed` marker exists under the `tmp_path` directory (AC-1).
- Eager test shape mirrors `test_validated_posture_reaches_uvicorn` (`tests/mcp_servers/test_posture_gate_start_path.py:51-59`): validated posture, uvicorn patched to raise a sentinel, then assert the store file exists after the refusal of the sentinel — the store opened during bootstrap, before uvicorn was reached (AC-2).

## Alternatives considered
N/A: asserting on the ambient isolation-root store was rejected — its path is fixture-owned and not deterministic for an absence assertion (Plan Risks, mitigation 4).

## Implementation
### Target file
`tests/mcp_servers/test_posture_gate_start_path.py`

### Procedure
Add two tests to the existing module; existing tests and the record-clearing fixture are not edited.

### Method
- Add `test_gate_refusal_creates_no_store_state` (new) (new, named against REQ-001 per AC-4): build a server instance, monkeypatch its module `_security_posture` to `_FAILED`, patch `ConfigLoader.restrict_to` and `ConfigLoader.load` with the `tmp_path` `[dedup]` table, patch `uvicorn.Config` so binding is refused, run `server.run_http()`, expect `SystemExit` with code 1, then assert the injected store path and the installation marker do not exist (REQ-001; REQ-004).
- Add `test_validated_posture_opens_store_eagerly` (new): same patches with `_OK` posture and the `_Reached` sentinel on `uvicorn.Config`, run `run_http()`, expect the sentinel, then assert the injected store file exists after bootstrap (REQ-002; REQ-004).

### Details
- Both tests use one server module already parametrized in this file (for example the shell server used at `tests/mcp_servers/test_posture_gate_start_path.py:51-59`); no new server fixture is created.
- The store file name asserted is exactly the injected `db_path`; the marker check looks for the `.mcp_dedup_installed` file in that path's parent directory (the store's own marker location, `scripts/shared/mcp_dedup.py:180-188`).
- The new tests land after document 01's move; before it the refusal test fails (store opened pre-gate), which is the regression this pin protects (Plan Tests).

## Compatibility considerations

- Existing pins in this module (`:36-48`, `:51-59`, `:63`, `:69-84`, and plan 001's gate-count tests) stay green without edit; the shared autouse fixture only clears process-global record state (Plan AC-1; plan 001 doc 13 Compatibility).
- `tests/mcp_servers/test_posture_gate_characterization.py:35` and the per-server `refusing to bind` health pins run unchanged as the validation companion (Plan Validation plan row 3).

## Security considerations
N/A: test-side only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_posture_gate_start_path.py` — both new tests green with existing pins (Plan Validation plan row 2).
- `uv run pytest tests/mcp_servers/test_posture_gate_characterization.py tests/mcp_servers/git/test_git_health_posture.py` — gate wording pins green without edit (Plan Validation plan row 3).

## Completion criteria

- AC-1 and AC-2 hold: after a gate refusal the injected store path holds no file and no marker; after a validated posture the store file exists before uvicorn is reached; AC-4: both tests live in this module with the REQ-001-facing names.

## Out of Scope

- The production move and comment/docstring rewrite (document 01) and the docs sentence (document 03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-162742 | 20261222-162742 | Lands after document 01 |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-162742 | 20261222-162742 | gates pass; tests/mcp_servers 4851 passed; lint-imports 10 kept; new pins use LLMAGENT_DB_DIR=tmp_path because load_dedup_section accepts only the canonical db path; refusal pin fails on the old order |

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
- **Requirement ID**: REQ-002 (eager bootstrap preserved), REQ-004 (a test asserts no store state on refusal)
- **Source issue**: `issues/done/20261221-035104_mcpstartrev003_store-init-before-gate.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-135607_mcpstartrev003_store-init-before-gate.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-105859
- **Related target files**: `tests/mcp_servers/test_posture_gate_start_path.py`
