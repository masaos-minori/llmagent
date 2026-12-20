## Goal
- Move `StartupInterrupted` from `scripts/agent/startup.py` into `scripts/agent/shared/exceptions.py` and turn the seven function-local `from agent.startup import StartupInterrupted` imports of `scripts/agent/startup_mcp_starter.py` and `scripts/agent/shared/retry_helper.py` into top-level imports, so the `agent.startup` <-> `agent.startup_mcp_starter` import cycle disappears without any behavior change.

## Priority
Medium

## Scope
- **In-Scope**: defining the class verbatim in `scripts/agent/shared/exceptions.py` and rewriting that module's docstring; importing it in `scripts/agent/startup.py`, `scripts/agent/startup_mcp_starter.py`, `scripts/agent/shared/retry_helper.py` and `scripts/agent/repl.py` (a consumer the Issue does not list); repointing the six test files that import or attribute-access it; a cycle-guard test; the docstring baseline row of `scripts/agent/shared/exceptions.py` if the rewrite fixes it.
- **Out-of-Scope**: changing the exception hierarchy, message format or raise sites; the duplicated guards and health-probe code of `scripts/agent/startup_mcp_starter.py` (sibling Issue on `McpServerStarter` internals); moving any other exception class; converting any lazy import that does not import `agent.startup`.
- **Dependencies**: The base-class change this move carries unchanged is complete (the star002 decision). Recommended order: this Plan lands before the `McpServerStarter` deduplication Plan (startuprev003), because both edit `scripts/agent/startup_mcp_starter.py`. No open dependency blocks this Plan.

## Background
`StartupInterrupted(BaseException)` is defined at `scripts/agent/startup.py:30`. `startup.py:21` imports `McpServerStarter` from `agent.startup_mcp_starter` at module level, so the starter and `scripts/agent/shared/retry_helper.py` cannot import the exception at module level and do it inside functions. `scripts/agent/shared/exceptions.py` is a placeholder docstring (`No public exceptions`). `PLC0415` is excluded in `pyproject.toml`, so lint does not see the lazy imports.

## Problem
Seven lazy imports hide the dependency direction: `scripts/agent/startup_mcp_starter.py` lines 66, 70, 84, 148, 192 and `scripts/agent/shared/retry_helper.py` lines 53, 58 (all confirmed in Step 3). Each new raise site must repeat the import. Step 2 also found a consumer the Issue omits: `scripts/agent/repl.py:40` imports `StartupInterrupted` from `agent.startup` and catches it at lines 151 and 195.

## Reason for Change
The exception is shared startup vocabulary, not a member of `StartupOrchestrator`. A leaf module removes the cycle and gives `scripts/agent/shared/exceptions.py` its documented purpose.

## Implementation Intent
Move the class verbatim (name, `BaseException` base, docstring), declare it in the module docstring, import it at module level in the four production consumers, repoint the tests, and add a small guard test that imports `agent.startup_mcp_starter` first in a clean interpreter.

## Requirements
- `REQ-001`: `agent.shared.exceptions` defines `StartupInterrupted(BaseException)` with the original docstring; `agent.startup` no longer defines it.
- `REQ-002`: `scripts/agent/startup_mcp_starter.py` and `scripts/agent/shared/retry_helper.py` import it once at module level; no `from agent.startup import` remains in either file.
- `REQ-003`: `scripts/agent/startup.py` and `scripts/agent/repl.py` import it from `agent.shared.exceptions`, so `repl.py`'s `except StartupInterrupted` branches keep working and mypy sees no implicit re-export.
- `REQ-004`: every test import site is repointed and a cycle-guard test proves `agent.startup_mcp_starter` imports without a prior `agent.startup` import; no test is deleted.

## Implementation Target Files
**Freeze status**: Frozen
Amended 2026-12-14 (fallout): added registry/manifests/agent_api.yaml — generate_reference_table.py --manifests writes this manifest and then renders agent_13 and agent_14 from it; Step 3c found it lists StartupInterrupted under scripts/agent/startup.py
Amended 2026-12-14 (fallout): added docs/23_agent/agent_14_reference-api-subpackages-generated.md — the subpackage reference renders scripts/agent/shared symbols (retry_helper is listed at :271) from the manifest
Amended 2026-12-14 (fallout): added docs/23_agent/agent_13_reference-api-generated.md — the generated reference renders top-level scripts/agent symbols from the manifest; it was a read-only reference row, moved to a target row because the regeneration rewrites it

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/shared/exceptions.py` | Define `StartupInterrupted`; rewrite the docstring | New home; the docstring says `No public exceptions` | `REQ-001` / AC-1 | Placeholder docstring, 274 B; `shared/` has no runtime import of `agent` modules (checked in Step 3) | `tests/agent/test_startup_rollback.py` | Verified |
| `scripts/agent/startup.py` | Delete the class; import it from `agent.shared.exceptions` | `REQ-001`, `REQ-003` | `REQ-001`, `REQ-003` / AC-1, AC-3 | Class at `:30`; own uses at `:88`, `:103`, `:136` (checked in Step 3) | `tests/agent/test_startup_rollback.py` | Verified |
| `scripts/agent/shared/retry_helper.py` | Replace the two lazy imports with one top-level import | `REQ-002` | `REQ-002` / AC-2 | Lazy imports at `:53`, `:58` (checked in Step 3) | `tests/agent/test_retry_helper.py` | Verified |
| `scripts/agent/startup_mcp_starter.py` | Replace the five lazy imports with one top-level import | `REQ-002` | `REQ-002` / AC-2 | Lazy imports at `:66`, `:70`, `:84`, `:148`, `:192` (checked in Step 3) | `tests/agent/test_startup_mcp_starter.py` | Verified |
| `scripts/agent/repl.py` | Import `StartupInterrupted` from `agent.shared.exceptions` instead of `agent.startup` | Consumer missing from the Issue; `:40` import, `:151` and `:195` catch sites | `REQ-003` / AC-3 | `from agent.startup import StartupInterrupted, StartupOrchestrator` at `:40` (checked in Step 2) | `tests/agent/test_repl.py` | Verified |
| `tests/agent/test_startup_rollback.py` | Repoint the import (`:18`) | `REQ-004` | `REQ-004` / AC-4 | 13 occurrences; import at `:18` (checked in Step 3) | itself | Verified |
| `tests/agent/test_startup_component_init.py` | Repoint the import (`:14`) | `REQ-004` | `REQ-004` / AC-4 | Import at `:14` (checked in Step 3) | itself | Verified |
| `tests/agent/test_repl.py` | Repoint the two function-local imports (`:1235`, `:1283`) | `REQ-004` | `REQ-004` / AC-4 | Imports at `:1235`, `:1283` (checked in Step 3) | itself | Verified |
| `tests/agent/test_startup_mcp_lifecycle.py` | Repoint the import (`:25`, inside the `from agent.startup import (...)` block) | `REQ-004` | `REQ-004` / AC-4 | Name imported at `:25` (checked in Step 3) | itself | Verified |
| `tests/agent/test_retry_helper.py` | Replace `agent.startup.StartupInterrupted` (`:203`, `:233`) with the new location | `REQ-004` | `REQ-004` / AC-4 | Attribute access at `:203`, `:233` after `import agent.startup` (checked in Step 3) | itself | Verified |
| `tests/agent/test_startup_mcp_starter.py` | Repoint the import (`:491`); add the cycle-guard test | `REQ-004` | `REQ-004` / AC-4 | Import at `:491` (checked in Step 3) | itself | Verified |
| `registry/manifests/agent_api.yaml` | Regenerate the agent API manifest: the StartupInterrupted entry moves from the top-level scripts/agent/startup.py list to the shared subpackage module scripts/agent/shared/exceptions.py; it is the source of both generated reference tables | generate_reference_table.py --manifests writes this manifest and then renders agent_13 and agent_14 from it; Step 3c found it lists StartupInterrupted under scripts/agent/startup.py | REQ-001 / AC-1 | registry/manifests/agent_api.yaml:1877-1881 lists StartupInterrupted under scripts/agent/startup.py (checked in Step 3c) | N/A: generated file, checked by generate_reference_table.py --check and the docs gate | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Regenerate the subpackage agent reference: a StartupInterrupted row appears under scripts/agent/shared/exceptions.py | the subpackage reference renders scripts/agent/shared symbols (retry_helper is listed at :271) from the manifest | REQ-001 / AC-1 | docs/23_agent/agent_14_reference-api-subpackages-generated.md lists scripts/agent/shared symbols (checked in Step 3c) | N/A: generated file, checked by generate_reference_table.py --check and the docs gate | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Regenerate the top-level agent reference: the StartupInterrupted row is removed | the generated reference renders top-level scripts/agent symbols from the manifest; it was a read-only reference row, moved to a target row because the regeneration rewrites it | REQ-001 / AC-1 | docs/23_agent/agent_13_reference-api-generated.md lists StartupInterrupted (checked in Step 3c) | N/A: generated file, checked by generate_reference_table.py --check and the docs gate | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.importlinter` | `shared-is-leaf` and agent layering contracts must stay satisfied by the new import | `REQ-001` |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Describes `StartupInterrupted` behavior without a module path; confirm no change | `REQ-001` |
| `pyproject.toml` | Confirms `PLC0415` is excluded, so lint cannot validate the import cleanup | `REQ-002` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `rg "class StartupInterrupted" scripts` matches only `scripts/agent/shared/exceptions.py`; its base is `BaseException`.
- AC-2 (`REQ-002`): `rg "from agent.startup import" scripts/agent/startup_mcp_starter.py scripts/agent/shared/retry_helper.py` matches nothing.
- AC-3 (`REQ-003`): `scripts/agent/startup.py` and `scripts/agent/repl.py` import the class from `agent.shared.exceptions`; `uv run mypy` reports no `implicit reexport` error for `repl.py`.
- AC-4 (`REQ-004`): every listed test file imports from the new location, the cycle-guard test passes, and the startup, rollback, retry, REPL and lifecycle tests pass with the same node count.

## Tests
- T-001 (`REQ-001`, `REQ-003`): `tests/agent/test_startup_rollback.py` and `tests/agent/test_repl.py` (the `except StartupInterrupted` branch of `AgentREPL.run()`) pass unchanged in outcome.
- T-002 (`REQ-002`): `tests/agent/test_retry_helper.py`, `tests/agent/test_startup_mcp_starter.py`, `tests/agent/test_startup_mcp_lifecycle.py` pass.
- T-003 (`REQ-004`): new cycle-guard test in `tests/agent/test_startup_mcp_starter.py` runs `python -I -c 'import agent.startup_mcp_starter'` in a subprocess and asserts exit 0 (the Issue calls it optional; it is the only direct proof of REQ-001's goal).

## Documentation Impact
`docs/23_agent/agent_13_reference-api-generated.md` must be regenerated (REQ-001, REQ-002) so the class shows under its new module; run the docs gate (`tools/run_validation_gates.py`). `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` quotes no module path (checked in Step 3), so no hand edit.

## Assumptions
- Further overlap judgments (Step 8b): compatible overlaps with the startuprev002, startuprev005, startuprev009 and startuprev010 Plans on `scripts/agent/startup.py` and `scripts/agent/shared/retry_helper.py` (this Plan edits import lines and the class definition; the others edit call sites, a logger argument or annotations), with the startuprev007 Plan on `scripts/agent/repl.py` and `tests/agent/test_repl.py` (import line versus construction line), and with the startuprev002 Plan on `tests/agent/test_startup_rollback.py` and `tests/agent/test_startup_mcp_lifecycle.py` (import lines versus call sites); no contradiction.
- Overlap judgment (Step 8b): sequencing dependency with the startuprev003 Plan on `scripts/agent/startup_mcp_starter.py` and `tests/agent/test_startup_mcp_starter.py`; this Plan edits import lines only and lands first; the other Plan declares the dependency.
- `from agent.shared.exceptions import StartupInterrupted` in `scripts/agent/startup.py` is used by that module itself, so no re-export suppression is needed there; `repl.py` is repointed rather than relying on re-export.
- Python resolves `agent.shared.exceptions` without importing `agent.startup`, because `scripts/agent/shared/__init__.py` is a 266 B package marker (checked in Step 3 as described by the sibling Issue; re-verify by the cycle-guard test).
- The docstring rewrite of `scripts/agent/shared/exceptions.py` may drop its row from `tools/check_docstrings_baseline.txt`; that is checked at implementation by `tools/run_validation_gates.py`, not decided here.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the new `agent.shared.exceptions` docstring clears its `missing separator` row in `tools/check_docstrings_baseline.txt` | Result of the docstring checker on the new text | Run the docstring checker in the implementation phase and tighten the baseline in the same change if the row clears | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/shared/exceptions.py` | Modify | Low: leaf module, new importers only | 0 | High (75% single author) | not applicable (rsynced) |
| `scripts/agent/startup.py` | Modify | Medium: orchestrator and `repl.py` import it | 2 | High (99% single author) | not applicable (rsynced) |
| `scripts/agent/shared/retry_helper.py` | Modify | Low: one helper, two raise sites | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/startup_mcp_starter.py` | Modify | Medium: five raise sites in the MCP startup stage | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/repl.py` | Modify | Medium: REPL entry; import line only | 6 | High (92% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_rollback.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_component_init.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_repl.py` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_mcp_lifecycle.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_retry_helper.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_mcp_starter.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low: generated file | N/A | N/A | not applicable (not rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low: generated file | N/A | N/A | not applicable (not rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low: generated file | N/A | N/A | not applicable (not rsynced) |

## Design
**Dependency graph** (Step 3, `rg "agent.startup import"`): production importers of `agent.startup` are `scripts/agent/repl.py:40`, `scripts/agent/startup_mcp_starter.py` (5 lazy), `scripts/agent/shared/retry_helper.py` (2 lazy). `startup_component_init.py:46` only mentions the name in a docstring. **Architecture**: `shared-is-leaf` governs the top-level `shared` package, not `agent.shared`; `agent.shared.exceptions` imports nothing, so the direction `agent.startup*` -> `agent.shared.exceptions` is acyclic. **Alternatives**: (a) keep the class in `startup.py` and import lazily (status quo, rejected: the Issue's goal); (b) re-export from `startup.py` and leave `repl.py` and tests alone (rejected: implicit re-export under mypy and a hidden second home). **Consumer scan**: removal of a symbol other modules read, so `repl.py` is a target row (not affected by the Issue's own list), `startup_component_init.py` is `not affected: docstring mention only`. **Predictable fallout**: module size not affected (`scripts/agent/startup_mcp_starter.py` 11,671 B and `scripts/agent/startup.py` 9,666 B shrink, 32,768 B gate); generated reference needs regeneration; pinned counts not affected: no test asserts a count of exception classes; tool inventory not affected; skill size not affected.

## Implementation steps
1. **Phase 1: Define the class in the shared module**
   - [ ] Add `StartupInterrupted` verbatim and rewrite the docstring (`REQ-001`; `scripts/agent/shared/exceptions.py`)
2. **Phase 2: Repoint production consumers**
   - [ ] Delete the class and import it in `startup.py` (`REQ-001`, `REQ-003`; `scripts/agent/startup.py`)
   - [ ] Replace the lazy imports in `retry_helper.py` (`REQ-002`; `scripts/agent/shared/retry_helper.py`)
   - [ ] Replace the lazy imports in the starter (`REQ-002`; `scripts/agent/startup_mcp_starter.py`)
   - [ ] Repoint `repl.py` (`REQ-003`; `scripts/agent/repl.py`)
3. **Phase 3: Repoint tests and add the cycle guard**
   - [ ] Update the six test files in table order (`REQ-004`; `tests/agent/test_startup_rollback.py`, `tests/agent/test_startup_component_init.py`, `tests/agent/test_repl.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_retry_helper.py`, `tests/agent/test_startup_mcp_starter.py`)
4. **Phase 4: Validation and deployment hand-off**
   - [ ] Run the validation commands below, regenerate the reference docs, then commit and push; deploying `scripts/` to `/opt/llm/` is a hand-off to `skills/deploy/SKILL.md` and the user's decision (`REQ-001`..`REQ-004`)
   - [ ] Regenerate the agent API manifest: the StartupInterrupted entry moves from the top-level `scripts/agent/startup.py` list to the shared subpackage module `scripts/agent/shared/exceptions.py`; it is the source of both generated reference tables (REQ-001; `registry/manifests/agent_api.yaml`) — amendment 2026-12-14
   - [ ] Regenerate the subpackage agent reference: a StartupInterrupted row appears under `scripts/agent/shared/exceptions.py` (REQ-001; `docs/23_agent/agent_14_reference-api-subpackages-generated.md`) — amendment 2026-12-14
   - [ ] Regenerate the top-level agent reference: the StartupInterrupted row is removed (REQ-001; `docs/23_agent/agent_13_reference-api-generated.md`) — amendment 2026-12-14

### Release units
**Unit**: move | **Phases**: 1, 2 | **Reason**: `startup.py` imports the class from the new module only after phase 1, and phase 1 alone leaves a duplicate definition; the consumers fail to import until both land.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/shared/exceptions.py`, `scripts/agent/startup.py`, `scripts/agent/shared/retry_helper.py`, `scripts/agent/startup_mcp_starter.py`, `scripts/agent/repl.py` | Static | `uv run ruff check scripts/agent && uv run mypy --no-namespace-packages && lint-imports` | No findings; contracts kept |
| Startup tests | Unit | `uv run pytest tests/agent/test_startup_rollback.py tests/agent/test_startup_mcp_lifecycle.py tests/agent/test_startup_mcp_starter.py tests/agent/test_retry_helper.py tests/agent/test_repl.py tests/agent/test_startup_component_init.py` | All pass, same node count |
| Cycle guard | Unit | `uv run pytest tests/agent/test_startup_mcp_starter.py -k cycle` | Clean import without `agent.startup` |
| Docs gate | Static | `uv run python tools/run_validation_gates.py` | Reference regenerated, gates pass |

## Risks
- **Risk**: A missed `from agent.startup import StartupInterrupted` (for example in a file outside the Issue list) fails at import time → **Mitigation**: Step 3 grep covered `scripts/` and `tests/`; the full suite and `mypy` run in phase 4 catch any miss
- **Risk**: Module-level import of `agent.shared.exceptions` from `agent.shared.retry_helper` creates a new cycle → **Mitigation**: The target module imports nothing; the cycle-guard test and `lint-imports` confirm
- **Risk**: `startup.py` edit conflicts with the wrapper-removal and prompt-merge Plans (same file) → **Mitigation**: This Plan lands first; later Plans rebase (recorded in their Dependencies)

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Define the class in `scripts/agent/shared/exceptions.py` | Completed | — | 20261214-194352 | REQ-001 |
| 2 | Repoint production consumers | Completed | — | 20261214-194352 | REQ-001..003 |
| 3 | Repoint tests and add the cycle guard | Completed | — | 20261214-194352 | REQ-004 |
| 4 | Validate, regenerate docs, hand off deploy | Completed | — | — | REQ-001..004; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-181800_01_scripts_agent_shared_exceptions.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261214-181800_02_scripts_agent_startup.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261214-181800_03_scripts_agent_shared_retry_helper.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261214-181800_04_scripts_agent_startup_mcp_starter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261214-181800_05_scripts_agent_repl.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261214-181800_06_tests_agent_test_startup_rollback.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261214-181800_07_tests_agent_test_startup_component_init.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261214-181800_09_tests_agent_test_startup_mcp_lifecycle.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261214-181800_12_registry_manifests_agent_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261214-181800_13_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261214-181800_14_docs_23_agent_agent_13_reference-api-generated.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-092807_startuprev001_remove-startup-circular-import.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261214-174430
- **Evidence revision**: b36d524a6d3a25928db8fa73336405767b7546ef
- **Related target files**: `scripts/agent/shared/exceptions.py`, `scripts/agent/startup.py`, `scripts/agent/shared/retry_helper.py`, `scripts/agent/startup_mcp_starter.py`, `scripts/agent/repl.py`, `tests/agent/test_startup_rollback.py`, `tests/agent/test_startup_component_init.py`, `tests/agent/test_repl.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_retry_helper.py`, `tests/agent/test_startup_mcp_starter.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/23_agent/agent_13_reference-api-generated.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` rows 1-2, `Acceptance Criteria` row 1; class at `startup.py:30` | `scripts/agent/shared/exceptions.py` | 1 | AC-1 | `tests/agent/test_startup_rollback.py` | Confirmed by repository evidence |
| REQ-001 | Issue `Required Changes` rows 1-2, `Acceptance Criteria` row 1; class at `startup.py:30` | `scripts/agent/startup.py` | 2 | AC-1, AC-3 | `tests/agent/test_startup_rollback.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` row 2; `repl.py:40,151,195` found in Step 2, absent from the Issue | `scripts/agent/startup.py` | 2 | AC-1, AC-3 | `tests/agent/test_startup_rollback.py` | Derived from confirmed evidence |
| REQ-002 | Issue `Problem` (seven lazy imports) and `Acceptance Criteria` row 2; confirmed lines | `scripts/agent/shared/retry_helper.py` | 2 | AC-2 | `tests/agent/test_retry_helper.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Problem` (seven lazy imports) and `Acceptance Criteria` row 2; confirmed lines | `scripts/agent/startup_mcp_starter.py` | 2 | AC-2 | `tests/agent/test_startup_mcp_starter.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` row 2; `repl.py:40,151,195` found in Step 2, absent from the Issue | `scripts/agent/repl.py` | 2 | AC-3 | `tests/agent/test_repl.py` | Derived from confirmed evidence |
| REQ-004 | Issue `Required Changes` row 4, `Testing Expectations` (optional cycle guard) | `tests/agent/test_startup_rollback.py` | 3 | AC-4 | N/A | Explicit in issue |
| REQ-004 | Issue `Required Changes` row 4, `Testing Expectations` (optional cycle guard) | `tests/agent/test_startup_component_init.py` | 3 | AC-4 | N/A | Explicit in issue |
| REQ-004 | Issue `Required Changes` row 4, `Testing Expectations` (optional cycle guard) | `tests/agent/test_repl.py` | 3 | AC-4 | N/A | Explicit in issue |
| REQ-004 | Issue `Required Changes` row 4, `Testing Expectations` (optional cycle guard) | `tests/agent/test_startup_mcp_lifecycle.py` | 3 | AC-4 | N/A | Explicit in issue |
| REQ-004 | Issue `Required Changes` row 4, `Testing Expectations` (optional cycle guard) | `tests/agent/test_retry_helper.py` | 3 | AC-4 | N/A | Explicit in issue |
| REQ-004 | Issue `Required Changes` row 4, `Testing Expectations` (optional cycle guard) | `tests/agent/test_startup_mcp_starter.py` | 3 | AC-4 | N/A | Explicit in issue |
| REQ-001 | Amendment 2026-12-14: generate_reference_table.py --manifests writes this manifest and then renders agent_13 and agent_14 from it; Step 3c found it lists StartupInterrupted under scripts/agent/startup.py | registry/manifests/agent_api.yaml | Phase 4 | AC-1 | N/A: generated file, checked by generate_reference_table.py --check and the docs gate | Confirmed by repository evidence |
| REQ-001 | Amendment 2026-12-14: the subpackage reference renders scripts/agent/shared symbols (retry_helper is listed at :271) from the manifest | docs/23_agent/agent_14_reference-api-subpackages-generated.md | Phase 4 | AC-1 | N/A: generated file, checked by generate_reference_table.py --check and the docs gate | Confirmed by repository evidence |
| REQ-001 | Amendment 2026-12-14: the generated reference renders top-level scripts/agent symbols from the manifest; it was a read-only reference row, moved to a target row because the regeneration rewrites it | docs/23_agent/agent_13_reference-api-generated.md | Phase 4 | AC-1 | N/A: generated file, checked by generate_reference_table.py --check and the docs gate | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-181800 -->
