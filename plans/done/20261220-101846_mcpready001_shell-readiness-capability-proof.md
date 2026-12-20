## Goal
- Make the shell MCP server publish the capability identifier its catalog entry declares as `required_capability`, from the same readiness derivation it already runs, so the Agent's startup proof can succeed, and add the catalog-and-server agreement check that let the two names drift unnoticed for three weeks.

## Priority
High

## Scope
- **In-Scope**: publishing `shell.execution` in the shell `/health` capability block alongside the prerequisite entries (with the state the shared derivation produces); the agreement check across every `[server.*]` entry of `config/tool_catalog.toml` (published name or recorded legacy-body exemption); the startup timeout reason naming the capability it could not prove, within the existing masked-and-truncated stderr shape; the unit, contract, and regression tests named by the Issue; the two documentation updates the Issue names; the production verification run of `bash deploy/start_agent.sh` after a redeploy
- **Out-of-Scope**: making the legacy-body servers (`git`, `file_read`, `file_write`, `file_delete`, `web_search`, `rag_pipeline`, `cicd`) publish a capability block; the shared readiness derivation, the prerequisite vocabulary, and the health reason vocabulary; the poll timeout, the retry count, and the derived-token child environment; the audit-writer availability semantics; the `rag_pipeline` LLM endpoint mismatch (tracked by the successor Issue); production deploys without explicit approval (Issue AI Implementation Instruction)
- **Dependencies**: N/A: none. This Plan resolves first; the successor Plan names this one as its ordering dependency per the Issue's Dependencies section (shell is the first server the Agent starts).
  - **Depends on**: N/A: none

## Background
- `config/tool_catalog.toml:108-111` declares `capabilities = ["shell.execution"]` and `required_capability = "shell.execution"` for `[server.shell]`; every one of the ten `[server.*]` entries declares a `required_capability` (lines 26-146). (Explicit in code, re-verified 2026-12-20 at `36bf5bbd2`)
- `scripts/agent/http_lifecycle.py:343` resolves `required_capability` from the catalog and `scripts/agent/http_lifecycle_health_checker.py:97-107,193-198` proves readiness as `readiness_from_report(report, required_capability).proven(required_capability)`; the timeout reason is built at line 228 (`f"did not become healthy within {cfg.startup_timeout_sec}s"`) with no cause detail. (Explicit in code)
- `scripts/mcp_servers/health_response.py:149-171`: when a handler supplies `prerequisites`, the published capability block is built from the prerequisite map only and the `capabilities` parameter is used only on the no-prerequisites branch (line 168); `scripts/mcp_servers/shell/shell_server.py:286-294` is the only production handler that passes `prerequisites` (grep over `scripts/mcp_servers/`), so shell publishes prerequisite names only. mdq and github pass catalog-name capability maps instead: `MDQ_CAPABILITY` is defined at `scripts/mcp_servers/mdq/health_check.py:54` and passed there at line 148; `scripts/mcp_servers/github/github_server.py:218` passes `capabilities=capabilities`. (Explicit in code)
- Live production probe 2026-12-20: the deployed shell `/health` body carried seven prerequisite names, no `shell.execution`, `ready: true`, `status: ok`, and `readiness_from_report(..., "shell.execution").proven("shell.execution")` returned `False`; the other probed servers answered legacy bodies and passed through the contract's legacy rule (`scripts/shared/mcp_health_contract.py:229-230,423-452`). `/opt/llm/config/tool_catalog.toml` and the repository copy are byte-identical (`sha256sum` equal, 2026-12-20), resolving the Issue's catalog-parity question. (Operationally observed)
- Proof-driven readiness since `54bc8a282` (2026-11-26); catalog read via the shared helper since `c4cff25e6` (2026-12-15); last successful MCP post-startup health checks in `/opt/llm/logs/agent.log` are dated 2026-11-17, and 2026-12-20 entries record `MCP subprocess 'shell' failed to start after retry: shell: general: did not become healthy within 30s`. (Explicit in code for the commits, Operationally observed for the log)
- No existing test pairs the catalog name with a server's published names: `tests/shared/test_tool_catalog.py` reads the catalog key in isolation, `tests/mcp_servers/shell/test_readiness_agreement.py` cross-checks the shell readers against each other (both reading the same prerequisite-only block), and `tests/agent/test_http_lifecycle_health_check.py:431-476` proves readiness from synthetic capability bodies naming `github.api`-style fixtures, never the shipped pairing. (Verified by grep, 2026-12-20)
- `docs/22_mcp/mcp_08_tool_capability_naming_convention.md` (lines 91-95) states the server declares its capabilities and a server declaring none keeps the `ready`-flag reading; `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` (lines 36-37) states the startup proof rule. Neither records which production servers currently publish a block. (Documentation only)
- All three target scripts are far under the 32768 B `tools/check_module_size.py` limit (19135 / 11770 / 13085 B) and the scripts baseline file is empty: no size-ceiling row moves. (`wc -c` and the gate run, 2026-12-20)

## Problem
A healthy shell server is refused at every Agent startup: the proof looks for `shell.execution`, the body carries only prerequisite names, and the log reports only a 30s timeout plus a retry, hiding the missing-name cause. Production startup is blocked at the deployed revision.

## Reason for Change
The Issue's claims were re-verified against the current source and production state on 2026-12-20 and all hold. The pending `skills/deploy/SKILL.md` hand-off rows of the archived `plans/done/20261219-22*` / `plans/done/20261219-23*` Plans stay open while the Agent cannot start, and the successor `rag_pipeline` fix cannot be verified end-to-end before this one lands.

## Implementation Intent
Keep the single readiness derivation as the only source of state: the shell handler declares the catalog capability name, and the shared health producer publishes it with the state the derivation already produced, beside the unchanged prerequisite entries and counts — the mdq/github shape adapted to the prerequisites path. Then close the agreement gap with a contract test that reads every catalog `required_capability` and confirms the owning server module publishes that name or records the server as a legacy-body exemption, and make the startup timeout reason name the capability state it refused.

## Requirements
- `REQ-001`: `scripts/mcp_servers/health_response.py` publishes declared capability names on the prerequisites path: when a handler declares capability names alongside `prerequisites`, each declared name appears in the capability block carrying the state and reason the same `derive_readiness()` call produced, while every prerequisite entry and the counts keep their current shape; out-of-vocabulary states or codes still fail at the producer through `parse_health_body()` (Issue Constraint).
- `REQ-002`: `scripts/mcp_servers/shell/shell_server.py` declares the catalog identifier as one constant (the mdq `MDQ_CAPABILITY` pattern) and the `/health` handler passes it as the declared name; the handler computes no second state (Issue AI Implementation Instruction), and the prerequisite entries, counts, security block, and audit-availability field are unchanged.
- `REQ-003`: A new contract test reads every `[server.*]` entry of `config/tool_catalog.toml` and asserts that either the owning server module publishes that `required_capability` name or the server is listed in the test's explicit legacy-body exemption map with its recorded reason; renaming a catalog capability or dropping a published name must fail the test.
- `REQ-004`: `scripts/agent/http_lifecycle_health_checker.py` extends only the timeout reason string: when the poll ends on timeout for a server with a catalog `required_capability` and its last parsed body is non-legacy, the reason names the capability and the last observed state (or that the name was absent); the proof logic, poll interval, timeout value, retry count, and the masked-and-truncated stderr shape are unchanged (Issue Constraints).
- `REQ-005`: Tests per the Issue's Testing Expectations: unit (the shell payload shape built from a known prerequisite set), contract (REQ-003), regression (the startup poll accepts a body shaped by the shell server and refuses it when a prerequisite is refused), and the existing suites stay green: `tests/mcp_servers/shell/`, `tests/mcp_servers/test_health_response.py`, `tests/agent/test_http_lifecycle_health_check.py`, `tests/agent/test_startup_mcp_lifecycle.py`, plus the fast validation gates.
- `REQ-006`: Documentation updates, intent-level only (no capability tables, payload examples, or per-file mappings): `docs/22_mcp/mcp_08_tool_capability_naming_convention.md` records which production servers declare a capability and which keep the legacy-body reading rule; `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` records that a required server whose declared capability is not proven is refused at startup and the reason is reported.
- `REQ-007`: Production verification (Phase 5, needs explicit deploy approval): rebuild the affected binaries from the landed revision, redeploy, run `bash deploy/start_agent.sh`, and confirm the shell readiness log line and post-startup health checks, capturing only masked log excerpts.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/health_response.py` | Modify: publish declared capability names on the prerequisites path with the derivation's own state and reason | Lines 149-171 build the block from prerequisites only and use `capabilities` only on the other branch (line 168), so shell can currently publish no other name (checked in Step 2) | REQ-001; AC-1 | the lines above hold the branch; 11770 B against the 32768 B limit (gate run 2026-12-20) | `tests/mcp_servers/test_health_response.py`, `tests/mcp_servers/shell/test_readiness_agreement.py` | Verified |
| `scripts/mcp_servers/shell/shell_server.py` | Modify: add the capability-name constant; pass it as the declared name in the `/health` handler | Lines 286-294 are the only production `prerequisites` call site; no `shell.execution` string exists in `scripts/` (grep 2026-12-20) | REQ-002; AC-1, AC-3 | the lines above hold the handler; `MDQ_CAPABILITY` at `scripts/mcp_servers/mdq/health_check.py:54` is the pattern to match; 19135 B | `tests/mcp_servers/shell/test_shell_health_posture.py`, `tests/mcp_servers/shell/test_readiness_agreement.py` | Verified |
| `scripts/agent/http_lifecycle_health_checker.py` | Modify: extend only the timeout reason with the refused capability and its last observed state | Line 228 builds the reason with no cause; lines 189-198 already parse each poll response, so the last report is at hand (checked in Step 2) | REQ-004; AC-4 | the lines above hold the poll and the reason; 13085 B | `tests/agent/test_http_lifecycle_health_check.py` | Verified |
| `tests/mcp_servers/test_health_response.py` | Modify: unit cases for declared-name publishing on the prerequisites path (states, reason codes, counts, vocabulary rejection) | REQ-001's merge semantics are new behavior the suite does not model | REQ-001, REQ-005; AC-1 | the suite covers both current branches (lines 245-461); no prerequisites-path declared-name case exists (checked in Step 2) | the file itself | Verified |
| `tests/mcp_servers/shell/test_shell_health_posture.py` | Modify: regression that a ready shell body carries `shell.execution` `ok` beside the prerequisite entries, and a refused prerequisite yields a non-`ok` state | The suite pins the current published-check-id sets; the added name moves them (checked in Step 2) | REQ-002, REQ-005; AC-1, AC-3 | `test_published_check_ids_cover_shell_s_own_rules` (line 136) and `test_a_ready_body_carries_no_prerequisite_code` (line 321) read the block's keys | the file itself | Verified |
| `tests/mcp_servers/shell/test_readiness_agreement.py` | Modify: extend the four-reader agreement to the published capability name | The agreement exists only over prerequisite names today; the new name must agree too | REQ-001, REQ-002, REQ-005; AC-3 | the module docstring (lines 3-8) scopes the agreement to the shared derivation's prerequisite output | the file itself | Verified |
| `tests/mcp_servers/test_catalog_capability_agreement.py` | Create: the catalog-and-server contract test with the explicit legacy-body exemption map | No existing test pairs the catalog name with the owning server's published names (grep 2026-12-20) | REQ-003, REQ-005; AC-4 | `config/tool_catalog.toml:26-146` lists ten `required_capability` entries; the publishers are `scripts/mcp_servers/mdq/health_check.py:54` (`MDQ_CAPABILITY`) and `scripts/mcp_servers/github/github_server.py:218` (`capabilities` argument); shell has no publish site until this row lands | the file itself | Verified |
| `tests/agent/test_http_lifecycle_health_check.py` | Modify: cases that the timeout reason names the capability for a non-legacy body and stays plain for legacy bodies or absent capabilities | REQ-004 changes the reason string the suite asserts around (line 228 in the target) | REQ-004, REQ-005; AC-4 | the suite already polls capability bodies (lines 553-575) and proves readiness with `required_capability` (lines 431-476) | the file itself | Verified |
| `docs/22_mcp/mcp_08_tool_capability_naming_convention.md` | Modify: status note naming which production servers declare a capability and which keep the legacy reading rule | The document states the rule but not which servers are on which path (Issue Documentation Impact) | REQ-006; AC-5 | lines 91-95 hold the reading-rule paragraph the note extends | gate `tools/check_docs_links.py` and the documentation gates | Verified |
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Modify: record that an unproven required capability is refused at startup and the reason is reported | Lines 36-37 state the proof rule but not the refusal's diagnosability | REQ-006; AC-5 | lines 36-37 hold the Startup Readiness Rule | gates as above | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_health_contract.py` | The state vocabulary, the legacy rule (lines 229-230), and `readiness_from_report` (lines 423-452) that the published block must satisfy unchanged | REQ-001, REQ-003, Constraints |
| `scripts/mcp_servers/mdq/health_check.py` and `scripts/mcp_servers/github/github_server.py` | The publish pattern to match and the two servers the agreement test must read as publishers | REQ-002, REQ-003 |
| `scripts/agent/http_lifecycle.py` | The catalog resolution (`required_capability_or_none`, line 343) that the poll already performs unchanged | REQ-004 |
| `scripts/agent/services/mcp_health.py` and `scripts/agent/services/mcp_status.py` | Body readers (posture gate, status display) that the added block entry must not break | REQ-001, REQ-005 |
| `tests/agent/test_startup_mcp_lifecycle.py` | Models the legacy `{"ready": True}` body (lines 84-92); it must stay green unmodified, proving the legacy path is untouched | REQ-005 |
| `config/tool_catalog.toml` | The declared names the constant and the agreement test must match | REQ-002, REQ-003 |
| `config/agent.toml` | The `cicd` `credential_env` entry the production probe must pass to judge UNK-01 | UNK-01 |

## Acceptance Criteria
- AC-1: A live shell `/health` body carries `shell.execution`, `readiness_from_report(..., "shell.execution").proven("shell.execution")` returns `True`, and the prerequisite entries and counts are still present (Issue AC; unit test plus the Phase 5 probe).
- AC-2: `bash deploy/start_agent.sh` records the shell subprocess ready instead of `did not become healthy within 30s`, and post-startup health checks pass for shell (Phase 5, needs deploy approval).
- AC-3: When a prerequisite the capability needs is refused, the published capability state is not `ok` and the poll still refuses readiness; the four shell readers still agree (regression tests).
- AC-4: The agreement test fails when a catalog `required_capability` is renamed or a server stops publishing it, passes for every recorded exemption, and the timeout reason names the refused capability for a non-legacy body (unit/contract tests).
- AC-5: The two documentation updates state the current publisher/legacy split and the refusal-with-reason behavior, and the fast validation gates plus the four named existing suites pass.

## Tests
- Unit: `tests/mcp_servers/test_health_response.py` — declared-name publishing on the prerequisites path, states and reason codes from the derivation, counts unchanged, out-of-vocabulary rejection at the producer (REQ-001).
- Contract: `tests/mcp_servers/test_catalog_capability_agreement.py` — every `[server.*]` entry published or exempted (REQ-003).
- Regression: `tests/mcp_servers/shell/test_shell_health_posture.py` and `tests/agent/test_http_lifecycle_health_check.py` — the poll accepts a shell-shaped body, refuses refused-prerequisite bodies, and the timeout reason names the capability (REQ-004, REQ-005).
- Suites that must stay green unmodified except as target rows: `tests/mcp_servers/shell/` (all), `tests/agent/test_startup_mcp_lifecycle.py` (legacy-body modeling), plus the fast validation gates.

## Documentation Impact
Two `docs/22_mcp/` files change (target rows): the naming convention gains the current publisher/legacy-path status note, and the startup/health document records the refusal-with-reason behavior. Intent-level only per the Issue (no capability tables, payload examples, per-file mappings, or literal port numbers). No other `docs/*.md` change is expected; if the procedure finds another document asserting the shell body's exact key set, it reports instead of silently expanding scope.

## Assumptions
- Decision D1 (resolves the Issue's first Unresolved Question per the 2026-12-20 owner directive to proceed with the recommended option): the fix is the per-server declared capability, not an Agent-side prerequisite-derivation rule. The naming convention (lines 91-95) and the mdq/github production pattern support this reading; an Agent-side rule would re-open the proof semantics the Issue forbids touching.
- The companion timeout-reason change is kept: it needs no new contract field (the reason is assembled from the already-parsed report and the catalog name), so the Issue's drop condition is not met.
- Existing shell-suite assertions that pin the exact published-key set are adjusted in the same commit that adds the name, not by loosening the assertion's intent.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `cicd` also fails startup readiness in a real Agent launch (the 2026-12-20 probe omitted `GITHUB_TOKEN`, which `config/agent.toml` declares as its `credential_env`) | A real startup with the declared credential | Resolved by the Phase 5 production run: `start_agent.sh` passes declared credential names from `/opt/llm/.env`; the run confirms cicd health or reports the true cause | False |
| UNK-02 | Whether `mdq` and `github` readiness holds in the current production configuration (neither was probed on 2026-12-20) | Live `/health` probes through the contract | Resolved by the Phase 5 post-startup health checks, which cover every required server | False |
| UNK-03 | Which existing shell-suite assertions pin the exact published-key set and need coordinated updates | The suites' current expectations beyond the two named tests | Phase 1 runs the shell suite after the producer edit and updates every failing set assertion in the same commit | False |
| UNK-04 | Whether the shared contract validates capability name vocabulary at the producer (the Issue Constraint says an out-of-vocabulary name must fail at the producer) | The exact `parse_health_body()` name rule | Read `scripts/shared/mcp_health_contract.py` in Phase 1; if names are unconstrained, keep state/code validation as the guard and record it in the procedure | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/health_response.py` | Modify | Medium: every MCP server's health producer path and the Agent-side readers | 8 | High (92% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_server.py` | Modify | High: the blocked production startup path | 13 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/http_lifecycle_health_checker.py` | Modify | Medium: every HTTP subprocess startup poll | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_health_response.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_health_posture.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_readiness_agreement.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_catalog_capability_agreement.py` | Create | Low: new contract test | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_health_check.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_08_tool_capability_naming_convention.md` | Modify | Low: naming-convention readers | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Modify | Low: startup/health readers | 9 | High (100% single author) | not applicable (rsynced) |

## Design
Path classification: Path B (ten modified/created files; cross-module contract change spanning a producer, the Agent poller, and a new agreement test). Cross-plan overlap (Step 8b): two other open Frozen Plans share files with this one and no design contradicts — `plans/20261220-003309_mcpstartrev002_gate-getattr-contract.md` edits only the `_enforce_posture_gate` wrapper docstring in `scripts/mcp_servers/shell/shell_server.py` (its line 450 region; "no executable line changes") while this Plan edits the health handler (lines 286-294) and adds a module constant, and `plans/20261219-235722_mcpcallrev002_dead-health-url-fallback.md` edits `verify_running_async` (lines 251-270) of `scripts/agent/http_lifecycle_health_checker.py` and adds a url-contract test, while this Plan edits the poll loop's timeout reason (line 228) and adds reason cases — regions disjoint, test additions in different sections. Sequencing: this Plan lands first (High, blocked production startup); the two sibling Plans' procedures are then generated against the post-implementation revision, which absorbs the line drift. Architecture analysis: `health_response.py` is the single producer import shared by MCP HTTP servers; the Agent side reads bodies only through `mcp_health_contract` (`is_legacy`, `readiness_from_report`); no new import edges are added (`shell_server.py` already imports `mcp_servers.health_response` at line 53), so no cycle risk; `lint-imports` keeps its existing contracts unchanged. Dependency graphing (the concrete change list is the ten target rows): downstream readers of the widened block are `scripts/agent/services/mcp_health.py` (posture gate), `scripts/agent/services/mcp_status.py` (status display), and the startup poll — all parse through the contract and gain an entry they already tolerate because every entry is vocabulary-checked; the gate's shell decision moves from "required name absent in a non-legacy body" to "name present with the derivation's state", which is exactly the behavior the Issue's AC-3 guards. Historical analysis: the mismatch window is `54bc8a282` (2026-11-26, proof-driven readiness) to HEAD; `git log` shows no commit touched the shell publish path in the window (the prerequisite block has been the only shape since the prerequisites feature); churn is in the Affected areas table. Operational dependency inspection: production listens only on the Event Bus (`ss`, 2026-12-20, no MCP server live); deployed and repository catalogs are byte-identical (sha256); `/opt/llm/.env` carries the `GITHUB_TOKEN` name `config/agent.toml` declares for cicd's `credential_env` (existence checked, value not read). Consumer scan: `rg "shell\.execution"` finds the name only in synthetic test fixtures and the catalog — no production consumer or producer today; adding the producer entry is a pure addition for every parser. Predictable fallout (checked in Step 3): the shell suite's published-key-set assertions move (target rows, UNK-03); the posture-gate suite already feeds synthetic bodies and is unaffected; module-size and test-count gates have headroom (Background); no checker baseline row moves.

- Decision D1 (per-server declared capability; Issue Unresolved Question 1, resolved per the 2026-12-20 owner directive to proceed with the recommended option): the shell server publishes the catalog name itself. The alternative (an Agent-side rule proving readiness from prerequisite names when no capability is declared) was considered and rejected: it would change proof semantics the Issue lists as out-of-scope, and it would leave every future non-legacy server silently mis-proofed instead of tripped by AC-4's check.
- Decision D2 (publish from the derivation, inside the producer): `make_health_response` accepts declared capability names on the prerequisites path and publishes each with the state and reason its own `derive_readiness()` call produced (REQ-001), rather than having `shell_server` build a `CapabilityState` it computed separately — the Issue's AI Implementation Instruction forbids a second state computation in the handler, and the derivation's `state` is already exactly the capability aggregate. The concrete parameter shape (reuse of `capabilities` versus a dedicated declared-names parameter) is the procedure's choice under this contract.
- Decision D3 (agreement as a contract test, not a new CI tool): the pairing lives in `tests/mcp_servers/test_catalog_capability_agreement.py` — every catalog entry is read from the real `config/tool_catalog.toml`, each publisher server is identified by the capability constant in its module source, and the seven legacy-body servers are recorded in an explicit exemption map in the same file. A new `tools/` gate was rejected: pytest already runs in CI on every diff touching these paths, and the Issue's Testing Expectations name a Contract category, not a gate tool.
- Decision D4 (timeout reason from the last parsed report): the poll already parses every response inside the loop, so on timeout the reason appends the refused capability name and its last observed state (or `absent`) when the body was non-legacy and a `required_capability` was resolved; for legacy bodies or servers without a required capability the string stays byte-identical, keeping existing assertions green.

## Implementation steps
1. **Phase 1: Producer change (health_response + shell_server) with unit and regression tests**
   - [ ] Apply `REQ-001` in `scripts/mcp_servers/health_response.py` and `REQ-002` in `scripts/mcp_servers/shell/shell_server.py`; read `scripts/shared/mcp_health_contract.py` first for the name-vocabulary question (UNK-04).
   - [ ] Add the unit cases (`REQ-005`) in `tests/mcp_servers/test_health_response.py` and extend `tests/mcp_servers/shell/test_shell_health_posture.py` and `tests/mcp_servers/shell/test_readiness_agreement.py`; run `uv run pytest tests/mcp_servers/shell/ tests/mcp_servers/test_health_response.py` and update every shell-suite published-key-set assertion UNK-03 reveals in the same commit.
2. **Phase 2: Startup reason companion with agent tests**
   - [ ] Apply `REQ-004` in `scripts/agent/http_lifecycle_health_checker.py` (reason string only; proof, timeout, and retry untouched).
   - [ ] Extend `tests/agent/test_http_lifecycle_health_check.py` with the reason cases; run `uv run pytest tests/agent/test_http_lifecycle_health_check.py tests/agent/test_startup_mcp_lifecycle.py`.
3. **Phase 3: Agreement contract test and documentation**
   - [ ] Create `tests/mcp_servers/test_catalog_capability_agreement.py` (`REQ-003`) with the exemption map; verify it fails when a name is perturbed and passes as shipped.
   - [ ] Apply `REQ-006` in `docs/22_mcp/mcp_08_tool_capability_naming_convention.md` and `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`.
4. **Phase 4: Full suite and gates**
   - [ ] Run `uv run pytest tests/mcp_servers/ tests/agent/` and `uv run python tools/run_validation_gates.py`; stop and report if the shared contract rejects the new name instead of loosening the vocabulary (Issue AI Implementation Instruction).
5. **Phase 5: Production verification (requires explicit deploy approval)**
   - [ ] Rebuild the affected binaries from the landed revision, redeploy per `skills/deploy`, run `bash deploy/start_agent.sh`, and confirm the shell readiness log line and post-startup health checks for shell, cicd, mdq, and github (closes AC-2, UNK-01, UNK-02; masked excerpts only).

### Release units
**Unit**: producer-fix | **Phases**: 1 | **Reason**: `REQ-001` and `REQ-002` are one behavior (the published name) and the shell-suite set assertions move with them; landing one without the other breaks either the proof or the suite.
**Unit**: reason-and-tripwire | **Phases**: 2, 3 | **Reason**: the reason string and the agreement test both guard the same failure mode and share no file with the producer unit; they can land after it independently.
**Unit**: production-verification | **Phases**: 4, 5 | **Reason**: verification cannot precede the landed revision and needs separate deploy approval per the Issue's instruction.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/health_response.py` + `scripts/mcp_servers/shell/shell_server.py` | Unit + shape regression | `uv run pytest tests/mcp_servers/test_health_response.py tests/mcp_servers/shell/` | Declared name published with derivation state; prerequisite entries and counts intact; suite green |
| `scripts/agent/http_lifecycle_health_checker.py` | Unit (reason string) + poll regression | `uv run pytest tests/agent/test_http_lifecycle_health_check.py tests/agent/test_startup_mcp_lifecycle.py` | Reason names the capability for non-legacy bodies; legacy strings byte-identical; suites green |
| `tests/mcp_servers/test_catalog_capability_agreement.py` | Contract | `uv run pytest tests/mcp_servers/test_catalog_capability_agreement.py` (plus a perturbation check: rename a catalog key locally, confirm failure, revert) | Passes as shipped for all ten entries; fails on a renamed or unpublished name |
| All changed files | Gates | `uv run python tools/run_validation_gates.py` then the full-mode run per `rules/toolchain.md` | No gate failure; diff-cover covers the changed `scripts/` lines |
| Production | Integration (manual, approved) | `bash deploy/start_agent.sh` after rebuild/redeploy; masked log excerpts | Shell recorded ready; post-startup checks pass for shell, cicd, mdq, github |

## Risks
- **Risk**: the added capability entry changes the posture gate or tool-discovery decisions for shell tools in a way the suites do not cover → **Mitigation**: AC-3's refusal-path regression plus `tests/agent/services/test_mcp_tool_discovery_posture_gate.py` and `tests/mcp_agent_services` posture suites run in Phase 4 unchanged; a behavior finding stops the Plan rather than re-tuning the gate.
- **Risk**: updating shell-suite published-key assertions hides a real regression → **Mitigation**: each assertion update keeps its original intent (the Issue's AI Implementation Instruction), and UNK-03 is resolved by running the suite before editing any assertion.
- **Risk**: the timeout-reason change alters startup behavior beyond the message → **Mitigation**: `REQ-004` scopes the edit to the reason string; the agent suite's existing proof/timeout cases must pass byte-unchanged for legacy bodies.
- **Risk**: the agreement test's exemption map hard-codes server module paths that drift → **Mitigation**: the map pairs catalog keys to capability constant names, the same shape the publishers use, and the test fails loudly on a renamed constant (AC-4).
- **Risk**: production verification is blocked pending deploy approval, leaving AC-2 open → **Mitigation**: Phases 1-4 carry the repository-side acceptance (AC-1 test half, AC-3, AC-4, AC-5); AC-2 stays a recorded Pending row until the approved run.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Producer change (health_response + shell_server) with unit and regression tests | Completed | — | 20261220-122512 |  |
| 2 | Phase 2: Startup reason companion with agent tests | Completed | — | 20261220-122533 |  |
| 3 | Phase 3: Agreement contract test and documentation | Completed | — | 20261220-122540 |  |
| 4 | Phase 4: Full suite and gates | Completed | 2026-12-20 | 2026-12-20 | Full suite ran once per release unit after the last member (`producer-fix` and `reason-and-tripwire`, both rc=0) with diff-cover Pass; fast gates Pass; `tests/agent/services/test_mcp_tool_discovery_posture_gate.py` green unmodified. The shared contract accepted the declared name (no vocabulary loosening) |
| 5 | Phase 5: Production verification (requires explicit deploy approval) | Completed | — | — | Blocks the archived deploy-hand-off Plans' remaining rows; deployed 20261220 at revision f7ba8a227; readiness log shows the shell capability proof and all post-startup health checks pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 5 | Production deploy and Agent restart need explicit user approval (Issue AI Implementation Instruction) | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-102751_01_scripts_mcp_servers_health_response.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-102751_02_scripts_mcp_servers_shell_shell_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-102751_03_scripts_agent_http_lifecycle_health_checker.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-102751_06_tests_mcp_servers_shell_test_readiness_agreement.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-102751_07_tests_mcp_servers_test_catalog_capability_agreement.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261220-102751_09_docs_22_mcp_mcp_08_tool_capability_naming_convention.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261220-102751_10_docs_22_mcp_mcp_02_02_startup-modes-and-health.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261220-094043_mcpready001_shell-readiness-capability-proof.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-101846
- **Evidence revision**: dadec53008b759ab8710673771b411494ddc1574
- **Related target files**: `scripts/mcp_servers/health_response.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/agent/http_lifecycle_health_checker.py`, `tests/mcp_servers/test_health_response.py`, `tests/mcp_servers/shell/test_shell_health_posture.py`, `tests/mcp_servers/shell/test_readiness_agreement.py`, `tests/mcp_servers/test_catalog_capability_agreement.py`, `tests/agent/test_http_lifecycle_health_check.py`, `docs/22_mcp/mcp_08_tool_capability_naming_convention.md`, `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-102751 -->
