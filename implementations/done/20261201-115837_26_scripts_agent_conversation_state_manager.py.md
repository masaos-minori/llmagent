## Goal
Give REQ-003 selection a caller: run the package public API for the active turn and append the framed
reference block through the existing injection path (amendment row, 2026-12-01; `handle_memory_injection`
is the only turn-injection path in the current source).

## Scope
- Modify `handle_memory_injection` (`scripts/agent/conversation_state_manager.py:133`) so it calls the
  package public API and appends the framed block.
- Build the initial snapshot on first use in this method (lazy load); no `scripts/agent/factory.py` or
  `startup_*` change (Decision D1, owner decision of 2026-12-01).
- No change to `scripts/agent/message_schema.py`: the existing `memory_injection` trusted source and the
  `_memory_injected` ephemeral key are reused (owner decision of 2026-12-01, Step 3a G4).
**Release unit**: N/A: not part of a release unit

## Assumptions
- The framed block is appended after the memory block inside the same injection step, so the existing
  per-turn ephemeral clear (`scripts/agent/workflow_engine_adapter.py:338`, which clears before injection)
  covers both blocks and no injected content accumulates in history.
- The existing `except Exception` shape in this method keeps the turn running when injection fails; a
  rejected or unsafe candidate produces no block rather than an exception, so no new error path is added.
- The snapshot reference is read through row 10's accessor; this module never builds a candidate when the
  section is disabled, and it appends nothing when the selection is empty.

## Design decisions
- This row is the only caller of the package: selection and framing are reached through the public API
  (row 8), so the role decision stays inside the framing module and this module passes the same role shape
  the memory path already uses (`source="memory_injection"`, `_memory_injected`).
- First use builds the snapshot here, which keeps Decision D1's no-signature-change rule for
  `AppServices` (row 10) and keeps the package out of factory wiring.
- Authority preference and the token budget are applied by the selector before this module appends, so the
  caller does not decide which sections reach the turn.

## Alternatives considered
- Wiring a new caller in a startup or factory module. Rejected by Decision D1 and the plan's Assumptions:
  the snapshot has no value until a turn runs, and `factory.py` stays a reference file.

## Implementation
### Target file
`scripts/agent/conversation_state_manager.py`

### Procedure
1. In `handle_memory_injection` (`scripts/agent/conversation_state_manager.py:133`), after the existing
   memory block, read the active snapshot through the row 10 accessor.
   - Correction (Step 3a, 2026-12-01, owner decision): the step is its own failure boundary, not the memory one.
     The existing `except Exception` sets `ctx.conv.memory_disabled`, so a repository failure inside it would
     mark the memory service degraded and change the behavior `tests/agent/test_memory_injection_recovery.py`
     pins. The step is the private helper `_inject_repository_reference`, called at the end of
     `handle_memory_injection`, and it logs at debug without touching the memory flags.
2. On first use, build the initial snapshot through the package public API (row 9) before selecting.
3. Select entries for the turn through the package public API (row 11), then frame the selected entries
   through the framing entry point (row 12).
   - Correction (Step 3a, 2026-12-01, owner decision): the per-turn token budget the selector needs is not
     defined by this procedure, and final-payload budgeting belongs to amem007, so the caller passes
     `ctx.cfg.llm.context_token_limit`. A 0 is not configured, so the selector is not called and nothing is
     appended.
   - Correction (Step 3a, 2026-12-01): the store assignment is part of this step. The counters the diagnostics
     rows read exist only on the copy `select` returns, so the caller assigns that copy to
     `ctx.services_required.repository_context`; the held reference is untouched (Decision D3). Without the
     assignment, `/stats` and `/debug verbose` would always report zero for the selection counters.
4. Append the framed block with `ctx.conv.append_message(..., source="memory_injection")` and the
   `_memory_injected` ephemeral key, the same shape as the existing memory block.
   - Note (2026-12-01): the role is the one the memory block already uses (`system`), which is what "the same
     shape" means here; instruction isolation is the framing boundary's, not the role's, and the framed output
     carries no role marker of its own (row 12).
5. Append nothing when the section is disabled, the candidate is rejected, or the selection is empty.

### Method
- Keep the existing try/except boundary in this method so an unsafe candidate cannot block the turn; the
  new call is one step inside that boundary, not a new handler.
  - Correction (Step 3a, 2026-12-01): replaced by the correction under Procedure step 1. The turn is not
    blocked; the boundary is narrower so the memory degraded state is not reached by a repository failure.
- Import the package as `agent.repository_context` (row 8), not an internal module.

### Details
- Module size stays under the 24576 B gate (9704 B now).
- No change to the message dict keys beyond reusing `_memory_injected`; no new source name.

## Compatibility considerations
- One caller reaches this method: `scripts/agent/workflow_engine_adapter.py:338`. The existing tests
  `tests/agent/test_memory_injection_recovery.py` must keep passing unchanged.
- Blast radius is Medium per the plan's Change-impact table (1 caller, 5 commits, single author).

## Security considerations
- Repository text enters the turn only as a framed, escaped reference block; it is never a System or
  Developer instruction (REQ-003, Decision D4).
- Injected content is ephemeral and is not stored in conversation history (Decision D4).

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/test_conversation_state_manager.py tests/agent/test_memory_injection_recovery.py -v`
  (row 26's Related Tests; the companion row 27 adds the active-turn injection and history
  non-accumulation cases).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- A turn receives the framed block when sources are configured and safe; no injected content remains in
  history on the next turn; the existing memory-injection recovery behavior is unchanged.

## Out of Scope
- Selection ranking (row 11), framing and escaping (row 12), snapshot ownership (rows 9 and 10),
  `scripts/agent/message_schema.py` (reference file).
- Any `docs/*.md` change (amem009).

### Companion test files
- `tests/agent/test_conversation_state_manager.py` (new at generation time; created by this cycle)
  - Correction (batch end, 2026-12-01): the `(new)` marker is dropped from this row now that the module exists,
    so `tools/detect_stale_references.py` reports no `new_target_exists` finding against an executed procedure.
  - Procedure: add the active-turn injection case and the history non-accumulation case for the caller
    path, asserting that the appended block carries the reused source and ephemeral key.
  - Validation: `uv run pytest tests/agent/test_conversation_state_manager.py -v` (Validation plan row 7).
  - Correction (Step 3a, 2026-12-01): row 27 has no generated procedure document, so the companion block in
    this document is what the cycle executed. The module has six cases: first-use build plus block append,
    counters recorded on the copy, history non-accumulation, disabled section, unconfigured budget, and a
    rejected candidate.
  - Correction (Step 3a, 2026-12-01): the source cannot be asserted directly, because `append_message` treats
    `source` as validation-only metadata and does not persist it (`scripts/agent/context.py:131`). The case
    asserts the ephemeral key surviving validation, which is only possible for the trusted `memory_injection`
    source. Fixtures are a stub ctx carrying the read-only accessor plus `tmp_path` files with
    `resolve_repo_root` patched, so no case reads the repository or the production state paths.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the package call and the framed-block append in `handle_memory_injection` | Completed | 2026-12-01T16:52:51+09:00 | 2026-12-01T16:52:51+09:00 | implemented as the private helper _inject_repository_reference, called at the end of handle_memory_injection with its own failure boundary, and the first-use build through the package public API. Decision D1 keeps no factory.py change. |
| 2 | Add or update tests per Validation plan (companion row 27) | Completed | 2026-12-01T16:52:51+09:00 | 2026-12-01T16:52:51+09:00 | tests/agent/test_conversation_state_manager.py created with six cases; targeted run 11 passed including the unchanged tests/agent/test_memory_injection_recovery.py. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261201-180642 | fast gates pass on both files (ruff check/format, module size, docstrings, test taxonomy, mock patch targets, comment length, workitem structure, importlinter 9 KEPT). The full sequence stays open until the batch-end run; the stale-manifest gate still needs the one regeneration for resolve_repo_root. Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | 2026-12-01T16:52:29+09:00 | 2026-12-01T16:52:38+09:00 | N/A: no docs/ row in this Plan (amem009 owns it). The gate results recorded here are recorded under step 3. |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/conversation_state_manager.py`, `tests/agent/test_conversation_state_manager.py`
