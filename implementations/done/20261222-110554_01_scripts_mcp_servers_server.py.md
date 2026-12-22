## Goal

State the full `run_http` bootstrap as an ordered step list in the `MCPServer` class docstring and the `run_http` docstring, so the inherited base-class contract is visible without reading the inline comments (REQ-001, one line per step in execution order; REQ-002, the order matches the body after mcpstartrev003; REQ-003, decisions cited by landed id only; REQ-004, no behavior change).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- UNK-01 proceeds with the plan's recommended owner decision: the full list goes in the `run_http` method docstring; the class docstring keeps a short summary sentence plus the step names pointing to it (Plan Assumptions, per the Issue's "without duplicating the inline rationale comments").
- Memo-order execution (Plan Design): plans 001 (`plans/done/20261221-133553_mcpstartrev001_startup-gate-runs-twice.md`), 002 (`plans/done/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md`), and 003 (`plans/done/20261221-135607_mcpstartrev003_store-init-before-gate.md`) land before this document writes the final text; the list is added to the docstring document 03 of plan 003 produced, and must not contradict its gate-before-store sentence.
- The cited ids are landed records (AC-3, verified in Step 2): `plans/done/20261121-172154_mcpdl003_dedup-config-isolation.md`, `plans/done/20261212-142431_audout002_audit-backed-reconciler.md`, `plans/done/20261123-090353_mcpdl004_call-state-control-api.md`, `plans/done/20261203-092459_auditsql003_audit-emission-migration.md`, `issues/done/20261107-213831_mcpstartup002_dedup-init-fail-open.md`, `plans/done/20261026-222848_mcp001_systemexit-not-caught-by-run_http.md`, plus ADR-004.
- `configure_tool_preview_capabilities` is listed by name only: no landed decision id exists in its inline comment or the plan record (Plan Assumptions; no invented id).

## Design decisions

- Step list for the method docstring, in the post-mcpstartrev003 execution order (each line names the step and, where a landed id exists, its owner):
  1. loopback allow-list check (pre-bind guard; `docs/22_mcp/mcp_02_01_endpoints-and-transport.md:172` stays consistent),
  2. config isolation and own-config load (mcpdl003 REQ-001),
  3. startup posture gate (ADR-004 authority; gate `SystemExit` propagates uncaught per mcp001; gate before the store per mcpstartrev003; one execution per process per plan 001),
  4. dedup config validation and store open (mcpdl003 REQ-001/REQ-006, eager per mcpstartup002),
  5. control-plane configuration receiving the single injected store handle (mcpdl004; handle sharing per plan 002),
  6. reconciliation-policy configuration and audit reconciler registration (audout002 REQ-004/REQ-005),
  7. audit client build and binding (auditsql003 REQ-009),
  8. tool retry-policy metadata (mcpdl003),
  9. tool preview-capability metadata (name only),
  10. uvicorn startup with post-start loopback re-verification.
- Class docstring: the two-sentence block at `scripts/mcp_servers/server.py:263-264` ("run_http() starts the HTTP server via uvicorn and binds the process audit client once before any socket is created.") is replaced by a summary line naming the bootstrap and its ordered contract, with the step names, pointing to the `run_http` docstring for the owned decisions (REQ-001).

## Alternatives considered
N/A: the UNK-01 override (full list in both docstrings) was rejected as duplicating the same text in two places.

## Implementation
### Target file
`scripts/mcp_servers/server.py`

### Procedure
Rewrite two docstring texts; no executable line changes.

### Method
- Rewrite the `MCPServer` class docstring summary sentence (`scripts/mcp_servers/server.py:263-264`) to a short summary plus the ordered step names pointing to the `run_http` docstring (REQ-001; REQ-003).
- Extend the `run_http` docstring (`scripts/mcp_servers/server.py:326-335`) with the one-line-per-step list above, appended after the existing `SystemExit` propagation paragraph, which stays verbatim (REQ-001; REQ-002; REQ-004).

### Details
- The order written must equal the method body after plans 001-003 land: gate call immediately after the config-isolation/load block, `load_dedup_section`/`configure_dedup` after the gate, `configure_control` with the injected handle (Plan Design; validation plan row 3 read check compares list against the body).
- No plan-001 wording conflict: the gate line states one execution per process (the record check), so the list must not imply a second gate call (Reference Files row 3).
- Inline comments are untouched (Out-of-Scope); the reconciler comment already reworded by plan 002's procedure (`implementations/20261222-104835_02_scripts_mcp_servers_server.py.md`) is left as-is.

## Compatibility considerations

- No test pins the docstring wording (Plan Background: `rg "audit client once before any socket" tests/ docs/` finds no pin); the class docstring executes at import and the method docstring on the path exercised by `tests/mcp_servers/test_posture_gate_start_path.py:51-59`, so diff-cover coverage is expected without new tests (Plan Tests).
- `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:77` (config errors abort before any socket) and `docs/22_mcp/mcp_02_01_endpoints-and-transport.md:172` (loopback raises before binding) stay consistent because the list keeps the loopback check and config isolation before the gate (Plan Risks, mitigation 3).
- No symbol, contract, or behavior change; `lint-imports` contracts unchanged (Plan Design).

## Security considerations
N/A: docstring text only; no secrets, paths, or token material appears in the added lines.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `git add -N scripts/mcp_servers/server.py && uv run python tools/run_validation_gates.py` — ruff clean, `check_docstrings.py` reports no new violation (Plan Validation plan row 1).
- `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` — diff-cover reaches `--fail-under=90` on the changed docstring lines; uncovered lines would be reported, not suppressed (Plan Tests).
- Read check: compare the docstring list against the `run_http` body after plans 001-003 land (Plan Validation plan row 3, AC-2).

## Completion criteria

- AC-1 to AC-4 hold: every bootstrap step appears once in execution order, the order matches the post-003 body, every cited id resolves to a landed `plans/done/` or `issues/done/` record, and no executable line changed.

## Out of Scope

- The bootstrap content and order itself (plans 002/003), the inline per-block rationale comments, and any `docs/` page (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-162743 | 20261222-162743 | Writes on top of plan 003's docstring output |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-162743 | 20261222-162743 | Includes the --full diff-cover expectation gates pass; tests/mcp_servers 4851 passed; lint-imports 10 kept; docstring only |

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
- **Requirement ID**: REQ-001 (ordered step list), REQ-002 (order matches post-003 body), REQ-003 (landed ids only), REQ-004 (no behavior change)
- **Source issue**: `issues/done/20261221-035105_mcpstartrev004_run-http-bootstrap-docstring.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-135919_mcpstartrev004_run-http-bootstrap-docstring.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-110554
- **Related target files**: `scripts/mcp_servers/server.py`
