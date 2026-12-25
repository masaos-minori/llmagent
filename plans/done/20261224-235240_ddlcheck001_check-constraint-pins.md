## Goal
- Pin with violation attempts the 17 CHECK constraints that no test currently reaches across the
  four DDL owners (`scripts/db/schema_sql.py`, `scripts/eventbus/schema.sql`,
  `scripts/audit_store/ddl.py`, `scripts/shared/mcp_dedup_schema.py`), each fixture built from the
  production DDL builder, and record which layer owns each invariant.

## Priority
Medium

## Scope
- **In-Scope**: 18 new test defs in four existing test modules (`tests/db/test_create_schema.py`,
  `tests/eventbus/test_eventbus_retention.py`, `tests/audit_store/test_ddl.py`,
  `tests/shared/test_mcp_dedup.py`); ownership records in the new class docstrings; local
  mutation verification per constraint family.
- **Out-of-Scope**: adding, removing, or renaming a CHECK clause or vocabulary member;
  consolidating test-local DDL copies; the existing `tasks`/`attempts` status pins; the
  `dedup_call_state` `pending` row-state gap owned by the call-state contract.
- **Dependencies**: N/A: none

## Background
`CHECK` clauses live in four DDL owners (`rg -c -F 'CHECK (' scripts/db/schema_sql.py
scripts/eventbus/schema.sql scripts/audit_store/ddl.py scripts/shared/mcp_dedup_schema.py`):
13 / 3 / 2 / 1 — 19 clauses. `scripts/eventbus/retention.py` is not one of them: its only `CHECK`
hit is the line 38 comment describing the clause at `scripts/eventbus/schema.sql:80`. One store's
vocabulary is pinned by real violation attempts: `tests/db/test_create_schema.py` holds 9
`pytest.raises(sqlite3.IntegrityError)` attempts, including the four out-of-vocabulary pins at
lines 719, 724, 734, 739 built by `TestWorkflowStatusCheckConstraints._fresh_conn` (`:688-692`,
`sqlite3.connect(":memory:")` + `executescript(build_workflow_schema_sql())`). Re-measured at HEAD
`ad82399b8` (2026-12-24): the four `rg -c` counts, every schema line citation
(`schema.sql:55,71,80`; `ddl.py:68,90`; `mcp_dedup_schema.py:56`), and the four pin lines all hold.
Two Step 2 corrections joined the record (see the Source issue Background/Problem): the episodic
constants are defined in `scripts/shared/episodic_values.py:33,41,46` and only substituted at
`scripts/db/schema_sql.py:208-210`; `documents.lang`/`chunks` guards belong to
`build_rag_schema_sql` (`:186`), not the session builder; `attempts.owner_id` (`:243`) and
`tool_call_state.state` (`:277`) are in `_WORKFLOW_SCHEMA` (`:214`); the eventbus
`sqlite3.IntegrityError` references now count 7 (`test_eventbus_crash_ack.py:237,:245`,
`test_eventbus_requeue_edge_cases.py:448,:453,:529`, `test_eventbus_concurrent.py:298,:333`), all
injected errors or except handlers, none a CHECK violation.

Verification update (plan-to-implementation-procedure Step 3a, 20261225): at HEAD `f35b38f89` none of the six new classes exists, and every CHECK clause named in the Design coverage table is still present in the four DDL owners (`schema_sql.py`, `schema.sql`, `audit_store/ddl.py`, `mcp_dedup_schema.py`). No claim changed.

Implementation note (20261225): the RAG fixture must drop the four `chunks` triggers because `apply_ddl_in_memory` strips the virtual tables they write to; the four host files hold 18 new defs and the four test trees ran 4191 passed. The four candidate docs carry no CHECK-constraint list, so no doc changed.

## Problem
17 of the 19 CHECK clauses are never violated by a test (`rg -c -F 'CHECK constraint failed'
tests/` → no match), so nothing proves SQLite enforces them or that the DDL the tests build is the
DDL production builds. The unpinned clauses: `documents.lang` (`schema_sql.py:34`),
`chunks.chunk_index >= 0` / `chunk_type` vocabulary / `length(content) > 0` (`:50-52`), the episodic
guards `event_type`, `resolution_state`, `recurrence >= 1`, the `importance` range, `relation_type`
(`:128-147`), `attempts.owner_id` non-empty (`:243`), `tool_call_state.state` vocabulary (`:277`),
`dlq_outbox.status` (`schema.sql:55`), `retention_participants.status` (`:71`), `retention_state
id = 1` (`:80`), `audit_retention_state id = 1` and `store_meta id = 1` (`ddl.py:68,90`), and
`dedup_call_state.status` (`mcp_dedup_schema.py:56`). `tool_call_state.state` already has a
DDL/Python vocabulary-equality pin (`test_create_schema.py:777`) but no violation attempt.

## Reason for Change
A CHECK clause is the last line of defense when a Python-side validator is bypassed by a direct
write, and a constraint that no violation attempt reaches is also a constraint a DDL refactor can
silently drop.

## Implementation Intent
Follow the `TestWorkflowStatusCheckConstraints` pattern store by store: build each schema from the
production DDL builder, attempt one violating insert and one violating update (or refused-singleton
pair) per constraint family, and assert `sqlite3.IntegrityError` plus the unchanged row after the
refused update. One def per column family, not per clause; record layer ownership in each new
class docstring.

## Requirements
- `REQ-001` (`tests/db/test_create_schema.py`, RAG store): new class `TestRagCheckConstraints` with
  four defs (`documents.lang`, `chunks.chunk_index`, `chunks.chunk_type`, `length(content)`):
  fixture `apply_ddl_in_memory(build_rag_schema_sql(384))` — `apply_ddl_in_memory` is the production
  helper that applies canonical DDL text to an in-memory database and strips virtual-table
  statements (`scripts/shared/schema_fingerprint.py:268-276`), so `chunks_vec` is absent and no
  extension is loaded. Each def: violating insert refused (`lang='de'`, `chunk_index=-1`,
  `chunk_type='image'`, `content=''`) and, for `lang` and the two numeric/list guards, a violating
  update refused with the row unchanged. The existing fixtures `rag_tmp_db`/`session_tmp_db`
  (`:201-231`) patch the builders with test-local DDL copies and must not be reused (Constraint).
- `REQ-002` (`tests/db/test_create_schema.py`, session store): new class `TestSessionCheckConstraints`
  with five defs (`event_type`, `resolution_state`, `recurrence`, `importance`, `relation_type`):
  fixture `sqlite3.connect(":memory:")` + `executescript(build_session_schema_sql(384,
  vector_enabled=False))` — the production builder's no-vector mode omits the Episodic Vector table
  (`schema_sql.py:196-206`), no local copy. Violating values must lie outside the substituted
  vocabularies imported from `scripts/shared/episodic_values.py` (`EVENT_TYPE_VALUES`,
  `RESOLUTION_STATE_VALUES`, `RELATION_TYPE_VALUES`, `:33,41,46`); out-of-range values for
  `recurrence` (0) and `importance` (1.5). Each def: violating insert refused, violating update
  refused, row unchanged.
- `REQ-003` (`tests/db/test_create_schema.py`, workflow store): new class
  `TestWorkflowIdempotencyCheckConstraints` with two defs: `tool_call_state.state` violating insert
  and update (fixture reuses the class-level `_fresh_conn` idiom: `executescript(build_workflow_schema_sql())`),
  and `attempts.owner_id` violating insert/update with `''` (the `length(owner_id) > 0` guard,
  `schema_sql.py:243`), inserting a valid parent task first per the existing `_insert_task` /
  `_insert_attempt` helpers (`test_create_schema.py:694-717`).
- `REQ-004` (`tests/eventbus/test_eventbus_retention.py`): new class `TestEventbusCheckConstraints`
  using the module's `db` fixture (`:52-59`, `eventbus.db_conn.open_db` applies `schema.sql`) and
  the existing row helpers `_insert_event`, `_outbox`, `_participant`, `_legal_hold` (`:60-145`):
  three defs — `dlq_outbox.status` violating insert (`_outbox(..., status='closed')`) after a real
  event row, violating update refused with the row unchanged; `retention_participants.status`
  violating insert (`'retired'`) and update, row unchanged; `retention_state` singleton: `INSERT
  INTO retention_state (id) VALUES (2)` refused and `UPDATE retention_state SET id = 2 WHERE id = 1`
  refused with the id-1 row unchanged.
- `REQ-005` (`tests/audit_store/test_ddl.py`): new class `TestAuditSingletonCheckConstraints` using
  the module's `_fresh_store` (`:29-31`, `apply_ddl_in_memory(mod.AUDIT_CANONICAL_DDL)`): two defs,
  one per singleton table (`audit_retention_state`, `store_meta`): `INSERT ... VALUES (2, ...)`
  refused and `UPDATE <table> SET id = 2 WHERE id = 1` refused with the id-1 row unchanged.
- `REQ-006` (`tests/shared/test_mcp_dedup.py`): new class `TestDedupStatusCheckConstraints` with two
  defs on a store opened through the production path `open_dedup_store(DedupStoreConfig(db_path=
  tmp_path/...))` (`scripts/shared/mcp_dedup.py:415`; module idiom at `:876-885`): direct
  `INSERT INTO dedup_call_state` with `status='running'` (outside the vocabulary at
  `mcp_dedup_schema.py:56`, covering every NOT NULL column) refused; and after
  `try_acquire_execution` creates a `pending` row, `UPDATE dedup_call_state SET status='running'`
  refused with the row read back unchanged. Pin the vocabulary as written; the `pending` row-state
  question stays with the call-state contract (Constraint).
- `REQ-007`: each new class docstring records the owning layer per constraint (Python validator
  primary where one exists, DDL backstop pinned here), including the adopted answers UNK-01/UNK-02.
  Docs stay untouched unless an existing store doc already lists the constraint — candidates
  measured at plan time: `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`,
  `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`,
  `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`; no new constraint inventory.
- `REQ-008`: no production file changes; the existing pins (four out-of-vocabulary defs, the three
  audit attempt pins, the seven eventbus injected-error references, the vocabulary-equality pins)
  stay untouched.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B
**Implementation route**: procedure

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/db/test_create_schema.py` | Add three classes after `TestWorkflowStatusCheckConstraints` (ends line 781): `TestRagCheckConstraints`, `TestSessionCheckConstraints`, `TestWorkflowIdempotencyCheckConstraints` (11 defs). | 11 of the 13 `schema_sql.py` CHECK clauses have no violation attempt | REQ-001, REQ-002, REQ-003; AC-1..AC-4 | `scripts/db/schema_sql.py:34,50-52,128-147,243,277`; `tests/db/test_create_schema.py:679-781` (pattern), `:25` (builder import) | new 11 defs; existing 9 IntegrityError pins unchanged | Verified |
| `tests/eventbus/test_eventbus_retention.py` | Add `TestEventbusCheckConstraints` (3 defs) after the module's helper functions and existing classes. | All three `schema.sql` CHECK clauses lack a violation attempt; existing IntegrityError uses are injected errors | REQ-004; AC-1..AC-4 | `scripts/eventbus/schema.sql:55,71,80`; `tests/eventbus/test_eventbus_retention.py:52-145` (`db` fixture via `open_db`, row helpers) | new 3 defs | Verified |
| `tests/audit_store/test_ddl.py` | Add `TestAuditSingletonCheckConstraints` (2 defs). | Both `id = 1` guards lack a violation attempt; the file's 3 existing pins are unique-key and NOT NULL | REQ-005; AC-1..AC-4 | `scripts/audit_store/ddl.py:68,90`; `tests/audit_store/test_ddl.py:29-31,66,98,106` | new 2 defs; existing 3 pins unchanged | Verified |
| `tests/shared/test_mcp_dedup.py` | Add `TestDedupStatusCheckConstraints` (2 defs). | The `dedup_call_state.status` vocabulary has no violation attempt | REQ-006; AC-1..AC-4 | `scripts/shared/mcp_dedup_schema.py:56`; `scripts/shared/mcp_dedup.py:415`; `tests/shared/test_mcp_dedup.py:876-885` (`open_dedup_store` idiom) | new 2 defs | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/schema_fingerprint.py` | `apply_ddl_in_memory` (`:268-276`) and `_strip_virtual_statements`: the production way to apply canonical DDL in memory without loading extensions. | REQ-001, REQ-005 |
| `scripts/shared/episodic_values.py` | The vocabulary tuples (`:33,41,46`) the violating values must sit outside. | REQ-002 |
| `scripts/eventbus/db_conn.py` | `open_db` (`:94`) applies the canonical `schema.sql` — proves the `db` fixture is a production-builder fixture. | REQ-004 |
| `scripts/audit_store/ddl.py` | `AUDIT_CANONICAL_DDL` (`:23`) and the two singleton tables (`:67-82,89-95`). | REQ-005 |
| `scripts/shared/mcp_dedup_schema.py` | `_CANONICAL_DDL` (`:98-105`) and the NOT NULL column list for the direct violating insert. | REQ-006 |
| `tests/shared/test_mcp_dedup.py` | `open_dedup_store` usage (`:876-885`) and `try_acquire_execution` row creation (`:871`) — the fixture idiom to copy. | REQ-006 |
| `implementations/done/20261211-012253_02_scripts_shared_mcp_dedup_schema.py.md` | The call-state contract that owns the `pending` row-state question this Plan must not settle. | REQ-006 (constraint) |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`): each of the 17 unpinned
  CHECK clauses has a named def in the Design coverage table; the six new class names exist (`rg -c
  'class TestRagCheckConstraints|class TestSessionCheckConstraints|class
  TestWorkflowIdempotencyCheckConstraints' tests/db/test_create_schema.py` → 3; the other three
  detectors → 1 each). Baseline: 0 for all detectors.
- `AC-2` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`; Constraint): every new
  fixture builds its schema through `build_rag_schema_sql`, `build_session_schema_sql`,
  `build_workflow_schema_sql`, `open_db`, `AUDIT_CANONICAL_DDL`, or `open_dedup_store`; the diff adds
  no `CREATE TABLE` statement to any test file (`rg -c 'CREATE TABLE' <diff>` → 0 added).
- `AC-3` (Testing Expectations): each family's pins fail when its CHECK clause is removed locally
  from the canonical DDL source, and pass again after restore; the repo is unchanged afterwards.
- `AC-4` (`REQ-007`, `REQ-008`): `uv run pytest tests/db tests/eventbus tests/audit_store tests/shared -q`
  passes (expected 4156 = 4138 + 18) and the full filtered run passes; the diff touches only the
  four test files.

## Tests
- RAG: `test_documents_lang_rejects_out_of_vocabulary` (insert `'de'`, update refused, row kept),
  `test_chunk_index_rejects_negative` (insert `-1`, update refused), `test_chunk_type_rejects_out_of_vocabulary`
  (`'image'`), `test_chunk_content_rejects_empty` (`''`).
- Session: `test_event_type_rejects_out_of_vocabulary`, `test_resolution_state_rejects_out_of_vocabulary`,
  `test_recurrence_rejects_zero`, `test_importance_rejects_above_range` (1.5),
  `test_relation_type_rejects_out_of_vocabulary` — each insert + update + row-unchanged.
- Workflow: `test_tool_call_state_rejects_out_of_vocabulary_status` (insert `'queued'` and update,
  row unchanged), `test_attempts_rejects_empty_owner_id` (insert `''` and update, row unchanged).
- Eventbus: `test_dlq_outbox_rejects_out_of_vocabulary_status` (`'closed'`),
  `test_retention_participants_rejects_out_of_vocabulary_status` (`'retired'`),
  `test_retention_state_rejects_non_singleton_id` (insert id 2, update id 1→2, row unchanged).
- Audit: `test_audit_retention_state_rejects_non_singleton_id`, `test_store_meta_rejects_non_singleton_id`
  (insert id 2 + update refused, row unchanged).
- Dedup: `test_dedup_call_state_rejects_out_of_vocabulary_insert` (`'running'`),
  `test_dedup_call_state_rejects_out_of_vocabulary_update` (`pending` → `'running'`, row read back
  `pending`).
- Mutation per family (`AC-3`): remove the clause from the canonical DDL source string, re-run the
  family's defs (they must fail), restore; `git diff` empty afterwards.

## Documentation Impact
Class docstrings carry the ownership record (`REQ-007`). The four candidate docs listed in `REQ-007`
already describe these stores' schemas; the implementation checks whether each already lists the
constraint and, only where it does, adds the layer-ownership sentence. No new constraint inventory
document is created.

## Assumptions
- `apply_ddl_in_memory`'s virtual-table strip leaves `documents`, `chunks`, and all session tables
  intact, so their CHECK clauses are live in the pinned fixture (verified by reading
  `schema_fingerprint.py:268-276`).
- SQLite raises `IntegrityError` for CHECK violations with `PRAGMA foreign_keys=ON` present once
  FK-valid parent rows exist (the existing workflow pins already rely on this exception type).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Episodic guards: is the invariant "the DB refuses a bad value" or "the Python layer never lets one reach the DB"? (Issue Unresolved Question). | No maintainer statement. | Recommended and adopted: both layers own it — Python (`scripts/db/session_consistency.py`, already tested) is the primary layer; the DDL is the backstop, and this Plan pins the backstop because it is the unpinned half. Class docstrings record the split. Owner may override. | False |
| UNK-02 | Assert the message text `CHECK constraint failed` or only the exception type? (Issue Unresolved Question). | No maintainer statement; SQLite message text is locale- and version-sensitive. | Recommended and adopted: exception type (`sqlite3.IntegrityError`) plus the unchanged-row assertion, matching all nine existing pins; no `match=` on the CHECK message. Owner may override. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/db/test_create_schema.py` | three added classes (11 defs) | test-only | 0 commits | low | none: no `scripts/` change |
| `tests/eventbus/test_eventbus_retention.py` | one added class (3 defs) | test-only | 0 commits | low | none |
| `tests/audit_store/test_ddl.py` | one added class (2 defs) | test-only | 0 commits | low | none |
| `tests/shared/test_mcp_dedup.py` | one added class (2 defs) | test-only | 0 commits | low | none |

## Design
Coverage of all 19 clauses. Existing = already pinned; New = def named here (P = violating insert,
U = violating update or refused-singleton pair, S = singleton).

| Clause | Source | Pin |
|---|---|---|
| `tasks.status` | `schema_sql.py:226` | Existing (`:719,:724`) — out of scope |
| `attempts.status` | `schema_sql.py:237` | Existing (`:734,:739`) — out of scope |
| `documents.lang` | `:34` | New P+U |
| `chunks.chunk_index >= 0` | `:50` | New P+U |
| `chunks.chunk_type` vocabulary | `:51` | New P+U |
| `length(content) > 0` on `chunks` | `:52` | New P |
| `episodic_events.event_type` | `:128` | New P+U |
| `episodic_events.resolution_state` | `:129` | New P+U |
| `episodic_events.recurrence >= 1` | `:138` | New P+U |
| `episodic_events.importance` range | `:139` | New P+U |
| `episodic_events.relation_type` | `:147` | New P+U |
| `attempts.owner_id` non-empty | `:243` | New P+U |
| `tool_call_state.state` vocabulary | `:277` | New P+U (equality pin at `:777` stays) |
| `dlq_outbox.status` | `schema.sql:55` | New P+U |
| `retention_participants.status` | `:71` | New P+U |
| `retention_state id = 1` | `:80` | New P+S (insert 2 + update 1→2) |
| `audit_retention_state id = 1` | `ddl.py:68` | New P+S |
| `store_meta id = 1` | `ddl.py:90` | New P+S |
| `dedup_call_state.status` | `mcp_dedup_schema.py:56` | New P+U |

1. Fixture builders (Constraint compliance): RAG via `apply_ddl_in_memory(build_rag_schema_sql(384))`
   — the production apply path with virtual statements stripped, so `documents`/`chunks` are real
   and no extension is needed; session via the production builder's `vector_enabled=False` mode
   (no local copy, unlike the existing `rag_tmp_db`/`session_tmp_db` fixtures that patch builders
   with copies — those fixtures are deliberately not reused); workflow via `build_workflow_schema_sql()`
   exactly as `_fresh_conn`; eventbus via the module `db` fixture (`open_db` reads `schema.sql`);
   audit via `apply_ddl_in_memory(AUDIT_CANONICAL_DDL)` (the module's own `_fresh_store`);
   dedup via `open_dedup_store` (the full production store path, including fingerprint stamping).
2. `length(content) > 0` gets a P pin only: an empty content update target cannot exist without
   first violating on insert, so an insert pin is the only reachable shape (recorded rather than
   skipped — the Python layer that owns non-empty chunk content is the ingestion validator, which
   existing ingestion tests already pin).
3. Chosen violating values sit outside each vocabulary but inside the exception family: `'de'`,
   `'image'`, `'queued'` (a workflow-legal value that is not dedup-legal — for
   `tool_call_state` it is simply outside the nine-state list), `'closed'`, `'retired'`, `'running'`
   for dedup. One violating value per def per the Issue's AI instruction.
4. UNK-01 adopted: the session stores' vocabularies are owned by both layers — Python
   (`session_consistency.py:34-36` re-exports `shared.episodic_values`) as primary, DDL as pinned
   backstop. `attempts.owner_id` and `tool_call_state.state` follow the same two-layer pattern with
   the Python side owned by `agent/workflow/models.py` vocabularies.
5. UNK-02 adopted: assert exception type only; unchanged-row assertions carry the behavioral half
   of the evidence (mirroring `test_tasks_rejects_out_of_vocabulary_update` `:724-733`).
6. Step 2 verification corrections to the Issue are recorded in Background (eventbus reference
   count 9→7 with re-anchored lines; RAG-vs-session builder attribution; constant definition site).
   `tool_call_state.state` and `attempts.owner_id` are not in the Issue's Required Changes but are
   in its Problem list, so they are in this Plan's scope; only `tasks`/`attempts` status stay out
   (Issue Out of Scope).
7. Mutation order (`AC-3`): mutate the canonical DDL source string, run only the affected family's
   defs, restore, and confirm `git diff` empty before the next family; per the Issue's AI
   Implementation Instruction.
8. Overlap check (post-freeze finding, judged compatible): `tests/db/test_create_schema.py` is also
   targeted by Frozen Plan `plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md`, whose
   only change there is deleting three `pass  # Placeholder` defs at `:956-973` inside
   `TestRagSchemaColumnIntegrity`. This Plan adds its three classes immediately after
   `TestWorkflowStatusCheckConstraints` (ends `:781`): disjoint regions, no shared defs, fixtures, or
   helpers, and neither Plan edits the other's code. The other three target files are not targeted by
   any other Frozen Plan (dedup001's Frozen Plan targets `tests/shared/test_mcp_dedup_identity.py`, a
   different module). Ordering note: if taudit002 is implemented first, its three def deletions shift
   this Plan's suite-count baseline (4138 → 4135, expected 4156 → 4153); the class-name detectors and
   the mutation checks are unaffected.

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [x] No preparation needed: canonical builders, apply helpers, and row helpers already exist in
     every host module (REQ-008)
2. **Phase 2: Core Logic Implementation**
   - [x] Add the three classes (11 defs) to `tests/db/test_create_schema.py` after
     `TestWorkflowStatusCheckConstraints` and run their mutations (REQ-001, REQ-002, REQ-003)
   - [x] Add `TestEventbusCheckConstraints` (3 defs) and run its mutations (REQ-004;
     `tests/eventbus/test_eventbus_retention.py`)
   - [x] Add `TestAuditSingletonCheckConstraints` (2 defs) and run its mutations (REQ-005;
     `tests/audit_store/test_ddl.py`)
   - [x] Add `TestDedupStatusCheckConstraints` (2 defs) and run its mutation (REQ-006;
     `tests/shared/test_mcp_dedup.py`)
3. **Phase 3: Deployment & Verification**
   - [x] Write the ownership docstrings (`REQ-007`) and check the four candidate docs for existing
     constraint lists; edit only where a list already exists
   - [x] Run `uv run pytest tests/db tests/eventbus tests/audit_store tests/shared -q`, the `AC-1`
     class detectors, the `AC-2` no-added-`CREATE TABLE` diff check, the full filtered run, and the
     standard validation gates (`run_validation_gates.py`) (AC-1..AC-4; the four target files)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/db/test_create_schema.py` | Unit + mutation | `uv run pytest tests/db/test_create_schema.py -q`; per-family CHECK-removal mutations | 11 new defs pass; mutations fail them | pass within the 4138-run |
| `tests/eventbus/test_eventbus_retention.py` | Unit + mutation | `uv run pytest tests/eventbus/test_eventbus_retention.py -q` | 3 new defs pass | pass within the 4138-run |
| `tests/audit_store/test_ddl.py` | Unit + mutation | `uv run pytest tests/audit_store/test_ddl.py -q` | 2 new defs pass | pass within the 4138-run |
| `tests/shared/test_mcp_dedup.py` | Unit + mutation | `uv run pytest tests/shared/test_mcp_dedup.py -q` | 2 new defs pass | pass within the 4138-run |
| Constraint detector | Static search | `rg -c -F 'CHECK constraint failed' tests/` (message-free pins) and the six class-name detectors | 6 classes present | 0 matches for the message and for all six class names (2026-12-24) |
| Fixture builder check | Diff review | `git diff` review per `AC-2` | no added `CREATE TABLE`; builders as Design item 1 | 4 DDL owners' `CHECK (` counts 13/3/2/1 unchanged |
| Four test suites | Suite | `uv run pytest tests/db tests/eventbus tests/audit_store tests/shared -q` | 4156 passed (4138 + 18) | 4138 passed in 124.10s at HEAD `ad82399b8` |
| Full filtered | Suite | `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"` | all pass | pass at HEAD `ad82399b8` |

## Risks
- **Risk**: session `episodic_events` inserts also hit FK or NOT NULL constraints before the CHECK,
  masking the violation. → **Mitigation**: each def inserts a fully valid row first (column list
  read from the canonical DDL at implementation time), then violates only the CHECK value; the
  mutation check (`AC-3`) proves the pin actually depends on the clause.
- **Risk**: `apply_ddl_in_memory` strips `CREATE VIRTUAL TABLE` statements, so a future change that
  moves a CHECK into a virtual-table DDL would slip past the pin. → **Mitigation**: the Design
  coverage table is the inventory; the `AC-1` detectors re-run at implementation, and the DDL owner
  files' `CHECK (` counts stay in the Validation plan.
- **Risk**: the dedup store path stamps fingerprints and markers, so a violating insert written
  through the store's own API could be pre-rejected by Python code before SQLite sees it. →
  **Mitigation**: `REQ-006` issues the violating statements via raw `conn.execute` on the opened
  store (direct-write bypass is the exact scenario the CHECK exists for); the update pin's row comes
  from the production `try_acquire_execution`.
- **Risk**: mutation restore mistakes (editing canonical DDL strings) could leave production
  modified. → **Mitigation**: Design item 7 ordering with a `git diff`-empty gate between families.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the RAG, session, and workflow CHECK pins (`tests/db/test_create_schema.py`) | Completed | 2026-12-25 | 2026-12-25 |  |
| 2 | Add the eventbus CHECK pins (`tests/eventbus/test_eventbus_retention.py`) | Completed | 2026-12-25 | 2026-12-25 |  |
| 3 | Add the audit singleton CHECK pins (`tests/audit_store/test_ddl.py`) | Completed | 2026-12-25 | 2026-12-25 |  |
| 4 | Add the dedup status CHECK pins (`tests/shared/test_mcp_dedup.py`) | Completed | 2026-12-25 | 2026-12-25 |  |
| 5 | Run the mutations, detectors, and gates (all target files) | Completed | 2026-12-25 | 2026-12-25 | AC-1..AC-4 verified; 4191 passed; gates pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-160005_01_tests_db_test_create_schema.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-160005_02_tests_eventbus_test_eventbus_retention.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-160005_03_tests_audit_store_test_ddl.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-160005_04_tests_shared_test_mcp_dedup.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-111443_ddlcheck001_check-constraint-pins.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-24
- **Evidence revision**: ad82399b87d1d64e9e8e236b0faf10a88d8838ba
- **Related target files**: `tests/db/test_create_schema.py`, `tests/eventbus/test_eventbus_retention.py`, `tests/audit_store/test_ddl.py`, `tests/shared/test_mcp_dedup.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem bullet 1 (`documents`/`chunks`); Required Changes 1 (builder correction) | `tests/db/test_create_schema.py` | Phase 2 step 1 | AC-1..AC-3 | Validation plan row 1 | Explicit in issue |
| REQ-002 | Problem bullet 2 (episodic guards); Required Changes 1 | `tests/db/test_create_schema.py` | Phase 2 step 1 | AC-1..AC-3 | Validation plan row 1 | Explicit in issue |
| REQ-003 | Problem (Problem list names `attempts.owner_id` and the idempotency `state`) | `tests/db/test_create_schema.py` | Phase 2 step 1 | AC-1..AC-3 | Validation plan row 1 | Explicit in issue |
| REQ-004 | Required Changes 2 | `tests/eventbus/test_eventbus_retention.py` | Phase 2 step 2 | AC-1..AC-3 | Validation plan row 2 | Explicit in issue |
| REQ-005 | Required Changes 3 | `tests/audit_store/test_ddl.py` | Phase 2 step 3 | AC-1..AC-3 | Validation plan row 3 | Explicit in issue |
| REQ-006 | Required Changes 4; Constraint 3 (pending gap) | `tests/shared/test_mcp_dedup.py` | Phase 2 step 4 | AC-1..AC-3 | Validation plan row 4 | Explicit in issue |
| REQ-007 | Required Changes 5; Documentation Impact; Unresolved Questions | the four target files + four candidate docs | Phase 3 step 1 | AC-4 | Validation plan rows 5, 6 | Explicit in issue |
| REQ-008 | Constraints 1-2, 4; Out of Scope | the four target files | All phases | AC-2, AC-4 | Validation plan rows 5, 6, 7, 8 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-160005 -->
