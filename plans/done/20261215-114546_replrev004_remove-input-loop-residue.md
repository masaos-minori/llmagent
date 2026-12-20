## Goal
- Remove two pieces of dead code from `scripts/agent/repl_input_loop.py`: the unused module constant `_REPL_RESERVED_COMMANDS` and the unused `loop` parameter of `_read_input` together with the `get_running_loop()` call that feeds it, and repoint the eight test call sites.

## Priority
Low

## Scope
- **In-Scope**: delete the constant; change `_read_input` to take no argument; update the caller in `_repl_loop`; update the eight test calls and delete the test-local `loop` variables that become unused.
- **Out-of-Scope**: the live reserved-command owner `repl.py`, the copy in `tools/check_docs_consistency.py`, any change to the shutdown race logic of `_read_input`, `_repl_loop` control flow, and the other replrev Issues.
- **Dependencies**: N/A: none. Sequencing-only: the reserved-command single-sourcing Plan also touches reserved-command handling, and the Plans for the memory wiring, the budget stage, and the pass-through initializers edit `tests/agent/test_repl.py` or `repl_input_loop.py`; land one at a time and rebase.

## Background
`scripts/agent/repl_input_loop.py:35` defines `_REPL_RESERVED_COMMANDS` and nothing in the file reads it; the live copy is `scripts/agent/repl.py:45`. `_read_input(self, loop)` at `:208` never reads `loop`; `_repl_loop` fetches it at `:426` and passes it at `:434`.

## Problem
Both are residue of earlier refactors. Verification against the tree confirmed the Issue and found one fact it does not state: in `tests/agent/test_repl.py` the `_read_input` call sites at `:776,793,803,813,825,848,870,882` are fed by test-local variables defined at `:769,784,802,812,822,842,861,880`; once the argument is removed, seven of them (`:769,784,802,812,822,861,880`) have no other use and ruff F841 would fail, so they must be deleted with the call-site change. The variable at `:842` stays because the same test patches `loop.run_in_executor` (`:846`) to prove the executor is never used. A second finding: `asyncio` stays imported in `repl_input_loop.py` (used by `ensure_future` and annotations).

## Reason for Change
The constant suggests the input loop enforces the reserved-command boundary, which it does not, and the parameter suggests a needed event-loop handle.

## Implementation Intent
Delete the constant, drop the parameter and the `get_running_loop()` call, repoint the callers, and delete the dead test-local variables, keeping the one used by the executor spy. The race logic is not touched.

## Requirements
- `REQ-001`: Delete `_REPL_RESERVED_COMMANDS` from `repl_input_loop.py`, leaving the `repl.py` definition untouched.
- `REQ-002`: Change `_read_input` to `async def _read_input(self) -> str | None`, delete `loop = asyncio.get_running_loop()` in `_repl_loop`, and call `await self._read_input()`; the race behavior is unchanged.
- `REQ-003`: Repoint the eight test call sites to the new signature, delete the test-local `loop` variables that become unused, keep the one used by `patch.object(loop, "run_in_executor")`, and leave all assertions and the node count unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/test_repl.py` | Modify | Update the eight `_read_input` calls and drop the unused locals | REQ-003; AC-3 | `tests/agent/test_repl.py:769-882` (checked in Step 2) | itself | Verified |
| `scripts/agent/repl_input_loop.py` | Modify | Delete the constant and the parameter; update the caller | REQ-001, REQ-002; AC-1, AC-2 | `scripts/agent/repl_input_loop.py:35,208,426,434` (checked in Step 2) | `tests/agent/test_repl.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/repl.py` | Live owner of `_REPL_RESERVED_COMMANDS` at `:45`; must stay untouched | REQ-001 |
| `tools/check_docs_consistency.py` | Separate copy at `:224`; out of scope | REQ-001 |

## Acceptance Criteria
- AC-1: `rg -n "_REPL_RESERVED_COMMANDS|get_running_loop" scripts/agent/repl_input_loop.py` returns no match (REQ-001, REQ-002).
- AC-2: `rg -n "_read_input\(" scripts/agent` shows only the definition and the argument-free call (REQ-002).
- AC-3: `uv run pytest tests/agent/test_repl.py -q` passes with the same node count as before the change and `uv run ruff check tests/agent/test_repl.py` reports no F841 (REQ-003).
- AC-4: `uv run ruff check scripts tests`, `uv run mypy --no-namespace-packages scripts/agent/repl_input_loop.py`, and `PYTHONPATH=scripts uv run lint-imports` pass (REQ-002).

## Tests
- Run `tests/agent/test_repl.py` before and after and compare node counts and outcomes (REQ-003).
- The SIGTERM race and no-executor tests keep their assertions unchanged (REQ-003).

## Documentation Impact
None required (REQ-002): `rg` over `docs registry tools skills rules` finds no mention of the `_read_input` signature; the generated reference carries no private method signature.

## Assumptions
- Removing the parameter is behavior-neutral because the body never reads it (checked against the whole method).
- Overlap with the other Plans that edit `tests/agent/test_repl.py` or `repl_input_loop.py` is sequencing only; the hunks are disjoint.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: no unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/test_repl.py` | Modify | Medium | 11 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/repl_input_loop.py` | Modify | High | 5 | High (100% single author) | not applicable (rsynced) |

## Design
Path A (two targets; a signature change with test repointing).

Architecture: no import change; `lint-imports` stays at 10 kept, 0 broken. Dependency graph: `rg -n "_read_input" scripts tests docs registry tools` lists the definition, one caller, eight test calls, four method patches (unaffected, they replace the method), and docstring mentions. Consumer scan (signature change of a private method): every call site is covered by a row.

Predictable fallout check: generated blocks, pinned counts, module size, skill size, and tool inventory are not affected; `repl_input_loop.py` shrinks by three lines.

Validation quality baseline (HEAD `655b82704`): `ruff` clean for both files; no pinned test counts. diff-cover: the changed production lines are deletions and one call, covered by the existing race tests; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Production change**
   - [ ] Delete the constant, drop the parameter, drop `get_running_loop()`, and call `_read_input()` (REQ-001, REQ-002; `scripts/agent/repl_input_loop.py`)
2. **Phase 2: Test change**
   - [ ] Repoint the eight calls and delete the unused locals; keep the executor-spy variable (REQ-003; `tests/agent/test_repl.py`)
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the validation plan; the change is rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-001, REQ-002, REQ-003; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_repl.py` | Unit | `uv run pytest tests/agent/test_repl.py -q` | Pass; same node count |
| `scripts/`, `tests/` | Static and contract | `uv run ruff check scripts tests`; `uv run mypy --no-namespace-packages scripts/agent/repl_input_loop.py`; `PYTHONPATH=scripts uv run lint-imports` | Clean; 10 kept, 0 broken |
| repository | Claim sweep | `rg -n "_REPL_RESERVED_COMMANDS|get_running_loop" scripts/agent/repl_input_loop.py` | No match |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: a leftover test-local `loop` variable fails ruff F841 → **Mitigation**: delete all but the executor-spy variable and run ruff on the test file.
- **Risk**: the four `_read_input` method patches hide a signature mismatch → **Mitigation**: they replace the method wholesale and are unaffected; the eight direct calls are repointed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: production change (row 2) | Completed | — | 20261215-172923 |  |
| 2 | Phase 2: test change (row 1) | Completed | — | 20261215-172923 |  |
| 3 | Phase 3: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-120630_02_scripts_agent_repl_input_loop.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-102122_replrev004_remove-input-loop-residue.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-114546
- **Evidence revision**: 655b8270437508799f4c3d4de5b6ca05b32c9cfb
- **Related target files**: `tests/agent/test_repl.py`, `scripts/agent/repl_input_loop.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Issue Required Changes; Step 2 found the unused locals | `tests/agent/test_repl.py` | 2 | AC-3 | `tests/agent/test_repl.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes | `scripts/agent/repl_input_loop.py` | 1 | AC-1, AC-2 | `tests/agent/test_repl.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes and Constraints | `scripts/agent/repl_input_loop.py` | 1 | AC-1, AC-2 | `tests/agent/test_repl.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-120630 -->
