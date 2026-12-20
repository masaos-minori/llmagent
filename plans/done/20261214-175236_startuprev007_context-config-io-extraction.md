## Goal
- Make `AgentContext.__init__` free of file I/O and global `ConfigLoader` mutation by taking a ready `AgentConfig`, and move the unconditional `ConfigLoader.restrict_to("agent.toml")`, the `build_agent_config()` call and the fail-closed `RuntimeError` wrap into an explicit `AgentContext.create()` classmethod that the production entry (`scripts/agent/repl.py`) calls, with REQ-001 behavior and startup order unchanged.

## Priority
Medium

## Scope
- **In-Scope**: `AgentContext.__init__(cfg)` and the new `AgentContext.create()` in `scripts/agent/context.py`; the single production call site `scripts/agent/repl.py:80`; the test sites that construct or patch `AgentContext` (`tests/agent/test_context.py`, `tests/agent/test_repl.py`, `tests/agent/test_startup.py`, `tests/agent/test_startup_config_error.py`); the two statements that name `AgentContext.__init__` as the `restrict_to` site in `docs/10_adr/adr_02_01_002_platform-config-isolation.md`; the regenerated reference; one regression test proving `AgentContext(cfg)` reads no file.
- **Out-of-Scope**: which config file the agent is restricted to and the cross-server permission model; config reload semantics (`services/config_reload.py` already uses `build_agent_config(cfg_override=...)`); `scripts/agent/session.py`'s fallback `build_agent_config()`; moving `restrict_to()` to `__main__.py` (decided against in Design); changing the broad `except Exception` into selective catches; `AgentSession(db_config=...)` timing.
- **Dependencies**: The factory-helper Plan (startuprev008) edits the same construction wiring region (`scripts/agent/factory.py`, not this Plan's files except in docs and reference); this Plan lands after it. The `AppServices` dead-field Plan (startuprev006) edits a different class in `scripts/agent/context.py` (a compatible overlap recorded in Assumptions).
  - **Depends on**: plans/20261214-175114_startuprev008_tighten-factory-builder-helpers.md | phase all | shares the construction wiring and the generated reference; the Issue asks the second to rebase

## Background
`AgentContext.__init__` runs `ConfigLoader.restrict_to("agent.toml")` (`scripts/agent/context.py:424`), `build_agent_config()` (`:426`) and wraps any failure in one `RuntimeError` (`:427-431`). The unconditional restriction is locked by `tests/agent/test_context.py::TestRestrictToUnconditional` (REQ-001); other process entries (`rag/ingester.py`, `rag/crawler.py`, `rag/chunk_splitter.py`, `mcp_servers/server.py`) call `restrict_to()` at their own entry.

## Problem
Confirmed in Step 3: the constructor mutates the process-global `ConfigLoader`, reads `agent.toml` and carries a `# noqa: BLE001` broad except, so every bare context in a test pays for file I/O and global state, and a caller cannot pass a pre-built `AgentConfig`. Production has exactly one construction site, `scripts/agent/repl.py:80`. Step 2 corrections to the Issue: (a) its `Documentation Impact` names `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, but that page does not mention `restrict_to` or `AgentContext`; the statements that do are `docs/10_adr/adr_02_01_002_platform-config-isolation.md:259` (Implementation Notes) and `:318` (References), and the docstring of `AgentContext` at `scripts/agent/context.py:414`; (b) its target list names `tests/agent/test_config_permission_cross_server.py`, which calls `ConfigLoader.restrict_to` directly (`:19`, `:28`) and never constructs `AgentContext`, so it needs no change; (c) it omits `tests/agent/test_repl.py:902`, which patches the class `agent.repl.AgentContext` with `return_value=ctx`: once `repl.py` calls `AgentContext.create()` that patch returns a different mock object and the test setup breaks, so the patch target must change to the classmethod; the two failure tests at `:1822` and `:1843` and the sites in `tests/agent/test_startup.py:698` and `tests/agent/test_startup_config_error.py:36` call `AgentContext()` directly. Tests using `AgentContext.__new__(AgentContext)` (`tests/agent/test_context.py:13,19,82`) bypass `__init__` and are unaffected.

## Reason for Change
Separating construction from config acquisition makes the startup wiring testable, removes hidden global mutation from `__init__`, and gives the entry an explicit place for the fail-closed load.

## Implementation Intent
`__init__(self, cfg: AgentConfig)` stores `cfg` and builds the state objects and `AgentSession(db_config=cfg.db)` exactly as today, with no `ConfigLoader` or `build_agent_config` call. `create()` runs `ConfigLoader.restrict_to("agent.toml")`, `build_agent_config()` inside the same `try` with the same `RuntimeError(f"Failed to load agent config ({config_dir}): {cls}: {e}")` wrap, and returns `cls(cfg)`. `AgentREPL.__init__` calls `AgentContext.create()`.

## Requirements
- `REQ-001`: `AgentContext.__init__` performs no config file read and no `ConfigLoader` mutation; `cfg` is a required `AgentConfig` parameter.
- `REQ-002`: `AgentContext.create()` applies `restrict_to("agent.toml")` unconditionally, loads the config, and keeps the fail-closed contract: a malformed or missing `agent.toml` raises `RuntimeError` naming the config directory and the cause class with the same message shape.
- `REQ-003`: `scripts/agent/repl.py` constructs the context through `AgentContext.create()` at the same point of startup; the construction order (context, then `factory.build_agent_context`, then MCP startup) is unchanged.
- `REQ-004`: Every test that constructed or patched `AgentContext` is repointed to the new entry with coverage preserved (REQ-001 restriction test, config-error tests, REPL tests), and a new test proves `AgentContext(cfg)` reads no file and does not touch `ConfigLoader`.
- `REQ-005`: The documents and reference that name `AgentContext.__init__` as the `restrict_to` site are updated.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/context.py` | `__init__` takes `cfg`; add `create()` with the restriction, load and wrap; update the class docstring (`:414`) | `REQ-001`, `REQ-002` | `REQ-001`, `REQ-002` / AC-1, AC-2 | `:417-431` constructor; `:414` docstring; imports of `ConfigLoader`, `build_agent_config`, `resolve_config_dir` already present (`:31-37`) (checked in Step 3) | `tests/agent/test_context.py`, `tests/agent/test_startup_config_error.py` | Verified |
| `scripts/agent/repl.py` | Call `AgentContext.create()` at `:80` | `REQ-003` | `REQ-003` / AC-3 | Single production construction `AgentContext()` at `:80`; `rg "AgentContext\(" scripts` finds no other (checked in Step 3) | `tests/agent/test_repl.py` | Verified |
| `tests/agent/test_context.py` | Repoint `TestRestrictToUnconditional` to `AgentContext.create()`; add the no-I/O regression test | `REQ-004` | `REQ-004` / AC-4 | `AgentContext()` at `:62` inside REQ-001 test; `__new__` uses at `:13`, `:19`, `:82` unaffected (checked in Step 3) | itself | Verified |
| `tests/agent/test_repl.py` | Patch `agent.repl.AgentContext.create` at `:902` (instead of the class); call `AgentContext.create()` at `:1822`, `:1843` | `REQ-004` | `REQ-004` / AC-4 | Class patch at `:902` with `return_value=ctx`; direct constructions at `:1822`, `:1843` (checked in Step 2) | itself | Verified |
| `tests/agent/test_startup.py` | Call `AgentContext.create()` at `:698` | `REQ-004` | `REQ-004` / AC-4 | `TestBuildAgentConfigErrorPath` constructs `AgentContext()` at `:698` (checked in Step 3) | itself | Verified |
| `tests/agent/test_startup_config_error.py` | Call `AgentContext.create()` at `:36` | `REQ-004` | `REQ-004` / AC-4 | `test_startup_fails_without_agent_toml` at `:28-36` (checked in Step 3) | itself | Verified |
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Update Implementation Notes `:259` and References `:318` to name `AgentContext.create()`; run the ADR preservation and structure checks | `REQ-005` | `REQ-005` / AC-5 | Both lines name `AgentContext.__init__` as the `restrict_to` site; the Decision text does not (checked in Step 2) | N/A: documentation, checked by `tools/check_adr_preservation.py` and `tools/check_adr_structure.py` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Regenerate; `AgentContext.__init__` signature and the new `create` | `REQ-005` | `REQ-005` / AC-5 | Generated reference of `scripts/agent/context.py` (checked in Step 3) | N/A: generated file, checked by the docs gate | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/test_config_permission_cross_server.py` | Locks cross-server denial through `ConfigLoader.restrict_to` directly; must pass unchanged, no edit needed | `REQ-002` |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Named by the Issue; contains no `restrict_to` or `AgentContext` statement, confirmed in Step 2 | `REQ-005` |
| `scripts/agent/config_builders.py` | `build_agent_config()` and `ConfigLoadError`; unchanged | `REQ-002` |
| `scripts/shared/config_loader.py` | `ConfigLoader.restrict_to` and `_allowed_files` semantics | `REQ-002` |
| `scripts/agent/services/config_reload.py` | Confirms reload bypasses the constructor via `cfg_override` | `REQ-002` |
| `scripts/agent/factory.py` | `build_agent_context` runs after the context exists; order must not change | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `AgentContext.__init__` has `cfg: AgentConfig` as a required parameter and calls neither `ConfigLoader` nor `build_agent_config`; the new test builds `AgentContext(cfg)` with `ConfigLoader` spied and sees no call.
- AC-2 (`REQ-002`): `AgentContext.create()` calls `restrict_to("agent.toml")` once, then `build_agent_config()`; a failing load raises `RuntimeError` matching `Failed to load agent config` with the config dir and cause class; `TestRestrictToUnconditional` and the config-error tests pass against `create()`.
- AC-3 (`REQ-003`): `rg "AgentContext\(" scripts` shows only the constructor call inside `create()`; `repl.py` calls `AgentContext.create()`; the `AgentREPL` tests pass.
- AC-4 (`REQ-004`): no test is deleted; node count of the four edited test files is not lower than before plus one.
- AC-5 (`REQ-005`): the ADR lines and the regenerated reference name `create()`; `uv run python tools/run_validation_gates.py` passes.

## Tests
- T-001 (`REQ-001`): new test in `tests/agent/test_context.py`: `AgentContext(cfg=<AgentConfig>)` performs no `ConfigLoader.restrict_to` / `load_all` call and no disk read (spy on `ConfigLoader`).
- T-002 (`REQ-002`): `tests/agent/test_context.py::TestRestrictToUnconditional` (now `create()`), `tests/agent/test_startup_config_error.py` and `tests/agent/test_startup.py::TestBuildAgentConfigErrorPath`.
- T-003 (`REQ-003`): `tests/agent/test_repl.py` (`AgentREPL` construction through the patched `create`, and the two RuntimeError tests).
- T-004 (`REQ-004`, `REQ-005`): `tests/agent/test_config_permission_cross_server.py` unchanged; full suite; `uv run ruff check`, `uv run mypy --no-namespace-packages`.

## Documentation Impact
`docs/10_adr/adr_02_01_002_platform-config-isolation.md` lines 259 and 318 (Implementation Notes and References, which do not change a decision) name `AgentContext.__init__`; update them to `AgentContext.create()` and run `tools/check_adr_preservation.py` and `tools/check_adr_structure.py` (REQ-005). `docs/23_agent/agent_13_reference-api-generated.md` is regenerated by the docs gate. `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` needs no edit (Step 2).

## Assumptions
- Further overlap judgment (Step 8b): compatible overlaps with the startuprev001 Plan on `scripts/agent/repl.py` and `tests/agent/test_repl.py` (import line versus construction line), and with the startuprev008 and startuprev009 Plans on `docs/23_agent/agent_13_reference-api-generated.md` (a generated file regenerated by the docs gate, last run wins); no contradiction.
- `restrict_to()` stays tied to context creation (`create()`), the Issue's default, because REQ-001 and its test are phrased on context construction and `repl.py` is the only caller; moving it to `__main__.py` is the open Unknown the Issue raised and is decided here (see Design).
- `AgentSession(db_config=cfg.db)` stays in `__init__`: it is existing behavior and the Issue allows it provided no new I/O is introduced.
- Overlap judgment (Step 8b): sequencing dependency with the startuprev008 Plan; compatible overlaps with the startuprev006 Plan on `scripts/agent/context.py` (different class, `AppServices` vs `AgentContext`) and with the startuprev002, startuprev009 and startuprev011 Plans on `tests/agent/test_startup.py` (different region: `TestBuildAgentConfigErrorPath`); no contradiction.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner prefers `restrict_to()` at the process entry (`__main__.py`) like the other processes | The Issue marks it `不明`; the REQ-001 test passes under either choice | Decided in Design: keep it in `create()`; revisit in a separate Issue if the owner prefers the entry, which would only move one call out of `create()` | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/context.py` | Modify | High: central context used by every agent module; one construction site | 8 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/repl.py` | Modify | Medium: process entry | 6 | High (92% single author) | not applicable (rsynced) |
| `tests/agent/test_context.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_repl.py` | Modify | Medium: shared REPL test factory patches the class | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_config_error.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Modify | Low: two non-decision lines | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | 30 | High (100% single author) | not applicable (rsynced) |

## Design
**Dependency graph** (Step 3): `rg "AgentContext\("` finds the production site `scripts/agent/repl.py:80` and the test sites listed above; the class is otherwise imported for typing. **Architecture**: no new import edge (`ConfigLoader`, `build_agent_config` and `resolve_config_dir` are already imported by `scripts/agent/context.py`); `AgentConfig` is imported under `TYPE_CHECKING` from `agent.config_dataclasses`. **Alternatives**: (a) `create()` classmethod (chosen: keeps the REQ-001 wording and one entry); (b) a free function in `factory.py` (rejected: `factory.build_agent_context` is the next stage and runs after the context exists); (c) move `restrict_to()` to `__main__.py` (rejected: the REQ-001 test and ADR text anchor it at context creation, and it would add a second ordering contract); (d) keep the constructor and add an optional `cfg=None` (rejected: keeps the hidden I/O path). **Public surface**: `AgentContext()` with no arguments stops working, a compatibility break for any external caller; none exists in `scripts/`, and tests are repointed. **Fallout**: `scripts/agent/context.py` is 20,789 B (gate 32,768 B) and grows by about 600 B; generated reference regenerated; ADR lines edited (preservation checks); pinned counts: no test pins the `AgentContext` signature; tool inventory and skill size not affected.

## Implementation steps
1. **Phase 1: Split construction from loading**
   - [ ] Change `__init__` to take `cfg` and add `create()` (`REQ-001`, `REQ-002`; `scripts/agent/context.py`)
   - [ ] Switch the production call site (`REQ-003`; `scripts/agent/repl.py`)
2. **Phase 2: Repoint and extend the tests**
   - [ ] Repoint the REQ-001 test and add the no-I/O regression test (`REQ-001`, `REQ-004`; `tests/agent/test_context.py`)
   - [ ] Update the class patch and the two failure tests (`REQ-004`; `tests/agent/test_repl.py`)
   - [ ] Update the config-error sites (`REQ-004`; `tests/agent/test_startup.py`, `tests/agent/test_startup_config_error.py`)
3. **Phase 3: Documents and reference**
   - [ ] Update the ADR Implementation Notes and References (`REQ-005`; `docs/10_adr/adr_02_01_002_platform-config-isolation.md`)
   - [ ] Regenerate the reference (`REQ-005`; `docs/23_agent/agent_13_reference-api-generated.md`)
4. **Phase 4: Validation and deployment hand-off**
   - [ ] Run the validation commands and the full suite; commit and push; deploying `scripts/` is a hand-off to `skills/deploy/SKILL.md` and the user's decision (`REQ-001`..`REQ-005`)

### Release units
**Unit**: context-split | **Phases**: 1, 2 | **Reason**: after phase 1 the zero-argument `AgentContext()` fails at every production and test call site until phase 2 repoints them, so neither phase can be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/context.py`, `scripts/agent/repl.py` | Static | `uv run ruff check scripts/agent && uv run mypy --no-namespace-packages && uv run bandit -r scripts/agent/context.py scripts/agent/repl.py -c pyproject.toml` | No findings; the `BLE001` suppression moves with the wrap |
| Context and REPL tests | Unit | `uv run pytest tests/agent/test_context.py tests/agent/test_repl.py tests/agent/test_startup.py tests/agent/test_startup_config_error.py tests/agent/test_config_permission_cross_server.py` | All pass; one new node |
| ADR and docs gate | Static | `uv run python tools/check_adr_preservation.py && uv run python tools/check_adr_structure.py && uv run python tools/run_validation_gates.py` | No findings |
| Construction scan | Static | `rg "AgentContext\(" scripts tests` | Only `create()` and `__new__`/mock uses remain |

## Risks
- **Risk**: A test or external script still calls `AgentContext()` and fails with a missing `cfg` argument → **Mitigation**: The scan covers `scripts/` and `tests/`; the full suite runs in phase 4
- **Risk**: The class patch of `agent.repl.AgentContext` at `tests/agent/test_repl.py:902` silently returns a different mock, so a REPL test passes against the wrong object → **Mitigation**: The row names the line; `ctx.cfg.shutdown_deadline_seconds` assertions in that helper fail when the wrong mock is used
- **Risk**: The ADR edit is read as a decision change → **Mitigation**: Only Implementation Notes and References lines change; `check_adr_preservation.py` and `check_adr_structure.py` verify
- **Risk**: Fail-closed behavior regresses if the wrap loses the broad except → **Mitigation**: `create()` keeps the identical `try`/`except Exception` and message; the config-error tests pin it

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Split `AgentContext.__init__` and add `create()`; switch `repl.py` | Completed | — | 20261215-115216 | REQ-001..003 |
| 2 | Repoint and extend the four test files | Completed | — | 20261215-115216 | REQ-001, REQ-002, REQ-004 |
| 3 | Update the ADR lines and regenerate the reference | Completed | — | 20261215-115659 | REQ-005 |
| 4 | Validate, run the full suite, hand off deploy | Completed | — | — | REQ-001..005; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-191432_01_scripts_agent_context.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261214-191432_02_scripts_agent_repl.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261214-191432_05_tests_agent_test_startup.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261214-191432_07_docs_10_adr_adr_02_01_002_platform-config-isolation.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261214-191432_08_docs_23_agent_agent_13_reference-api-generated.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-092813_startuprev007_context-config-io-extraction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261214-175236
- **Evidence revision**: b36d524a6d3a25928db8fa73336405767b7546ef
- **Related target files**: `scripts/agent/context.py`, `scripts/agent/repl.py`, `tests/agent/test_context.py`, `tests/agent/test_repl.py`, `tests/agent/test_startup.py`, `tests/agent/test_startup_config_error.py`, `docs/10_adr/adr_02_01_002_platform-config-isolation.md`, `docs/23_agent/agent_13_reference-api-generated.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` row 2, `Acceptance Criteria` row 1 | `scripts/agent/context.py` | 1 | AC-1, AC-2 | `tests/agent/test_context.py`, `tests/agent/test_startup_config_error.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` rows 1, 4 and `Constraints` row 1 | `scripts/agent/context.py` | 1 | AC-1, AC-2 | `tests/agent/test_context.py`, `tests/agent/test_startup_config_error.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` row 3, `Constraints` row 2; single site `repl.py:80` | `scripts/agent/repl.py` | 1 | AC-3 | `tests/agent/test_repl.py` | Confirmed by repository evidence |
| REQ-004 | Issue `Testing Expectations`; Step 2 found `tests/agent/test_repl.py:902` and dropped `test_config_permission_cross_server.py` | `tests/agent/test_context.py` | 2 | AC-4 | N/A | Derived from confirmed evidence |
| REQ-004 | Issue `Testing Expectations`; Step 2 found `tests/agent/test_repl.py:902` and dropped `test_config_permission_cross_server.py` | `tests/agent/test_repl.py` | 2 | AC-4 | N/A | Derived from confirmed evidence |
| REQ-004 | Issue `Testing Expectations`; Step 2 found `tests/agent/test_repl.py:902` and dropped `test_config_permission_cross_server.py` | `tests/agent/test_startup.py` | 2 | AC-4 | N/A | Derived from confirmed evidence |
| REQ-004 | Issue `Testing Expectations`; Step 2 found `tests/agent/test_repl.py:902` and dropped `test_config_permission_cross_server.py` | `tests/agent/test_startup_config_error.py` | 2 | AC-4 | N/A | Derived from confirmed evidence |
| REQ-005 | Issue `Documentation Impact`; Step 2 found the quoting statements in the ADR, not in `agent_08_01` | `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | 3 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Issue `Documentation Impact`; Step 2 found the quoting statements in the ADR, not in `agent_08_01` | `docs/23_agent/agent_13_reference-api-generated.md` | 3 | AC-5 | N/A | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-191432 -->
