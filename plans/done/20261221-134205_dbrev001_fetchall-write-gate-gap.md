## Goal
- Make `SQLiteHelper.fetchall` refuse and count write statements through the db write gate exactly like `execute` and `executemany`, so no write can escape the bounded-shutdown gate and its refused-write count while reads stay ungated.

## Priority
Medium

## Scope
- **In-Scope**: one gate call at the top of `fetchall` in `scripts/db/helper.py`; regression tests in `tests/db/test_write_gate.py`; one sentence update in `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` section 4.
- **Out-of-Scope**: `fetchall`'s `list[Any]` result boundary (landed under `implementations/done/20261217-192508_02_scripts_db_helper.py.md`). Gate state-machine design and the authorization context in `scripts/db/write_gate.py`. Whether `health_check` or `interrupt_when` need classification — they issue no caller-supplied statement.
- **Dependencies**: the landed cliplc004 bounded-shutdown machine (plan id `cliplc004`) built the gate this guard serves; its Execution Status row 1 still reads `In Progress` — recorded as UNK-02, not an ordering block (see Design). The landed cliplc004 helper procedure whose step 5 left `fetchall` ungated is reversed by this Plan; the owner decision is recorded in UNK-01.

## Background
`scripts/db/helper.py` gates every statement entry point: `execute` and `executemany` call `_ensure_statement_allowed(operation, sql)`, which consults `write_gate.is_write_statement` before any work; `executescript` is always gated; `commit` is gated when `conn.in_transaction` is true; `checkpoint`, `vacuum`, `_begin_transaction` and `open(write_mode=True)` are gated. `fetchall`'s body is `conn = self._require_conn(); return conn.execute(sql, params).fetchall()` with no classification. A read-only assumption about `fetchall` exists nowhere as an enforcement: no code check, no test, no lint rule.

## Problem
The bounded-shutdown contract counts every refused write so the shutdown report can show what was suppressed. A write issued through `fetchall` escapes both the refusal and the count; its transaction survives into the settle step, where an authorized `commit()` can make it durable after the write window is supposed to be closed. Adversarial verification confirmed the gap and narrowed the call-site claim: every `fetchall` call site in `scripts/` passes a read statement today (the `deleted_rows = db.fetchall(...)` case at `scripts/agent/session_message_repo.py:414` is a `SELECT` whose `DELETE` goes through the gated `execute`), so the defect is latent, not exercised.

## Reason for Change
`plans/done/20261124-095950_cliplc004_bounded-shutdown-machine.md` built the gate so shutdown-bound writes cannot slip past it uncounted; its landed helper procedure step 5 listed `fetchall` among read paths that "gain no check (REQ-006, REQ-008)" on the assumption its callers only read. That assumption needs enforcement, not restatement.

## Implementation Intent
Call `self._ensure_statement_allowed("fetchall", sql)` at the top of `fetchall`, mirroring `execute`: reads stay ungated because the classifier is write-only, so the documented "Reads are never gated" behavior is unchanged. Add gate-state regression tests in `tests/db/test_write_gate.py` (the Issue allows either test file; the refusal/count state tests already live there) and name `fetchall` in the doc's entry-point enumeration.

## Requirements
- `REQ-001`: A `DELETE`/`INSERT`/`UPDATE` passed to `fetchall` is refused with `WriteGateClosed` and counted whenever `execute` would refuse it, in both the `closing` and `closed` gate states; the exception is not caught inside the helper; statements the classifier cannot resolve stay fail-closed.
- `REQ-002`: Regression tests pin refusal and `refused_count` increment for a `fetchall` write in both shutdown states, and pin that a read through `fetchall` still succeeds when the gate is closed; the existing read-state test does not weaken.
- `REQ-003`: `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` section 4's gated-entry-point enumeration names `fetchall` on a write statement; section 4d's "Reads are never gated" statement remains true and unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/helper.py` | Modify: add a `_ensure_statement_allowed("fetchall", sql)` call at the top of `fetchall` | `fetchall` is the only statement entry point with no gate consultation | REQ-001 | `scripts/db/helper.py` `fetchall` body `conn = self._require_conn(); return conn.execute(sql, params).fetchall()` (`:609-621`) while `execute` gates at `:585` and `_ensure_statement_allowed` sits at `:195` (checked in Step 2) | `tests/db/test_write_gate.py` | Verified |
| `tests/db/test_write_gate.py` | Modify: add `fetchall` write-refusal and counter tests in the `closing` and `closed` states | The gate-state suite that refuses each gated entry point is this file | REQ-002 | `tests/db/test_write_gate.py` `test_fetchall_succeeds_when_closed` `:360` and `test_execute_of_a_write_is_refused` `:262` show the state fixtures the new tests reuse (checked in Step 2) | itself | Verified |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify: section 4 entry-point sentence names `fetchall` on a write statement | The documented enumeration must match the enforced behavior | REQ-003 | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` sentence "Every write entry point — `open(write_mode=True)`, `execute` and `executemany` on a write statement, `executescript`, `commit`, and the transaction helpers of 4c — consults the write gate" `:52` (checked in Step 2) | N/A: prose claim verified by `tools/check_docs_consistency.py --domain db` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/write_gate.py` | `is_write_statement`'s fail-closed posture and the refused-write counter must stay unchanged | REQ-001 |
| `tests/db/test_sqlite_helper.py` | The Issue lists it as an alternative test home; reading it confirms no helper-level test needs to move — gate-state tests belong to `tests/db/test_write_gate.py` | REQ-002 |

## Acceptance Criteria
- `AC-001` (REQ-001): the reproduction case — `fetchall("DELETE ... RETURNING id, v")` after `get_write_gate().close_now()` raises `WriteGateClosed`, `refused_count` increments, and nothing is committed without an authorized context.
- `AC-002` (REQ-002): `tests/db/test_write_gate.py` and `tests/db/test_sqlite_helper.py` are green, including the existing `test_fetchall_succeeds_when_closed` read assertion.
- `AC-003` (REQ-003): `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` section 4 names `fetchall` on a write statement, `tools/check_docs_consistency.py --domain db` reports no issues.

## Tests
- `T-001` (REQ-001, REQ-002): targeted pytest on `tests/db/test_write_gate.py` and `tests/db/test_sqlite_helper.py`; new cases assert refusal plus `refused_count` increment for a `fetchall` write in `closing` and in `closed`, and read success in `closed`. No full-suite run at step level (the implementation gates of `rules/toolchain.md` still run at the release gate).

## Documentation Impact
`docs/41_db/db_01_architecture_and_schema-overview-and-config.md` (the `docs/00_index.md` task row for the db helper and write gate): section 4's entry-point enumeration gains `fetchall` on a write statement; section 4d's "Reads are never gated" statement stays unchanged. Driven by REQ-003.

## Assumptions
- Every current `fetchall` call site passes a read statement only — verified by a `scripts/` scan; gating `fetchall` therefore changes the observable behavior of no existing caller.
- Reads stay ungated in every gate state (REQ-006 and REQ-008 of the cliplc004 machine are not modified); the classifier's fail-closed posture is unchanged.
- The owner's live instruction in the 2026-12-21 memo1 batch ("proceed with the recommended proposal") resolves the Issue's Needs-confirmation item toward gating `fetchall`; UNK-01 records the decision.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Gating `fetchall` reverses an explicit scoping line in the landed cliplc004 helper procedure step 5 ("read paths ... gain no check (REQ-006, REQ-008)"); is the reversal intended? | No owner decision recorded in the repository at Issue-filing time | Resolved this cycle by the owner's live instruction in the 2026-12-21 memo1 batch to proceed with the recommended proposal; the implementation procedure records the decision before editing `scripts/db/helper.py` | False |
| UNK-02 | The cliplc004 dependency Plan's Execution Status row 1 still reads `In Progress` — is the dependency open against this Plan? | Row 1 covers the budget/config phases; its own Notes mark R1 work complete, and row 1 changes no file in this Plan's targets nor the gate symbols (`is_write_statement`, `WriteGateClosed`, `refused_count`) this Plan's rows depend on — those landed with row 2 (`Completed`) | Confirm no cliplc004 row is reopened before implementation; no re-execution is needed for this Plan | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/helper.py` | Modify | Medium: shared by agent, rag, and mcp db users, but the guard fires only for write statements no current caller passes through `fetchall` | N/A | N/A | not applicable (rsynced) |
| `tests/db/test_write_gate.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Path A classification: 3 target files, no signature or public-interface change for existing callers (no caller passes a write through `fetchall` — verified), no schema change. Recorded in Step 3.
- Validation quality baseline (Step 5): the clean tree has no diff against master, so `diff-cover` measures no changed lines before implementation; the 90 percent threshold of `rules/toolchain.md` section 7 applies to this Plan's own diff. Suite baseline recorded 2026-12-21: 20210 passed, 1 skipped (filtered run per `rules/toolchain.md` section 7).
- Consumer scan (`tools/scan_change_consumers.py --seed fetchall`): candidates are test files that execute `scripts/db/helper.py` through testmon; guidance only, no other module is affected — every production `fetchall` call site passes a read.
- Predictable fallout check: module size — `scripts/db/helper.py` is 25660 B, under the 32768 B gate, no row in `tools/check_module_size_baseline.txt`, so no split row and no baseline move. Skill size — N/A: no covered instruction file gains text. Pinned counts — `tests/db/test_db_public_api.py` pins the public db API names; `fetchall` stays, only its gate behavior changes, so no count moves. Tool inventory — N/A: no tool added or removed. Generated blocks — `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` is a hand-written page, not a generated block.

## Implementation steps
1. **Phase 1: Gate `fetchall`**
   - [ ] Add `self._ensure_statement_allowed("fetchall", sql)` as the first statement of `fetchall`, mirroring `execute`; no other helper change (REQ-001; `scripts/db/helper.py`)
2. **Phase 2: Regression tests**
   - [ ] Add cases to `tests/db/test_write_gate.py`: a `fetchall` write is refused with `WriteGateClosed` and increments `refused_count` once in `closing`, once in `closed`, and a `fetchall` read still succeeds when closed (REQ-002; `tests/db/test_write_gate.py`)
3. **Phase 3: Documentation, verification, deploy hand-off**
   - [ ] Update `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` section 4's entry-point sentence to name `fetchall` on a write statement (REQ-003; `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`)
   - [ ] Run the targeted pytest pair and `tools/check_docs_consistency.py --domain db` (REQ-001, REQ-002, REQ-003; `tests/db/test_write_gate.py`, `tests/db/test_sqlite_helper.py`)
   - [ ] Deploy hand-off per `skills/deploy/SKILL.md`: `scripts/` changed, so deploy after the change is committed and pushed; deploying is the user's decision (approval gate) (REQ-001; `scripts/db/helper.py`)

### Release units
N/A: no release unit — each phase passes validation alone (Phase 1 breaks no existing test because no `fetchall` call site passes a write).

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/db/helper.py` | Unit | `uv run pytest tests/db/test_write_gate.py tests/db/test_sqlite_helper.py` | Green, including the new refusal/count cases |
| `tests/db/test_write_gate.py` | Unit | `uv run pytest tests/db/test_write_gate.py -q` | New `fetchall` cases pass; `test_fetchall_succeeds_when_closed` stays green |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Consistency check | `uv run python tools/check_docs_consistency.py --domain db`; `uv run python tools/check_docs_structure.py` | No issues |
| Whole change | Release gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: a future caller legitimately needs a write with `RETURNING` through `fetchall` → **Mitigation**: the classifier routes it through the gate and shutdown steps already own the `authorize` context; the refusal is counted and reported, not silent.
- **Risk**: the fail-closed classifier refuses an unresolvable statement through `fetchall` → **Mitigation**: identical posture to `execute`/`executemany`, documented in `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` section 4d.
- **Risk**: the cliplc004 Plan's stale `In Progress` row 1 hides reopened work overlapping this Plan's files → **Mitigation**: UNK-02; `tools/check_plan_target_overlaps.py --plan` ran at this Plan's freeze and the row touches no target here.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: gate `fetchall` in the helper | Completed | — | 20261221-220550 |  |
| 2 | Phase 2: `fetchall` refusal/count regression tests | Completed | — | 20261221-220550 |  |
| 3 | Phase 3: docs sentence, verification, deploy hand-off | Completed | — | 20261221-220550 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded during planning | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-200110_01_scripts_db_helper.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-200110_03_docs_41_db_db_01_architecture_and_schema-overview-and-config.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-055129_dbrev001_fetchall-write-gate-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-134205
- **Evidence revision**: c6320f48aa55e82ce527e69ca1f2461ca1ac8fdf
- **Related target files**: `scripts/db/helper.py`, `tests/db/test_write_gate.py`, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; `scripts/db/helper.py` `fetchall` `:609-621` | `scripts/db/helper.py` | 1, 3 | AC-001 | `tests/db/test_write_gate.py` | Explicit in issue |
| REQ-002 | Required Changes / Testing Expectations; `tests/db/test_write_gate.py` `:360` | `tests/db/test_write_gate.py` | 2, 3 | AC-002 | `tests/db/test_write_gate.py` | Explicit in issue |
| REQ-003 | Documentation Impact; `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` `:52` | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 3 | AC-003 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-200110 -->
