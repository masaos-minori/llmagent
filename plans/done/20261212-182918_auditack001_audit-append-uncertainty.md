## Goal
- Make the audit client and the Audit Writer distinguish a persisted, a rejected, and an unknown append when an acknowledgement is lost: the Writer acknowledges a resend of a committed event as persisted, answers a distinct code when a timed-out job may still commit, and the client reports an unknown append with a typed error that is neither success nor a clean refusal.

## Priority
Medium

## Scope
- **In-Scope**: one new reply code and one new success field in the runtime protocol; a duplicate-with-identical-content result in the store append; the Writer's persisted acknowledgement and its timeout classification; a typed unknown error in the client and its use in the socket writer; fault-injection and guard tests; the documentation of the three states and the resend rule.
- **Out-of-Scope**: mapping the new error to caller-facing response codes (`audit_unavailable`, `applied_audit_failed`) and any change to the server-specific audit-failure policies; the emission guard's behavior (it already stays set); the audit-backed reconciler and the operator-resolution Plans; append-only, retention, capacity policy, and the hash chain; ADR-018 text.
- **Dependencies**: None required. The audit-backed reconciler Plan and the operator-resolution Plan (audout002, audout003) edit the maintenance modules and the same document in other places; the two need no order.

## Background
- `SocketWriter._exchange` resends the identical payload once after an `OSError` or `ProtocolError` when the first connection was reused; `SocketWriter.append` turns every non-`ok` reply into `AuditUnavailableError`; `REPLY_ERRORS` has no member for persisted or unknown (Explicit in code).
- `event_id` is the primary key of `audit_events`, so a duplicate raises `sqlite3.IntegrityError`, which `AuditStore.append` rolls back and re-raises as `AuditStoreError`; the Writer answers every store failure and a request timeout with `store_refused` (Explicit in code).
- On a Writer timeout `asyncio.wait_for` cancels the wrapped future; the single worker skips a job it has not started (`set_running_or_notify_cancel`) and commits a job already running (Explicit in code).
- The client's socket timeout and the Writer's `request_timeout_seconds` are both 5 seconds, so the client can time out first and resend while the first request is queued or running (Strongly implied by code).
- The store connection is owned by the worker thread, so a duplicate check must run inside `AuditStore.append` (Explicit in code). The capacity check runs before the queue, so a resend of a committed intent record at critical capacity is refused with `capacity_critical` (Explicit in code).
- About 20 modules catch `AuditUnavailableError`; `REPLY_ERRORS` is pinned by `tests/audit_store/test_ipc_protocol.py`; the refusal tests of the socket writer and the maintenance CLI parametrize over it (Explicit in code and tests).
- `AuditEmission.emit` sets its flag before the append, so the guard already stays set after any failed append (Explicit in code).
- Maintainer decision of 2026-12-12 (recorded in the Issue): add the wire support (a persisted acknowledgement and an unknown code) and a typed client result; caller-facing response codes are a follow-up.

## Problem
After a committed append whose acknowledgement is lost, the resend is refused as a duplicate or the Writer times out first, and the caller sees `AuditUnavailableError`. The record exists, yet the call reports an audit failure, and an operator cannot tell a record that was never written from one that was.

## Reason for Change
Audit evidence is the basis of the operator step in `docs/41_db/db_10_audit_store.md`; a protocol that cannot say "unknown" makes that step guess, and an unsafe resend can turn a committed record into a reported failure. The condition needs a lost acknowledgement or a timeout, so it is rare; the priority stays Medium.

## Implementation Intent
Add the smallest additive wire support: one reply code for an unknown outcome and one success field marking a persisted resend. Detect a persisted resend inside the store append by comparing the stored row's contract content with the incoming event. Let the Writer classify a timeout by whether the job was already running. Let the client raise a subclass of the existing error for an unknown append, so every existing handler keeps working. Reproduce each lost-acknowledgement case with a failing test first.

## Requirements
- `REQ-001`: The runtime protocol MUST define the reply code `append_unknown` in the closed reply set and the success field `persisted`, and MUST NOT add any other code or field.
- `REQ-002`: `AuditStore.append` MUST, for a duplicate `event_id` whose contract content (every field except `recorded_at`, `event_seq`, `previous_hash`, and `record_hash`) equals the stored row, return the stored record hash without a second row or a head change, and MUST still refuse a duplicate with different content.
- `REQ-003`: The Writer MUST acknowledge a persisted resend with `ok`, the stored record hash, and `persisted` true; on a request timeout it MUST answer `append_unknown` when the job was already running and keep `store_refused` when the job was abandoned before it started.
- `REQ-004`: The client MUST define an unknown-append error that subclasses `AuditUnavailableError`, and the socket writer MUST raise it for an `append_unknown` reply and for an append that was sent without a reply, and MUST keep the plain error for an unreachable Writer and for every other typed refusal.
- `REQ-005`: The emission guard MUST stay set after an unknown append, and no silent second emission occurs.
- `REQ-006`: `docs/41_db/db_10_audit_store.md` MUST state the three append states and the resend rule.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/ipc_protocol.py` | Add the `append_unknown` code to the closed set and name the `persisted` field | The reply set is closed and `error_reply` refuses any other code | REQ-001; AC-1 | `ERR_*` constants and `REPLY_ERRORS` lines 33-51, `error_reply` lines 93-97 (checked in Step 3) | `tests/audit_store/test_ipc_protocol.py` | Verified |
| `tests/audit_store/test_ipc_protocol.py` | Update the exact reply set pin and add the persisted success case | The test pins the seven codes exactly | REQ-001; AC-1 | `test_reply_set_is_exactly_the_typed_codes` at lines 139-147, `test_ok_reply_carries_fields` at line 121 (checked in Step 3) | `tests/audit_store/test_ipc_protocol.py` | Verified |
| `scripts/audit_store/store.py` | Return the stored hash for a duplicate with identical content through a distinct exception, refuse one with different content | The append only knows a duplicate as `AuditStoreError`, and the connection is owned by the worker thread | REQ-002; AC-2 | `AuditStore.append` lines 188-240 with the `IntegrityError` handler at the duplicate rejection; `event_id` primary key at `scripts/audit_store/ddl.py` line 26 (checked in Step 3) | `tests/audit_store/test_store.py` | Verified |
| `tests/audit_store/test_store.py` | Add the identical-content, different-content, and no-second-row tests | The existing test covers only the refusal | REQ-002; AC-2 | `test_duplicate_event_id_is_rejected` at lines 150-160 (checked in Step 3) | `tests/audit_store/test_store.py` | Verified |
| `scripts/audit_store/writer_server.py` | Acknowledge a persisted resend and classify a timeout by whether the job was running | `_append` answers every store failure and a timeout with `store_refused` | REQ-003; AC-3, AC-4 | `_append` lines 465-502, worker loop with `set_running_or_notify_cancel` at lines 206-246 (checked in Step 3) | `tests/audit_store/test_writer_server.py` | Verified |
| `tests/audit_store/test_writer_server.py` | Add tests for the persisted resend, a timeout of a running job, and a timeout of an abandoned job | The existing tests pin `store_refused` for failures | REQ-003; AC-3, AC-4 | `store_refused` pins at lines 366, 583, 1042 (checked in Step 3) | `tests/audit_store/test_writer_server.py` | Verified |
| `scripts/audit_store/client.py` | Add the unknown-append error as a subclass of `AuditUnavailableError` | The client has one unavailable error and about 20 handlers catch it | REQ-004; AC-5 | `AuditUnavailableError` at line 42; `AuditClient.append` lines 165-182 passes the writer's exception through (checked in Step 3) | `tests/audit_store/test_socket_writer.py` | Verified |
| `scripts/audit_store/socket_writer.py` | Raise the unknown error for an `append_unknown` reply and for a sent request without a reply, accept the persisted reply | `_exchange` and `append` cannot tell a lost reply from an unreachable Writer | REQ-004; AC-5, AC-6 | `_exchange` and `append` in the first 120 lines (checked in Step 3) | `tests/audit_store/test_socket_writer.py` | Verified |
| `tests/audit_store/test_socket_writer.py` | Add the fault-injection tests: reply lost after commit, reconnect failure, persisted resend, `append_unknown` reply | No test injects a lost acknowledgement | REQ-004; AC-5, AC-6 | Stub server `_StubServer` at lines 31-70 (returning `None` closes without a reply), reply-timeout and reconnect tests at lines 162-195 (checked in Step 3) | `tests/audit_store/test_socket_writer.py` | Verified |
| `tests/mcp_servers/test_audit_redaction.py` | Add the guard test: the flag stays set and a second emit is ignored after an unknown append | The guard behavior after an ambiguous failure is untested | REQ-005; AC-7 | `TestAuditEmission` at lines 42-86; the flag is set before the append in `scripts/mcp_servers/audit.py` (checked in Step 3) | `tests/mcp_servers/test_audit_redaction.py` | Verified |
| `docs/41_db/db_10_audit_store.md` | State the persisted, rejected, and unknown append states and the resend rule | The document states acknowledgement after commit and says nothing about a resend | REQ-006; AC-8 | Line 31 (acknowledges an event only after its commit); Writer outage evidence from line 220 (checked in Step 3) | N/A: documentation-only; checkers listed in Validation plan | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks.
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/ddl.py` | `event_id` is the primary key, so a duplicate is detected by the store | REQ-002 |
| `scripts/audit_store/events.py` | The `AuditEvent` contract fields the content comparison covers | REQ-002 |
| `scripts/mcp_servers/audit.py` | `AuditEmission.emit` sets the flag before the append; no change needed | REQ-005 |
| `scripts/audit_store/maintenance_cli.py` | Prints refusal codes from `REPLY_ERRORS`; must keep working with the new code | REQ-001 |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | States per-request timeouts and typed refusals; not changed here (UNK-01) | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): The closed reply set contains `append_unknown`, `error_reply` accepts it, and no other code or field is added; the pinned set test is updated.
- `AC-2` (REQ-002): A duplicate `event_id` with identical content returns the stored record hash with no second row and no head change; one with different content is refused.
- `AC-3` (REQ-003): A resend of a committed event is acknowledged with `ok`, the stored hash, and `persisted` true, with no duplicate row and no refusal.
- `AC-4` (REQ-003): A timeout of a running job answers `append_unknown`; a timeout of a job abandoned before it started answers `store_refused`.
- `AC-5` (REQ-004): An `append_unknown` reply, and a sent request with no reply after the resend, raise the unknown error; an unreachable Writer and every other typed refusal raise the plain `AuditUnavailableError`; the unknown error is catchable as `AuditUnavailableError`.
- `AC-6` (REQ-004): The four fault-injection cases (reply lost after commit, reconnect failure, persisted resend, unknown reply) pass against the stub Writer.
- `AC-7` (REQ-005): After an unknown append the guard stays set and a second emit writes nothing and warns.
- `AC-8` (REQ-006): The document states the three states and the resend rule, and `uv run pytest tests/audit_store -q` and the documentation gates pass.

## Tests
- `REQ-001`: the pinned reply set and the persisted success reply.
- `REQ-002`: store tests for identical content, different content, no second row, and an unchanged head.
- `REQ-003`: Writer tests with a stand-in store that blocks the worker, to produce a running-job timeout and an abandoned-job timeout, and a duplicate resend through the real store.
- `REQ-004`: stub-Writer fault injection: reply lost after commit, reconnect failure, persisted resend, `append_unknown` reply, and the hierarchy check.
- `REQ-005`: the guard test.

## Documentation Impact
`docs/*.md` must be updated (REQ-006): the audit store document (`docs/41_db/db_10_audit_store.md`), located through `docs/00_index.md` "Document References by Task". State the three append states, the resend rule, and the unknown outcome as behavior and boundaries; do not record the maintainer decision or its date in `docs/`. The ADR is not changed here (UNK-01).

## Assumptions
- Reply code name `append_unknown` and field name `persisted` are chosen to avoid the write-outcome value `outcome_unknown`; only their meaning is fixed by the decision. Falsifiable by a reviewer rejecting the names.
- The unknown outcome is reported only when the job was already running, because an abandoned job is never written (`set_running_or_notify_cancel`); that cancel propagates through `asyncio.wait_for` and `wrap_future` (Strongly implied by code; pinned by the Writer test, UNK-03).
- Both the Writer and the clients are deployed together by the deployment script, and the change is additive: a client without the change reads an `ok` reply with an extra field and an unknown code as an ordinary refusal (Explicit in code: `append` reads `ok` and `record_hash` only, and maps a code outside its set to `unknown`).
- Freshness re-verification (Step 3, current HEAD `329a048b0`): `tests/audit_store/test_maintenance_cli.py` changed
  since the revision this Plan recorded, only inside `TestOfflineRestore`, which writes a writer config for an absent
  store. The claim this Plan relies on, the parametrized refusal check over `REPLY_ERRORS` at line 390, is unchanged
  and still passes with the added code.
- Overlap judgment (Step 8b), compatible: the operator-resolution Plan (audout003) also targets `scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`, and `docs/41_db/db_10_audit_store.md`; it changes the maintenance dispatch (`_execute`) while this Plan changes the runtime append (`_append`), and the document in different paragraphs. The audit outage evidence Plan (audout001) also targets the document, with its text already in master. Each edit is written against the file as it is at implementation time.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether ADR-018, which states per-request timeouts and typed refusals, needs an amendment note for the added code and field | A maintainer judgment on ADR change policy | Raise at review of the procedure; the ADR is not edited by this Plan | False |
| UNK-02 | Whether a resend of a committed intent record at critical capacity should be acknowledged as persisted instead of `capacity_critical` | A maintainer judgment; the capacity check precedes the queue by design | Left as a clean refusal; a follow-up Issue if wanted | False |
| UNK-03 | Whether cancelling the awaited future always marks the queued job cancelled before the worker starts it | An observation under a blocked worker | The Writer test of row 6 asserts both timeout outcomes; report any difference | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/ipc_protocol.py` | Modify | Medium: closed reply set read by Writer, clients, and maintenance CLI | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_ipc_protocol.py` | Modify | Low: test module | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/store.py` | Modify | Medium: the single append path of the store | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_store.py` | Modify | Low: test module | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/writer_server.py` | Modify | High: every runtime append is answered here | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_writer_server.py` | Modify | Low: test module | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/client.py` | Modify | Medium: error type caught by about 20 modules | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/socket_writer.py` | Modify | High: every process appends through it | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_socket_writer.py` | Modify | Low: test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_audit_redaction.py` | Modify | Low: test module | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_10_audit_store.md` | Modify | Low: documentation | 12 | High (100% single author) | not applicable (rsynced) |

## Design
- **D-1 Wire names.** Alternatives: reuse `store_refused` for the timeout (rejected: it conflates unknown with refusal), reuse `outcome_unknown` (rejected: it is a write-outcome value), or a new `append_unknown` code plus a `persisted` success field (chosen by the maintainer). Compatibility: additive; an older client treats the extra field as absent and the unknown code as a refusal.
- **D-2 Persisted detection.** The store connection belongs to the worker thread, so the comparison runs in `AuditStore.append`: on a duplicate `event_id`, read the stored row inside the open transaction, compare the contract fields except the four store-stamped ones with the incoming event (details compared in canonical form), and raise a subclass of `AuditStoreError` that carries the stored hash on a match, or the existing refusal on a mismatch. Alternative: a Writer-level lookup (rejected: wrong thread).
- **D-3 Timeout classification.** After `TimeoutError` the Writer checks whether the request's future was cancelled: cancelled means the job never started (stay `store_refused`), otherwise it was running (`append_unknown`). The helper is a separate method so `_append` does not grow in complexity.
- **D-4 Client.** `_exchange` records whether the request was sent in the last attempt. For an append, a failure after the send completed, with no reply after the at most one resend, raises the unknown error; a failure to connect or to send raises the plain error. The resend stays, now safe because the Writer acknowledges a duplicate with identical content.
- **D-5 Callers.** The subclass keeps every existing handler working; the emission guard already stays set; caller-facing response codes are a follow-up.
- **Consumer scan** (`tools/scan_change_consumers.py`, seeds `REPLY_ERRORS`, `ERR_STORE_REFUSED`, run in Step 3): scripts consumers are `ipc_protocol.py` (row 1), `socket_writer.py` (row 8), `maintenance_cli.py` (prints the code; not affected), and `writer_server.py` (row 5). Tests with a fixed set are `tests/audit_store/test_ipc_protocol.py` (row 2); `tests/audit_store/test_maintenance_cli.py` and `tests/audit_store/test_socket_writer.py` parametrize over the set and pass for the new code: not affected. The `store_refused` pins in `tests/audit_store/test_writer_server.py` stay valid and are extended in row 6.
- **Predictable fallout check**: module size gate (32768 B) — `writer_server.py` 25542 B, `store.py` 10291 B, `client.py` 8424 B, `socket_writer.py` 7372 B, `ipc_protocol.py` 5196 B: not affected. Docs: `docs/41_db/db_10_audit_store.md` is 29961 B and grows by a few lines, verified by the documentation checker. Pinned counts: the reply set pin (row 2). Tool inventory and generated blocks: not affected; run `tools/generate_reference_table.py --check` at the end.
- **Persisted schema check** (`rules/persisted-schema-change.md`): no DDL, schema version, or migration changes; the duplicate comparison reads existing columns by the primary key.
- **Operational dependency inspection**: no lock check was run (no production database is touched; tests use isolated stores); the deployment hand-off restarts the Writer and the clients together.
- **Validation quality baseline** (Step 5): `radon cc -s -n C` over the five scripts found `_append` (C, 11) and `_execute` (C, 14) in `writer_server.py`; row 5 keeps `_append` from growing by extracting the timeout classification. `vulture --min-confidence 80` and `bandit` reported no finding. The diff-cover baseline is `N/A: no changed lines before implementation`; the implementation diff must reach the 90% threshold of `rules/toolchain.md` section 7.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Define the wire additions**
   - [ ] Add the code and the field name in `scripts/audit_store/ipc_protocol.py` (REQ-001)
   - [ ] Update the pinned set and add the persisted reply case in `tests/audit_store/test_ipc_protocol.py` (REQ-001)
2. **Phase 2: Recognize a persisted duplicate in the store**
   - [ ] Return the stored hash for an identical duplicate in `scripts/audit_store/store.py` (REQ-002)
   - [ ] Add the duplicate tests in `tests/audit_store/test_store.py` (REQ-002)
3. **Phase 3: Answer in the Writer**
   - [ ] Acknowledge the persisted resend and classify the timeout in `scripts/audit_store/writer_server.py` (REQ-003)
   - [ ] Add the Writer tests in `tests/audit_store/test_writer_server.py` (REQ-003)
4. **Phase 4: Report in the client**
   - [ ] Add the unknown-append error in `scripts/audit_store/client.py` (REQ-004)
   - [ ] Raise it and accept the persisted reply in `scripts/audit_store/socket_writer.py` (REQ-004)
   - [ ] Add the fault-injection tests in `tests/audit_store/test_socket_writer.py` (REQ-004)
5. **Phase 5: Pin the emission guard**
   - [ ] Add the guard test in `tests/mcp_servers/test_audit_redaction.py` (REQ-005)
6. **Phase 6: Documentation**
   - [ ] State the three append states and the resend rule in `docs/41_db/db_10_audit_store.md` (REQ-006)
7. **Phase 7: Deployment and verification**
   - [ ] Run the validation sequence and `tools/run_validation_gates.py`; hand off to `skills/deploy/SKILL.md` once the change is committed and pushed (deploying is the user's decision); the Writer and the clients restart together (REQ-001 to REQ-006; all rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/ipc_protocol.py`, `scripts/audit_store/store.py` | Unit | `uv run pytest tests/audit_store/test_ipc_protocol.py tests/audit_store/test_store.py -v` | The pinned set and the duplicate cases pass |
| `scripts/audit_store/writer_server.py` | Unit | `uv run pytest tests/audit_store/test_writer_server.py -v` | Persisted ack and both timeout outcomes pass (UNK-03) |
| `scripts/audit_store/client.py`, `scripts/audit_store/socket_writer.py` | Unit (fault injection) | `uv run pytest tests/audit_store/test_socket_writer.py -v` | The four cases pass; unknown is a subclass of the unavailable error |
| Emission guard | Unit | `uv run pytest tests/mcp_servers/test_audit_redaction.py -v` | The guard stays set after an unknown append |
| Writer and client end to end | Integration | `uv run pytest tests/audit_store tests/integration -k audit -q` | The roundtrips pass with the added code and field |
| All changed Python files | Static | `uv run ruff format --check <files>`, `uv run ruff check <files>`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run bandit -r scripts/ -c pyproject.toml -ll` | No new finding |
| `docs/` row | Checker | `uv run python tools/check_docs_quality.py`, `uv run python tools/generate_reference_table.py --check` | Documentation and generated-reference checks pass |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Gates pass; diff-cover above 90% on changed lines |

## Risks
- **Risk**: Cancelling the awaited future may not mark an unstarted job cancelled, so an abandoned job is reported unknown (a safe over-report) or a running job is reported refused (an unsafe under-report) → **Mitigation**: the Writer test asserts both outcomes (UNK-03); the unsafe direction is covered because a running job is the only one that cannot be cancelled.
- **Risk**: A different event that reuses an `event_id` is acknowledged as persisted → **Mitigation**: persisted requires identical contract content; a different-content duplicate keeps the refusal, with a test.
- **Risk**: A resend of a committed intent record at critical capacity is refused as `capacity_critical` although persisted → **Mitigation**: documented residual (UNK-02); the refusal is clean and the original record is intact.
- **Risk**: Version skew between a restarted Writer and running clients → **Mitigation**: the change is additive in both directions and the deployment restarts them together.
- **Risk**: `_append` is already complexity C and the new logic makes it harder to read → **Mitigation**: the timeout classification and the persisted mapping are separate small methods.
- **Risk**: Edits to `writer_server.py` collide with the operator-resolution Plan's dispatch branch → **Mitigation**: different methods; each edit is written against the file at implementation time.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Define the wire additions (`scripts/audit_store/ipc_protocol.py`, `tests/audit_store/test_ipc_protocol.py`) | Completed | — | 20261213-130330 | procedure documents generated |
| 2 | Recognize a persisted duplicate in the store (`scripts/audit_store/store.py`, `tests/audit_store/test_store.py`) | Completed | — | 20261213-130330 | procedure documents generated |
| 3 | Answer in the Writer (`scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`) | Completed | — | 20261213-130330 | procedure documents generated |
| 4 | Report in the client (`scripts/audit_store/client.py`, `scripts/audit_store/socket_writer.py`, `tests/audit_store/test_socket_writer.py`) | Completed | — | 20261213-130330 | procedure documents generated |
| 5 | Pin the emission guard (`tests/mcp_servers/test_audit_redaction.py`) | Completed | — | 20261213-130330 | procedure documents generated |
| 6 | Update the audit store document | Completed | — | 20261213-130330 | UNK-01 examined, no ADR amendment needed (row 11 Assumptions) |
| 7 | Deployment hand-off and verification | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-012527_01_scripts_audit_store_ipc_protocol.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-012527_02_tests_audit_store_test_ipc_protocol.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-012527_03_scripts_audit_store_store.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-012527_04_tests_audit_store_test_store.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-012527_05_scripts_audit_store_writer_server.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-012527_06_tests_audit_store_test_writer_server.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-012527_07_scripts_audit_store_client.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261213-012527_08_scripts_audit_store_socket_writer.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261213-012527_09_tests_audit_store_test_socket_writer.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261213-012527_10_tests_mcp_servers_test_audit_redaction.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261213-012527_11_docs_41_db_db_10_audit_store.md.md | 6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261211-103015_auditack001_audit-append-uncertainty.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261212-182918
- **Evidence revision**: 329a048b09b3db9a600515ad5f93bbbe059c33fc
- **Related target files**: `scripts/audit_store/ipc_protocol.py`, `tests/audit_store/test_ipc_protocol.py`, `scripts/audit_store/store.py`, `tests/audit_store/test_store.py`, `scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`, `scripts/audit_store/client.py`, `scripts/audit_store/socket_writer.py`, `tests/audit_store/test_socket_writer.py`, `tests/mcp_servers/test_audit_redaction.py`, `docs/41_db/db_10_audit_store.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent; scripts/audit_store/ipc_protocol.py lines 33-51 (Step 3) | `scripts/audit_store/ipc_protocol.py` | 1 | AC-1 | `tests/audit_store/test_ipc_protocol.py` | Confirmed by repository evidence |
| REQ-001 | Issue Implementation Intent; scripts/audit_store/ipc_protocol.py lines 33-51 (Step 3) | `tests/audit_store/test_ipc_protocol.py` | 1 | AC-1 | `tests/audit_store/test_ipc_protocol.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; scripts/audit_store/store.py append and ddl.py line 26 (Step 3) | `scripts/audit_store/store.py` | 2 | AC-2 | `tests/audit_store/test_store.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; scripts/audit_store/store.py append and ddl.py line 26 (Step 3) | `tests/audit_store/test_store.py` | 2 | AC-2 | `tests/audit_store/test_store.py` | Confirmed by repository evidence |
| REQ-003 | Issue Implementation Intent; scripts/audit_store/writer_server.py lines 206-246 and 465-502 (Step 3) | `scripts/audit_store/writer_server.py` | 3 | AC-3, AC-4 | `tests/audit_store/test_writer_server.py` | Confirmed by repository evidence |
| REQ-003 | Issue Implementation Intent; scripts/audit_store/writer_server.py lines 206-246 and 465-502 (Step 3) | `tests/audit_store/test_writer_server.py` | 3 | AC-3, AC-4 | `tests/audit_store/test_writer_server.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes; scripts/audit_store/socket_writer.py and client.py (Step 3) | `scripts/audit_store/client.py` | 4 | AC-5 | `tests/audit_store/test_socket_writer.py` | Derived from confirmed evidence |
| REQ-004 | Issue Required Changes; scripts/audit_store/socket_writer.py and client.py (Step 3) | `scripts/audit_store/socket_writer.py` | 4 | AC-5, AC-6 | `tests/audit_store/test_socket_writer.py` | Derived from confirmed evidence |
| REQ-004 | Issue Required Changes; scripts/audit_store/socket_writer.py and client.py (Step 3) | `tests/audit_store/test_socket_writer.py` | 4 | AC-5, AC-6 | `tests/audit_store/test_socket_writer.py` | Derived from confirmed evidence |
| REQ-005 | Issue Acceptance Criteria; scripts/mcp_servers/audit.py emit (Step 3) | `tests/mcp_servers/test_audit_redaction.py` | 5 | AC-7 | `tests/mcp_servers/test_audit_redaction.py` | Confirmed by repository evidence |
| REQ-006 | Issue Documentation Impact (Step 2) | `docs/41_db/db_10_audit_store.md` | 6 | AC-8 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-012527 -->
