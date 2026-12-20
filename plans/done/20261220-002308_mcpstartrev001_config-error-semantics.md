# `run_http()` raises a misleading `ConfigPermissionError` for a falsy config path and treats two no-config states inconsistently

## Goal
- Apply the recorded decision: give the falsy-`own_config_file` startup refusal its own error class so the raised error names its actual condition, and document the intentional asymmetry between the two no-config states.

## Priority
Medium

## Scope
- **In-Scope**: add `ConfigIsolationError` to `scripts/shared/config_errors.py` with a Raised-by contract naming the `MCPServer.run_http()` falsy branch; raise it in that branch (message unchanged); retarget the two existing falsy tests; add one test locking the warn-and-continue outcome for the fixture-server state; update the config-isolation doc and the shared config-error class listing.
- **Out-of-Scope**: dedup bootstrap behavior; control-plane token resolution; the `ConfigLoader.restrict_to()` permission path; the asymmetry outcomes themselves (refuse vs warn-and-continue stay as they are).
- **Dependencies**: `N/A: none` (per the Issue).

## Background
- Falsy branch: `scripts/mcp_servers/server.py` raises `ConfigPermissionError` with the message "Config Isolation: own_config_file is falsy — cannot start without config isolation" (lines 354-358) (`Confirmed by repository evidence`).
- `ConfigPermissionError` inherits `RuntimeError` and its class contract lists only `ConfigLoader.load()`, `load_all()`, and `restrict_to()` as raisers (`scripts/shared/config_errors.py`) (`Confirmed by repository evidence`); the falsy branch calls no `ConfigLoader` method, so the raise violates the class's own Raised-by contract — this is the mislabel the Problem names.
- The warn-and-continue claim is confirmed at a different site than the `except` branch: `except ConfigMissingError: own_data = None` (lines 351-352) has no warning at the branch itself; the warning is emitted by the dedup bootstrap, `event=dedup_bootstrap_missing_config` (lines 387-392), for `own_data is None` (`Confirmed by repository evidence`; the Issue's "proceeds with a warning" is true through this later site, and the fail-closed-at-dispatch comment (lines 365-367, mcpdl003) is in the same block).
- ADR-002 line 86 describes the falsy state without naming a class ("an empty value aborts startup"), and line 70 attributes `ConfigPermissionError` to `restrict_to()` violations only, so no ADR wording conflicts with retargeting the falsy branch (checked in Step 3).
- Test names cited by ADR-002 INV-01 (line 228) include `test_falsy_own_config_file_raises_error`; the plan keeps that test name unchanged, so the ADR citation stays valid.

## Problem
Two different exception semantics for the same conceptual state (no own config): one refuses startup, the other warns and continues with fail-closed dispatch. The exception type also mislabels the condition (Confidence High).

## Reason for Change
Error-semantics drift confuses operators diagnosing startup failures; decide one policy before more servers inherit the mismatch.

## Implementation Intent
Recorded decision (see Design): a dedicated startup error, `ConfigIsolationError`, for the falsy case. The Issue's Unresolved Question (whether `ConfigPermissionError` was deliberately chosen as the startup-refusal class) is resolved as follows: the two falsy tests treat it as the refusal class, but the class's own Raised-by contract contradicts that role, so the deliberate choice cannot be attributed to `ConfigPermissionError`; the clean resolution is a class that names the refusal, while `ConfigPermissionError` stays the documented `restrict_to()` violation class. The asymmetry of outcomes is kept and documented as intentional, not unified.

## Requirements
- `REQ-001`: `ConfigIsolationError` exists in `scripts/shared/config_errors.py` with the standard class format and a Raised-by contract naming `MCPServer.run_http()` for the falsy `own_config_file` state.
- `REQ-002`: the falsy branch in `scripts/mcp_servers/server.py` raises `ConfigIsolationError`; the message text is unchanged.
- `REQ-003`: the config-isolation doc states the two no-config states and their outcomes (refuse vs warn-and-continue, fail-closed at dispatch), and the shared config-error class listing includes the new class.
- `REQ-004`: the two existing falsy tests expect the new class; one new test locks the warn-and-continue outcome (startup proceeds, `own_data is None`, warning logged, dispatcher left unconfigured).
- `REQ-005` (Constraint): both paths still fail before any socket is created; the fail-closed dispatch behavior for fixture servers does not change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/config_errors.py` | Modify: add one class, `ConfigIsolationError`, in the existing error-class module | The falsy condition has no class that names it; the current raise violates `ConfigPermissionError`'s Raised-by contract | REQ-001, REQ-003; AC-1 | class contract docstring format and Raised-by lists (lines 4-40); `ConfigPermissionError` lists only `ConfigLoader` raisers (checked in Step 3) | `tests/mcp_servers/test_mcp_server_base.py` (row 3), `tests/mcp_servers/test_config_isolation_fail_closed.py` (row 4) | Verified |
| `scripts/mcp_servers/server.py` | Modify: the falsy branch imports and raises `ConfigIsolationError` instead of `ConfigPermissionError` | The raised error must name its actual condition (AC-1); the branch calls no `ConfigLoader` method | REQ-002, REQ-005; AC-1 | falsy branch raise at lines 354-358, message "Config Isolation: own_config_file is falsy" (line 357); branch runs before the dedup bootstrap and before any socket | `tests/mcp_servers/test_mcp_server_base.py` (row 3), `tests/mcp_servers/test_config_isolation_fail_closed.py` (row 4) | Verified |
| `tests/mcp_servers/test_mcp_server_base.py` | Modify: `TestConfigIsolationValidation::test_falsy_own_config_file_raises_error` expects `ConfigIsolationError`; name unchanged | The test currently locks the mislabeled class (line 136); ADR-002 INV-01 cites it by name (line 228), so the name must stay | REQ-004; AC-1 | test at lines 117-136, `pytest.raises(ConfigPermissionError, match="Config Isolation")` (line 136), docstring line 120 | itself (row 3) | Verified |
| `tests/mcp_servers/test_config_isolation_fail_closed.py` | Modify: the falsy test expects `ConfigIsolationError`; add the new warn-and-continue test | No existing test locks the warn-and-continue outcome; no test logs `dedup_bootstrap_missing_config` (checked in Step 3); the falsy test locks the wrong class | REQ-004, REQ-005; AC-1, AC-2 | falsy test raises check (match at lines 59-60); warn-and-continue path has no test, the file's coverage is the falsy raise and the dedup-table states (checked in Step 3) | itself (row 4) | Verified |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Modify: the Process Isolation Policy section states the two no-config states and their outcomes | Documentation Impact of the Issue; the section currently documents only the `restrict_to()` enforcement path | REQ-003, REQ-004; AC-2 | Process Isolation Policy section (lines 24-28), `ConfigPermissionError upon violation` sentence (line 27) | `tests/mcp_servers/test_config_isolation_fail_closed.py` (row 4) | Verified |
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Modify: the config-error class sentence lists `ConfigIsolationError` | A new error class in `scripts/shared/config_errors.py` must appear in the shared config-error listing | REQ-003; AC-2 | error-class sentence (line 31) listing the four existing classes | — (documentation check, row 5) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Confirms no ADR wording names a class for the falsy state (line 86, "an empty value aborts startup") and cites the falsy test by name for INV-01 (line 228); read to confirm the decision needs no ADR change | REQ-003; Background |
| `scripts/shared/config_loader.py` | The `restrict_to()` violation path keeps raising `ConfigPermissionError`; read to confirm the retarget does not touch it | REQ-005 |

## Acceptance Criteria
- AC-1 (REQ-002): the raised error for a falsy config path names its actual condition (`ConfigIsolationError`).
- AC-2 (REQ-003, REQ-004): the asymmetry is documented in the config-isolation doc, and both semantics have a test: the retargeted falsy refusal test and the new warn-and-continue test.
- AC-3 (REQ-005): existing startup tests keep passing, including the `restrict_to()` violation tests (they keep asserting `ConfigPermissionError`) and the dispatch fail-closed tests.

## Tests
- T-01 (REQ-004): retargeted falsy tests in `tests/mcp_servers/test_mcp_server_base.py` and `tests/mcp_servers/test_config_isolation_fail_closed.py` assert `ConfigIsolationError` with the unchanged message match.
- T-02 (REQ-004): new test in `tests/mcp_servers/test_config_isolation_fail_closed.py` locks the warn-and-continue outcome: a truthy `own_config_file`, `ConfigLoader.load()` raising `ConfigMissingError`, startup proceeds, warning logged (`event=dedup_bootstrap_missing_config`).
- T-03 (REQ-005): existing `restrict_to()` tests keep passing (`tests/mcp_servers/test_mcp_server_base.py` line 360 group, `tests/agent/test_config_permission_cross_server.py`, `tests/shared/test_config_loader.py` restriction tests).
- Group run: `uv run pytest tests/mcp_servers/test_mcp_server_base.py tests/mcp_servers/test_config_isolation_fail_closed.py`, then the full suite per `rules/toolchain.md`.

## Documentation Impact
- `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` (Process Isolation Policy, per the Issue's Documentation Impact and `docs/00_index.md` task-scope mapping for MCP config inventory): state the two no-config states — falsy `own_config_file` refuses startup with `ConfigIsolationError`; truthy name with an absent file warns and continues with an unconfigured dispatcher that fails side-effecting calls closed at dispatch (mcpdl003), intentional for test-fixture servers.
- `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` (line 31 class listing): add `ConfigIsolationError` to the config-error class sentence.
- No `docs/10_adr/` change required (checked in Step 3, Background).

## Assumptions
- Recommended decision is the dedicated startup error (see Implementation Intent): the memo batch instructs proceeding with the recommended option, and `ConfigMissingError` cannot serve the falsy state without breaking its own Raised-by contract — it is actively caught inside the same method for the fixture state, so reusing it for the refusal state would make the two conceptual states share one class name.
- `ConfigIsolationError` inherits `RuntimeError` like `ConfigPermissionError`, because the refusal is a startup decision, not a load failure.
- The message keeps the "Config Isolation:" prefix so both existing tests' `match` patterns keep working after the class change.
- The existing vulture findings in `scripts/mcp_servers/server.py` (lines 53, 282, 284, recorded in Step 5) are pre-existing and not part of this change.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `ConfigPermissionError` was deliberately chosen as the startup-refusal class (the Issue's `Needs confirmation`) | Author intent is not inspectable; the class contract contradicts the role the tests treat it as | Resolved for planning by the recorded decision (dedicated class); the contradiction evidence is recorded in Background and Implementation Intent | False |
| UNK-02 | Plan Gap found at batch close (end-of-batch run, 2 failed): REQ-004's "two existing falsy tests" undercounts the falsy-branch pins — `tests/agent/test_startup.py::TestMCPServerFalsyOwnConfigFile::test_falsy_own_config_file_raises` and `tests/agent/test_config_permission_cross_server.py::test_falsy_own_config_file_blocks_cross_server_access` also assert `ConfigPermissionError` on the falsy branch; T-03's "keep passing" claim was false for the latter | The two files are outside the frozen target table; the plan-time consumer scan listed `test_config_permission_cross_server.py` only as a `restrict_to()` consumer, missing its falsy-branch test | Resolved per the memo instruction (proceed with the recommended option): the two assertions and their class-naming comments/docstrings retargeted to `ConfigIsolationError`; test names unchanged (neither is cited by ADR-002); executed at batch 5 close | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/config_errors.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/server.py` | Modify | Medium | 13 | High (98% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_mcp_server_base.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_config_isolation_fail_closed.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Modify | Low | 13 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B classification: 6 target files (> 3); the decision adds an error class consumed by a startup path (runtime-facing), so it is not Path A.
- Architecture analysis (Step 5): `server.py` already imports `shared.config_errors` inside the falsy branch; `mcp_servers` → `shared` is an established direction; `uv run lint-imports`: 10 contracts kept, 0 broken; no new boundary or cycle.
- Dependency graphing (Step 5): consumers of `ConfigPermissionError` that stay unchanged — `ConfigLoader.restrict_to()` in `scripts/shared/config_loader.py`, `tests/agent/test_config_permission_cross_server.py`, `tests/mcp_servers/test_mcp_server_base.py` line 360 group. Files requiring changes: the 6 rows above. `ConfigIsolationError` has exactly one raiser (the falsy branch) and two test consumers.
- Historical analysis (Step 5): `Churn (30d)` in the Affected areas table; `scripts/mcp_servers/server.py` (13) and `docs/22_mcp/mcp_06_01` (13) are the highest-churn files in the change and the riskier ones to touch; no regression is described, so no `git log -S`/`git bisect` localization was needed. Bus Factor filled by `tools/fill_affected_areas.py`.
- Operational dependency inspection: not applicable — no port, MCP server process, or database lock is involved; `pip-audit` not applicable (no dependency change).
- Persisted schema check: not applicable (no DDL, schema version, or migration).
- Error-handling style: the new class follows the existing `config_errors.py` format (docstring with a Raised-by list); no restructure of the bootstrap sequence (per the Issue's AI Implementation Instruction).

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Add `ConfigIsolationError` to `scripts/shared/config_errors.py` in the existing class format with the Raised-by contract naming `MCPServer.run_http()` for the falsy state, and retarget the falsy branch in `scripts/mcp_servers/server.py` to raise it with the unchanged message (REQ-001, REQ-002; rows 1, 2).
2. **Phase 2: Tests**
   - [ ] Retarget the two falsy tests to expect `ConfigIsolationError` in `tests/mcp_servers/test_mcp_server_base.py` and `tests/mcp_servers/test_config_isolation_fail_closed.py` (test names unchanged per the ADR-002 citation) (REQ-004; rows 3, 4).
   - [ ] Add the warn-and-continue test (truthy `own_config_file`, `ConfigLoader.load()` raising `ConfigMissingError`, startup proceeds with the `dedup_bootstrap_missing_config` warning) to `tests/mcp_servers/test_config_isolation_fail_closed.py` (REQ-004; row 4).
3. **Phase 3: Documentation**
   - [ ] State the two no-config states and their outcomes in the Process Isolation Policy section of `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`, and add `ConfigIsolationError` to the class listing in `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` (REQ-003; rows 5, 6).
4. **Phase 4: Deployment & Verification**
   - [ ] Run the targeted test files, then the full validation gates including the workitem-structure and docs checkers (REQ-001, REQ-004, REQ-005; rows 1-4): `uv run pytest tests/mcp_servers/test_mcp_server_base.py tests/mcp_servers/test_config_isolation_fail_closed.py`, then `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the two `scripts/` files (rows 1, 2): the change is committed and pushed first, and deploying is the user's decision (it has an approval gate).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/server.py`, `scripts/shared/config_errors.py` | Static baseline | `uv run radon cc scripts/mcp_servers/server.py scripts/shared/config_errors.py -s` | Recorded baseline in Step 5: `run_http` C (11); class addition adds no branch, no change required |
| the two `scripts/` files | Dead-code and security baseline | `uv run vulture scripts/mcp_servers/server.py scripts/shared/config_errors.py --min-confidence 80`; `uv run bandit -c pyproject.toml scripts/mcp_servers/server.py scripts/shared/config_errors.py` | Bandit: No issues identified; vulture: pre-existing findings in `server.py` only (lines 53, 282, 284), none from this change; recorded in Step 5 |
| import contract | Architecture baseline | `uv run lint-imports` | 10 kept, 0 broken; recorded in Step 5 |
| targeted tests | Unit | `uv run pytest tests/mcp_servers/test_mcp_server_base.py tests/mcp_servers/test_config_isolation_fail_closed.py` | Retargeted falsy tests pass; new warn-and-continue test passes; `restrict_to()` tests keep asserting `ConfigPermissionError` |
| `scripts/` coverage for this Plan's change | Diff-scoped coverage | `rules/toolchain.md` section 7 sequence without `--fail-under`, run at plan time | Baseline recorded in Step 5: no measurable diff-coverage lines at HEAD `67112f4fe` (no code change yet); the Plan must raise diff coverage to the section 7 threshold of 90 percent when the change lands |

## Risks
- **Risk**: retargeting the two falsy tests could weaken the ADR-002 INV-01 evidence chain → **Mitigation**: the cited test name `test_falsy_own_config_file_raises_error` is kept; only the expected class changes; the refusal semantics (before socket creation) are unchanged.
- **Risk**: an operator tool that catches `ConfigPermissionError` broadly at startup would stop catching the falsy case → **Mitigation**: no in-repo catcher of `ConfigPermissionError` exists (checked in Step 3, catch sites scan); the new class inherits `RuntimeError`, keeping the broadest `RuntimeError` catch behavior if any caller adds one later.
- **Risk**: `scripts/mcp_servers/server.py` and `docs/22_mcp/mcp_06_01` are the highest-churn files in the change (13 commits each in 30 days) → **Mitigation**: the change is one import, one raise, and two documentation sentences; targeted tests and the docs checker run in the same pass.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Core logic: new class and retargeted falsy branch | Completed | — | 20261220-102659 |  |
| 2 | Tests: retargeted falsy tests, new warn-and-continue test | Completed | — | 20261220-102659 |  |
| 3 | Documentation: config-isolation doc and class listing | Completed | — | 20261220-102659 |  |
| 4 | Deployment & verification: targeted tests, gates, deploy hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-080803_01_scripts_shared_config_errors.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-080803_02_scripts_mcp_servers_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-080803_03_tests_mcp_servers_test_mcp_server_base.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-080803_04_tests_mcp_servers_test_config_isolation_fail_closed.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-080803_05_docs_22_mcp_mcp_06_01_configuration-file-inventory.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261220-080803_06_docs_40_shared_shared_03_01_runtime_and_execution-config-and-logging.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-215125_mcpstartrev001_config-error-semantics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-002308
- **Evidence revision**: 67112f4fe188c71e814035747b4bc1e48ffff194
- **Related target files**: `scripts/shared/config_errors.py`, `scripts/mcp_servers/server.py`, `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_config_isolation_fail_closed.py`, `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`, `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent (recorded decision); Problem; class contract contradiction confirmed in Step 3 | `scripts/shared/config_errors.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_config_isolation_fail_closed.py` | Derived from confirmed evidence |
| REQ-003 | Documentation Impact | `scripts/shared/config_errors.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_config_isolation_fail_closed.py` | Explicit in issue |
| REQ-002 | Required Changes; Acceptance Criteria; falsy branch location confirmed in Step 3 (lines 354-358) | `scripts/mcp_servers/server.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_config_isolation_fail_closed.py` | Confirmed by repository evidence |
| REQ-005 | Constraints; socket-order claim confirmed in Step 3 | `scripts/mcp_servers/server.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_config_isolation_fail_closed.py` | Confirmed by repository evidence |
| REQ-004 | Testing Expectations; existing falsy tests confirmed in Step 3 | `tests/mcp_servers/test_mcp_server_base.py` | 2 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-004 | Testing Expectations; warn-and-continue coverage gap confirmed in Step 3 | `tests/mcp_servers/test_config_isolation_fail_closed.py` | 2 | AC-1, AC-2 | `tests/mcp_servers/test_config_isolation_fail_closed.py` | Derived from confirmed evidence |
| REQ-005 | Constraints; fail-closed dispatch comment confirmed in Step 3 (lines 365-367) | `tests/mcp_servers/test_config_isolation_fail_closed.py` | 2 | AC-1, AC-2 | `tests/mcp_servers/test_config_isolation_fail_closed.py` | Confirmed by repository evidence |
| REQ-003 | Documentation Impact; Process Isolation Policy section confirmed in Step 3 | `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | 3 | AC-2 | `tests/mcp_servers/test_config_isolation_fail_closed.py` | Confirmed by repository evidence |
| REQ-004 | Testing Expectations | `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | 3 | AC-2 | `tests/mcp_servers/test_config_isolation_fail_closed.py` | Explicit in issue |
| REQ-003 | Documentation Impact; class listing confirmed in Step 3 (line 31) | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 3 | AC-2 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-080803 -->
