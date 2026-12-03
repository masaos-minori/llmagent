## Goal
- Define one typed audit event contract and the dedicated `audit.sqlite` store that persists it as
  the system of record: canonical DDL, store identity, a dedicated `synchronous=FULL` append-only
  connection, atomic stream sequencing, and the hash chain. This Plan covers Unit A of the issue's
  permitted split (contract and store, no network); the Writer and IPC unit is not row-scoped here.

## Priority
High

## Scope
- **In-Scope**: the canonical event DTO with closed vocabularies and the normalization map; canonical
  DDL for `audit_events`, `audit_stream_heads`, `audit_retention_state`, `audit_legal_holds`,
  `store_meta`; store identity (store UUID, generation, `PRAGMA user_version`, schema fingerprint,
  installation marker, refusal states); a dedicated `sqlite3` connection with WAL,
  `synchronous=FULL`, `foreign_keys=ON`, bounded `busy_timeout`, `BEGIN IMMEDIATE`, INSERT-only
  runtime authorizer, duplicate event-ID rejection, atomic stream-sequence allocation with
  stream-head update in the same transaction, `record_hash` chaining; event-size limits; secret
  hygiene in `details_json`; the import-layer contract entry for the new package; the DB-separation
  inventory entries; the generated reference-table manifest source and its pinned test; the audit
  store documentation and the index task-scope row.
- **Out-of-Scope**: the IPC protocol, server, client, and Writer lifecycle (Unit B, gated on the
  ADR-018 approval recorded as UNK-01); migrating Agent or MCP emission (issue 003);
  intent-before-dispatch (issue 004); retention, backup, query, export, maintenance callers
  (issue 005); legacy removal (issue 006); changing `DbConfig` or `SQLiteHelper`; the
  `write_outcome` spelling decision (owned by issue 004); the global-stream versus
  per-instance-stream choice (UNK-02).
- **Dependencies**: depends on the architecture issue that fixed the writer-process boundary, per its
  title `auditsql001`; that Plan is `Frozen` and its decisions remain pending owner approval, so the
  gate is recorded as UNK-01 rather than as an ordering dependency. This Plan is depended on by
  `auditsql003` and `auditsql004`.
  - **Depends on**: plans/20261202-210050_auditsql001_audit-domain-writer-boundary.md | all | the
    store shape (single write owner, no client store path key) and the approval of the IPC,
    caller-authentication, permission, and fail-closed decisions come from that Plan; its
    documentation rows are already `Completed` and this Plan continues the same doc file.

## Background
Evidence confirmed against current source (2026-12-03):
- `scripts/agent/audit_event_emitter.py` lines 77 and 88 put `ctx.turn.current_turn_id` into
  `task_id`; `scripts/mcp_servers/audit.py` defines its own `AuditRecord` (line 56) and
  `AuditEmission` (line 272); `scripts/db/helper.py` applies `PRAGMA synchronous=NORMAL`
  (lines 44-70, 335). No `scripts/audit_store/` package exists.
- `scripts/shared/write_outcome.py` defines `WriteOutcome = Literal["outcome_unknown",
  "applied_audit_failed", "confirmed-not-applied"]` and `AUDIT_PHASES` (`intent`, `completion`), plus
  `build_write_audit_fields(op, phase, session, request, call)`, a third older flat record shape.
- Store identity precedent exists in `scripts/shared/mcp_dedup_schema.py` and
  `scripts/shared/mcp_dedup.py` (`store_meta` UUID plus generation, `PRAGMA user_version`,
  fingerprint, installation marker, refusal states); `scripts/shared/schema_fingerprint.py` is the
  only mechanism that accepts or refuses a persisted database (`assert_matches`, line 388).
- `tools/check_db_separation.py` holds `TABLE_OWNERSHIP` (line 64) and `DB_PATH_REGISTRATIONS`
  (line 149), and its `_schema_ddl()` (line 166) enumerates the DDL authority per database; none of
  them has an `audit` entry today.
- `registry/manifests/db_schema_versions.yaml` is generated from `scripts/db/config.py`,
  `config/agent.toml`, `scripts/eventbus/schema.sql`, `scripts/shared/mcp_dedup_schema.py`;
  `tests/tools/test_generate_reference_table.py` pins the entry list (line ~353), so a new schema
  source changes a pinned assertion.
- `.importlinter` lists six root packages (`agent`, `db`, `mcp_servers`, `rag`, `shared`, `eventbus`)
  with `audit_store` absent; the current run reports 9 contracts KEPT, 0 broken.
- `docs/41_db/db_10_audit_store.md` exists (created by the upstream Plan) and states that the
  `audit.sqlite` domain is describable only once approved; `docs/00_index.md` has no task-scope row
  for it, and `routing.md` refers new modules to that index table.

## Problem
Event names, field names, identifier semantics, timestamps, error vocabulary, and persistence
behavior differ between Agent and MCP events, and `build_write_audit_fields` is a third shape.
Creating the SQLite schema before normalizing this permanently encodes the inconsistency. The shared
database helper cannot provide the durability, append-only behavior, identity, sequencing, and
hash-chain support the audit store needs.

## Reason for Change
The typed event model must be authoritative before the DDL and the store API derive from it, and the
emission-migration and intent-before-dispatch issues both depend on this contract. The store identity
and schema gates already scan the repository, so the new domain has to be registered in them at the
same time as the package is created.

## Implementation Intent
- The typed event model is the single authority; derive the canonical DDL and the store interface from
  it.
- Use a dedicated connection implementation for the audit store, not the shared helper, with explicit
  store identity reusing the `mcp_dedup` pattern without importing MCP dedup modules across the layer
  contract.
- Runtime exposes append-only operations only: no arbitrary SQL, DDL, `UPDATE`, or `DELETE`; enforced
  with a `sqlite3` authorizer on the runtime connection, while maintenance connections belong to a
  later issue.
- Preserve field semantics by normalizing names, not carrying both spellings.
- Keep this Plan row-scoped to Unit A so it can be frozen; the Writer and IPC unit stays out of scope
  until the recorded approval gate clears.

## Requirements
- `REQ-001`: One typed audit event contract is the single authority for the event shape, with at least
  the issue's field list: `event_id`, `schema_version`, `event_type`, `occurred_at`, `recorded_at`,
  `service`, `service_instance_id`, `stream_id`, `event_seq`, `source`, `actor_type`, `actor_id_hash`,
  `session_id`, `turn_id`, `workflow_id`, `task_id`, `operation_id`, `request_id`,
  `idempotency_key_hash`, `args_hash`, `tool_name`, `target_type`, `target_id`, `outcome`,
  `write_outcome`, `error_code`, `details_json`, `previous_hash`, `record_hash`.
- `REQ-002`: Closed vocabularies for `event_type`, `outcome`, and `error_code` cover every value
  emitted by current code (enumerated in Design); `write_outcome` is carried as an opaque closed
  enum sourced from `scripts/shared/write_outcome.py` so the later spelling rename changes one
  definition only.
- `REQ-003`: The normalization map is recorded in the contract documentation as one table, and the
  DTO exposes the normalized names only, including `task_linkage`→`task_id` as one atomic change and
  `build_write_audit_fields` keys absorbed into the contract.
- `REQ-004`: Canonical DDL for `audit_events`, `audit_stream_heads`, `audit_retention_state`,
  `audit_legal_holds`, `store_meta` is the single DDL authority for the store.
- `REQ-005`: Store identity is built from the store UUID, generation, `PRAGMA user_version`, schema
  fingerprint, and the installation marker, and a drift or identity mismatch is refused before any
  modification.
- `REQ-006`: The store connection is dedicated: WAL, `synchronous=FULL`, `foreign_keys=ON`, bounded
  `busy_timeout`, short `BEGIN IMMEDIATE` write transactions.
- `REQ-007`: The runtime interface is append-only: `append(event)` only, no arbitrary SQL, no `UPDATE`
  or `DELETE`, enforced by a connection authorizer; maintenance callers are out of scope.
- `REQ-008`: `event_seq` is allocated inside the same transaction as the insert, the insert and the
  stream-head update are atomic, duplicate event IDs are rejected, and `record_hash` chains from
  `previous_hash` with canonical `orjson` serialization (`OPT_SORT_KEYS`).
- `REQ-009`: Event-size limits and `details_json` key allow-lists per `event_type` reject values
  matching absolute-path or URL patterns; truncated previews carry original length, content hash, and
  a truncation flag.
- `REQ-010`: The new package lives in a layer both `agent` and `mcp_servers` may import and imports
  nothing from them; it is added to the import-layer contract deliberately.
- `REQ-011`: The repository inventory gates that scan `scripts/` and the generated manifest register
  the new domain (DB table ownership, DDL authority, schema source) and their pinned tests stay true.
- `REQ-012`: Documentation records the event contract and field meanings, DDL and store identity, the
  append-only guarantees, and the refusal behavior; the index gains a task-scope row for the new doc.
- `REQ-013`: Unit tests cover DTO validation, closed vocabularies, DDL creation, store identity,
  fingerprint mismatch, duplicate rejection, sequence conflict, and atomic insert plus stream-head
  update.

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this table — no other
file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/__init__.py` | Create: package marker with the module docstring in the existing package style | The new package must exist as an importable package that imports nothing from `agent` or `mcp_servers` | REQ-010; AC-8 | `scripts/db/__init__.py`, `scripts/shared/__init__.py`, `scripts/eventbus/__init__.py` are package markers; `scripts/audit_store/` does not exist | `tests/audit_store/test_package_contract.py` | Verified |
| `scripts/audit_store/events.py` | Create: frozen typed event model, closed vocabularies, `details_json` allow-list validator, event-size limits | Single authority for the event shape before DDL is derived; current code has three shapes | REQ-001, REQ-002, REQ-003, REQ-009; AC-1, AC-2, AC-7 | `scripts/shared/write_outcome.py` (`WriteOutcome`, `AUDIT_PHASES`, `build_write_audit_fields`); emitted event names enumerated in Design | `tests/audit_store/test_events.py` | Verified |
| `scripts/audit_store/ddl.py` | Create: single canonical DDL string for the five audit tables plus the INSERT-only guard | DDL derives from the contract; the store has no DDL authority today | REQ-004, REQ-007; AC-3, AC-5 | `scripts/shared/mcp_dedup_schema.py` is the precedent for a module-owned canonical DDL read by `tools/check_db_separation.py::_schema_ddl()` | `tests/audit_store/test_ddl.py` | Verified |
| `scripts/audit_store/identity.py` | Create: store identity from store UUID, generation, `PRAGMA user_version`, fingerprint, installation marker, refusal states | A persisted store must be refused on drift or identity mismatch before any modification | REQ-005; AC-3 | `scripts/shared/schema_fingerprint.py` (`assert_matches`, `expected_fingerprint`); `scripts/shared/mcp_dedup.py` refusal states | `tests/audit_store/test_identity.py` | Verified |
| `scripts/audit_store/store.py` | Create: dedicated connection (WAL, `synchronous=FULL`, `foreign_keys=ON`, bounded `busy_timeout`), `BEGIN IMMEDIATE`, runtime authorizer, `append(event)` only, duplicate rejection, atomic stream-head and sequence allocation, hash chain | The shared helper applies `synchronous=NORMAL` and cannot provide append-only, identity, sequencing, or chaining | REQ-006, REQ-007, REQ-008; AC-4, AC-5, AC-6 | `scripts/db/helper.py` lines 44-70 and 335; no audit store connection exists | `tests/audit_store/test_store.py` | Verified |
| `tools/check_db_separation.py` | Modify: add the audit domain to `TABLE_OWNERSHIP`, `_schema_ddl()`, and the path-registration inventory | The CI gate compares each database's DDL tables against its ownership entry; an unregistered audit store is a gap | REQ-011; AC-9 | `TABLE_OWNERSHIP` line 64, `DB_PATH_REGISTRATIONS` line 149, `_schema_ddl()` lines 166-181 have no `audit` entry; CI runs `uv run python tools/check_db_separation.py` | `tests/tools/test_check_db_separation.py` | Verified |
| `tools/generate_reference_table.py` | Modify: add `scripts/audit_store/ddl.py` as a `db_schema_versions` source | The manifest is generated from named sources; the store's DDL authority must appear in it | REQ-011, REQ-012; AC-9, AC-10 | `sources` in `registry/manifests/db_schema_versions.yaml`; `build_manifest("db_schema_versions")` at line 1049 | `tests/tools/test_generate_reference_table.py` | Verified |
| `registry/manifests/db_schema_versions.yaml` | Modify: regenerate with the audit schema entry | The committed manifest is the reference table the documentation cites | REQ-011; AC-9 | Current manifest lists `eventbus` and `mcp_dedup` schema entries only | `tests/tools/test_generate_reference_table.py` | Verified |
| `tests/tools/test_generate_reference_table.py` | Modify: update the pinned `db_schema_versions` entry list | The test pins the exact entry list, so a new source changes the assertion | REQ-011; AC-9 | Pins at line ~353 assert `("schema", "eventbus")` and `("schema", "mcp_dedup")` only | itself | Verified |
| `tests/audit_store/test_package_contract.py` | Create: asserts the package imports nothing from `agent` or `mcp_servers` and matches the declared contract | The layer rule is enforced by `import-linter`; the repository keeps a test that names the declared contract | REQ-010, REQ-013; AC-8, AC-11 | `.importlinter` root_packages has six packages and no `audit_store`; current run reports 9 contracts, 0 broken | itself | Verified |
| `.importlinter` | Modify: add `audit_store` to `root_packages` and a contract that it imports nothing from `agent`, `mcp_servers`, `rag`, `db` | A new package must be added to the contract deliberately, per the issue's Constraint | REQ-010; AC-8 | `skills/DESIGN.md` Shared Vocabulary; existing contracts cover `shared`, `db`, `rag`, `mcp_servers`, `eventbus` | `tests/audit_store/test_package_contract.py` | Verified |
| `docs/41_db/db_10_audit_store.md` | Modify: record the event contract fields and meanings, the normalization map, DDL and store identity, append-only guarantees, refusal behavior, and the stream choice once decided | The doc exists and states the domain is describable only once approved; the Issue requires the contract documented | REQ-001, REQ-003, REQ-004, REQ-005, REQ-007, REQ-012; AC-1, AC-2, AC-3, AC-5, AC-10 | `docs/41_db/db_10_audit_store.md` sections: DDL authority, Store identity, Lifecycle, Verification references, Keywords | `tests/docs/test_db_ownership_boundaries.py` | Verified |
| `docs/00_index.md` | Modify: add the task-scope row for the audit store domain | `docs/00_index.md` and `routing.md` have no task-scope row for the audit store doc, so the mapping is missing | REQ-012; AC-10 | `docs/00_index.md` "Document References by Task" has no audit row; `grep auditsql` in governance names the open issues only | `tests/docs/test_db_ownership_boundaries.py` | Verified |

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
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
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
| `scripts/shared/write_outcome.py` | The outcome vocabulary the contract must source as an opaque closed enum, and the older `build_write_audit_fields` key set to absorb | `scripts/audit_store/events.py`; REQ-002, REQ-003 |
| `scripts/shared/schema_fingerprint.py` | The only mechanism that accepts or refuses a persisted database (`assert_matches`, `expected_fingerprint`) | `scripts/audit_store/identity.py`; REQ-005 |
| `scripts/shared/mcp_dedup_schema.py` | Store-identity and DDL-authority precedent (store uuid, generation, `user_version`, marker, refusal states); must not be imported into `audit_store` | `scripts/audit_store/identity.py`, `scripts/audit_store/ddl.py`; REQ-005 |
| `scripts/shared/mcp_dedup.py` | The refusal states and open-store pattern to mirror without a cross-layer import | `scripts/audit_store/identity.py`; REQ-005, REQ-010 |
| `scripts/db/helper.py` | Shows the current `PRAGMA synchronous=NORMAL` behavior the audit store must not inherit | `scripts/audit_store/store.py`; REQ-006 |
| `scripts/agent/audit_event_emitter.py` | The live `event`/`ts` event names and the `task_id` holding a turn ID that the normalization map must cover | `scripts/audit_store/events.py`; REQ-002, REQ-003 |
| `scripts/agent/tool_audit.py` | The `ToolApprovalEvent` carrying both `task_linkage` and `turn_id`, the reason the rename must be atomic | `scripts/audit_store/events.py`; REQ-003 |
| `scripts/mcp_servers/audit.py` | The MCP `AuditRecord`/`AuditEmission` shape and the `error_type` vocabulary to enumerate for the closed set | `scripts/audit_store/events.py`; REQ-002, REQ-003 |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | INV-01 single write owner and INV-02 no client store path key, which decide the store's ownership and path handling | REQ-007; the approval gate in Unknowns |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Current `NC-004` and `AAL-043` state for the approval gate | Unknowns |
| `rules/persisted-schema-change.md` | The checklist applied to the new persisted schema, recorded in Design | REQ-004, REQ-005 |
| `skills/DESIGN.md` | The import-layer contract the new package must satisfy | REQ-010 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-002): one field has one meaning for Agent and MCP callers, and `event_type`,
  `outcome`, `error_code` accept only values from the closed sets, tested per value.
- AC-2 (REQ-003): the contract exposes only normalized names; no `event`, `ts`, `error_type`,
  `mcp_request_id`, or turn-as-`task_id` field remains in the DTO.
- AC-3 (REQ-004, REQ-005): a fresh database is created from the canonical DDL; existing schema drift
  and store-identity mismatch are refused before any modification.
- AC-4 (REQ-006): WAL and `synchronous=FULL` are enabled on the store connection.
- AC-5 (REQ-007): duplicate event IDs are rejected and the runtime connection cannot execute
  arbitrary SQL, `UPDATE`, `DELETE`, or DDL.
- AC-6 (REQ-008): `event_seq` is allocated in the same transaction as the insert; a stream-sequence
  conflict is rejected; committed events remain visible after the connection is reopened without a
  clean close; `record_hash` recomputes from `previous_hash` with the fixed canonical serialization.
- AC-7 (REQ-009): an oversized event, a `details_json` key outside the per-`event_type` allow-list, and
  a string value matching an absolute-path or URL pattern are rejected.
- AC-8 (REQ-010): `PYTHONPATH=scripts uv run lint-imports` passes with the audit contract present.
- AC-9 (REQ-011): `uv run python tools/check_db_separation.py` passes with the audit domain
  registered, and the regenerated manifest and its pinned test agree.
- AC-10 (REQ-012): `uv run python tools/run_validation_gates.py` passes for the changed docs, and the
  index has a task-scope row for the audit store.
- AC-11 (REQ-013): `uv run pytest tests/audit_store/ -q` passes.

## Tests
- Unit tests, `tests/audit_store/test_events.py` (REQ-001, REQ-002, REQ-003, REQ-009): DTO validation,
  closed vocabularies against the enumerated live values, normalization mapping, `details_json`
  allow-list, size limits.
- Unit tests, `tests/audit_store/test_ddl.py` (REQ-004): DDL creation in memory through
  `apply_ddl_in_memory` and the INSERT-only guard.
- Unit tests, `tests/audit_store/test_identity.py` (REQ-005): identity stamp on a fresh store,
  fingerprint mismatch refused before any write.
- Unit tests, `tests/audit_store/test_store.py` (REQ-006, REQ-007, REQ-008): pragmas, authorizer
  denials, duplicate rejection, sequence conflict, atomic insert plus stream-head update, and
  durability across a reopened connection.
- Unit test, `tests/audit_store/test_package_contract.py` (REQ-010): no import from `agent` or
  `mcp_servers`, and the declared contract matches `.importlinter`.
- Existing gates re-run unchanged: `tests/tools/test_check_db_separation.py`,
  `tests/tools/test_generate_reference_table.py`, `tests/docs/test_db_ownership_boundaries.py`,
  `tests/deploy/test_init_db_schema_gate.py` (REQ-011).
- Integration tests (IPC, queue, shutdown, crash-then-reopen, concurrent multi-client load) are not in
  this Plan: they belong to the Unit B writer scope.
- Full validation per `rules/toolchain.md` (format → lint → type → arch → security → test → coverage)
  and the taxonomy gate; new tests are `contract` tests for the closed vocabularies and the append-only
  interface, and no `characterization` test is added for code that does not exist yet.

## Documentation Impact
- Yes. `docs/41_db/db_10_audit_store.md` must record the event contract and field meanings, the
  normalization map, canonical DDL, store identity, append-only guarantees, and the refusal behavior
  (REQ-001, REQ-003, REQ-004, REQ-005, REQ-007, REQ-012); the doc is named here through
  `docs/00_index.md`'s "Document References by Task", which currently has no row for it, so
  `docs/00_index.md` gains that task-scope row. The generated reference table is updated through
  `registry/manifests/db_schema_versions.yaml` per REQ-011.

## Assumptions
- The package lives at the `shared` level of the layer contract, so `agent` and `mcp_servers` may both
  import it and it imports nothing from them (issue 002's own layer-risk note).
- Store path ownership follows ADR-018 INV-02: no client store path key, so `scripts/db/config.py` and
  `config/agent.toml` are not modified and the store path is passed as an argument.
- The store-identity pattern from `mcp_dedup` is re-implemented inside `audit_store` rather than
  extracted into a shared neutral module; extraction is a separate scope decision and is not taken
  here.
- Closed vocabularies are frozen to the values currently emitted by code plus the contract's own
  values; no value is dropped from a live emitter (issue 002's adversarial note).
- Unit tests use a temporary database, consistent with the production-database isolation tests.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The ADR-018 decisions the issue's Constraint requires (IPC mechanism, caller authentication, permissions, fail-closed) are recorded as `Proposed`; `NC-004` and `AAL-043` are open | No recorded owner approval; `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` Status is `Proposed` | Owner sign-off comment on this Plan entry per `rules/coding.md` Explicit sign-off gates. The owner's 2026-12-03 decision scoped this Plan to Unit A only, so no row here depends on an unapproved decision; the approval itself is still outstanding and keeps the gate open for the Unit B writer process | False (resolved for this Plan's rows by the recorded 2026-12-03 scoping decision; the sign-off gate stays open for the Unit B writer process, which is out of this Plan's scope) |
| UNK-02 | Whether `stream_id` is one stream per `service_instance_id` or a single global stream | Owner decision recorded nowhere in the repository; the issue lists it as open | Owner decision, recorded in the contract doc; per-instance streams are assumed for DDL shape in Design, and the choice does not change which files are rows | False |
| UNK-03 | The exact closed value sets for `event_type` and `error_code` are enumerated from code but not confirmed complete for values emitted outside `scripts/` | `scripts/shared/secrets_masker.py`, named by the issue as a defense-in-depth reference, does not exist | Enumerate from the files listed in Reference Files and confirm no emitter outside `scripts/` emits audit values; stop if a live value is missing from the frozen set | False |
| UNK-04 | Whether `tools/generate_reference_table.py` can absorb a new manifest source without exceeding the recorded tools module-size gate | Current size 52945 B, grandfathered at that recorded size in `tools/check_module_size_tools_baseline.txt`; adding a source increases it | Run the tools module-size gate after the change; if it fails, the offset or split decision needs owner confirmation | False |
| UNK-05 | The `write_outcome` spelling (`confirmed-not-applied` hyphen versus the memo's `confirmed_not_applied` underscore) | The decision belongs to issue 004, which is not processed yet | Issue 004 decides the spelling; this Plan carries the outcome as an opaque enum sourced from `scripts/shared/write_outcome.py` so only one definition changes | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`' rows — this
table analyzes change-impact risk for those same files; it is not a separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/__init__.py` | Create | Low (new package, no existing caller) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/audit_store/events.py` | Create | Low (new module; the only future consumers are the emitters migrated by issue 003) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/audit_store/ddl.py` | Create | Medium (read by `tools/check_db_separation.py::_schema_ddl()` and by the manifest generator, so a DDL change moves two gates at once) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/audit_store/identity.py` | Create | Low (new module; refusal states are new behavior for a store that does not exist yet) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/audit_store/store.py` | Create | Medium (the append path is the single write owner every later issue depends on; the durability pragmas differ from `scripts/db/helper.py`) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tools/check_db_separation.py` | Modify | Medium (CI runs it on every change; adding a domain changes the ownership inventory that `tests/deploy/test_init_db_schema_gate.py` also imports) | 10 | High (100% single author) | not applicable (not rsynced) |
| `tools/generate_reference_table.py` | Modify | Medium (already at its grandfathered module size; one new source can trip the tools module-size gate — UNK-04) | 9 | High (100% single author) | not applicable (not rsynced) |
| `registry/manifests/db_schema_versions.yaml` | Modify | Low (generated output; the pinned test is the only consumer) | 13 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_generate_reference_table.py` | Modify | Low (pins the entry list only; `rg -c` over `tests/` shows no other test asserts the manifest entries) | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_package_contract.py` | Create | Low (new test, no existing caller) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `.importlinter` | Modify | Medium (the contract file governs all nine existing contracts; adding a package re-runs every contract) | 1 | High (100% single author) | not applicable (not rsynced) |
| `docs/41_db/db_10_audit_store.md` | Modify | Low (the doc is currently only approved-pending; the docs consistency gate reads it for stale claims) | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/00_index.md` | Modify | Medium (the task-scope table is read by `tools/_docs_index.py` for every doc lookup) | 1 | High (100% single author) | not applicable (rsynced) |

## Design
Path B classification: a new top-level `scripts/audit_store/` package, cross-layer import surface,
a persisted schema, and a new service/process. The four Path B analyses were completed before this
section; the service and process parts belong to Unit B and are described only as boundary facts.

Architecture:
- `audit_store` is a leaf package in the layer contract, at the same level as `shared`: it may be
  imported by `agent` and `mcp_servers`, and it imports nothing from `agent`, `mcp_servers`, `rag`, or
  `db`. `.importlinter` gains the package and one forbidden-import contract for it.
- Internal order is contract first: `events.py` (shape and vocabularies), `ddl.py` (DDL derived from
  the shape), `identity.py` (identity and fingerprint), `store.py` (connection and append path). No
  module in the package imports a later module.
- Dependency graph for the affected consumers, from one consumer scan per seed recorded in
  `/tmp/opencode/scans/`: `AuditRecord` (eventbus and mcp_servers definitions), `AuditEmission`,
  `tool_audit`, `mcp_dedup_schema`, `schema_fingerprint`, `scripts/db/helper.py`,
  `scripts/shared/mcp_dedup.py`, `tools/check_db_separation.py`, `deploy/init_db.sh`,
  `scripts/agent/audit_event_emitter.py`. `audit_call_state` has zero consumers because the table does
  not exist. None of these consumers is a target row here: emission migration is issue 003.

Persisted schema check (`rules/persisted-schema-change.md`, applies to the new store):
- DDL authority is a single module-level canonical string in `scripts/audit_store/ddl.py`, matching the
  `mcp_dedup` precedent, and `tools/check_db_separation.py::_schema_ddl()` must read it so table
  ownership and the DDL inventory agree.
- Acceptance or refusal of a persisted database happens only through
  `scripts/shared/schema_fingerprint.py::assert_matches`; `identity.py` builds the expected
  fingerprint from the canonical DDL and refuses drift before any write.
- Version stamp: `PRAGMA user_version` is set at creation only; there is no migration runner for the
  audit store, so the first version is 1 and drift is refused rather than migrated.
- FTS and virtual tables: none in the audit DDL, so the fingerprint's virtual-statement handling does
  not apply.
- No migration step is planned for an existing `audit.sqlite`; no such file exists, and
  `deploy/init_db.sh` creation and identity verification are recorded here as the gate's expectation,
  not as a target row.

Store identity: store UUID, generation, `PRAGMA user_version`, schema fingerprint, installation marker,
and the same refusal states as `mcp_dedup`, implemented in `identity.py` without importing MCP dedup
modules.

Append-only enforcement: `sqlite3.Connection.set_authorizer` on the runtime connection denies
`DELETE`, `UPDATE`, and DDL; the DDL carries `NOT NULL` and uniqueness on `event_id`; the INSERT-only
guard is enforced in code, not by triggers, because the maintenance connection for retention belongs
to issue 005.

Sequencing and hash chain: `event_seq` is allocated inside the same `BEGIN IMMEDIATE` transaction as
the insert by reading and updating `audit_stream_heads` for `stream_id`;
`record_hash = SHA-256(canonical_json(event without record_hash) || previous_hash)` with canonical
serialization fixed by the `orjson` option set `OPT_SORT_KEYS`. DDL is written for per-`service_instance_id`
streams, which is the assumption recorded in Assumptions pending UNK-02.

Historical analysis: the audit files are low-churn in the last 30 days (`audit_event_emitter.py`,
`scripts/mcp_servers/audit.py`, `scripts/shared/write_outcome.py`), and `tools/generate_reference_table.py`
is the highest-churn target row; `fill_affected_areas.py` recomputes the values for the frozen rows.

Operational dependency inspection: no process holds the audit store today because the store does not
exist; no listening socket exists for the audit writer on this host, and no `AF_UNIX` usage exists in
`scripts/`. Nothing was skipped for lack of tooling except `grimp`, `networkx`, and
`universal-ctags`, which are not installed; `pyan3`, `pydeps`, `ast-grep`, `bandit`, `vulture`,
`radon`, `diff-cover`, `import-linter`, `pip-audit`, `ss`, and `fuser` are available.

Validation quality baseline: `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not
integration and not production_paths_allowed and not repo_scan"` reports 1 failed, 17549 passed, 4
skipped, where the single failure is `tests/tools/test_check_workitem_structure.py`
template-leftover caused by this unfilled Plan scaffold. diff-cover reports no covered diff lines for a
documentation-only change, so the coverage baseline is 0. Vulture on `scripts/` at 80% confidence
reports 11 findings, none in audit files; bandit on `scripts/` reports 45 Low, 0 Medium, 0 High;
`PYTHONPATH=scripts uv run lint-imports` reports 9 contracts KEPT, 0 broken.

## Implementation steps
Each step description cites rows of `Implementation Target Files` in 1-indexed row order.

1. **Phase 1: Contract definition**
   - [ ] Create the package marker with the package docstring and no imports from `agent`,
     `mcp_servers`, `rag`, or `db` (REQ-010; `scripts/audit_store/__init__.py`)
   - [ ] Define the typed event model, the closed vocabularies frozen from the enumerated live values,
     the normalization map as code comments pointing to the doc table, `details_json` allow-list, and
     event-size limits (REQ-001, REQ-002, REQ-003, REQ-009; `scripts/audit_store/events.py`)
2. **Phase 2: DDL and store identity**
   - [ ] Write the single canonical DDL string for the five audit tables derived from the contract
     (REQ-004, REQ-007; `scripts/audit_store/ddl.py`)
   - [ ] Implement store identity with the `mcp_dedup` pattern and the fingerprint refusal path
     (REQ-005; `scripts/audit_store/identity.py`)
3. **Phase 3: Append-only store**
   - [ ] Implement the dedicated connection with WAL, `synchronous=FULL`, `foreign_keys=ON`, bounded
     `busy_timeout`, `BEGIN IMMEDIATE`, runtime authorizer, duplicate rejection, atomic stream-head and
     sequence allocation, and the hash chain (REQ-006, REQ-007, REQ-008; `scripts/audit_store/store.py`)
4. **Phase 4: Inventory and gate registration**
   - [ ] Register the audit domain in `TABLE_OWNERSHIP`, `_schema_ddl()`, and the path-registration
     inventory (REQ-011; `tools/check_db_separation.py`)
   - [ ] Add the audit DDL module as a `db_schema_versions` source (REQ-011, REQ-012;
     `tools/generate_reference_table.py`)
   - [ ] Regenerate the committed manifest (REQ-011; `registry/manifests/db_schema_versions.yaml`)
   - [ ] Update the pinned entry list to the regenerated manifest (REQ-011;
     `tests/tools/test_generate_reference_table.py`)
5. **Phase 5: Layer contract and package test**
   - [ ] Add `audit_store` to `root_packages` and a forbidden-import contract that it imports nothing
     from `agent`, `mcp_servers`, `rag`, or `db` (REQ-010; `.importlinter`)
   - [ ] Add the package-contract test that names the declared contract (REQ-010;
     `tests/audit_store/test_package_contract.py`)
6. **Phase 6: Documentation**
   - [ ] Write the contract fields and meanings, the normalization map, DDL and store identity,
     append-only guarantees, and refusal behavior (REQ-001, REQ-003, REQ-004, REQ-005, REQ-007,
     REQ-012; `docs/41_db/db_10_audit_store.md`)
   - [ ] Add the task-scope row for the audit store domain (REQ-012; `docs/00_index.md`)
7. **Phase 7: Deployment and verification**
   - [ ] Unit tests for the package files, run per the Validation plan (REQ-013;
     `tests/audit_store/test_events.py`, `tests/audit_store/test_ddl.py`,
     `tests/audit_store/test_identity.py`, `tests/audit_store/test_store.py`)
   - [ ] Deployment check: confirm `deploy/deploy.sh` needs no per-file copy list for the new package
     (rsync of `scripts/` wholesale) and that `deploy/init_db.sh` is the place a future audit store
     creation step belongs, which is not modified by this Plan (REQ-011, REQ-005); no target row, so
     this step is validation only and creates no service or `init.d` unit (Unit B)

### Release units
N/A: no release unit — every phase passes validation alone within Unit A.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/__init__.py` | Unit | `uv run pytest tests/audit_store/test_package_contract.py -q` | Package imports nothing from `agent`, `mcp_servers`, `rag`, `db` |
| `scripts/audit_store/events.py` | Unit | `uv run pytest tests/audit_store/test_events.py -q` | Closed vocabularies accept only enumerated values; normalization names; `details_json` allow-list and size limits reject violations |
| `scripts/audit_store/ddl.py` | Unit | `uv run pytest tests/audit_store/test_ddl.py -q` | Canonical DDL builds the five tables in memory and the INSERT-only guard holds |
| `scripts/audit_store/identity.py` | Unit | `uv run pytest tests/audit_store/test_identity.py -q` | Fresh store stamped; fingerprint or identity mismatch refused before any write |
| `scripts/audit_store/store.py` | Unit | `uv run pytest tests/audit_store/test_store.py -q` | Pragmas applied; authorizer denies `UPDATE`/`DELETE`/DDL; duplicate and sequence conflict rejected; insert and stream-head update atomic; visible after reopen |
| `tools/check_db_separation.py` | Unit (existing) | `uv run python tools/check_db_separation.py` and `uv run pytest tests/tools/test_check_db_separation.py -q` | Audit domain registered in ownership, DDL inventory, path registrations; no new finding |
| `tools/generate_reference_table.py` | Unit (existing) | `uv run pytest tests/tools/test_generate_reference_table.py -q` | Audit schema source appears in the generated manifest and matches the pinned list |
| `registry/manifests/db_schema_versions.yaml` | Unit (generated) | `uv run python tools/generate_reference_table.py` | Manifest regenerated with the audit entry; committed content agrees |
| `tests/tools/test_generate_reference_table.py` | Unit | `uv run pytest tests/tools/test_generate_reference_table.py -q` | Pinned entry list includes the audit schema entry |
| `tests/audit_store/test_package_contract.py` | Unit | `uv run pytest tests/audit_store/test_package_contract.py -q` | Declared contract matches `.importlinter` |
| `.importlinter` | Static analysis | `PYTHONPATH=scripts uv run lint-imports` | All contracts KEPT, including the audit package contract |
| `docs/41_db/db_10_audit_store.md` | Docs gate | `git add -N docs/41_db/db_10_audit_store.md && uv run python tools/run_validation_gates.py` | No stale claim, no unregistered Needs-Confirmation marker, no drift |
| `docs/00_index.md` | Docs gate | `uv run python tools/run_validation_gates.py` | Task-scope row resolves for the audit store doc |
| Full suite | Impact-radius and coverage | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` then `uv run diff-cover` | New audit tests pass; no unrelated failure; the prior single failure is the unfilled-scaffold artifact and disappears once the Plan is filled |
| Taxonomy and structure gates | Static | `uv run python tools/finalize_plan.py plans/20261203-072812_auditsql002_audit-event-store-contract.md --stage pre-freeze` | Pass, then `--stage post-freeze` reports no overlap conflict |

## Risks
- **Risk**: `tools/generate_reference_table.py` is already at its grandfathered module size, so adding a
  manifest source can break the tools module-size gate → **Mitigation**: measure the size after the
  change (UNK-04); do not add a suppression, offset, or split without owner confirmation.
- **Risk**: freezing the closed vocabularies from the memo can drop a live value emitted by current
  code → **Mitigation**: enumerate values from `scripts/agent/audit_event_emitter.py`,
  `scripts/agent/tool_audit.py`, `scripts/mcp_servers/audit.py` and each server before freezing; treat
  `write_outcome` as an opaque enum sourced from `scripts/shared/write_outcome.py` so the spelling
  decision stays in one definition (issue 004).
- **Risk**: `ToolApprovalEvent` carries both `task_linkage` and `turn_id`, so `task_linkage`→`task_id`
  collides with the existing wrong `task_id`; a field-by-field rename would silently change meaning →
  **Mitigation**: perform the rename as one atomic DTO change in `scripts/audit_store/events.py` and do
  not touch the emitters in this Plan (issue 003 migrates emission).
- **Risk**: cross-layer reuse of the `mcp_dedup` identity pattern through an import would break the
  layer contract → **Mitigation**: re-implement in `identity.py`; extraction into a shared neutral
  module is a separate scope decision, not taken here.
- **Risk**: the approval gate for the writer process decisions is open, so an implementation could
  encode an unapproved IPC, authentication, or permission choice (likelihood: moderate if Unit B were
  row-scoped now; none within Unit A) → **Mitigation**: Unit B is out-of-scope and no target row depends
  on those decisions; the gate is recorded as UNK-01 with the sign-off channel being a comment on this
  Plan entry, and a later Unit B Plan cannot be frozen until it is answered.
- **Risk**: the DB separation and schema-fingerprint gates currently pass only because no audit store
  exists; the new package's connection path may trigger a finding for an unregistered store path →
  **Mitigation**: register the domain in the same change and re-run the gates before freeze.
- **Risk**: issue 003 and issue 004 depend on this Plan, and their Issues cannot be archived while
  this Plan is unfrozen or their dependency is open → **Mitigation**: report Blocked for those cycles;
  do not archive them until this Plan is `Frozen` and their dependency rows pass.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Contract definition: `scripts/audit_store/__init__.py`, `scripts/audit_store/events.py` | Completed | — | 20261203-140054 |  |
| 2 | DDL and store identity: `scripts/audit_store/ddl.py`, `scripts/audit_store/identity.py` | Completed | — | 20261203-140054 |  |
| 3 | Append-only store: `scripts/audit_store/store.py` | Completed | — | 20261203-140054 |  |
| 4 | Inventory and gate registration: `tools/check_db_separation.py`, `tools/generate_reference_table.py`, `registry/manifests/db_schema_versions.yaml`, `tests/tools/test_generate_reference_table.py` | Completed | — | 20261203-140054 |  |
| 5 | Layer contract and package test: `.importlinter`, `tests/audit_store/test_package_contract.py` | Completed | — | 20261203-140054 |  |
| 6 | Documentation: `docs/41_db/db_10_audit_store.md`, `docs/00_index.md` | Completed | — | 20261203-140054 |  |
| 7 | Deployment and verification (validation only, no target row) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | UNK-01: ADR-018 writer-process decisions are `Proposed` (`NC-004`, `AAL-043` open), so Unit B could not be row-scoped; the owner decided on 2026-12-03 to scope this Plan to Unit A only, which unblocked the freeze but left the approval itself open | Partially (scope decided; approval outstanding) | 20261203 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| `implementations/20261203-103937_1_scripts_audit_store___init__.py.md` | 1 | Procedure | Completed | — | — |
| `implementations/20261203-103937_2_scripts_audit_store_events.py.md` | 1 | Procedure | Completed | — | — |
| `implementations/20261203-103937_3_scripts_audit_store_ddl.py.md` | 2 | Procedure | Completed | — | — |
| `implementations/20261203-103937_4_scripts_audit_store_identity.py.md` | 2 | Procedure | Completed | — | — |
| `implementations/20261203-103937_5_scripts_audit_store_store.py.md` | 3 | Procedure | Completed | — | — |
| `implementations/20261203-103937_6_tools_check_db_separation.py.md` | 4 | Procedure | Completed | — | — |
| `implementations/20261203-103937_7_tools_generate_reference_table.py.md` | 4 | Procedure | Completed | — | — |
| `implementations/20261203-103937_8_registry_manifests_db_schema_versions.yaml.md` | 4 | Procedure | Completed | — | — |
| `implementations/20261203-103937_9_tests_tools_test_generate_reference_table.py.md` | 4 | Procedure | Completed | — | — |
| `implementations/20261203-103937_10_tests_audit_store_test_package_contract.py.md` | 5 | Procedure | Completed | — | — |
| `implementations/20261203-103937_11_.importlinter.md` | 5 | Procedure | Completed | — | — |
| `implementations/20261203-103937_12_docs_41_db_db_10_audit_store.md.md` | 6 | Procedure | Completed | — | — |
| `implementations/20261203-103937_13_docs_00_index.md.md` | 6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261201-182227_auditsql002_audit-event-store-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261203-072812
- **Evidence revision**: 2846ba7e21e04e9a678c79f49b371bf72c6736a7
- **Related target files**: `scripts/audit_store/__init__.py`, `scripts/audit_store/events.py`,
  `scripts/audit_store/ddl.py`, `scripts/audit_store/identity.py`, `scripts/audit_store/store.py`,
  `tools/check_db_separation.py`, `tools/generate_reference_table.py`,
  `registry/manifests/db_schema_versions.yaml`, `tests/tools/test_generate_reference_table.py`,
  `tests/audit_store/test_package_contract.py`, `.importlinter`, `docs/41_db/db_10_audit_store.md`,
  `docs/00_index.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (canonical event contract field list) | `scripts/audit_store/events.py` | 1 | AC-1 | `tests/audit_store/test_events.py` | Explicit in issue |
| REQ-001 | Documentation Impact | `docs/41_db/db_10_audit_store.md` | 6 | AC-1 | docs gate (`tools/run_validation_gates.py`) | Explicit in issue |
| REQ-002 | Unresolved Questions (closed vocabularies) plus Adversarial Verification (enumerate live values) | `scripts/audit_store/events.py` | 1 | AC-1 | `tests/audit_store/test_events.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (normalize existing models) plus Adversarial Verification (`build_write_audit_fields`, `ToolApprovalEvent`) | `scripts/audit_store/events.py` | 1 | AC-2 | `tests/audit_store/test_events.py` | Confirmed by repository evidence |
| REQ-003 | Documentation Impact (normalization map table) | `docs/41_db/db_10_audit_store.md` | 6 | AC-2 | docs gate | Explicit in issue |
| REQ-004 | Required Changes (canonical DDL) | `scripts/audit_store/ddl.py` | 2 | AC-3 | `tests/audit_store/test_ddl.py` | Explicit in issue |
| REQ-004 | Documentation Impact (DDL) | `docs/41_db/db_10_audit_store.md` | 6 | AC-3 | docs gate | Explicit in issue |
| REQ-005 | Required Changes (store identity) and Design (persisted schema check) | `scripts/audit_store/identity.py` | 2 | AC-3 | `tests/audit_store/test_identity.py` | Confirmed by repository evidence |
| REQ-005 | Documentation Impact (store identity) | `docs/41_db/db_10_audit_store.md` | 6 | AC-3 | docs gate | Explicit in issue |
| REQ-006 | Required Changes (Audit Writer connection pragmas); `scripts/db/helper.py` `synchronous=NORMAL` | `scripts/audit_store/store.py` | 3 | AC-4 | `tests/audit_store/test_store.py` | Confirmed by repository evidence |
| REQ-007 | Required Changes (append-only constraints) and Proposed Realization Approach (`set_authorizer`) | `scripts/audit_store/ddl.py` | 2 | AC-5 | `tests/audit_store/test_ddl.py` | Explicit in issue |
| REQ-007 | Required Changes (append-only constraints) and Proposed Realization Approach (`set_authorizer`) | `scripts/audit_store/store.py` | 3 | AC-5 | `tests/audit_store/test_store.py` | Derived from confirmed evidence |
| REQ-007 | Documentation Impact (append-only guarantees, failure behavior) | `docs/41_db/db_10_audit_store.md` | 6 | AC-5 | docs gate | Explicit in issue |
| REQ-008 | Required Changes (atomic stream sequencing, hash chain) and Design | `scripts/audit_store/store.py` | 3 | AC-6 | `tests/audit_store/test_store.py` | Explicit in issue |
| REQ-009 | Required Changes (event-size limits) and Proposed Realization Approach (secret hygiene) | `scripts/audit_store/events.py` | 1 | AC-7 | `tests/audit_store/test_events.py` | Explicit in issue |
| REQ-010 | Constraints (import-layer contract) and Adversarial Verification (layer risk); `.importlinter` root_packages | `scripts/audit_store/__init__.py` | 1 | AC-8 | `tests/audit_store/test_package_contract.py` | Confirmed by repository evidence |
| REQ-010 | Adversarial Verification (add the package to `.importlinter` deliberately) | `.importlinter` | 5 | AC-8 | `PYTHONPATH=scripts uv run lint-imports` | Confirmed by repository evidence |
| REQ-010 | Adversarial Verification (layer contract test) | `tests/audit_store/test_package_contract.py` | 5 | AC-8 | itself | Confirmed by repository evidence |
| REQ-011 | Target Files or Areas and Design (inventory gates scan `scripts/`); `tools/check_db_separation.py` lines 64, 149, 166-181 | `tools/check_db_separation.py` | 4 | AC-9 | `tests/tools/test_check_db_separation.py` | Confirmed by repository evidence |
| REQ-011 | Documentation Impact (canonical references generated from manifests); `tools/generate_reference_table.py` line 1049 | `tools/generate_reference_table.py` | 4 | AC-9 | `tests/tools/test_generate_reference_table.py` | Confirmed by repository evidence |
| REQ-011 | `registry/manifests/db_schema_versions.yaml` sources | `registry/manifests/db_schema_versions.yaml` | 4 | AC-9 | `tests/tools/test_generate_reference_table.py` | Confirmed by repository evidence |
| REQ-011 | Pinned entry list at `tests/tools/test_generate_reference_table.py` line ~353 | `tests/tools/test_generate_reference_table.py` | 4 | AC-9 | itself | Confirmed by repository evidence |
| REQ-012 | Documentation Impact | `docs/41_db/db_10_audit_store.md` | 6 | AC-10 | docs gate | Explicit in issue |
| REQ-012 | `docs/00_index.md` "Document References by Task" has no audit row; `routing.md` Docs → task mapping | `docs/00_index.md` | 6 | AC-10 | docs gate | Confirmed by repository evidence |
| REQ-013 | Testing Expectations (unit tests) | `tests/audit_store/test_package_contract.py` | 5 | AC-11 | Validation plan: `uv run pytest tests/audit_store/ -q` (the other new test files, `tests/audit_store/test_events.py`, `tests/audit_store/test_ddl.py`, `tests/audit_store/test_identity.py`, `tests/audit_store/test_store.py`, are Validation plan entries, not target rows) | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261203-103937 -->
