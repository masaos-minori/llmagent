## Goal

State in `scripts/shared/runtime_tool_registry.py` the routing-authority boundary already held in code and the contractual shape-inspection role of `tool_spec_map()`, retaining the method and removing nothing (REQ-005, REQ-008, AC-04, AC-07, D4).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the module docstring (`scripts/shared/runtime_tool_registry.py:2-9`) and the `tool_spec_map()` docstring (`:242-251`) — statement additions only.
- Out of scope: every method body, including `tool_spec_map()`, `tool_spec_for_call()`, `resolve()`, `get()` and `apply_policy()`; `scripts/shared/route_resolver.py` (read as evidence); `scripts/shared/tool_spec.py`; `scripts/agent/commands/cmd_mcp.py` and `scripts/agent/commands/registry.py` (the `diagnostics()` callers, read only).

## Assumptions

- The routing-authority statement is already true in code and in the module docstring (`:5-9`: `ToolRouteResolver.resolve()` consults this registry as the sole routing authority, no fallback to `shared.tool_registry.ToolRegistry`), and `scripts/shared/route_resolver.py:5-11` states the same; the row makes the boundary explicit against ADR-003 rather than adding new behavior (REQ-005).
- The `tool_spec_map()` caller inventory recorded in the Plan `Design` (D4) is verified: definition `scripts/shared/runtime_tool_registry.py:242`; test pins `tests/shared/test_runtime_tool_registry.py:95` and `tests/shared/test_tool_routing_validation.py:96`; no `scripts/` caller, no deploy or operator tooling; `vulture --min-confidence 80` reports nothing in the target files.
- The method stays: removal is an entry-point removal and the issue's rule (REQ-008) requires a recorded caller search, test review and security review plus an owner decision, none of which exists (`UNK-02` recommended option).

## Design decisions

- Docstring-only change (REQ-008): retain the method and state its contractual role, so a later pass reading the caller inventory cannot remove it on the strength of this Plan (Risk mitigation for `tool_spec_map()`).
- State the role on two levels: the method docstring already says "shape/config inspection, not for representing an actual call" (`:244-247`); the module docstring gains one sentence naming `tool_spec_map()` a retained shape-inspection API with test pins and no production caller, and stating that removal requires an owner decision with the REQ-008 review recorded.
- Keep the no-fallback statement where it is (`:5-9`) and add the ADR-003 citation to it, so the boundary, not the mechanism, is what the row changes.

## Alternatives considered

- Remove `tool_spec_map()` as dead code: rejected — it has a documented contractual role and two test pins, and REQ-008 forbids removal without the recorded reviews and an owner decision (`UNK-02`).
- Mark it deprecated in code (e.g. a warning): rejected, because its sibling `diagnostics()` shows the diagnostics surface is live API (`scripts/agent/commands/cmd_mcp.py:286`, `scripts/agent/commands/registry.py:104`), and a warning would change behavior consumed by the two test pins.

## Implementation
### Target file
`scripts/shared/runtime_tool_registry.py`

### Procedure

- Edit only the module docstring (`scripts/shared/runtime_tool_registry.py:2-9` region) and the `tool_spec_map()` docstring (`:242-251`); leave every statement body byte-for-byte unchanged.
- In the module docstring, cite ADR-003 (`docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`) beside the existing sole-authority/no-fallback sentence.
- Add one sentence naming `tool_spec_map()` the retained shape-inspection API: no production caller under `scripts/`, test pins in `tests/shared/test_runtime_tool_registry.py` and `tests/shared/test_tool_routing_validation.py`, and removal requires an owner decision with the REQ-008 caller, test and security review recorded.
- Extend the method docstring (`:243-247`) with one clause: the map is a per-registry snapshot for inspection, not a routing or scheduling input.

### Method

- Wording anchors: keep the existing "sole routing authority — no fallback" sentence (`:8-9`) and the existing import-layer design-decision notes below it; append the ADR citation and the role sentence without reflowing the existing paragraphs.
- Method docstring keeps its existing "empty `call_id`/`args`" explanation (`:245-246`), which is the mechanism part of the role statement.

### Details

- Module size: 16523 B at HEAD, the largest target; the added sentences keep it well under the 32768 B gate, so no split row is needed (Plan Assumption).
- No executable line changes, so the recorded per-file coverage rate 1.0 is unchanged.

## Compatibility considerations

- 44 importers and 34 test files consume this module (Plan affected-areas); a docstring-only change affects none.
- `tests/shared/test_runtime_tool_registry.py:95` and `tests/shared/test_tool_routing_validation.py:96` pin `tool_spec_map()` and keep passing unchanged (AC-07).
- `tool_spec_for_call()` remains the only path that represents an actual call (`agent/tool_preparation.py` per `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:40`); this row changes nothing there.

## Security considerations

- Keeping the single routing authority explicit is the ADR-003 invariant this registry enforces: no static-registry fallback path is introduced or hinted at (REQ-005).
- The role statement prevents a later "cleanup" from removing an API whose contract is asserted by tests, which is the failure mode REQ-008 exists to gate.

## Rollback considerations

- Revert the docstring alone; the row introduces no behavioral dependency. If a later owner decision removes `tool_spec_map()`, that change must also remove its two test pins — recorded in Out of Scope, not here.

## Validation plan

- `uv run pytest tests/shared/test_runtime_tool_registry.py` — passes; `tool_spec_map()` pins keep passing.
- `uv run pytest tests/shared/test_tool_routing_validation.py` (row `06` extends this file; its registry-authority tests stay unchanged).
- `uv run ruff format && uv run ruff check && uv run mypy && uv run bandit -r scripts/ -c pyproject.toml` — clean.
- `uv run lint-imports` — contracts kept, including `shared-is-leaf`; the module-size check from `rules/toolchain.md` — under 32768 B; `uv run python tools/check_docstrings.py` — no new finding.

## Completion criteria

- The module states the routing-authority boundary with its ADR-003 citation, and no code path routes through the static registry (AC-04).
- The caller inventory is recorded and `tool_spec_map()` is retained with its role stated in the module (AC-07).
- All existing pins in `tests/shared/test_runtime_tool_registry.py` pass unchanged.

## Out of Scope

- Removing `tool_spec_map()` or changing any method body.
- Editing `scripts/shared/route_resolver.py`, `scripts/shared/tool_spec.py` or the `diagnostics()` call sites.
- The owner decision on `tool_spec_map()` removal (`UNK-02`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-031433 | 20261211-031433 |  |
| 2 | No new tests; confirm `tests/shared/test_runtime_tool_registry.py` passes unchanged | Completed | 20261211-031433 | 20261211-031433 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-031433 | 20261211-031433 |  |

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
- **Requirement ID**: `REQ-005` (single routing authority stated), `REQ-008` (`tool_spec_map()` retained with recorded inventory)
- **Source issue**: `issues/20261204-102137_shared002_runtime-routing-authority.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-151040_shared002_runtime-routing-authority.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-003605
- **Related target files**: `scripts/shared/runtime_tool_registry.py`
