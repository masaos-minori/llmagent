## Goal
- Pin the two unpinned branches of `scripts/shared/mcp_dedup.py::resolve_store` — the identity-row
  generation read and the WAL/SHM sidecar move — with two new tests in
  `tests/shared/test_mcp_dedup_identity.py::TestOperatorResolution`, so a regression that drops or
  misdirects either branch fails the suite.

## Priority
Medium

## Scope
- **In-Scope**: two new test methods in the existing `TestOperatorResolution` class reusing its
  helpers; local mutation checks confirming each pin bites.
- **Out-of-Scope**: any change to `scripts/shared/mcp_dedup.py`; the never-executed no-store early
  return (`mcp_dedup.py:460-464`) noted in Background; the `dedup_call_state.status` row-state gap
  tracked by the completed schema implementation record.
- **Dependencies**: N/A: none

## Background
`resolve_store` (line 433) is the operator resolution for a lost, replaced, legacy, or drifted dedup
store: it validates the start state, reads the previous generation, archives the old file as
`<path>.corrupt-<ts>` (ADR-020 DD-09; ADR-008 records the rule's move in its 2026-11-24 change-log
entry), removes the installation marker, and stamps the new
generation into the recreated store. At HEAD `1ccb5881b` four pins exist in
`tests/shared/test_mcp_dedup_identity.py::TestOperatorResolution` — generation rollover with the
decision log, archiving the old file, refusal for a healthy store, and the removed-shape scan — plus
one in `tests/shared/test_execution_snapshot.py::TestDedupComponent::test_generation_rollover_flags_only_dedup`
(line 374). Re-measured at HEAD `4274f4b49` (2026-12-24): the four pins and the snapshot pin still
exist unchanged, both detectors still report no match, and coverage of `scripts/shared/mcp_dedup.py`
over the full `tests/shared` suite (91%) reports line `474-475` (identity-row read success) as never
executed and line `495` (sidecar `os.replace`) as executed only incidentally by
`tests/shared/test_execution_snapshot.py::test_generation_rollover_flags_only_dedup`, whose
lost-store fixture leaves hot `-wal`/`-shm` files that the move carries along with no assertion on
them. The same coverage run lists `460-464` (the no-store early return) as a third never-executed
branch, out of scope for this issue.

Verification update (20261225): at HEAD `f35b38f89` the two pins did not exist; both were added and mutation-checked (identity read replaced by `rec = None` fails the generation pin; empty sidecar loop fails the sidecar pin). The branch lines moved to about 482-485 after other edits; coverage of the target branches is complete, and the remaining missing `471-475` is the unrelated first_initialization branch. `tests/shared`: 2097 passed.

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
are already there: build a resolvable store whose `store_meta` row carries a generation, resolve it,
and assert the new generation is that value plus one; build a resolvable store with hot `-wal` and
`-shm` sidecars, resolve it, and assert the sidecars moved with the archive and are not left beside
the new store. Both fixture shapes were validated with throwaway probes at HEAD `4274f4b49` before
this Plan was written; no repository file was touched by the probes.

## Requirements
- `REQ-001`: A pin whose store file exists with `store_meta.generation = 7` (installation marker
  removed so the state is resolvable) resolves to generation 8 with a `<path>.corrupt-<ts>` archive,
  taking the identity-row read (`mcp_dedup.py:473-475`), not the marker fallback (`:481-484`).
- `REQ-002`: A pin whose resolvable store has hot `-wal` and `-shm` sidecars asserts that after
  `resolve_store` the sidecars exist next to the archive as `<archive>-wal`/`<archive>-shm` and not
  next to the new store (`mcp_dedup.py:492-495`).
- `REQ-003`: Both pins live in the existing `TestOperatorResolution` class and reuse its helpers
  (`_make_healthy`, `_marker`, `_store_meta`, `_stamp_generation` usage); `scripts/shared/mcp_dedup.py`
  is not modified.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/shared/test_mcp_dedup_identity.py` | Add two test methods to `TestOperatorResolution` (after line 274) covering the identity-row read and the sidecar move; reuse the module's existing helpers. | The two branches have no assertion anywhere in `tests/shared`; coverage at HEAD `4274f4b49` shows `474-475` never executed and `495` only incidentally reached (verified 2026-12-24) | REQ-001 to REQ-003; AC-1 to AC-4 | itself | new `test_resolution_reads_generation_from_store_meta`, `test_resolution_moves_wal_and_shm_sidecars` | Pending |

### Direct route details
- `tests/shared/test_mcp_dedup_identity.py`: location: two new defs inside `TestOperatorResolution`;
  method: build a healthy store, stamp generation 7 via `store._stamp_generation(7)` before closing,
  unlink the installation marker (`_marker(path).unlink()`) so the start state is resolvable; for the
  sidecar pin additionally hold an open `sqlite3.connect` writer that commits one
  `call_attempt_history` row (columns `key, attempt_number, owner_id, outcome, detail,
  recorded_epoch`) so hot `-wal`/`-shm` files persist through resolution; assert generation 8 via
  `_store_meta(path)`, the `dedup.sqlite.corrupt-*` glob, and the sidecar locations; validation: the
  `rg` detector in `AC-1`, the two mutation checks in `AC-2` and `AC-3`, and
  `uv run pytest tests/shared -q`.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_dedup.py` | Read-only: the pinned branch sequence (`resolve_store` at `:433`, identity read `:469-484`, archive and sidecar move `:486-495`, generation stamp `:499-504`). | REQ-001, REQ-002 |
| `tests/shared/test_execution_snapshot.py` | The incidentally covering test (`:374-386`) whose mechanism (lost-store fixture leaving hot sidecars) motivates the sidecar fixture; it stays unchanged. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-002`): `rg -n "resolve_store" -A 14 tests/shared | rg -n "wal|shm"` reports a match
  inside the new sidecar pin. Baseline: no match.
- `AC-2` (`REQ-001`): the generation pin fails when the identity read is locally replaced by the
  marker fallback (mutation: skip the `store_meta` read), and passes unchanged. Baseline: 4 pins in
  `TestOperatorResolution` pass.
- `AC-3` (`REQ-002`): the sidecar pin fails when the sidecar loop is locally deleted (mutation), and
  passes unchanged.
- `AC-4` (`REQ-001` to `REQ-003`): `uv run pytest tests/shared -q` and the full filtered suite pass;
  coverage of `scripts/shared/mcp_dedup.py` over `tests/shared` reports neither `474-475` nor `495`
  among its missing lines. Baseline: 2079 passed, coverage 91%.

## Tests
- `test_resolution_reads_generation_from_store_meta` (`REQ-001`): healthy store stamped at generation
  7, marker unlinked; after `resolve_store`, `_store_meta` reports generation 8 and the archive glob
  is non-empty. Verified by the `AC-2` mutation.
- `test_resolution_moves_wal_and_shm_sidecars` (`REQ-002`): same resolvable store plus an open writer
  connection with a committed `call_attempt_history` row; after `resolve_store` (before closing the
  writer), `<archive>-wal` and `<archive>-shm` exist and `resolved-wal`/`resolved-shm` do not.
  Verified by the `AC-3` mutation.

## Documentation Impact
N/A: no `docs/` change; the pins assert existing documented behavior (ADR-020 DD-09) that the docs
already state.

## Assumptions
- A store whose file exists but whose installation marker was removed is a resolvable start state
  (`resolve_store` proceeds rather than refusing); confirmed by a feasibility probe at HEAD
  `4274f4b49` and by the existing `test_marker_only_deletion_is_not_silently_healthy` classification.
- An open external writer connection keeps the `-wal`/`-shm` sidecars hot through `resolve_store`'s
  internal probe and identity-read connections (they are not last closes); confirmed by the probe,
  which observed the sidecars moving to `<archive>-wal`/`<archive>-shm` and no sidecar beside the new
  store.
- Stamping generation 7 with `_stamp_generation` (the same call `resolve_store` itself uses at `:502`)
  is an acceptable fixture action, mirroring the probe and the module's own usage.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the third never-executed branch (`mcp_dedup.py:460-464`, the no-store early return) should get a pin in this issue or a future one. | No maintainer statement; the issue names only the two branches. | Recommended and adopted: leave it out of scope here and record it in Background; a later issue can pin it. Owner may override. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/shared/test_mcp_dedup_identity.py` | two added test defs | test-only; no production path touched (`scripts/shared/mcp_dedup.py` is read-only here, churn 30d: 3 commits) | 1 commit | low: one test module, single class | none: no `scripts/` change |

## Design
1. Fixture shape (probe-verified at HEAD `4274f4b49`): healthy `DedupStore` + `_stamp_generation(7)`
   + marker unlink yields a resolvable store whose file exists, so `resolve_store` takes the
   identity-row read and reports `previous_generation=7 new_generation=8`. This is the only start
   state that exercises `:474-475`.
2. Sidecar fixture via the store's own connection lifecycle, not planted files: explicit
   `write_bytes` sidecars are consumed by `resolve_store`'s probe connection (SQLite discards an
   invalid WAL and deletes the sidecar on its close), so the pin holds an open writer connection
   instead. The probe confirmed the hot sidecars move to `<archive>-wal`/`<archive>-shm` with no
   sidecar beside the new store, and generation 8 stamped.
3. Assertions run before closing the writer: after the move, the writer's file handles point at the
   renamed inodes; closing it before the assertions would let its own close interact with the freshly
   recreated store path. The probe recorded sidecar state at both points.
4. Step 2 verification corrections to the Issue: the archive-naming rule is owned by ADR-020 DD-09
   (ADR-008 states "DD-22 is not used" and logs the move in its 2026-11-24 change entry); the Issue's
   "never taken by a test" claim was refined — coverage shows `495` is reached incidentally by the
   snapshot test without any assertion, and a third branch (`:460-464`) is also never executed
   (UNK-01). All line citations (`433`, `473`, `481-484`, `491-495`, `499`) were re-verified at HEAD
   `4274f4b49` unchanged.
5. No source change: the Plan adds assertions only; the resolution sequence and archive naming stay
   as ADR-020 DD-09 owns them.
6. Step 8b overlap judgment: `tests/shared/test_mcp_dedup_identity.py` is also targeted by the Frozen
   repo-scan-marker-normalization Plan, which adds one `pytest.mark.repo_scan` decorator line to
   `test_resolve_lost_store_and_touch_are_removed` (line 298) — a different class and def from the two
   new `TestOperatorResolution` methods (added after line 274). The edits touch disjoint regions and
   neither changes the other's assertions or fixtures, so the overlap is judged compatible with no
   ordering dependency; the new pins are tmp_path unit tests and stay unmarked (out of taudit001's
   repo-scan marker scope).

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [x] No preparation needed: helpers `_make_healthy`, `_marker`, `_store_meta` already exist and the
     fixture shape was probe-verified (REQ-003; `tests/shared/test_mcp_dedup_identity.py`)
2. **Phase 2: Core Logic Implementation**
   - [x] Add `test_resolution_reads_generation_from_store_meta` to `TestOperatorResolution` per the
     Direct route details and run the `AC-2` mutation (REQ-001; `tests/shared/test_mcp_dedup_identity.py`)
   - [x] Add `test_resolution_moves_wal_and_shm_sidecars` per the Direct route details and run the
     `AC-3` mutation (REQ-002; `tests/shared/test_mcp_dedup_identity.py`)
3. **Phase 3: Deployment & Verification**
   - [x] Run `uv run pytest tests/shared -q`, the coverage check in `AC-4`, and the standard validation
       gates (`run_validation_gates.py`); no deploy.sh or script changes exist to validate (REQ-001 to
       REQ-003; `tests/shared/test_mcp_dedup_identity.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/shared/test_mcp_dedup_identity.py` | Unit | `uv run pytest tests/shared/test_mcp_dedup_identity.py -q` | 21 passed (19 + 2 new) | 19 passed |
| `scripts/shared/mcp_dedup.py` | Coverage of the pinned branches | `uv run coverage run -m pytest tests/shared -q && uv run coverage report --include='*mcp_dedup.py'` | `474-475` and `495` no longer in the Missing list | 91%, Missing includes `474-475`; `495` only incidentally covered |
| `tests/shared` | Suite | `uv run pytest tests/shared -q` | all pass, 2 new tests collected | 2079 passed |
| Detector | Static search | `rg -n "resolve_store" -A 14 tests/shared \| rg -n "wal\|shm"` | match in the new sidecar pin | no match |
| `scripts/shared/mcp_dedup.py` | Mutation bites | locally skip the identity read / delete the sidecar loop, re-run the two pins | each pin fails; repo restored unchanged | 4 existing pins pass |
| diff-cover baseline (Step 5 record) | diff coverage floor for the implementation phase | `uv run diff-cover coverage.xml --compare-branch=HEAD` after the implementation run | new test lines covered; module diff coverage meets the toolchain threshold | module coverage 91% at plan time; no test-file lines changed yet |

## Risks
- **Risk**: the hot-sidecar fixture depends on SQLite WAL cleanup timing (last-close checkpoint), so a
  future `resolve_store` refactor that closes probes differently could change which sidecar exists at
  the loop. → **Mitigation**: assert on both directions (archive sidecars exist, new-store sidecars
  absent); the pin describes the contract, not the timing.
- **Risk**: the open writer's close after the assertions could touch the recreated store path. →
  **Mitigation**: the probe observed no sidecar beside the new store after resolution; the test closes
  the writer only after the assertions, and AC-4 re-runs the whole suite.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the identity-row and sidecar pins to `TestOperatorResolution` and run the mutations | Completed | 2026-12-25 | 2026-12-25 | two pins added; mutations fail as required |
| 2 | Run `tests/shared`, coverage, and gates | Completed | 2026-12-25 | 2026-12-25 | tests/shared 2097 passed; target branches covered |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-111440_dedup001_resolve-store-branch-pins.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-24
- **Evidence revision**: eb7c7e4d98b8e2332f85cbed82e84446e90814c8
- **Related target files**: `tests/shared/test_mcp_dedup_identity.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem bullet 2; `scripts/shared/mcp_dedup.py:473-475,499`; coverage Missing `474-475` | `tests/shared/test_mcp_dedup_identity.py` | Phase 2 step 1 | AC-2, AC-4 | Validation plan rows 1, 2, 5 | Explicit in issue |
| REQ-002 | Problem bullet 1; `scripts/shared/mcp_dedup.py:491-495`; incidentally-covered `495` | `tests/shared/test_mcp_dedup_identity.py` | Phase 2 step 2 | AC-1, AC-3, AC-4 | Validation plan rows 1, 2, 4, 5 | Explicit in issue |
| REQ-003 | Required Changes bullet 3 and Constraints | `tests/shared/test_mcp_dedup_identity.py` | Phase 1, Phase 2 steps 1-2 | AC-4 | Validation plan row 3 | Explicit in issue |
