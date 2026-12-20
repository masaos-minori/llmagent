## Goal
- Close the three type holes in the `/stats` collector in `scripts/agent/commands/cmd_config_stats.py`: delete the unchecked `_safe` helper in favor of the strict `_int_safe`, give `_get_rag_db_configured` a typed signature that matches what it reads, and remove the unreachable `ctx.stats is not None` guard, without changing any printed `/stats` line.

## Priority
Low

## Scope
- **In-Scope**: `_collect_stats` and the two module-level helpers in `cmd_config_stats.py`; two tests in `test_agent_cmd_config.py` that pin the strict helper's behavior through `/stats`.
- **Out-of-Scope**: the pass-through `__init__` and its `Any` import (the pass-through initializer Plan), `MaskedArgs`, caching the `agent.toml` load, moving `_get_rag_db_configured` to a service, `_cmd_stats` formatting, the `Hint:` wording, and `context_view.py`.
- **Dependencies**: N/A: no hard dependency. Sequencing-only: land after the pass-through initializer Plan (it deletes `__init__` and the `Any` import in this file) and after the memory-counters Plan (it rewrites the three `stat_memory_*` reads in `_collect_stats`), so this Plan touches only what remains; either order works with a rebase.

## Background
`cmd_config_stats.py` defines `_safe[T]` (returns `getattr` as `T`), uses it for nine reads in `_collect_stats` and `_int_safe` (from `agent.services.context_view`) for one; `_get_rag_db_configured(ctx)` has an untyped `ctx` it never reads; `latency` is built under `if ctx.stats is not None` although `ctx.stats` is dereferenced unconditionally above.

## Problem
Verification against the tree confirmed all three holes and corrected the Issue in five places that change the design. (1) No `_bool_safe` helper is needed: the only bool read, `stat_memory_circuit_open`, is a plain `bool` field of `RuntimeStats` (`scripts/agent/context.py:287`) and `ctx.stats` is never `None`, so a direct typed read matches its neighbors and keeps the `context_view.py` module untouched; this also means no unit test for a new helper. (2) The three `stat_memory_*` reads are being rewritten by the memory-counters Plan (the circuit and fallback fields are replaced by facade counters), so the Plan is written against both states: reads that still exist are converted, and none are re-added. (3) The `Any` import is not this Plan's: the pass-through initializer Plan deletes `_ConfigStatsMixin.__init__` and the import together, so this Plan must not touch line 15. (4) `docs` and `registry` do not mention `_safe`, `_get_rag_db_configured`, or `cmd_config_stats` at all (`rg` finds nothing), so the Issue's generated-reference regeneration does not apply; no document changes. (5) All five collaborator attributes `_safe` reads exist in production (`LLMClient.stat_reconnects`, `stat_heartbeat_timeouts`, `stat_parse_errors` at `scripts/shared/llm_client.py:78-81`; `HistoryManager.stat_compress_count`, `stat_fallback_truncate_count` at `scripts/agent/history.py:115-117`), so `/stats` does not crash today; the change is a tightening for mocks and a robustness gain for a missing attribute, not a production fix. `AppServices.llm` and `hist_mgr` are non-optional in production (`context.py:355-358`), so the helper's `None` default exists for test doubles; the Issue's default (keep the helper) is followed because the test fixtures set `llm` and `hist_mgr` to `None`.

## Reason for Change
`/stats` is the operator-facing report; values entering a typed view model should pass one strict check, and a signature should state what the function reads.

## Implementation Intent
Replace every remaining `_safe(...)` read of an int field with `_int_safe(...)`; read the bool field directly from `ctx.stats`; delete `_safe`; change `_get_rag_db_configured(ctx)` to `_get_rag_db_configured() -> bool` and drop the argument at the call site (the function reads no context; the Issue's `TYPE_CHECKING` alternative would keep an unused parameter); build `LatencySnapshot(data=ctx.stats.stat_latency)` unconditionally. `StatsViewModel` and every printed line stay unchanged.

## Requirements
- `REQ-001`: `_safe` is deleted and every int read in `_collect_stats` that used it goes through `_int_safe`; the bool read is a direct typed read of `ctx.stats`; no helper returns `getattr`'s `Any` as a typed value.
- `REQ-002`: `_get_rag_db_configured` takes no parameter, returns `bool`, keeps its lazy imports and `except (ValueError, RuntimeError)`, and its single call site passes no argument.
- `REQ-003`: The `ctx.stats is not None` conditional is removed and `latency` is always a `LatencySnapshot`; `StatsViewModel.latency` keeps its `LatencySnapshot | None` type.
- `REQ-004`: `/stats` output is byte-identical for production-typed contexts; the existing `/stats` tests pass unchanged and two added tests pin the strict helper behavior: a collaborator missing an attribute yields the default instead of raising, and a non-int attribute value yields the default.
- `REQ-005`: No `type: ignore` is added, the `Any` import and `__init__` are left to the pass-through initializer Plan, and no `StatsViewModel` field changes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Add two `/stats` tests for the strict helper | REQ-004; AC-3 | `tests/agent/commands/test_agent_cmd_config.py:88-210` (stub `_make_llm_svc`, `/stats` tests; checked in Step 2) | itself | Verified |
| `scripts/agent/commands/cmd_config_stats.py` | Modify | Delete `_safe`, type `_get_rag_db_configured`, drop the guard | REQ-001, REQ-002, REQ-003, REQ-005; AC-1, AC-2, AC-4 | `scripts/agent/commands/cmd_config_stats.py:19-37,59-82` (checked in Step 2) | `tests/agent/commands/test_agent_cmd_config.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/context_view.py` | Owner of `_int_safe` (`:24-38`); not edited, its callers stay green | REQ-001 |
| `scripts/agent/commands/models.py` | `StatsViewModel` and `LatencySnapshot`; unchanged | REQ-003 |
| `scripts/agent/context.py` | `RuntimeStats.stat_memory_circuit_open: bool` (`:287`) and `AppServices.llm`/`hist_mgr` types | REQ-001 |
| `scripts/shared/llm_client.py` | Defines `stat_reconnects`, `stat_heartbeat_timeouts`, `stat_parse_errors` | REQ-001 |
| `scripts/agent/history.py` | Defines `stat_compress_count`, `stat_fallback_truncate_count` | REQ-001 |

## Acceptance Criteria
- AC-1: `rg -n "def _safe|_safe\(" scripts/agent/commands/cmd_config_stats.py` shows only `_int_safe` uses and no `_safe` definition (REQ-001).
- AC-2: `_get_rag_db_configured` has no unannotated parameter and `rg -n "ctx.stats is not None" scripts/agent/commands/cmd_config_stats.py` returns no match (REQ-002, REQ-003).
- AC-3: `uv run pytest tests/agent/commands -q` passes with the existing `/stats` tests unchanged and the two new tests collected (REQ-004).
- AC-4: `uv run mypy --no-namespace-packages scripts/agent/commands` passes, `rg -n "type: ignore" scripts/agent/commands` shows no new suppression, and `uv run ruff check scripts tests` is clean (REQ-005).

## Tests
- Add a `/stats` test whose `llm` stub is a plain object without the four counters and whose `hist_mgr` lacks its two counters: `/stats` prints zeros and does not raise (REQ-004).
- Add a `/stats` test whose stub attributes are non-int values (`MagicMock`, a float): the printed values are 0 (REQ-004).
- Existing `/stats` tests, including the hint test that patches `db.config.build_db_config`, pass unchanged (REQ-002, REQ-004).

## Documentation Impact
None required (REQ-004): `rg` over `docs` and `registry` finds no mention of `_safe`, `_get_rag_db_configured`, or `cmd_config_stats`, so no generated reference lists these helpers and no document changes; the `/stats` output lines are unchanged.

## Assumptions
- Production values are plain `int` and `bool`, so swapping `_safe` for `_int_safe` changes no real output; the only behavior differences are for test doubles (non-int values) and a missing attribute (default instead of `AttributeError`).
- The direct bool read matches what `_safe(ctx.stats, "stat_memory_circuit_open", False)` returned for a real `RuntimeStats`; for a `MagicMock` stats object both return the mock, so mock-based tests are unaffected.
- If the memory-counters Plan lands first, the `stat_memory_*` reads no longer exist and only the five collaborator reads need converting.
- Overlap with the pass-through initializer and memory-counters Plans on `cmd_config_stats.py` is sequencing only; this Plan touches helper definitions and the remaining `_safe` reads.
- Overlap on `cmd_config_stats.py` with the pass-through initializer Plan and on `tests/agent/commands/test_agent_cmd_config.py` with the test-harness consolidation Plan was judged compatible in Step 8b: hunks are disjoint (the initializer Plan edits `__init__` and the import, the consolidation Plan edits the config-display test class and the memory-settings helper, this Plan adds two `/stats` tests); land one at a time and rebase.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the int reads should become plain typed accesses instead of `_int_safe` | Test fixtures set `llm` and `hist_mgr` to `None`, which a plain access would break | Left as the Issue's default: keep the strict helper | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_config_stats.py` | Modify | Medium | 4 | High (94% single author) | not applicable (rsynced) |

## Design
Path A (two targets; a helper and typing consolidation).

Architecture: no import-layer change; `cmd_config_stats.py` already imports `_int_safe` from `agent.services.context_view`; `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept, 0 broken. Dependency graph: `rg -n "_safe|_get_rag_db_configured" scripts tests` lists the helper, nine reads, the typed-function call site, and the `_int_safe` callers in `context_view.py`. Consumer scan (a private helper is deleted and a private signature changes): every consumer is in the target file.

Predictable fallout check: generated blocks, pinned counts, module size, skill size, and tool inventory are not affected.

Validation quality baseline (HEAD `655b82704`): `mypy --no-namespace-packages scripts/agent/commands` is clean; the existing `/stats` tests use stubs with explicit ints. diff-cover: changed lines are on the `/stats` path covered by existing tests plus the two new ones; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Tests first**
   - [ ] Add the two strict-helper `/stats` tests; the missing-attribute test fails against the current `_safe` and passes after Phase 2 (REQ-004; `tests/agent/commands/test_agent_cmd_config.py`)
2. **Phase 2: Production change**
   - [ ] Convert the reads, delete `_safe`, retype `_get_rag_db_configured`, remove the guard (REQ-001, REQ-002, REQ-003, REQ-005; `scripts/agent/commands/cmd_config_stats.py`)
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the validation plan; the change is rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/commands/` | Unit | `uv run pytest tests/agent/commands -q` | Pass; existing `/stats` tests unchanged |
| `scripts/`, `tests/` | Static and contract | `uv run ruff check scripts tests`; `uv run mypy --no-namespace-packages scripts/agent/commands`; `PYTHONPATH=scripts uv run lint-imports` | Clean; no new suppression |
| repository | Claim sweep | `rg -n "def _safe|ctx.stats is not None" scripts/agent/commands/cmd_config_stats.py` | No match |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: a test stub relied on `_safe` passing a mock through → **Mitigation**: the Issue's rule applies, fix the stub; the existing `/stats` tests use explicit ints and run in Phase 1 and Phase 3.
- **Risk**: the memory-counters Plan rewrites the same function concurrently → **Mitigation**: land one at a time; this Plan converts only reads that remain.
- **Risk**: dropping the `ctx` argument breaks a patch target → **Mitigation**: the test patches `db.config.build_db_config`, not the function.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: tests first (row 1) | Completed | — | 20261215-190148 |  |
| 2 | Phase 2: production change (row 2) | Completed | — | 20261215-190148 |  |
| 3 | Phase 3: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-121242_02_scripts_agent_commands_cmd_config_stats.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-102130_replrev012_close-stats-type-holes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-115739
- **Evidence revision**: 655b8270437508799f4c3d4de5b6ca05b32c9cfb
- **Related target files**: `tests/agent/commands/test_agent_cmd_config.py`, `scripts/agent/commands/cmd_config_stats.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-004 | Issue Constraints and Testing Expectations | `tests/agent/commands/test_agent_cmd_config.py` | 1 | AC-3 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; Step 2 checked the field types | `scripts/agent/commands/cmd_config_stats.py` | 2 | AC-1, AC-2, AC-4 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes and Constraints | `scripts/agent/commands/cmd_config_stats.py` | 2 | AC-1, AC-2, AC-4 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes | `scripts/agent/commands/cmd_config_stats.py` | 2 | AC-1, AC-2, AC-4 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-005 | Issue Constraints and Out of Scope | `scripts/agent/commands/cmd_config_stats.py` | 2 | AC-1, AC-2, AC-4 | `tests/agent/commands/test_agent_cmd_config.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-121242 -->
