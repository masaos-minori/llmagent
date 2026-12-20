# Replace the private-name getattr posture-gate contract and the six duplicated per-server wrappers

## Goal
- Apply the recorded decision: keep the documented private-name convention (`MCPServer._enforce_startup_posture_gate` resolves `_enforce_posture_gate` via `getattr`) and converge the ten per-server wrappers into identical thin definitions that supply only the label; state the full contract, including the fail-closed refusal for a module without a gate, in the MCP server startup documentation, and add the missing test for that fail-closed path.

## Priority
Medium

## Scope
- **In-Scope**: canonical docstring convergence for the ten `_enforce_posture_gate` wrappers (the Issue counts six; repository evidence shows ten, see Background); one new test locking the fail-closed refusal of a module that defines no gate; one documentation sentence stating the complete gate contract in the MCP server startup doc.
- **Out-of-Scope**: posture validation logic itself (per the Issue); the `getattr` lookup code in `scripts/mcp_servers/server.py` (unchanged under the recorded decision); the `__main__`/runpy single-instance registration behavior (unchanged, per the Issue); the labels (unchanged, pinned by tests).
- **Dependencies**: `N/A: none` (per the Issue).

## Background
- `Explicit in code`: the `getattr` lookup at `scripts/mcp_servers/server.py` line 317 and the fail-closed `RuntimeError` for a module without a gate (lines 318-321); the per-server wrappers exist only to satisfy this lookup, per `server.py`'s own comment (`Confirmed by repository evidence`).
- Wrapper count correction: the Issue names six server modules; repository evidence shows **ten** definitions of `_enforce_posture_gate` — the six named plus `read_server.py` (line 213), `write_server.py` (line 321), `delete_server.py` (line 322), `shell_server.py` (line 450) (`Confirmed by repository evidence`). All ten bodies are a single call `enforce_posture_gate(_security_posture, logger, "<label>")`; they differ only in docstring. The plan covers all ten because convergence is the Issue's Acceptance Criterion and covering only six leaves four drifting definitions.
- The private-name convention is already documented: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` line 71 states that the gate body lives once in `shared.security.startup_flow.enforce_posture_gate` and each server's `_enforce_posture_gate()` wrapper supplies posture, logger, and label (`Confirmed by repository evidence`). This resolves the Issue's Unresolved Question: the convention is required by a documented decision, so the explicit-interface alternatives are not needed (see Implementation Intent).
- The gate runs before any socket is created: `run_http()` calls `_enforce_startup_posture_gate()` (line 435) before the `try` block that creates the socket; the `SystemExit(1)` propagates intentionally (docstring lines 331-334) (`Confirmed by repository evidence`).
- Test gap confirmed: no test in `tests/` references `_enforce_startup_posture_gate` (checked in Step 3), so the `getattr` contract and its fail-closed refusal are unpinned; the Issue's Testing Expectation adds exactly this test.
- Existing test consumers of the wrapper name: `tests/mcp_servers/test_posture_gate_characterization.py` calls `module._enforce_posture_gate()` per server with per-server label pins, and `tests/mcp_servers/shell/test_shell_health_posture.py` calls `shell_server._enforce_posture_gate()` (checked in Step 3). No test pins any wrapper docstring text (checked in Step 3).

## Problem
The contract exists only as a private name by convention: renaming `_enforce_posture_gate` in any server module moves a fail-closed startup refusal to a runtime `AttributeError`-style failure only at gate resolution, and ten near-duplicate definitions with drifting docstrings are maintenance noise (the Issue says six; see Background correction) (Confidence High).

Note: a rename does not remove the fail-closed protection — the `getattr` lookup raises `RuntimeError` before any socket is created — but the failure mode becomes contract-violation-by-naming rather than a documented gate refusal, and the `if __name__ == "__main__"` direct call sites break with `NameError`.

## Reason for Change
The getattr contract and the wrapper duplication were introduced together; consolidating them now prevents name-drift failures across the ten servers.

## Implementation Intent
Recorded decision (see Design): keep the documented private-name convention and unify the ten wrappers into identical thin definitions. The Issue's Implementation Intent offers explicit-interface alternatives (base-class gate method, registry, wrapper factory); they are rejected for planning because:
- base method / registry: the wrappers read module-level `_security_posture`, which the base class does not own; every explicit-interface form would require rewiring ten modules plus all existing call sites (`__main__` blocks, the rag_pipeline lifespan call at line 117, and the test pins), contradicting the Issue's requirement to keep the `__main__`/runpy single-instance resolution behavior;
- wrapper factory: a factory-created closure captures the posture object at import time, so the existing characterization pins that `monkeypatch` the module global `_security_posture` at call time would no longer observe the patch — the behavior locks would have to be rewritten;
- the convention is already the documented decision (`docs/22_mcp/mcp_02_02` line 71), so the only real defect left is docstring drift; convergence plus the fail-closed test satisfies both Acceptance Criteria with the smallest change surface.

## Requirements
- `REQ-001`: the ten `_enforce_posture_gate` wrappers converge to one canonical definition shape: canonical two-part docstring plus the single `enforce_posture_gate(_security_posture, logger, "<label>")` call; labels unchanged.
- `REQ-002`: the complete gate contract is stated in the MCP server startup documentation: the base resolves the private name at startup, a module that defines no gate is refused fail-closed before any socket, and each wrapper supplies only posture, logger, and label.
- `REQ-003`: one new test locks the fail-closed refusal for a module without a gate under the chosen form (the `getattr` contract path currently unpinned).
- `REQ-004` (Constraint): fail-closed behavior and the `__main__`/runpy single-instance resolution behavior are preserved unchanged; the gate still raises `SystemExit(1)` when unvalidated.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_server.py` | Modify: wrapper docstring converged to canonical form | Docstring drift (AC-2); body already matches canonical shape | REQ-001; AC-2 | wrapper at line 618, label `git-mcp` (checked in Step 3) | `tests/mcp_servers/test_posture_gate_characterization.py` (row 11) | Verified |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify: wrapper docstring converged to canonical form | Docstring drift (AC-2) | REQ-001; AC-2 | wrapper at line 497, label `cicd-mcp` (checked in Step 3) | row 11 | Verified |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify: wrapper docstring converged to canonical form | Docstring drift (AC-2) | REQ-001; AC-2 | wrapper at line 600, label `mdq-mcp` (checked in Step 3) | row 11 | Verified |
| `scripts/mcp_servers/github/github_server.py` | Modify: wrapper docstring converged to canonical form | Docstring drift (AC-2) | REQ-001; AC-2 | wrapper at line 381, label `github-mcp` (checked in Step 3) | row 11 | Verified |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify: wrapper docstring converged to canonical form | Docstring drift (AC-2) | REQ-001; AC-2 | wrapper at line 455, label `web-search-mcp` (checked in Step 3) | row 11 | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify: wrapper docstring converged to canonical form | Docstring drift (AC-2) | REQ-001; AC-2 | wrapper at line 361, label `rag-pipeline-mcp` (checked in Step 3); lifespan call site line 117 unaffected | row 11 | Verified |
| `scripts/mcp_servers/file/read_server.py` | Modify: wrapper docstring converged to canonical form | Docstring drift (AC-2); file not named by the Issue but part of the ten (Background correction) | REQ-001; AC-2 | wrapper at line 213, label `file-read-mcp` (checked in Step 3) | row 11 | Verified |
| `scripts/mcp_servers/file/write_server.py` | Modify: wrapper docstring converged to canonical form | Docstring drift (AC-2); file not named by the Issue | REQ-001; AC-2 | wrapper at line 321, label `file-write-mcp` (checked in Step 3) | row 11 | Verified |
| `scripts/mcp_servers/file/delete_server.py` | Modify: wrapper docstring converged to canonical form | Docstring drift (AC-2); file not named by the Issue | REQ-001; AC-2 | wrapper at line 322, label `file-delete-mcp` (checked in Step 3) | row 11 | Verified |
| `scripts/mcp_servers/shell/shell_server.py` | Modify: wrapper docstring converged to canonical form | Docstring drift (AC-2); file not named by the Issue | REQ-001; AC-2 | wrapper at line 450, label `shell-mcp` (checked in Step 3) | row 11, `tests/mcp_servers/shell/test_shell_health_posture.py` | Verified |
| `tests/mcp_servers/test_posture_gate_characterization.py` | Modify: add the fail-closed no-gate test | The `getattr` contract path has no test (Background, checked in Step 3) | REQ-003; AC-1 | file pins behavior for all ten servers via `module._enforce_posture_gate()`; no docstring pins found | itself (row 11) | Verified |
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Modify: state the complete gate contract (private-name resolution, fail-closed refusal, wrapper supplies only posture/logger/label) | Documentation Impact of the Issue; the section documents the wrapper convention but not the fail-closed name-resolution outcome | REQ-002; AC-1, AC-2 | line 71 wrapper-convention sentence (checked in Step 3) | row 11 | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/server.py` | The unchanged `getattr` contract and fail-closed branch (lines 293-321); read to confirm the canonical docstring wording matches the code's own docstring and that no code change is required under the recorded decision | REQ-004; Implementation Intent |
| `scripts/shared/security/startup_flow.py` | The single gate rule `enforce_posture_gate()` (line 241); unchanged; read to confirm the canonical wrapper body shape is exactly the current call | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-002, REQ-003): the contract has one documented form in the startup doc, and the new test proves a module missing the gate still refuses startup (fail-closed `RuntimeError` before any socket).
- AC-2 (REQ-001): all ten wrapper docstrings converge to the canonical form; existing label pins keep passing unchanged.
- AC-3 (REQ-004): the `__main__`/runpy single-instance behavior, the fail-closed refusal, and `SystemExit(1)` on unvalidated posture are unchanged; existing gate tests keep passing.

## Tests
- T-01 (REQ-003): new test in `tests/mcp_servers/test_posture_gate_characterization.py`: a synthetic module registered in `sys.modules` under an `mcp_servers.` name without `_enforce_posture_gate` causes `_enforce_startup_posture_gate()` to raise the fail-closed `RuntimeError` match `defines no _enforce_posture_gate`.
- T-02 (REQ-001): existing characterization pins (per-server label lines, validated-posture silence) pass unchanged after docstring convergence; no test asserts docstring text (checked in Step 3).
- T-03 (REQ-004): `tests/mcp_servers/shell/test_shell_health_posture.py` gate call sites keep passing; run the full suite per `rules/toolchain.md`.
- Group run: `uv run pytest tests/mcp_servers/test_posture_gate_characterization.py tests/mcp_servers/shell/test_shell_health_posture.py`, then the full suite.

## Documentation Impact
- `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` (per the Issue's Documentation Impact and `docs/00_index.md` task-scope mapping for MCP startup behavior): extend the gate paragraph to state the complete contract — `MCPServer._enforce_startup_posture_gate()` resolves the private name `_enforce_posture_gate` from the server module at startup, a module that defines no gate is refused before any socket is created, and each wrapper supplies only its posture, logger, and label.
- No other doc change required: the wrapper-convention sentence already exists (line 71); no ADR names a different contract form.

## Assumptions
- Recommended decision is the recorded option (keep the convention, converge docstrings); see Implementation Intent for the rejected alternatives.
- Canonical docstring: two parts — the gate rule sentence (matching the shared helper's wording, "the one copy of the gate rule") and the wrapper responsibility sentence (supplies the label only). Server-specific sensitive-path notes inside current docstrings are dropped because the redaction rule they restate is already global in the startup doc (line 72) and in the shared helper's docstring; no test pins them (checked in Step 3).
- The four server files beyond the Issue's six are included (Background correction); if the owner intended only the six, the plan's ten-row table reduces to six plus the same tests and docs — decision recorded here per the memo instruction to proceed with the recommended option.
- Pre-existing vulture findings in `scripts/mcp_servers/server.py` (lines 53, 284, recorded in Step 5) are not part of this change.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the private-name convention is required by a documented decision (the Issue's `Needs confirmation`) | Author intent is not inspectable | Resolved for planning: the convention is documented at `docs/22_mcp/mcp_02_02` line 71, so the recorded decision keeps it; the doc line is evidence, not proof of intent | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_server.py` | Modify | Low | 13 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_server.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/read_server.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/write_server.py` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_server.py` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_server.py` | Modify | Low | 13 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_posture_gate_characterization.py` | Modify | Low | 1 | High (100% single author) | — |
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Modify | Low | 9 | High (100% single author) | — |

## Design
- Path B classification: 12 target files (> 3); the change touches ten production server modules, so it is not Path A even though each change is docstring-only.
- Architecture analysis (Step 5): `mcp_servers` → `shared` import direction is already established (each server module imports `enforce_posture_gate`); `uv run lint-imports`: 10 contracts kept, 0 broken; no new boundary or cycle; `scripts/mcp_servers/server.py` unchanged.
- Dependency graphing (Step 5): consumers of the private name — `server.py` `getattr` (runtime, unchanged), ten `if __name__ == "__main__"` call sites (unchanged), the rag_pipeline lifespan call (unchanged), and the characterization plus shell health posture tests (unchanged). Files requiring changes: the 12 rows above.
- Historical analysis (Step 5): `Churn (30d)` in the Affected areas table; `scripts/mcp_servers/server.py` and `scripts/mcp_servers/git/git_server.py` (13) are the highest-churn files touched or referenced; no regression is described, so no `git log -S`/`git bisect` localization was needed.
- Operational dependency inspection: not applicable — no port, database lock, or new dependency; no pip-audit.
- Persisted schema check: not applicable.
- Error-handling style: fail-closed refusal paths must not be weakened during consolidation (per the Issue's AI Implementation Instruction); the plan changes no executable line, only docstrings, so the fail-closed paths are structurally untouched.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Update the ten `_enforce_posture_gate` wrapper docstrings to the canonical form in `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/web_search/web_search_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/shell/shell_server.py` (REQ-001; rows 1-10). No executable line changes; the single call line is already the canonical body.
2. **Phase 2: Tests**
   - [ ] Add the fail-closed no-gate module test to `tests/mcp_servers/test_posture_gate_characterization.py` (REQ-003; row 11).
3. **Phase 3: Documentation**
   - [ ] State the complete gate contract in `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` (REQ-002; row 12).
4. **Phase 4: Deployment & Verification**
   - [ ] Run the targeted test files, then the full validation gates including the workitem-structure and docs checkers (REQ-001, REQ-003, REQ-004; row 11): `uv run pytest tests/mcp_servers/test_posture_gate_characterization.py tests/mcp_servers/shell/test_shell_health_posture.py`, then `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the ten server modules (rows 1-10): the change is committed and pushed first, and deploying is the user's decision (it has an approval gate).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/server.py`, `scripts/shared/security/startup_flow.py` | Static baseline | `uv run radon cc scripts/mcp_servers/server.py scripts/shared/security/startup_flow.py -s` | Recorded baseline in Step 5: `run_http` C (11), `_enforce_startup_posture_gate` A (5), `enforce_posture_gate` A (4); docstring-only change, no complexity change |
| the ten server modules plus the two unchanged baseline files | Dead-code and security baseline | `uv run vulture scripts/mcp_servers/server.py scripts/shared/security/startup_flow.py --min-confidence 80`; `uv run bandit -c pyproject.toml scripts/mcp_servers/server.py scripts/shared/security/startup_flow.py` | Bandit: No issues identified; vulture: pre-existing findings in `server.py` only (lines 53, 284), none from this change; recorded in Step 5 |
| import contract | Architecture baseline | `uv run lint-imports` | 10 kept, 0 broken; recorded in Step 5 |
| targeted tests | Unit | `uv run pytest tests/mcp_servers/test_posture_gate_characterization.py tests/mcp_servers/shell/test_shell_health_posture.py` | New no-gate test passes; all existing label pins pass unchanged |
| `scripts/` coverage for this Plan's change | Diff-scoped coverage | `rules/toolchain.md` section 7 sequence without `--fail-under`, run at plan time | Baseline recorded in Step 5: no measurable diff-coverage lines at HEAD `67112f4fe` (no code change yet); the new no-gate test adds the only measurable diff-coverage line when the change lands, at the section 7 threshold of 90 percent |

## Risks
- **Risk**: docstring convergence drops server-specific sensitive-path notes that operators may rely on as inline redaction reminders → **Mitigation**: the redaction rule is already stated globally in the shared helper's docstring and the startup doc (line 72); no test pins the docstrings (checked in Step 3); the canonical form keeps the check-id/reason-code wording.
- **Risk**: a rename of `_enforce_posture_gate` in any module still breaks the `__main__` call sites and the `getattr` contract, which the plan keeps → **Mitigation**: the new no-gate test pins the fail-closed outcome, and the contract is now stated in the startup doc; the recorded decision explicitly keeps the convention, so the residual name-drift risk is documented rather than engineered away.
- **Risk**: the ten server modules are individually high-churn files → **Mitigation**: each change is a docstring replacement only; the full suite and the docs checker run in the same pass.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Core logic: canonical docstring convergence for the ten wrappers | Completed | — | 20261220-104218 |  |
| 2 | Tests: fail-closed no-gate test | Completed | — | 20261220-104218 |  |
| 3 | Documentation: gate contract statement | Completed | — | 20261220-104218 |  |
| 4 | Deployment & verification: targeted tests, gates, deploy hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-081430_01_scripts_mcp_servers_git_git_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-081430_02_scripts_mcp_servers_cicd_cicd_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-081430_03_scripts_mcp_servers_mdq_mdq_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-081430_04_scripts_mcp_servers_github_github_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-081430_05_scripts_mcp_servers_web_search_web_search_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-081430_06_scripts_mcp_servers_rag_pipeline_rag_pipeline_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-081430_07_scripts_mcp_servers_file_read_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-081430_08_scripts_mcp_servers_file_write_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-081430_09_scripts_mcp_servers_file_delete_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-081430_10_scripts_mcp_servers_shell_shell_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-081430_11_tests_mcp_servers_test_posture_gate_characterization.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-081430_12_docs_22_mcp_mcp_02_02_startup-modes-and-health.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-215126_mcpstartrev002_gate-getattr-contract.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-003309
- **Evidence revision**: 67112f4fe188c71e814035747b4bc1e48ffff194
- **Related target files**: `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/web_search/web_search_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/server.py`, `scripts/shared/security/startup_flow.py`, `tests/mcp_servers/test_posture_gate_characterization.py`, `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Explicit in issue; wrapper shapes confirmed in Step 3 (count corrected from six to ten, see Background) | `scripts/mcp_servers/git/git_server.py` | 1 | AC-2 | `tests/mcp_servers/test_posture_gate_characterization.py` | Explicit in issue |
| REQ-001 | Explicit in issue; wrapper shapes confirmed in Step 3 (count corrected from six to ten, see Background) | `scripts/mcp_servers/cicd/cicd_server.py` | 1 | AC-2 | N/A | Explicit in issue |
| REQ-001 | Explicit in issue; wrapper shapes confirmed in Step 3 (count corrected from six to ten, see Background) | `scripts/mcp_servers/mdq/mdq_server.py` | 1 | AC-2 | N/A | Explicit in issue |
| REQ-001 | Explicit in issue; wrapper shapes confirmed in Step 3 (count corrected from six to ten, see Background) | `scripts/mcp_servers/github/github_server.py` | 1 | AC-2 | N/A | Explicit in issue |
| REQ-001 | Explicit in issue; wrapper shapes confirmed in Step 3 (count corrected from six to ten, see Background) | `scripts/mcp_servers/web_search/web_search_server.py` | 1 | AC-2 | N/A | Explicit in issue |
| REQ-001 | Explicit in issue; wrapper shapes confirmed in Step 3 (count corrected from six to ten, see Background) | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 1 | AC-2 | N/A | Explicit in issue |
| REQ-001 | Explicit in issue; wrapper shapes confirmed in Step 3 (count corrected from six to ten, see Background) | `scripts/mcp_servers/file/read_server.py` | 1 | AC-2 | N/A | Explicit in issue |
| REQ-001 | Explicit in issue; wrapper shapes confirmed in Step 3 (count corrected from six to ten, see Background) | `scripts/mcp_servers/file/write_server.py` | 1 | AC-2 | N/A | Explicit in issue |
| REQ-001 | Explicit in issue; wrapper shapes confirmed in Step 3 (count corrected from six to ten, see Background) | `scripts/mcp_servers/file/delete_server.py` | 1 | AC-2 | N/A | Explicit in issue |
| REQ-001 | Explicit in issue; wrapper shapes confirmed in Step 3 (count corrected from six to ten, see Background) | `scripts/mcp_servers/shell/shell_server.py` | 1 | AC-2 | `tests/mcp_servers/shell/test_shell_health_posture.py` | Explicit in issue |
| REQ-003 | Testing Expectations; getattr contract test gap confirmed in Step 3 | `tests/mcp_servers/test_posture_gate_characterization.py` | 2 | AC-1 | `tests/mcp_servers/test_posture_gate_characterization.py` | Derived from confirmed evidence |
| REQ-002 | Documentation Impact | `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | 3 | AC-1, AC-2 | N/A | Explicit in issue |
| REQ-004 | Constraints; fail-closed branch and socket-order confirmed in Step 3 | N/A: verification only, no file row | 4 | AC-3 | `tests/mcp_servers/test_posture_gate_characterization.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-081430 -->
