## Goal

Make `undo_last_turn` async, route the ambiguous-match reload through the validated `replace_history` seam (REQ-001), and place the `stat_turns` decrement on a shared success tail so every successful undo outcome decrements exactly once (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 1 of `plans/20261221-104349_sessrev003_undo-ambiguous-path-parity.md`. One file is modified: this module. Companion test file covered per `### Companion test files`.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): ambiguous branch `scripts/agent/services/undo_service.py:110-133` with raw assignment `:126` and early return `:133` before the decrement `:135`; clean cut `:134`; blocked returns `:105,108`; `UndoReloadError` raise `:125` — all confirmed.
- Citation-checker findings classified by manual read in this cycle (content correct, symbol association is a prose artifact): `scripts/agent/commands/registry.py:77-84` reported `absent` under symbol `stat_turns` — lines 77-84 are the fail-fast `is_coro`/`is_async` validation as claimed; `scripts/agent/services/undo_service.py:134` reported `absent` under symbol `replace_history` — line 134 is the clean-path slicing line cited by UNK-01 as claimed.
- UNK-01 (Needs confirmation, non-blocking, recommended proposal: leave the clean-path slicing out — re-validating already-validated in-memory rows through the seam is redundant and the issue only requires the reload branch): recorded here; pending the owner.
- `ctx.conv` in production is always a real `ConversationState` (Plan Assumption); no duck-typing fallback needed.

## Design decisions

- Use `await ctx.conv.replace_history(remaining)` (lock-held + per-row untrusted-restore validation, `scripts/agent/context.py:186-199`) at the actual write site, completing the histlock001 pattern.
- One shared success tail after the branch split holds the decrement; both outcomes reach it with non-empty `deleted_rows`; blocked returns and the `UndoReloadError` raise stay before it (REQ-002, REQ-004).
- The two identical `UndoResult(...)` constructions collapse into the shared tail without changing the returned values (Plan Design).

## Alternatives considered

- `session_restore._validated_history` scratch route (`scripts/agent/services/session_restore.py:170`): rejected by the Plan — it still ends in a raw live assignment in the caller; the seam puts validation and the lock discipline at the write site.

## Implementation
### Target file
`scripts/agent/services/undo_service.py`

### Procedure

- `undo_last_turn` becomes `async def` (REQ-003).
- In the ambiguous branch, replace `ctx.conv.history = remaining` (`:126`) with `await ctx.conv.replace_history(remaining)` (REQ-001).
- Move the `stat_turns` decrement (`:135`) to the shared success tail so the clean cut and the ambiguous reload each decrement exactly once; blocked outcomes and the `UndoReloadError` path do not decrement (REQ-002).
- DB-delete-first ordering, the `UndoReloadError` log-and-raise semantics, the `_undo_blocked` gate, and the clean-path slicing are unchanged (REQ-004).

### Method

Signature keyword change, one statement swap in the ambiguous branch, and one statement move; the decrement guard conditions come from the existing control flow (`deleted_rows` non-empty at `:107`, blocked returns `:105,108`).

### Details

- If seam validation ever strips a fetched row, the history can shrink and `undo_floor` could point past its end; per the Plan's floor instruction, report rather than bypass the seam (precedent clamp: `scripts/agent/services/session_restore.py:178`). DB rows are sanitized at write time, so a strip is not expected in practice.

### Companion test files
- `tests/agent/test_undo_db_memory_parity.py`
  - Procedure: convert the eight sync `undo_service.undo_last_turn(ctx)` call sites (`:114,143,157,193,246,267,272,299`) to the async API; replace the `SimpleNamespace` conv in the `_ctx` fixture (`:72-79`) with a real `ConversationState`; add `test_ambiguous_stat_parity_and_validated_seam` (new) asserting `stat_turns` decreased by exactly one, the seam was used (history equals the validated reload), and memory/DB parity holds (REQ-001, REQ-002, REQ-005).
  - Validation: `uv run pytest tests/agent/test_undo_db_memory_parity.py` — converted locks pass with identical assertions; blocked/reload-failure cases keep `stat_turns` unchanged (AC-1, AC-2, AC-3).

## Compatibility considerations

- The only production caller is `scripts/agent/commands/cmd_context.py:161`; its async conversion and the `/undo` `is_async` flag are separate target rows (plan Steps 1-2 land in the same change set, so the registry fail-fast stays satisfied).
- Existing clean/blocked/reload-failure undo tests keep their assertions after conversion (REQ-005).

## Security considerations

- N/A: no trust boundary or config change; the seam itself is the validation boundary.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Module tests (converted + new case) | `uv run pytest tests/agent/test_undo_db_memory_parity.py` | New stat/seam assertions pass; existing parity assertions unchanged |
| Gates | `uv run python tools/run_validation_gates.py` | ruff and mypy report no finding |

## Completion criteria

- An ambiguous-undo test asserts the seam call and `stat_turns` decreased by exactly one; blocked and `UndoReloadError` paths leave `stat_turns` unchanged (REQ-001, REQ-002, AC-1, AC-2).

## Out of Scope

- The clean-path slicing move to the seam (UNK-01, out of this Plan); `undo_floor` mechanics; `_match_deleted_tail` tolerance rules; `cmd_context.py` and `command_defs_list.py` (separate rows); the generated reference row (separate row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the async signature, seam call, and shared decrement tail per Procedure (REQ-001, REQ-002, REQ-003, REQ-004) | Completed | 20261221-170130 | 20261221-170130 | Files changed: `scripts/agent/services/undo_service.py` (`undo_last_turn` → `async def`; ambiguous branch: `await ctx.conv.replace_history(remaining)`; the two `UndoResult` constructions collapsed into one shared success tail holding the `stat_turns` decrement). Blocked returns and the `UndoReloadError` raise return before the tail (REQ-004). Re-verified at HEAD `376b6c5e8`: branch `:110-133`, raw assignment `:126`, early return `:133`, decrement `:135`, blocked `:105,108`, raise `:125`, seam `context.py:186-199` — all accurate as cited. UNK-01 executed per the recorded recommended proposal (clean-path slicing left raw). |
| 3 | Convert the call sites and fixture per Companion test files (REQ-005) | Completed | 20261221-170130 | 20261221-170130 | Files changed: `tests/agent/test_undo_db_memory_parity.py` — 8 call sites converted to `await` and the 7 existing test methods made async (asyncio auto mode); `_ctx` fixture now builds a real `ConversationState`. All existing assertions unchanged; `stat_turns`-unchanged assertions added to the blocked and the two reload-failure cases per AC-2, and to the clean cut per REQ-002. |
| 4 | Add the new stat-parity/seam case per Companion test files (REQ-001, REQ-002, REQ-005) | Completed | 20261221-170130 | 20261221-170130 | New case `TestUndoStatParityAndSeam::test_ambiguous_stat_parity_and_validated_seam`: spies `ConversationState.replace_history` with `AsyncMock(wraps=…)` so the observed call is the real write, asserts the seam was called once, `stat_turns` decreased by exactly one, and memory equals the validated reload / DB parity. Red-first verified against the pre-row-1 service (`git stash`): seam not called and `stat_turns` unchanged (also confirmed by an ad-hoc run on the pre-change module). Green after. |
| 5 | Run the validation sequence including this document's gates (AC-6) | Completed | 20261221-170130 | 20261221-170130 | Gates fast mode Pass (module size, mock patch targets, docstrings, metadata field policy, ADR checks, test taxonomy, ruff format/check), except `generate_reference_table.py --check`, which reports drift on the `undo_last_turn` signature row until plan row 6 (procedure document 06) regenerates the guarded block — same change set, recorded not bypassed. File 8 passed. Full suite runs once at the plan-batch end. Note: `tests/agent` is outside the mypy `files` scope (`pyproject.toml` `[tool.mypy]`); the file's pre-existing `SimpleNamespace`/`AgentContext` findings are unchanged (13 vs 19 baseline, all conversion-related ones resolved). Plan-batch end full suite (20261221-172733): 20278 passed / 1 skipped; the only failure `tests/agent/test_turn_persistence.py::TestOffloadedWrites::test_locked_write_does_not_stall_event_loop` is timing-bound and passed 3/3 isolated — classified flaky, not caused by this change set; diff-cover 100% (0 missed of 6 changed lines). The first batch-end run additionally failed `tests/agent/test_history_compression_consistency.py:528,547` (unawaited service calls outside the frozen target table); fixed by adding `await` at those two sites, recorded in the plan Step 3 note. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: `issues/20261221-012933_sessrev003_undo-ambiguous-path-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-104349_sessrev003_undo-ambiguous-path-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-151143
- **Related target files**: `scripts/agent/services/undo_service.py`, `tests/agent/test_undo_db_memory_parity.py`
