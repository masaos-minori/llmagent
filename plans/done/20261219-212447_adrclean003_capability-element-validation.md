## Goal
- Make MCP tool discovery reject two malformed producer inputs that it tolerates today (a `capabilities` element that is not a string, and a tool entry without `config_dependent`), keep the legacy `ready` readiness fallback (D-6) with its reason documented and a guard that every shipped catalog server declares `required_capability`, and state the three decisions in ADR-003 and the tool-runtime-availability document.

## Priority
Medium

## Scope
- **In-Scope**: the entry validator in `scripts/agent/services/mcp_tool_discovery_fetch.py` (two new rejections, its docstrings and the `ValidatedToolEntry` shape); the registry builder's read of `config_dependent`; negative and positive tests; a catalog guard test; the contract statement in `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` and one Implementation Notes bullet in ADR-003
- **Out-of-Scope**: the pre-discovery drift helper and the post-discovery drift enforcement; unknown-key rejection, the circuit-breaker visibility rule, and the live drift and duplicate-owner fatal paths; new catalog fields; changing or removing `scripts/shared/tool_catalog.py`, `scripts/agent/services/mcp_health.py`, `scripts/agent/http_lifecycle.py`, or `scripts/agent/startup_mcp_starter.py`; the three pending ADR-003 approvals (the Plan on them leaves the ADR-003 `## Approval` section unchanged, and this Plan does not touch it either)
- **Dependencies**: N/A: none open (the Plan on the pending ADR-003 approvals is archived and edits no ADR-003 text; this Plan edits only the Implementation Notes of ADR-003)
  - **Depends on**: N/A: none

## Background
Measured on 2026-12-19 against the checkout:
- `scripts/agent/services/mcp_tool_discovery_fetch.py` (300 lines): `_entry_optional_field_error` (lines 273-304) rejects a present `status`, `enabled`, or `config_dependent` of the wrong type, and a `capabilities` value that is not a list, but never checks the list's elements; `ValidatedToolEntry` (lines 50-82) declares `capabilities: NotRequired[list[str]]` and `config_dependent: NotRequired[bool]`, and its docstring says the elements are not checked. The docstring of `_entry_optional_field_error` says an absent `config_dependent` is accepted although the producer's entry shape marks it Required. An invalid entry becomes a finding through `_warning_entry`, which the discovery service escalates to FATAL for a required server (`test_malformed_capabilities_produces_warning_not_fatal` and its production sibling at lines 1779-1820 of `tests/agent/services/test_mcp_tool_discovery.py` pin this).
- `scripts/agent/services/mcp_tool_discovery_registry.py` line 109 builds `RuntimeTool` with `entry.get("config_dependent", False)`; its docstring (line 135) explains why this field alone is read with a default. `scripts/shared/runtime_tool.py` line 104 gives the dataclass field the default `False`.
- Producers: `scripts/mcp_servers/models.py` line 268 declares `config_dependent: Required[bool]` and states that no field is `NotRequired`. A scan of every `TOOL_LIST` under `scripts/mcp_servers/` (90 tools) found 0 tools without `config_dependent` and 0 tools carrying a `capabilities` field, so no current producer sends a non-string capability or omits the field (Step 2 measurement, run read-only by importing the modules).
- `config/tool_catalog.toml` has 10 `[server.*]` entries (`cicd`, `file_delete`, `file_read`, `file_write`, `git`, `github`, `mdq`, `rag_pipeline`, `shell`, `web_search`), and all 10 declare `required_capability`; `config/agent.toml` `[mcp_servers]` lists the same 10 keys. `required_capability_for` (`scripts/shared/tool_catalog.py` line 48) returns None for a missing entry or field, and `required_capability_or_none` (line 62) resolves an unreadable catalog to None after a warning, which the readiness helpers read as the legacy `ready` fallback (D-6); its docstring states that the fail-closed FATAL for a missing catalog stays at tool discovery (REQ-005). Callers: `scripts/agent/services/mcp_health.py` line 472, `scripts/agent/http_lifecycle.py` line 343, `scripts/agent/startup_mcp_starter.py` line 227.
- `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` section 1 (line 28 onward) says "an absent field keeps the field default". ADR-003 `## Implementation Notes` (line 421 onward) holds two bullets and ends with "See Implementation References".
- Baseline (Step 5, run before any change): `radon cc` on the two script files: `_fetch_server_tools` B (7), `_validate_entry` B (6), `_entry_optional_field_error` B (6), all others A; `vulture --min-confidence 80` and `bandit -c pyproject.toml` report nothing for both files.
- Source plan of the Issue: `plans/done/20261215-095247_mcprev002_type-validated-tool-entries.md` (UNK-02 deferred the element check to a follow-up issue that is this one).

## Problem
A producer that sends a non-string capability or omits `config_dependent` is accepted and silently given default policy attributes, so a tool can register with wrong policy data; a missing `required_capability` makes readiness read an unproven `ready` flag. None of the three has a recorded decision saying it is still wanted.

## Reason for Change
The element check was deferred to a follow-up that was never filed, and the other two tolerances are labelled legacy. They sit on the startup and routing path, so an invalid contract can pass without a finding. This is a contract-clarity risk with no reproduced failure, Medium.

## Implementation Intent
Decisions taken here (recommended, resolved from the evidence above; the Issue assigns them to the owner, who can reverse them before implementation): (1) reject a `capabilities` list with a non-string element, (2) reject an entry without `config_dependent`, because no producer omits either and the producer shape already requires the field, (3) keep the legacy `ready` fallback because it is the readiness path's fail-open for an unreadable catalog (the FATAL stays at tool discovery), and add a guard test so the shipped catalog can never rely on it. Rejections follow the existing finding style and fail-closed escalation; each gets a negative test written first, plus a valid-entry test. ADR-003 and `mcp_03_06` state the contract and the kept fallback.

## Requirements
- `REQ-001`: a tool entry whose `capabilities` list contains a non-string element is rejected with a finding that names the server, the tool, and "capabilities must contain only strings", through `_warning_entry` as the existing malformed-`capabilities` finding is; a valid string list still registers.
- `REQ-002`: a tool entry without `config_dependent` is rejected with a finding that names the server and tool and says the field is missing; a present non-bool value keeps its existing rejection; `ValidatedToolEntry` declares `config_dependent` as required and the registry builder indexes it directly instead of defaulting to `False`.
- `REQ-003`: the legacy `ready` fallback (D-6) stays; a test over the shipped `config/tool_catalog.toml` fails when any `[server.*]` entry lacks a string `required_capability`, and the reason for keeping the fallback is stated once in ADR-003 and `mcp_03_06`.
- `REQ-004`: the existing live-drift fatal, duplicate-owner fatal, unknown-key rejection, and circuit-breaker behavior are unchanged, shown by the existing tests (`test_duplicate_name_production_is_fatal_and_excluded`, `test_duplicate_live_tool_fatal_when_production`, `test_duplicate_live_tool_fatal_even_if_local`) passing unchanged.
- `REQ-005`: ADR-003 (Implementation Notes only) and `mcp_03_06_tool-runtime-availability-metadata.md` describe the owned contract and consequence for the three paths without copying the producer field inventory, a port, a path, or a threshold; the ADR `## Approval` section and every Decision Detail are unchanged.

## Implementation Target Files
**Freeze status**: Frozen
Amended 2026-12-19 (fallout): added tests/agent/services/test_mcp_tool_discovery_posture_gate.py — Requiring config_dependent makes the entries of this module fail validation (measured: 14 tests fail with the rejection applied)
Amended 2026-12-19 (fallout): added tests/agent/services/test_runtime_tool_routing_integration.py — Requiring config_dependent makes that test's discovered entry fail validation (measured: 1 test fails with the rejection applied)

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/services/test_mcp_tool_discovery.py` | Modify: add negative tests for a non-string capability element and for an absent `config_dependent`, and a valid-entry test, before the code change | The Issue requires a failing test before each behavior change; no test pins either tolerance's rejection | `REQ-001`, `REQ-002`, `REQ-004`; AC-1, AC-2, AC-4 | `test_missing_capabilities_tolerated` (line 1697), `test_capabilities_present_and_valid_normalizes_to_tuple` (line 1738), `test_malformed_capabilities_produces_warning_not_fatal` (line 1779) set the pattern; `rg -n "config_dependent" tests/agent/services/test_mcp_tool_discovery.py` shows 9 uses, none for an absent field (checked in Step 3) | `uv run pytest tests/agent/services/test_mcp_tool_discovery.py` | Verified |
| `tests/shared/test_tool_catalog.py` | Modify: add the guard test that every `[server.*]` entry of the shipped catalog declares a string `required_capability` | Keeping D-6 needs a guard so the shipped catalog never depends on it | `REQ-003`; AC-3 | The file tests `load_tool_catalog` and `required_capability_or_none` (lines 30-77); the shipped catalog has 10 entries and all declare it (checked in Step 3) | `uv run pytest tests/shared/test_tool_catalog.py` | Verified |
| `scripts/agent/services/mcp_tool_discovery_fetch.py` | Modify: reject a non-string capability element and an absent `config_dependent` in `_entry_optional_field_error`; make `config_dependent` Required in `ValidatedToolEntry`; update the three docstrings that say "not checked today" or "absent is accepted" | The two tolerances are the Issue's subject | `REQ-001`, `REQ-002`; AC-1, AC-2 | Lines 50-82, 135-150, 273-304; `_entry_optional_field_error` is the only place that checks `capabilities` and `config_dependent`; radon B (6) for the function before the change; module is 300 lines (checked in Step 3) | `tests/agent/services/test_mcp_tool_discovery.py`; `uv run mypy` | Verified |
| `scripts/agent/services/mcp_tool_discovery_registry.py` | Modify: read `config_dependent` by index instead of `.get(..., False)` and update the docstring that explains the default | Once the fetch layer requires the field, the default is dead and misleading | `REQ-002`; AC-2 | Line 109 and the docstring at line 135; `_build_runtime_tools` receives only entries that passed `_validate_entry` (checked in Step 3) | `tests/agent/services/test_mcp_tool_discovery.py`, `tests/shared/test_runtime_tool_registry.py` | Verified |
| `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` | Modify: section 1 states that `config_dependent` is required of every producer and an absent field is rejected, that a non-string capability is rejected, and that a server with no declared `required_capability` is read through `ready` (D-6) and why | The document says "an absent field keeps the field default" | `REQ-005`; AC-5 | Section 1 (line 28 onward) states the default behavior (checked in Step 3) | `tools/check_docs_structure.py`, `tools/run_validation_gates.py` | Verified |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify: add one bullet to `## Implementation Notes` stating the contract owner, what discovery does with malformed entries, and the retained legacy path | The Issue asks ADR-003 to describe the owned contract and operational consequence | `REQ-005`; AC-5 | `## Implementation Notes` at line 421 holds two bullets; the Approval section (line 452 onward) is not edited because `tools/check_adr_preservation.py` rejects any change there (checked in Step 3) | `tools/check_adr_structure.py`, `tools/check_adr_preservation.py` (Decision section is untouched), `tools/check_adr_authority.py` | Verified |
| `tests/agent/services/test_mcp_tool_discovery_posture_gate.py` | Modify: add `config_dependent` to every tool entry fixture that omits it | Requiring config_dependent makes the entries of this module fail validation (measured: 14 tests fail with the rejection applied) | REQ-002 / AC-2 | A trial run of the rejection on a scratch worktree failed 14 tests of this module (TestPostureGateIsNotAvailability, TestGateAgreesWithSharedDerivation, TestPostureGateReachesTheRegistry, TestRequiredCapabilityProofFromTheGateReport); the entries are the module's inline tool dicts (checked in Step 3a) | uv run pytest `tests/agent/services/test_mcp_tool_discovery_posture_gate.py` | Verified |
| `tests/agent/services/test_runtime_tool_routing_integration.py` | Modify: add `config_dependent` to the tool entry fixture that omits it in `test_disabled_discovered_tool_excluded_from_llm_payload` | Requiring config_dependent makes that test's discovered entry fail validation (measured: 1 test fails with the rejection applied) | REQ-002 / AC-2 | A trial run of the rejection on a scratch worktree failed TestDiscoveryToLlmVisibilityEndToEnd::test_disabled_discovered_tool_excluded_from_llm_payload; the other tests of the module already carry the field (11 uses) (checked in Step 3a) | uv run pytest `tests/agent/services/test_runtime_tool_routing_integration.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/models.py` | The producer entry shape marks `config_dependent` Required and no field `NotRequired` | `REQ-002` |
| `scripts/shared/tool_catalog.py` | Defines the D-6 fallback and its fail-open reason; unchanged | `REQ-003` |
| `scripts/shared/runtime_tool.py` | The `config_dependent` field default stays `False` for direct construction | `REQ-002` |
| `scripts/agent/services/mcp_health.py` | Caller of `required_capability_for` (line 472) | `REQ-003` |
| `scripts/agent/http_lifecycle.py` | Caller of `required_capability_or_none` (line 343) | `REQ-003` |
| `scripts/agent/startup_mcp_starter.py` | Caller of `required_capability_or_none` (line 227) | `REQ-003` |
| `config/tool_catalog.toml` | The shipped catalog the guard test reads | `REQ-003` |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Checked for a restatement of the changed behavior; edited only if it restates it | `REQ-005` |
| `plans/done/20261215-095247_mcprev002_type-validated-tool-entries.md` | Origin of the element-check question (UNK-02) | `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`): a capability list with a non-string element yields a finding naming the server and tool, with a test; a valid string list still registers (`test_capabilities_present_and_valid_normalizes_to_tuple` passes unchanged).
- AC-2 (`REQ-002`): an entry without `config_dependent` yields a finding, with a test; a valid entry with the field registers; `mypy` accepts the `ValidatedToolEntry` change and the indexed read.
- AC-3 (`REQ-003`): the guard test fails on a catalog entry without `required_capability` and passes on the shipped catalog; the D-6 fallback code is unchanged.
- AC-4 (`REQ-004`): the three duplicate and drift fatal tests named in `REQ-004` and the existing malformed-`capabilities` tests pass unchanged.
- AC-5 (`REQ-005`): ADR-003 Implementation Notes and `mcp_03_06` state the contract, the rejections, and the retained fallback with its reason; `tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, and `tools/check_adr_authority.py` report no ERROR.
- AC-6 (all): `uv run pytest tests/agent/services tests/shared`, `uv run mypy`, `uv run ruff check`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `tests/agent/services/test_mcp_tool_discovery.py` (`REQ-001`, `REQ-002`): a non-string capability element is rejected, an entry without `config_dependent` is rejected, and a fully valid entry registers; each negative test is written first and fails before the code change.
- `tests/shared/test_tool_catalog.py` (`REQ-003`): every `[server.*]` of the shipped catalog declares a string `required_capability`.
- Regression (`REQ-004`): the live drift and duplicate-owner fatal tests pass unchanged.
- `uv run pytest tests/agent/services tests/shared`, `uv run mypy`, `uv run ruff check`, and the ADR and docs gates (AC-5, AC-6).

## Documentation Impact
Yes. `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` section 1 changes from "an absent field keeps the field default" to the required-field rule and the two other paths (`REQ-005`); ADR-003 gains one Implementation Notes bullet (`REQ-005`). `docs/22_mcp/mcp_03_02_tool-registry.md` is checked and changed only if it restates the old behavior. `docs/00_index.md` is not changed.

## Assumptions
- Plan Step 8b overlap judgment: no other Frozen Plan targets these files; the Plan on the pending ADR-003 approvals leaves ADR-003 unchanged.
- The decisions in Implementation Intent are the recommended defaults for the Issue's three owner questions; they rest on measured facts (90 producer tools all declare `config_dependent`, none declares `capabilities`, all 10 catalog servers declare `required_capability`).
- Test fixtures that build an entry without `config_dependent` exist or may exist in other test modules; they are fixed in the test files that fail, not by weakening the rejection (`UNK-01`).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which existing test fixtures build a tool entry without `config_dependent` and will fail once it is required | Only the producer `TOOL_LIST` scan was run; fixtures in `tests/` were not enumerated | The procedure runs `uv run pytest tests/agent tests/shared` after the code change and adds the field to each failing fixture; it adds no new target file beyond the `tests/` modules those failures name, and reports them | False |
| UNK-02 | Whether the owner reverses a recommended decision (for example, removing D-6 instead of keeping it) | An owner statement | The decisions are recorded as the recommended defaults in the Plan; a reversal is a Plan amendment before implementation | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/services/test_mcp_tool_discovery.py` | Modify | Low: test-only additions | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_tool_catalog.py` | Modify | Low: one guard test | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/mcp_tool_discovery_fetch.py` | Modify | Medium: every server's tool entries pass this validator at startup | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/mcp_tool_discovery_registry.py` | Modify | Medium: builds every RuntimeTool from validated entries | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` | Modify | Low: one section | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify | Low: one Implementation Notes bullet | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_mcp_tool_discovery_posture_gate.py` | Modify | Low: fixture fields only | N/A | N/A | Not assessed (amendment 2026-12-19) |
| `tests/agent/services/test_runtime_tool_routing_integration.py` | Modify | Low: fixture field only | N/A | N/A | Not assessed (amendment 2026-12-19) |

## Design
- Rejections: in `_entry_optional_field_error`, after the existing typed-field loop, return a finding when `config_dependent` is absent, and after the list check return a finding when any capability element is not a `str`; both strings follow the existing `"{server_key}: tool {name!r} ..."` style, and `_validate_entry` already turns the string into a finding that the service escalates by the server's `required` value.
- Type shape: move `config_dependent` from the `NotRequired` block to the required block of `ValidatedToolEntry` and update the docstrings of `ValidatedToolEntry`, `_validate_entry`, and `_entry_optional_field_error`; `capabilities` stays `NotRequired[list[str]]`, now true by validation.
- Registry: `config_dependent=entry["config_dependent"]` and a shortened docstring; `RuntimeTool.config_dependent` keeps its default for direct construction in tests.
- Fallback D-6: unchanged. The guard test reads the shipped catalog with `tomllib` and asserts a `str` for every `[server.*]`; it is the reason-to-keep evidence in executable form.
- Docs: `mcp_03_06` section 1 states the producer-to-consumer rule (required field, rejection, the capability element rule, and the D-6 retention) as intent and consequence; ADR-003 gets one Implementation Notes bullet without a field inventory.
- Architecture analysis: callers of the two script modules are `scripts/agent/services/mcp_tool_discovery.py` only (`rg` over `scripts/`); no import changes. Dependency graphing: tests first, then fetch, then registry, then docs. Historical analysis: churn is in the `Affected areas` table. Operational dependency inspection: startup tool discovery; a producer that omitted the field would lose that tool's entry (warning, FATAL for a required server), which the producer scan shows does not occur. Consumer scan (checked in Step 3): `ValidatedToolEntry.config_dependent` changes from optional to required; its consumers are the registry builder and the tests; no persisted schema or public API changes. Predictable fallout (checked in Step 3): module size, `mcp_tool_discovery_fetch.py` stays near 310 lines and is not baseline-listed; skill size and tool inventory `not affected`; pinned counts, `rg -n "config_dependent" tests` shows no count pinned to the tolerance; generated blocks, none.

## Implementation steps
1. **Phase 1: Failing tests first**
   - [ ] Add the negative tests (non-string capability element, absent `config_dependent`) and the valid-entry test, and run them to see the two negative tests fail (`REQ-001`, `REQ-002`; `tests/agent/services/test_mcp_tool_discovery.py`)
   - [ ] Add the shipped-catalog guard test (`REQ-003`; `tests/shared/test_tool_catalog.py`)
   - [ ] Modify: add `config_dependent` to every tool entry fixture that omits it (REQ-002; `tests/agent/services/test_mcp_tool_discovery_posture_gate.py`) — amendment 2026-12-19
   - [ ] Modify: add `config_dependent` to the tool entry fixture that omits it in `test_disabled_discovered_tool_excluded_from_llm_payload` (REQ-002; `tests/agent/services/test_runtime_tool_routing_integration.py`) — amendment 2026-12-19
2. **Phase 2: Core logic**
   - [ ] Add the two rejections, make `config_dependent` Required in `ValidatedToolEntry`, and update the docstrings (`REQ-001`, `REQ-002`; `scripts/agent/services/mcp_tool_discovery_fetch.py`)
   - [ ] Index `config_dependent` in the registry builder and update its docstring (`REQ-002`; `scripts/agent/services/mcp_tool_discovery_registry.py`)
3. **Phase 3: Documentation**
   - [ ] Rewrite `mcp_03_06` section 1 and add the ADR-003 Implementation Notes bullet (`REQ-005`; `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`)
4. **Phase 4: Deployment & Verification**
   - [ ] Run `pytest tests/agent/services tests/shared`, fix fixtures that fail for `UNK-01`, run `mypy`, `ruff check`, the ADR checkers, and `tools/run_validation_gates.py`. Deployment: `scripts/agent/services/` files reach `/opt/llm` only through the `deploy` skill, which is a separate explicit request and is not run here (`REQ-001` to `REQ-005`; all rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/services/test_mcp_tool_discovery.py` | Unit (negative and positive) | `uv run pytest tests/agent/services/test_mcp_tool_discovery.py` | new negative tests fail before the code change, all pass after (AC-1, AC-2, AC-4) |
| `tests/shared/test_tool_catalog.py` | Unit | `uv run pytest tests/shared/test_tool_catalog.py` | guard test passes on the shipped catalog (AC-3) |
| `scripts/agent/services/` and `tests/shared` | Suite | `uv run pytest tests/agent/services tests/shared` | passes after fixture fixes (AC-6) |
| `scripts/agent/services/mcp_tool_discovery_fetch.py` | Type check | `uv run mypy` | no new error (AC-2) |
| `scripts/agent/services/` | Lint | `uv run ruff check` | no finding (AC-6) |
| ADR-003 and `mcp_03_06` | ADR and docs checks | `uv run python tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, `tools/check_adr_authority.py` | no ERROR (AC-5) |
| all rows | Whole-diff gate | `uv run python tools/run_validation_gates.py` | every applicable gate passes (AC-6) |

- Validation baseline (checked in Step 5): `radon cc` `_fetch_server_tools` B (7), `_validate_entry` B (6), `_entry_optional_field_error` B (6), `_detect_duplicates` A (5), `_build_runtime_tools` A (4), others A (4) or lower; `vulture --min-confidence 80` and `bandit -c pyproject.toml` report nothing for both files. After the change `_entry_optional_field_error` must stay B or better; diff-cover covers the changed lines of the two script files.

## Risks
- **Risk**: a producer or a test fixture omits `config_dependent` and the tool is dropped at startup (likelihood: low for producers, measured 0 of 90; medium for fixtures) → **Mitigation**: the producer scan, `UNK-01`, and running the suites after the change; a dropped production tool is FATAL for a required server, so a regression shows at startup, not silently.
- **Risk**: the new `ValidatedToolEntry` shape breaks `mypy` at a consumer → **Mitigation**: `mypy` runs in AC-2; consumers are the registry builder and tests only.
- **Risk**: the guard test pins the catalog to the fallback's absence and blocks a legitimately optional server later → **Mitigation**: the test names the decision (D-6 kept; shipped servers all declare it) and an owner change is a Plan amendment.
- **Risk**: editing ADR-003 trips `tools/check_adr_preservation.py` → **Mitigation**: only `## Implementation Notes` changes, and the checker runs as AC-5.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the failing tests and the catalog guard test | Completed | — | 20261219-215321 |  |
| 2 | Add the two rejections and the registry change | Completed | — | 20261219-215321 |  |
| 3 | Update `mcp_03_06` and the ADR-003 Implementation Notes | Completed | — | 20261219-215321 |  |
| 4 | Run the suites, mypy, ruff, the ADR checkers, and the validation gates | Completed | — | — | full suite 20181 passed, diff-cover 100%, mypy, ruff, ADR checkers, run_validation_gates.py Pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | `tools/check_adr_structure.py` reports the two files the new ADR-003 Implementation Notes bullet cites (`scripts/agent/services/mcp_tool_discovery_fetch.py`, `scripts/shared/tool_catalog.py`) as absent from `## Implementation References`. Adding them was tried and reverted: `tools/check_adr_preservation.py` reports an ERROR for each added Implementation References item, while the structure findings are warnings of the same class as the five pre-existing `adr_02_01_002` warnings. Accepted state: the two warnings stand, no ERROR | Yes | 2026-12-19 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-213000_1_tests_agent_services_test_mcp_tool_discovery.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261219-213000_2_tests_shared_test_tool_catalog.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261219-213000_3_scripts_agent_services_mcp_tool_discovery_fetch.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-213000_4_scripts_agent_services_mcp_tool_discovery_registry.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-213000_5_docs_22_mcp_mcp_03_06_tool-runtime-availability-metadata.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-213000_6_docs_10_adr_adr_02_02_003_agent-runtime-tool-registry-routing-authority.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-213000_7_tests_agent_services_test_mcp_tool_discovery_posture_gate.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261219-213000_8_tests_agent_services_test_runtime_tool_routing_integration.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-092849_adrclean003_capability-element-validation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-212447
- **Evidence revision**: fbfe9d17d91cd4fa490e4795c15a313d7ba23aaa
- **Related target files**: `tests/agent/services/test_mcp_tool_discovery.py`, `tests/shared/test_tool_catalog.py`, `scripts/agent/services/mcp_tool_discovery_fetch.py`, `scripts/agent/services/mcp_tool_discovery_registry.py`, `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `tests/agent/services/test_mcp_tool_discovery_posture_gate.py`, `tests/agent/services/test_runtime_tool_routing_integration.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 |  | `tests/agent/services/test_mcp_tool_discovery.py` | 1 | AC-1, AC-2, AC-4 | `tests/agent/services/test_mcp_tool_discovery.py` |  |
| REQ-002 |  | `tests/agent/services/test_mcp_tool_discovery.py` | 1 | AC-1, AC-2, AC-4 | `tests/agent/services/test_mcp_tool_discovery.py` |  |
| REQ-004 |  | `tests/agent/services/test_mcp_tool_discovery.py` | 1 | AC-1, AC-2, AC-4 | `tests/agent/services/test_mcp_tool_discovery.py` |  |
| REQ-003 |  | `tests/shared/test_tool_catalog.py` | 1 | AC-3 | `tests/shared/test_tool_catalog.py` |  |
| REQ-001 |  | `scripts/agent/services/mcp_tool_discovery_fetch.py` | 2 | AC-1, AC-2 | `tests/agent/services/test_mcp_tool_discovery.py` |  |
| REQ-002 |  | `scripts/agent/services/mcp_tool_discovery_fetch.py` | 2 | AC-1, AC-2 | `tests/agent/services/test_mcp_tool_discovery.py` |  |
| REQ-002 |  | `scripts/agent/services/mcp_tool_discovery_registry.py` | 2 | AC-2 | `tests/agent/services/test_mcp_tool_discovery.py`, `tests/shared/test_runtime_tool_registry.py` |  |
| REQ-005 |  | `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` | 3 | AC-5 | N/A |  |
| REQ-005 |  | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | 3 | AC-5 | N/A |  |
| REQ-002 | Amendment 2026-12-19: Requiring config_dependent makes the entries of this module fail validation (measured: 14 tests fail with the rejection applied) | tests/agent/services/test_mcp_tool_discovery_posture_gate.py | Phase 1 | AC-2 | uv run pytest tests/agent/services/test_mcp_tool_discovery_posture_gate.py | Confirmed by repository evidence |
| REQ-002 | Amendment 2026-12-19: Requiring config_dependent makes that test's discovered entry fail validation (measured: 1 test fails with the rejection applied) | tests/agent/services/test_runtime_tool_routing_integration.py | Phase 1 | AC-2 | uv run pytest tests/agent/services/test_runtime_tool_routing_integration.py | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-213000 -->
