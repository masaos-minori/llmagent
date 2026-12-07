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
- The startup depth is read from configuration by the caller, which row 15 defines, and passed in as an argument; this module does not name the configuration key.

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
- The first retained row of a stream without an anchor is checked against sequence 1 and an empty previous hash.
- `verify_recent` (new) does not read the anchor: it starts at the oldest row inside the bounded window and only proves the steps inside the window, which is what startup can afford.

## Compatibility considerations
- `docs/41_db/db_10_audit_store.md` has a `Verification references` section that points at this behavior; its row is covered by its own Plan procedure.
- The operator command module reads `Finding` field names, so the names here are the contract the CLI depends on.

## Security considerations
- Read-only by construction; no write capability is needed for verification, so the module cannot turn a check into a repair.

## Rollback considerations
- Revert the commit; the module is new and no deployed store is affected.

## Validation plan
- `uv run pytest tests/audit_store/test_integrity.py -q` — an intact chain reports nothing, a gap and a modified row are detected from an anchor, a stream with no anchor starts at 1, head consistency is checked, and the bounded variant raises the typed error.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
