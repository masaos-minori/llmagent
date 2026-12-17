## Goal

Add the single-source posture gate helper `enforce_posture_gate()` (new) to
`scripts/shared/security/startup_flow.py` and create the companion characterization file
`tests/mcp_servers/test_posture_gate_characterization.py` (new) that pins the ten servers'
rendered gate behavior before their bodies are reduced to wrappers (mcpsrvrev001 REQ-001 helper body,
REQ-004 durable pins, REQ-005 fail-closed preservation, REQ-006 import shape).

## Scope
**Release unit**: single-source gate

- In scope (this document): the helper definition, its `from shared.logger import Logger` import
  line, the module docstring member-list entry, and the companion characterization test file.
- The ten wrapper delegations are documents seq 03-12; they land after this release unit (Plan
  `### Release units`: Phases 1-2 are one commit).

## Assumptions

- Verification correction 1 (imports): REQ-001 says "Add `import logging` and the
  `SecurityCheckStatus` import"; both already exist at HEAD and at the Plan's evidence revision
  `377f13fd7` — `import logging` (`:7`) and `SecurityCheckStatus` in the result_dto import block
  (`:20-29`). No new import is needed for those two names.
- Verification correction 2 (annotation): the `logger` argument the ten wrappers pass is
  `shared.logger.Logger` — a composition wrapper class (`scripts/shared/logger.py:154`, delegates via
  `__getattr__`), not a subclass of `logging.Logger`; every server's module-level `logger` is a
  `Logger(...)` instance (e.g. `git_server.py:87`). A `logging.Logger` annotation (the Plan's
  REQ-001 wording) would fail mypy `[arg-type]` at the ten wrapper call sites, so the helper
  annotates `logger: Logger` and adds `from shared.logger import Logger` (new) to
  `startup_flow.py` — intra-shared, leaf contract preserved.
- Verification correction 3 (docstring): the module docstring has no member list today (single line
  at `:2`); the `Members:` line follows the `scripts/shared/security/__init__.py:3` convention and
  names the public members including `enforce_posture_gate` (new).
- Cross-plan overlaps (Plan Assumptions, `tools/compute_plan_dependency_order.py` overlap report):
  all compatible, 001 lands first, each sibling re-derives its anchors by token —
  002 (docs file, disjoint section), 004 (server import lines vs wrapper bodies), 007
  (`_include_routers` block), 009 (file-server import/exception-handler blocks), 011 (`_FastAPIApp`
  imports and `cast(...)` arguments), 015 (logger/SERVER_NAME lines), 017 (cicd import lines;
  already landed — `cicd_server.py` gate body now sits at `:498-515`, +1 from the Plan anchor).
- Companion taxonomy marker: none, following the sibling
  `tests/mcp_servers/test_posture_gate_start_path.py` (no `pytestmark`); `tests/mcp_servers` is not
  a classified area in `tools/check_test_taxonomy.py` ("a module outside those areas is checked only
  when it carries a taxonomy marker").
- Log capture: `tests/mcp_servers/conftest.py` autouse fixture `_propagate_server_loggers`
  (`:129-132`) restores propagation so `caplog` can capture the server `Logger` records.

## Design decisions

- The helper body is copied verbatim from the HEAD gate body (`shell_server.py:451-468`):
  `validated` short-circuit, `", ".join` of `check_id:reason_code` over
  `SecurityCheckStatus.FAILED` checks, lazy `%`-style `logger.error`, `raise SystemExit(1)`
  outside any `try` (REQ-005; the ebrev003 outside-`try` contract).
- Placement: after `run_startup_validation` (`:173-232`), keeping the public flow API grouped.
- Signature per REQ-001 with the annotation correction:
  `def enforce_posture_gate(posture: SecurityPosture, logger: Logger, label: str) -> None:` —
  the label parameter carries the per-server label; the helper raises `SystemExit`, never returns a
  verdict object.
- The helper docstring states the shared semantics ("reads only `validated`", "the log line carries
  check ids and reason codes only"). The ten wrapper docstrings stay verbatim per REQ-002 (frozen
  Plan Assumptions UNK-03 keeps the per-server notes in the docstrings; this is the Plan's
  authoritative resolution of the Issue's "move the wording" bullet).

## Alternatives considered

- New module `shared/security/posture_gate.py` — rejected (Plan Design decision 1: a 12th import
  edge for one function; `startup_flow` already owns the startup ordering per its docstring).
- `logging.Logger` annotation — rejected: `shared.logger.Logger` is not a stdlib subclass; mypy
  reports `[arg-type]` at the ten call sites (see Assumptions correction 2).
- Defining the helper in `posture_contract.py` — rejected: that module models posture data, not the
  fail-closed startup flow (Plan Design decision 1).

## Implementation
### Target file
`scripts/shared/security/startup_flow.py`
### Procedure
1. Add `from shared.logger import Logger` (new) as a new import line immediately before the
   `from shared.security.posture_contract import (` block (`:12`) — ruff isort order:
   `shared.logger` sorts before `shared.security.*`.
2. Add the `enforce_posture_gate()` function (new) after `run_startup_validation` (ends at `:232`,
   before `_log_fatal_stage` at `:235`), mirroring the HEAD body (see Design decisions).
3. Extend the module docstring (`:2`) with a `Members:` line naming `StartupStage`, `StageOutcome`,
   `check_own_config_only`, `check_auth_token_present`, `check_published_tools_declared`,
   `run_startup_validation`, `enforce_posture_gate` (new) — following the `shared/security/__init__.py`
   convention.
### Method
Three additive edits in one file; no existing line changes except the docstring extension. Anchors
verified at HEAD (the 017 commit landed after the Plan freeze; nothing else in this file moved).
### Details

- The rendered line stays byte-identical: `logger.error("%s: security posture FAILED (%s) — refusing to bind", label, failed)`
  — em dash and lazy `%s` formatting preserved (REQ-005, AC-5).
- The helper must not import anything from `mcp_servers` (leaf contract, REQ-006).
- `posture.validated` and `posture.checks` are the only posture fields read; `SecurityCheckStatus`
  comparison uses `is` (HEAD semantics).

### Companion test files
- `tests/mcp_servers/test_posture_gate_characterization.py` (new)
  - Procedure: create a module (no `pytestmark`, mirroring
    `tests/mcp_servers/test_posture_gate_start_path.py`'s import style) with 23 tests: for each of
    the ten modules (`_SERVERS`-style module-name/label pairs), a failed-posture test that imports
    the module with `importlib.import_module`, monkeypatches `module._security_posture` with
    `SimpleNamespace(validated=False, checks=(SecurityCheckResult(check_id="gate.characterization",
    status=SecurityCheckStatus.FAILED, reason_code=REASON_CONFIG_INVALID, message="pin"),))`, calls
    `module._enforce_posture_gate()` expecting `SystemExit` code 1 and a `caplog` record whose
    `getMessage()` equals exactly `"<label>: security posture FAILED (gate.characterization:config_invalid)
    — refusing to bind"` with the module's own label; and a validated-posture test monkeypatching
    `SimpleNamespace(validated=True, checks=())` asserting the call returns `None` and logs nothing
    at ERROR level. Plus three helper unit tests calling `enforce_posture_gate` (new) directly with a
    stdlib `logging.getLogger` instance: failed posture raises `SystemExit(1)` with the exact
    rendered line, validated posture is silent, and a `WARNING`-status check is not joined into the
    failure list (only `FAILED` checks are).
  - Correction at implementation (test spec): the drafted `reason_code="pin_reason"` is rejected by
    `SecurityCheckResult.__post_init__` (`result_dto.py:199`: the reason code must be a
    `SECURITY_REASON_CODES` member), so the pins use `REASON_CONFIG_INVALID` (`"config_invalid"`)
    and the `WARNING` pin uses `REASON_ALLOWLIST_EMPTY`.
  - Correction at implementation (log capture): `shared.logger.Logger` sets `propagate=False` at
    construction, so the file re-enables propagation *after* `importlib.import_module` returns
    (`Logger(...)` runs during import and would otherwise undo an earlier patch). The conftest
    autouse fixture `_propagate_server_loggers` covers only six of the ten logger names, so the file
    patches all ten itself instead of relying on it.
  - Validation: `uv run pytest tests/mcp_servers/test_posture_gate_start_path.py -q` (25, runs
    first per the Plan) then `uv run pytest tests/mcp_servers/test_posture_gate_characterization.py -q`
    (>= 21, AC-4) — both must pass before any server-body edit and again after all edits.

## Compatibility considerations

- `startup_flow.py` grows from 9611 B to roughly 11 KB — far under the 32768 B ceiling
  (`tools/check_module_size.py` re-run, REQ-006; `tools/check_module_size_baseline.txt` is empty).
- New intra-shared import edge `startup_flow -> shared.logger`; no new cross-package edge; `shared`
  stays a leaf; lint-imports expected 10 kept / 0 broken (AC-6).
- `enforce_posture_gate` (new) has no consumer until documents seq 03-12 land; the release unit
  lands it with its direct helper unit tests, so no intermediate commit carries an unconsumed
  public symbol.

## Security considerations

- Fail-closed contract preserved: `SystemExit(1)`, raised outside any `try`, log content limited to
  check ids and reason codes — no path, token, or host appears (REQ-005; AC-5 pins this).
- The helper keeps lazy `%`-style logging so no log-format drift (Plan Design decision 3).

## Rollback considerations

- Revert the release-unit commit (helper + companion tests land together; the ten wrappers are
  still byte-identical at that commit).

## Validation plan

- `uv run pytest tests/mcp_servers/test_posture_gate_start_path.py -q` — 25 pass, file
  byte-identical (AC-3).
- `uv run pytest tests/mcp_servers/test_posture_gate_characterization.py -q` — 23 pass (AC-4).
- `uv run ruff format --check scripts/shared/security && uv run ruff check scripts/shared/security`
  — clean.
- `uv run mypy --no-namespace-packages scripts tests/eventbus tools` — clean.
- `PYTHONPATH=scripts uv run lint-imports` — 10 kept / 0 broken (AC-6).
- `uv run python tools/check_module_size.py` — ALL OK (AC-7).
- `uv run python tools/check_docstrings.py` — no new violations.

## Completion criteria

- `rg -n "def enforce_posture_gate" scripts/shared/security/startup_flow.py` reports exactly one
  definition (AC-1).
- The characterization file collects at least 21 tests and its per-module `caplog` assertions pass
  against the still-unchanged ten HEAD gate bodies (AC-4, AC-5) — proof the pins describe current
  behavior.
- All static gates above are green and `scripts/mcp_servers/server.py`, `posture_contract.py`,
  `result_dto.py`, `test_posture_gate_start_path.py` remain byte-identical.

## Out of Scope

- The ten wrapper bodies and their `SecurityCheckStatus` import removals (documents seq 03-12).
- `scripts/mcp_servers/server.py`, `scripts/shared/security/posture_contract.py`,
  `scripts/shared/security/result_dto.py`, `scripts/mcp_servers/health_response.py`,
  `registry/manifests/component_mandatoriness.yaml` — reference-only, must stay byte-identical.
- `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` (document seq 13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-113144 | 20261217-114900 | helper body + Members docstring + shared.logger import |
| 2 | Create the companion characterization test file per Validation plan | Completed | 20261217-114900 | 20261217-120030 | 23 pins pass; reason_code and log-propagation corrections applied |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-121000 | 20261217-122020 | batch gates: tests/mcp_servers 4782 passed 4 skipped (= baseline 4763 collected + 23 new pins, 0 failed); start_path 25; characterization 23; -k posture 235; production_security_regression 8 passed 1 skipped; ruff/mypy clean; lint-imports 10 kept; module-size OK; check_docstrings no new violations; vulture no new entries |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: docs change is seq 13 |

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
- **Requirement ID**: REQ-001 (single helper body), REQ-004 (characterization pins, via the companion file), REQ-005 (fail-closed preservation), REQ-006 (import shape and architecture gates)
- **Source issue**: issues/20261214-174001_mcpsrvrev001_consolidate-posture-gate-bodies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-065940_mcpsrvrev001_consolidate-posture-gate-bodies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-112847
- **Related target files**: `scripts/shared/security/startup_flow.py`, `tests/mcp_servers/test_posture_gate_characterization.py`
