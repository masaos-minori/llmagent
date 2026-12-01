## Goal
Hold the active Repository Context snapshot and expose its aggregate state to the turn and the
diagnostics path (REQ-002, REQ-003; Decision D1: `AgentContext` gains one held snapshot reference).

## Scope
- Add one additive optional reference to `AppServices` (`scripts/agent/context.py:338`), defaulted to
  `None`, and one read-only accessor on `AgentContext` (`scripts/agent/context.py:404`).
- No constructor signature change, no change to the required-services invariant loop, no factory change.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The snapshot is populated on first use by row 26, so this module never builds a candidate itself; the
  reference stays `None` until the first turn (Decision D3, Initial state).
- `scripts/agent/factory.py` and the `startup_*` modules stay reference files (owner decision of
  2026-12-01); the optional field defaults to `None`, so no wiring code changes.

## Design decisions
- The accessor is read-only: a turn reads the snapshot without mutating it, and an in-progress turn keeps
  the reference it started with, so a swap during a turn does not change that turn's injected content
  (Decision D3).
- Aggregate state is exposed as counters only (source count, aggregate size, candidate count, selected
  count, exclusion reasons) for rows 14 to 16; content is not exposed.

## Alternatives considered
- A constructor parameter for the snapshot. Rejected by Decision D1's no-signature-change rule: the file
  is imported by 15 `scripts/` files, and the snapshot has no value until the first turn builds it.

## Implementation
### Target file
`scripts/agent/context.py`

### Procedure
1. Add an optional `repository_context` reference to `AppServices` (`scripts/agent/context.py:338`) with a
   `None` default, outside the required-services invariant loop.
2. Add a read-only accessor on `AgentContext` (`scripts/agent/context.py:404`) returning the held
   reference, returning `None` before the first turn.
3. Expose the aggregate counters through the accessor for the diagnostics rows; no content access.
   - Correction (Step 3a, 2026-12-01): the accessor returns the held snapshot object itself, because the
     selection path (rows 11 and 26) reads section content through the same accessor; "no content access"
     is read as a consumer rule, not a return-shape rule — the diagnostics rows (14 to 16) read only the
     counter fields, and nothing in this module prints content. The accessor also returns `None` when
     `services` is not yet initialized, so it never raises before `build_agent_context()`.

### Method
- Follow the existing additive-optional pattern in this module (the `diagnostics` field at
  `scripts/agent/context.py:404` region is wired later than construction, the same shape as this field),
  so the diff stays inside the module's existing service-holder style.
- Confirmed (Step 3a, 2026-12-01): the type is imported inside the existing `if TYPE_CHECKING:` block
  (`scripts/agent/context.py:42`), the module's convention for agent-layer types, so no runtime import
  cycle is added; the annotation resolves under `from __future__ import annotations`.

### Details
- Module size stays under the 24576 B gate (19767 B now).
- The accessor must not raise when the reference is `None`; callers branch on `None` like the memory
  service path does.

## Compatibility considerations
- 15 `scripts/` files import `AgentContext`; the change is additive, so no consumer changes.
- `tests/agent/test_context.py` and `tests/agent/test_context_append_message.py` are the covering test
  rows; neither is this row's companion (both are named by this row only, and they assert existing
  behavior that must keep passing).

## Security considerations
- The accessor exposes counters only; no diagnostic path through this module prints source content or an
  unsafe path (`skills/DESIGN.md` No secrets in output).

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/test_context.py tests/agent/test_context_append_message.py -v` (Validation
  plan row 7 full suite; the plan names these files in row 10's Related Tests).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- Before the first turn the accessor returns `None`; after row 26 builds the snapshot, a turn holds its
  own reference and a later swap does not change that turn's content; aggregate counters are readable by
  rows 14 to 16.

## Out of Scope
- Candidate building and swapping (row 9), first-use population (row 26), selection and framing (rows 11
  and 12).
- Any `docs/*.md` change (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the optional reference and the read-only accessor | Completed | 20261201-152142 | 20261201-152142 | optional AppServices param + read-only AgentContext accessor; TYPE_CHECKING import; accessor returns None before services |
| 2 | Tests: covered by `tests/agent/test_context.py` and `tests/agent/test_context_append_message.py` | Completed | 20261201-152142 | 20261201-152142 | targeted run 38 passed 1 skipped; asserting existing behavior kept passing per procedure |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261201-180642 | fast gates pass except the stale-manifest gate; full sequence at batch end Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | — | — | N/A: no docs/ row in this Plan (amem009 owns it) |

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/context.py`
