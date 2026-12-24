# Two branches of the dedup store resolution path are unpinned

## Priority
Medium

## Summary
Pin the WAL/SHM sidecar move and the identity-row generation read in
`scripts/shared/mcp_dedup.py::resolve_store`.

## Background
`resolve_store` (line 433) is the operator resolution for a lost, replaced, legacy, or drifted dedup
store: it validates the start state, reads the previous generation, archives the old file as
`<path>.corrupt-<ts>` (ADR-020 DD-09; ADR-008 records the rule's move in its 2026-11-24 change-log
entry), removes the installation marker, and stamps the new
generation into the recreated store. At HEAD `1ccb5881b` four pins exist in
`tests/shared/test_mcp_dedup_identity.py::TestOperatorResolution` — generation rollover with the
decision log, archiving the old file, refusal for a healthy store, and the removed-shape scan — plus
one in `tests/shared/test_execution_snapshot.py::TestDedupComponent::test_generation_rollover_flags_only_dedup`
(line 374). Re-measured at HEAD `af656c319` (2026-12-24): the four pins and the snapshot pin still
exist unchanged, both detectors still report no match, and coverage of `scripts/shared/mcp_dedup.py`
over the full `tests/shared` suite (91%) reports line `474-475` (identity-row read success) as never
executed and line `495` (sidecar `os.replace`) as executed only incidentally by
`tests/shared/test_execution_snapshot.py::test_generation_rollover_flags_only_dedup`, whose
lost-store fixture leaves hot `-wal`/`-shm` files that the move carries along with no assertion on
them. The same coverage run lists `460-464` (the no-store early return) as a third never-executed
branch, out of scope for this issue.

## Problem
Two branches inside the pinned function are never pinned by a test: the identity-row read is never
executed anywhere in `tests/shared`, and the sidecar move executes only as an unasserted side effect
of another test:
- The sidecar move. After archiving (`os.replace(resolved, archive)`, line 491), the function walks
  `("-wal", "-shm")` (line 492) and `os.replace`s each existing sidecar to `<archive><suffix>` (lines
  493-495). `rg -n "resolve_store" -A 14 tests/shared | rg -n "wal|shm"` reports no match, and
  `rg -n -F -e "-wal" tests/` and `rg -n -F -e "-shm" tests/` reach only the WAL-backup and
  production-isolation tests, never this function; the snapshot test reaches the branch only by
  accident, with no sidecar assertion. So a regression that drops or misdirects the
  sidecar move leaves a live WAL from the old store beside a freshly created generation.
- The identity-row generation read. When the store file exists, the function reads
  `SELECT generation FROM store_meta` before archiving (line 473) and falls back to the installation
  marker only when that read fails or returns nothing (lines 481-484). The rollover pin deletes the
  file first, so it exercises only the marker fallback, and the archive pin builds a legacy database
  without a `store_meta` table, so it exercises only the failure path. The branch that reads a real
  `store_meta.generation` and increments it (line 499) is untested.

## Reason for Change
Generation continuity is what makes a resolved store auditable: the wrong previous generation, or a
stale sidecar paired with a new store, changes what a later reader believes the store's history is.

## Implementation Intent
Add two pins to the existing `TestOperatorResolution` class, following the style of the four that
are already there: build a store that has a `store_meta` row with a generation, resolve it, and
assert the new generation is that value plus one; build a store with `-wal` and `-shm` files
present, resolve it, and assert the sidecars moved with the archive and are not left beside the new
store.

## Target Files or Areas
- `scripts/shared/mcp_dedup.py` (read only)
- `tests/shared/test_mcp_dedup_identity.py`

## Required Changes
- Add a pin for the identity-row generation read: a store whose `store_meta.generation` is `N`
  resolves to `N+1`, with the archive named `<path>.corrupt-<ts>`.
- Add a pin for the sidecar move: `-wal` and `-shm` files that exist before resolution exist next to
  the archive afterward and do not exist beside the new store.
- Keep both pins in the existing test class and reuse its helpers.

## Constraints
- The pins must create the sidecars through the store's own connection lifecycle or as explicit
  files, not by assuming SQLite creates them.
- Do not change the resolution sequence or the archive naming: ADR-020 DD-09 owns them.
- The `dedup_call_state.status` vocabulary row-state gap is owned by the call-state contract and is
  tracked at `implementations/done/20261211-012253_02_scripts_shared_mcp_dedup_schema.py.md`; this
  issue does not touch it.

## Acceptance Criteria
- `rg -n "resolve_store" -A 14 tests/shared | rg -n "wal|shm"` reports a match, or the new sidecar
  pin names the helper it uses.
- A pin asserts the generation increment comes from `store_meta`, and fails when the read is
  replaced by the marker fallback locally.
- `uv run pytest tests/shared -q` and the full filtered run pass.

## Testing Expectations
- Unit pins in `tests/shared/test_mcp_dedup_identity.py`, each verified by a local mutation.
- Full: `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and
  not repo_scan"`, then the section 7 coverage sequence for the `scripts/` change (the function's
  uncovered lines are the target).

## Documentation Impact
ADR-008 records the resolution decision; the pins confirm it rather than change it. Update the
module docstring only if a pin shows the documented sequence differs from the code.

## Out of Scope
- Changing the archive naming, the marker semantics, or the generation stamping.
- The `dedup_call_state` status vocabulary question.
- `tools/check_db_separation.py` changes proposed by
  `plans/done/20261224-101116_adrrev009_adr-matrix-consistency.md`.

## Dependencies
None.

## Unresolved Questions
- Is creating a real `-wal`/`-shm` pair deterministic enough for a pin, or must the test create the
  sidecar files explicitly? If explicitly, the pin documents that it simulates the sidecars.

## AI Implementation Instruction
Extend the existing `TestOperatorResolution` helpers rather than writing new scaffolding. Assert on
filesystem state after resolution. Do not weaken the four existing pins.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111440
- **Related target files**: `scripts/shared/mcp_dedup.py`, `tests/shared/test_mcp_dedup_identity.py`
