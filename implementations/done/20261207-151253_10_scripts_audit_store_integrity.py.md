## Goal
- Verify the hash chain from the retention anchor forward, detect gaps, modified rows and stream-head disagreement, and provide the bounded variant the Writer runs at startup (REQ-004, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- The new module `scripts/audit_store/integrity.py` (new): the full walk, the bounded walk, the finding shape, and the typed integrity error.
- `scripts/audit_store/store.py` is read-only for this row: `recompute_from_stored_row` and `canonical_json` are used, not changed.

## Assumptions
- Verification runs on the maintenance connection, which has `SELECT` on the audit tables; the runtime connection also has `SELECT`, so the startup walk can run before the sockets exist.
- A stream with no anchor row starts at `event_seq` 1 with an empty `previous_hash` (the Plan's rule).
- The retention design only guarantees the chain from the anchor forward; rows before the anchor are gone and are not expected to be verifiable.
- The startup depth is read from configuration by the caller, which row 15 defines, and passed in as an argument; this module does not name the configuration key. (The `verify_recent` row in Implementation > Procedure says the depth is a configuration value, not an argument, which contradicts this row. Resolved 2026-12-07 in favour of the argument reading: the module takes `startup_depth` as an argument and the caller reads the configuration key.)

## Design decisions
- Findings are data, not exceptions: `verify_stream` (new) returns a list of findings, so one run reports every stream and the operator command prints them; the exception path is reserved for the startup check, where a failure must stop the process before serving.
- The startup variant is bounded per stream and only compares the last rows with `audit_stream_heads`, because a full walk at every start is not affordable on a store near the retention bound.
- Sequence gaps are reported as findings rather than assumed tampering, so a purge that has not recorded its anchor is distinguishable from a modified row by the `reason` value.
- No repair here: verification never writes, consistent with the refusal-not-upgrade rule of `rules/persisted-schema-change.md`.

## Alternatives considered
- Raise on the first mismatch: rejected, an operator investigating tampering needs the full set of findings, and the bounded variant would report only the first.
- Store a running checksum per stream to make verification cheap: rejected, the anchor already gives the O(1) entry point, and a stored checksum would need UPDATE capability outside the anchor's scope.

## Implementation
### Target file
`scripts/audit_store/integrity.py` (new)
### Procedure
- Module docstring: what a finding means, that verification never writes, and that the anchor is the chain entry point.
- `Finding` (new): `stream_id`, `event_seq`, `reason` as dataclass fields.
- `IntegrityError` (new): typed error carrying the stream and the sequence, used by the startup check.
- `verify_stream` (new): read the anchor row; require the first retained row to be `anchor_seq + 1` with `previous_hash` equal to `anchor_record_hash`; walk forward, recomputing each hash with `recompute_from_stored_row` and checking the sequence step and `previous_hash`; compare the last row with `audit_stream_heads`; return the findings.
- `verify_all` (new): iterate the streams that have retained rows and collect findings.
- `verify_recent` (new): the bounded variant for startup, limited to the configured startup depth per stream plus head consistency, raising `IntegrityError` (new) on any finding. The depth is a configuration value, not an argument, so the request carries none.
### Method
- Only `SELECT` statements, each a fixed string with bound parameters, so the module cannot mutate the store it is checking.
- The canonical recomputation is imported from `scripts/audit_store/store.py`; no hash logic is duplicated here.
- The module is called from the Writer worker thread, which owns the connection, so no connection is created in this module.
### Details
- Reason values are fixed strings: `anchor_mismatch` (new), `sequence_gap` (new), `hash_mismatch` (new), `head_mismatch` (new), `protected_gap` (new); the tests pin the set.
- `protected_gap` definition (owner decision of 2026-12-07, not stated in the Plan, the issue, or `docs/`): a missing row that a legal hold covers, that is a gap the purge could not have produced, because a hold protects every row in its stream. A gap in a stream no hold covers is the generic `sequence_gap`.
- A gap finding names the sequence the missing row should have had, `expected_seq`, not the sequence of the row after the gap: the missing row is what the walk cannot prove, and a finding row that no longer exists cannot be reported as a stored row. The bounded variant raises at the same sequence.
- Hash argument semantics: the recomputation input is the chain pointer the walk carries, `anchor_record_hash` at the entry point and then the hash of the row before. The stored `previous_hash` column is the chain reference the walk compares with that pointer; a row whose stored reference disagrees with the pointer was written from a different predecessor, which is `anchor_mismatch` at the entry point and `hash_mismatch` for later rows. This is what makes a chain built through `AuditStore.append` verifiable: `append` hashes with the stream head and stores the caller-supplied `previous_hash` unchanged, so the two agree only when the caller passes the hash the walk will read, and a test chain must derive `previous_hash` from the value `append` returns.
- The first retained row of a stream without an anchor is checked against sequence 1 and an empty previous hash.
- `verify_recent` (new) does not read the anchor: it starts at the oldest row inside the bounded window and only proves the steps inside the window, which is what startup can afford. The first row inside the window has no predecessor inside it, so it is not provable by the bounded variant; the test pins that the same row is proved by the full walk.
- The row statements select the contract column list as a literal, not built from `dataclasses.fields`, so `bandit` does not report B608 on the module; the tests pin that the literal names are the contract fields.

## Compatibility considerations
- `docs/41_db/db_10_audit_store.md` has a `Verification references` section that points at this behavior; its row is covered by its own Plan procedure.
- The operator command module reads `Finding` field names, so the names here are the contract the CLI depends on.

## Security considerations
- Read-only by construction; no write capability is needed for verification, so the module cannot turn a check into a repair.

## Rollback considerations
- Revert the commit; the module is new and no deployed store is affected.

## Validation plan
- `uv run pytest tests/audit_store/test_integrity.py -q` — an intact chain reports nothing, a gap and a modified row are detected from an anchor, a stream with no anchor starts at 1, head consistency is checked, `protected_gap` names a gap inside a held stream, and the bounded variant raises the typed error; the read-only property is pinned by an AST check that every module-level statement constant is a `SELECT` and that the row statements select the contract fields.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on this file; `uv run bandit -r scripts/ -c pyproject.toml` reports no new finding.
- `uv run lint-imports` keeps the layer contract.

## Completion criteria
- Verification reports every finding type listed above, the bounded variant refuses startup when a chain inside its window is broken, and no verification path writes to the store (AC-4).

## Out of Scope
- The purge algorithm, the authorizer, the second listener, and the operator commands.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-07 | 2026-12-07 | Created scripts/audit_store/integrity.py: Finding, IntegrityError, covered_by_hold, verify_stream, verify_all, verify_recent, the five fixed reason values, and the six SELECT-only statement constants. Verification findings written into the procedure: (1) `protected_gap` was not defined anywhere in the Plan, the issue, or docs; the owner defined it on 2026-12-07 as a missing row a legal hold covers, and the definition is recorded in Details. (2) The `verify_recent` row contradicted the Assumptions row on the startup depth; the argument reading was chosen and recorded. (3) The `verify_stream` row reads as checking the step and `previous_hash` without saying which value the recomputation is given; the implementation carries the walk pointer as the hash argument and validates the stored column against it, recorded in Details. (4) A gap finding is reported at the sequence the missing row should have had, recorded in Details. (5) The row statements select the contract columns as literals so bandit reports no B608 on the module. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-07 | 2026-12-07 | Created tests/audit_store/test_integrity.py, modelled on tests/audit_store/test_store.py: 17 tests. The chain is built through `AuditStore.append` and each event carries the `previous_hash` the walk reads, so the chain builder takes the hash `append` returns. Tampering uses a separate plain connection because the MaintenanceStore authorizer has no write capability on audit_events, and the denial is asserted as `sqlite3.DatabaseError` with "not authorized", the shape test_store.py asserts. Covers: intact chain, verification starts after the anchor, a stream with no anchor, nothing retained after the anchor, every stream walked, a gap after the anchor, `protected_gap` inside a held stream, the entry point against the anchor hash, a modified stored value, head disagreement, the reason set, the bounded variant raising the typed error, the first row of the window not being provable, a gap inside the window, a depth smaller than the window, and the AST read-only check. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-07 | 2026-12-07 | ruff format and check pass on both files; mypy clean on the module and on this test file; pytest 17 passed. bandit on the module reports no finding after the row statements were written with a literal column list; the whole-`scripts/` run reports the pre-existing baseline only. lint-imports runs once at the end of the batch. The CI mypy scope note from procedure 2 still applies: CI covers scripts/, tests/eventbus, tools, so this test file is checked by hand. check_db_separation.py is not applicable: no DDL change here. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-004` (hash-chain verification, full and bounded)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Workflow phase**: plan-to-implementation-procedure
- **Generated at**: 20261207-151253
- **Related target files**: `scripts/audit_store/integrity.py`, `tests/audit_store/test_integrity.py`

### Companion test files
- `tests/audit_store/test_integrity.py` (new)
  - Procedure: model it on `tests/audit_store/test_store.py`; build a chain, delete a row and detect the gap, modify a stored value and detect the hash mismatch, set an anchor and verify from it, and check the bounded variant's refusal.
  - Validation: `uv run pytest tests/audit_store/test_integrity.py -q` passes.
