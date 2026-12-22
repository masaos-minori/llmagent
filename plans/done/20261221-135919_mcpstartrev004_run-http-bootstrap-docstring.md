## Goal
State the full `run_http` bootstrap as an ordered step list in the `MCPServer` class docstring and the `run_http` docstring, so the inherited contract is visible without reading the inline comments.

## Priority
Low

## Scope
- **In-Scope**: `scripts/mcp_servers/server.py` — the `MCPServer` class docstring (`:257-265`) and the `run_http` docstring (`:326-335`); the ordered step list is added, each step one line, citing the landed decisions by id.
- **Out-of-Scope**: the bootstrap content and order itself (owned by `plans/done/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md` and `plans/done/20261221-135607_mcpstartrev003_store-init-before-gate.md`); the inline per-block rationale comments, which stay as they are; `docs/` pages (no docs page states the bootstrap order); no behavior change.
- **Dependencies**: `plans/done/20261121-172154_mcpdl003_dedup-config-isolation.md` (landed, REQ-001/REQ-006), `plans/done/20261212-142431_audout002_audit-backed-reconciler.md` (landed, REQ-004/REQ-005), plus the decisions already cited by the inline comments: mcpdl004 (control plane), auditsql003 REQ-009 (audit client), mcpstartup002 (eager bootstrap), mcp001 (gate `SystemExit` propagates uncaught), ADR-004 (posture handling authority).

## Background
Verified at current source (Step 2):
- Class docstring (`scripts/mcp_servers/server.py:263-264`) says only "starts the HTTP server via uvicorn and binds the process audit client once before any socket is created" — the Issue is correct that the rest of the bootstrap is missing there.
- Method body order at HEAD (`scripts/mcp_servers/server.py`): loopback allow-list check (`:337-341`) → config isolation `ConfigLoader.restrict_to` and own-config load (`:343-357`) → `load_dedup_section` + `configure_dedup` (`:379-384`) → `configure_control` (`:405`) → `configure_reconciliation_policies` + `register_audit_reconcilers` (`:412-413`) → `build_audit_client` + `configure_audit_client` (`:423-430`) → `configure_tool_retry_policies` (`:432`) → `configure_tool_preview_capabilities` (`:433`) → `_enforce_startup_posture_gate()` (`:435`) → uvicorn with post-start loopback re-verification (`:437-446`). The Issue's listed order matches the body, and the `run_http` docstring (`:328-335`) already states that the loopback check, config isolation, and the gate run before the `try` block so `SystemExit` propagates uncaught (mcp001).
- Sequenced final order for the docstring: `plans/done/20261221-135607_mcpstartrev003_store-init-before-gate.md` (Frozen) moves the gate call to immediately after the config-isolation/load block and before the store open, so the docstring must list the gate before the dedup bootstrap (the Issue's Constraint: reflect the final order). `plans/done/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md` (Frozen) does not change the step names, only that `configure_control` receives the single store handle; its step line stays "control-plane configuration".
- Citation policy: only steps whose landed decision id exists in the source or the plan record are cited by id. `configure_tool_preview_capabilities` has no landed decision id in its inline comment (`scripts/mcp_servers/server.py:433`), so that line is listed by name only — recorded as an assumption rather than inventing an id.
- Pins that must stay green: no test pins the docstring wording (`rg "audit client once before any socket" tests/ docs/` finds no pin); `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:77` states that typed config errors abort startup "before any socket is created", which stays true under the enumerated order; `docs/22_mcp/mcp_02_01_endpoints-and-transport.md:172` states the loopback check raises before binding, which stays first in the list.
- Coverage: `scripts/` changes, so the diff-cover gate still runs per `rules/toolchain.md` section 7. The class docstring is executed at module import and the `run_http` docstring is executed on the call path exercised by `tests/mcp_servers/test_posture_gate_start_path.py:51-59` (validated posture reaches `uvicorn.Config`), so the changed lines are expected to stay covered; no new test is added (the Issue's Testing Expectations are none).
- Operational check: no runtime dependency; docstrings only. Import contract unchanged; `lint-imports` reports 10 contracts KEPT at HEAD.
- Path A: 1 target row.

## Problem
Readers of the base class cannot see the full bootstrap order and its owners; the order is recorded only in inline comments, and the class docstring names two of the nine steps.

## Reason for Change
A base-class contract inherited by ten server subclasses should be stated in the class and method docstrings.

## Implementation Intent
- Add an ordered step list to the `run_http` docstring, one line per step, in execution order, each line naming the step and, where a landed decision id exists, the decision that owns it: loopback allow-list check (config-isolation and pre-bind guard), config isolation and own-config load (mcpdl003 REQ-001), startup posture gate (ADR-004, gate `SystemExit` propagates uncaught per mcp001, gate-before-store per mcpstartrev003), dedup config validation and store open (mcpdl003 REQ-001/REQ-006, eager per mcpstartup002), control-plane configuration (mcpdl004), reconciliation-policy configuration and audit reconciler registration (audout002 REQ-004/REQ-005), audit client build and binding (auditsql003 REQ-009), tool retry-policy metadata (mcpdl003), tool preview-capability metadata (name only), uvicorn startup with post-start loopback re-verification.
- The class docstring's single sentence is replaced by the same ordered list in short form (class docstring stays a summary; the method docstring carries the list), so the two do not duplicate the inline rationale comments.
- The order written is the post-mcpstartrev003 order, since that Plan is Frozen and lands before this docstring text is finalized.

## Requirements
- `REQ-001`: The `run_http` docstring enumerates the bootstrap steps in execution order, one line per step.
- `REQ-002`: The enumerated order matches the final method body, including the gate-before-store position from mcpstartrev003.
- `REQ-003`: Landed decisions are cited by id where an id exists; steps without a landed id are listed by name only.
- `REQ-004`: No behavior change; the inline comments and the existing `SystemExit` propagation statement stay intact; static checks (ruff, `check_docstrings.py`) stay clean.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify: `MCPServer` class docstring and `run_http` docstring gain the ordered bootstrap step list | REQ-001; REQ-002; REQ-003; REQ-004 | REQ-001; REQ-002; REQ-003; REQ-004 | `scripts/mcp_servers/server.py:263-264` (class docstring), `:328-335` (method docstring), body order `:337-446` verified in Step 2 | `tests/mcp_servers/test_posture_gate_start_path.py:51-59` (executes the `run_http` docstring on the covered call path) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `plans/done/20261221-135607_mcpstartrev003_store-init-before-gate.md` | Frozen; fixes the final step order the docstring must state | REQ-002 |
| `plans/done/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md` | Frozen; confirms the control-plane step name is unchanged | REQ-001 |
| `plans/done/20261221-133553_mcpstartrev001_startup-gate-runs-twice.md` | Frozen; the gate step stays one execution per process, wording must not imply a second gate call | REQ-002 |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | `:77` config-error-before-socket statement that must stay consistent with the enumerated order | REQ-002 |
| `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` | `:172` pre-bind loopback statement, first step in the list | REQ-001 |
| `plans/done/20261121-172154_mcpdl003_dedup-config-isolation.md`, `plans/done/20261212-142431_audout002_audit-backed-reconciler.md` | The landed decisions cited by id | REQ-003 |

## Acceptance Criteria
- AC-1 (REQ-001): the `run_http` docstring lists every bootstrap step in the body's execution order, one line each.
- AC-2 (REQ-002): the listed order matches the method body after mcpstartrev003 lands (gate before the store bootstrap).
- AC-3 (REQ-003): every cited id names a landed plan or issue that exists in `plans/done/` or `issues/done/`; no invented id.
- AC-4 (REQ-004): no executable line changes; ruff and `check_docstrings.py` clean; the `SystemExit` propagation sentence and the inline comments are unchanged; the class-docstring change breaks no pin.

## Tests
- No new test (the Issue's Testing Expectations are none).
- Fast validation gates for the changed file: ruff and `check_docstrings.py`.
- diff-cover: a `scripts/` Python file changes, so the gate runs per `rules/toolchain.md` section 7; the class docstring executes at import and the method docstring executes on the `run_http` call path already exercised by `tests/mcp_servers/test_posture_gate_start_path.py:51-59`, so the changed lines are expected to remain covered. If the gate reports them uncovered, that is reported rather than suppressed.
- No full-suite run.

## Documentation Impact
Docstrings only; no `docs/` page change. No docs page states the bootstrap order, so no docs row; the existing statements that must stay consistent are `docs/41_db/db_09:77` and `docs/22_mcp/mcp_02_01:172` (verified in Step 2).

## Assumptions
- `configure_tool_preview_capabilities` is listed without a decision id because none exists in the source comment or the plan record; the alternative is to cite `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`, which is documentation, not a landed decision.
- The docstring is finalized after mcpstartrev003's ordering move, in memo order; if the owner overrides mcpstartrev003 to the docs-record route, the step list here must be rewritten to the order actually implemented.
- The class docstring keeps a short summary sentence plus the step names; the detailed rationale stays in the inline comments, per the Issue's "without duplicating the inline rationale comments".

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether the ordered list belongs in the class docstring, the method docstring, or both — the Issue's Target Files name both, while its Required Changes say "the docstring enumerates" (singular) | No recorded convention for multi-step base-class contracts in this repository | Owner decision. Recommended: full list in the `run_http` method docstring, one summary line in the class docstring pointing to it (this Plan's choice); override: full list in both, which duplicates the same text in two places | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify | Low: docstrings only, no behavior change; read by ten subclasses and by readers following the base-class contract | 14 | High (98% single author) | not applicable (rsynced) |

## Design
- Path A (1 row): docstring text only. No symbol, contract, or behavior change.
- Post-freeze overlap judgment (Step 8b): `scripts/mcp_servers/server.py` is also targeted by `plans/done/20261221-133553_mcpstartrev001_startup-gate-runs-twice.md`, `plans/done/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md`, and `plans/done/20261221-135607_mcpstartrev003_store-init-before-gate.md` — **compatible**. This Plan writes only the two docstrings; 001 changes `_enforce_startup_posture_gate` (`:293-323`), 002 the `configure_control` call (`:405`), 003 the gate call position (`:435`) plus its own wording updates. The one overlap to manage is wording: 003 already rewrites the `run_http` docstring order statement, so this Plan's list must be written after 003 lands and must not contradict its sentence; implement in memo order (001, 002, 003, then this Plan) and add the list to the docstring 003 produced.
- Import graph: no change; `lint-imports` reports 10 contracts KEPT at HEAD.
- Consumer scan: no symbol renamed or removed; no test reads the docstrings.
- Predictable fallout: none beyond the text; the coverage expectation is recorded in Tests.

## Implementation steps
1. **Phase 1: Docstring text**
   - [ ] Rewrite the `MCPServer` class docstring in `scripts/mcp_servers/server.py` to a summary line plus the ordered step names (REQ-001; REQ-003).
   - [ ] Extend the `run_http` docstring in `scripts/mcp_servers/server.py` with the ordered one-line-per-step list in the post-mcpstartrev003 order, keeping the existing `SystemExit` propagation sentence (REQ-001; REQ-002; REQ-004).
2. **Phase 2: Verification**
   - [ ] Run the fast validation gates for the changed file (ruff, `check_docstrings.py`) and the diff-cover run described in Tests (REQ-004; `scripts/mcp_servers/server.py`).
3. **Phase 3: Deployment**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate). No runtime behavior changes, so no service restart is required by this Plan.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/server.py` | Static checks | `git add -N scripts/mcp_servers/server.py && uv run python tools/run_validation_gates.py` | ruff clean; `uv run python tools/check_docstrings.py` reports no new violation; docstring step list matches the body order |
| `scripts/mcp_servers/server.py` (coverage) | Gate run | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | `diff-cover` reaches `--fail-under=90` on the changed docstring lines (executed at import and on the exercised `run_http` path) |
| Gate-order consistency | Read check | compare the docstring list against `scripts/mcp_servers/server.py:337-446` after mcpstartrev003 lands | AC-2 satisfied; `docs/41_db/db_09:77` and `docs/22_mcp/mcp_02_01:172` remain consistent |

## Risks
- **Risk**: the docstring order can drift from the body again if a later change reorders the bootstrap, and a docstring has no test that pins it → **Mitigation**: recorded as an accepted limitation; the docstring states the order as implemented at the time of writing, and `check_docstrings.py` keeps the docstring shape valid. No new test is added because the Issue's Testing Expectations are none.
- **Risk**: writing the list before mcpstartrev003 lands could freeze wording that contradicts the implemented order → **Mitigation**: memo-order implementation is recorded in Design; the plan must be executed after 003.
- **Risk**: `docs/41_db/db_09:77` and `docs/22_mcp/mcp_02_01:172` describe steps in a specific position (config errors before any socket, loopback check before binding); a docstring that lists the gate first could be read as contradicting them → **Mitigation**: the list keeps the loopback check and config isolation before the gate, so both statements remain true.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Class and method docstring step list | Completed | — | 20261222-162752 |  |
| 2 | Fast gates and coverage expectation | Completed | — | 20261222-162752 |  |
| 3 | Deploy hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-110554_01_scripts_mcp_servers_server.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261221-035105_mcpstartrev004_run-http-bootstrap-docstring.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-135919
- **Evidence revision**: c41e54eacbf2affc772215d858f745ac8da3ed32
- **Related target files**: `scripts/mcp_servers/server.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; class docstring `scripts/mcp_servers/server.py:263-264` and body order `:337-446` verified in Step 2 | `scripts/mcp_servers/server.py` | Phase 1 | AC-1 | Validation plan row 3 | Confirmed by repository evidence |
| REQ-002 | Constraints (reflect the final order after mcpstartrev003); `plans/done/20261221-135607_mcpstartrev003_store-init-before-gate.md` | `scripts/mcp_servers/server.py` | Phase 1 | AC-2 | Validation plan row 3 | Confirmed by repository evidence |
| REQ-003 | Implementation Intent (citing the landed decisions by id); `plans/done/20261121-172154_mcpdl003_dedup-config-isolation.md`, `plans/done/20261212-142431_audout002_audit-backed-reconciler.md`, inline comment citations at `scripts/mcp_servers/server.py:378-382` `:408-411` `:415-421` | `scripts/mcp_servers/server.py` | Phase 1 | AC-3 | Validation plan row 3 | Confirmed by repository evidence |
| REQ-004 | Constraints (docstrings only, no behavior change) + Documentation Impact | `scripts/mcp_servers/server.py` | Phase 1, Phase 2 | AC-4 | Validation plan rows 1 and 2 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-110554 -->
