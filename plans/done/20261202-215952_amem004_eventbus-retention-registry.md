## Goal
- Close the only actionable remainder of the EventBus retention issue without changing any approved decision: implement the documented `latest_available_seq` bound as a read-path value exposed through the `/health` retention snapshot, and add the automated evidence for two already-documented claims that currently have no test.

## Priority
High

## Scope
- **In-Scope**: the read-path bound getter in `scripts/eventbus/retention.py`; its exposure as one key of the `/health` `retention` snapshot; tests for the value, for the snapshot key, and for the documented rule that connection, token, TTL, and restart events are not a decommission; wording updates to the two documents whose pins this Plan changes; regeneration of the generated reference outputs the new public symbol enters; citation of the new tests in the invariant-coverage manifest; re-recording the docs size ceiling the regenerated index block exceeds; the deploy hand-off for the two `scripts/` files.
- **Out-of-Scope**: every item that changes the approved minimal model recorded in `AAL-042` — explicit administrative registration, actor, reason-code and decommission-time columns, normal-versus-forced decommission and the fail-while-unprocessed rule, the consumer-ID reuse prohibition, per-event or per-consumer legal holds, and an ADMIN read-and-set operation for `legal_hold` (legal-hold semantics is inside `AAL-042`'s review trigger); the shape of the HTTP 410 body; the one-Event-per-cycle throughput question; any `config/` or `deploy/` change; any DDL change, schema-fingerprint move, or archive-and-recreate. Each out-of-scope item is recorded as an Unknown with its options and consequences, not decided here.
- **Dependencies**: none open. The sibling that filed the purge, replay floor, HTTP 410, and health signals is closed and archived, so the fix order the Issue required is satisfied, and this Plan does not repeat its 37 executed procedures. This Plan is a prerequisite for the two later documentation-sync and validation-gate issues named in the Issue.
  - **Depends on**: N/A: no open Plan or Issue dependency; the sibling that carried the purge, replay floor, HTTP 410, and health signals is closed.

## Background
The Issue is bundle item H-04. Its Background is stale: the registry, `retention_state`, the eligibility predicate, the purge unit, the dedicated retention task, the decommission route, the health signals, and the replay floor are implemented on `master`, and `AAL-042` carries an approver and a date in a deliberately minimal approved form. `EVENTBUS-002` was deleted while its implementation half was unfinished, so a documented claim now has no Known Issue entry and no automated evidence. The remaining work is a delta: one documented value with no implementation, and documented claims whose test evidence does not exist. The registry model itself is an approved decision, so this Plan implements only what the documents already state.

## Problem
`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` and `docs/24_eventbus/eventbus_11_replay_endpoint.md` state that `latest_available_seq` is the highest retained `seq`, and `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md` states that the two bounds bound the retained history. No code produces that value: the name has no match under `scripts/`. The reporting surface for retention state is the `/health` `retention` snapshot, whose key set is pinned by `docs/24_eventbus/eventbus_10_health_endpoint.md` at six keys, so the implementation and the pin disagree. Separately, `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` Decision Detail 18 states that authorization TTL expiry is not a decommission, and ADR-006 Decision Detail 18 states that connected subscribers, authorization generations, offsets, and delivery rows are each insufficient to identify the participant set; no test asserts that a disconnect, a token or TTL expiry, or a restart leaves `retention_participants` unchanged, so those documented claims have no automated evidence.

## Reason for Change
The Issue's actionable remainder is this gap, and it is the only part of the Issue that can be executed without a new owner decision. Leaving it unfilled keeps a documented-but-unimplemented claim with no inventory entry, which is what the governance rule for unused and unverified claims exists to prevent, and keeps storage growth unbounded because nothing reports the upper bound of the retained history. The implementation is read-path only, so it does not reopen the schema decision.

## Implementation Intent
Add one read-only getter in the module that already owns the retention read path, expose it through the snapshot that already reports retention state, and read it inside the existing single database-lock acquisition so no new lock contention or second read is introduced. Do not add a column, do not touch the schema fingerprint, and do not change the pinned HTTP 410 body. Prove the already-documented participant rules with tests, and prove the new value with tests. Record evidence by extending the citations of the invariant entries that already cover these claims, because creating an invariant identifier is a governance decision this Plan cannot make. Write no approval text, approver, or date.

## Requirements
- `REQ-001`: `scripts/eventbus/retention.py` computes `latest_available_seq` as the highest `seq` still retained, as a read-path query over `events`, with no persisted state and no DDL change.
- `REQ-002`: `scripts/eventbus/health_route.py` reports that value as the `latest_available_seq` key of the `retention` snapshot, read in the same lock acquisition as the existing state and count read; the documented empty-when-retention-disabled or read-failed behavior is unchanged.
- `REQ-003`: tests cover the value (populated store, empty store, store after a purge) and the snapshot key in the populated case while the empty-snapshot pin still holds.
- `REQ-004`: tests cover the documented rule that a disconnect, a token expiry, an authorization TTL expiry, and a restart do not change `retention_participants`.
- `REQ-005`: the documents that pin the changed contracts are updated — the `retention` snapshot key list and the implementation reference for the bounds sentence — and the generated reference outputs that the new public symbol enters are regenerated.
- `REQ-006`: the new tests are recorded as automated evidence by extending the `cited:` lists of the invariant-coverage entries that already cover these claims; no new invariant identifier is created.
- `REQ-007`: no approved decision is changed and no approval text is written; the items that would change `AAL-042`'s minimal model stay out of scope with their options and consequences recorded for the owner.

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/retention.py` | Modify | Add `get_latest_available_seq` as the read-path counterpart of `get_earliest_available_seq`: `MAX(seq)` over the rows still in `events` | `REQ-001`, AC-001 | The three documents state the bound (`adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` line 98, `eventbus_11_replay_endpoint.md` line 68, `eventbus_05_dlq_offsets_and_delivery_semantics.md` line 199) and `grep` finds no `latest_available_seq` under `scripts/`; the module already owns the `retention_state` read path (`get_earliest_available_seq` at line 129) and is 11361 B, under the 24576 B `scripts/` module-size gate `rules/tool-gates.md` row 21 (checked in Step 2 and Step 3) | `tests/eventbus/test_eventbus_retention.py` | Verified |
| `scripts/eventbus/health_route.py` | Modify | Add the `latest_available_seq` key to the `retention` snapshot read through the existing `run_with_db_lock` acquisition | `REQ-002`, AC-002 | `docs/24_eventbus/eventbus_10_health_endpoint.md` names `scripts/eventbus/health_route.py` as the schema owner; the snapshot block builds six keys from `get_retention_state` and `count_blocked_events` (checked in Step 3); 13642 B, under the 24576 B gate | `tests/eventbus/test_eventbus_health.py` | Verified |
| `tests/eventbus/test_eventbus_retention.py` | Modify | Add the bounds tests for the new getter and the tests that a disconnect and a restart leave `retention_participants` unchanged | `REQ-003`, `REQ-004`, AC-003, AC-004 | `TestParticipantRegistry` asserts registration at first ACK and the decommission update only, and no test in the file asserts that a connection, token, or lifecycle event leaves the registry unchanged (checked in Step 2 and Step 3) | `tests/eventbus/test_eventbus_retention.py` | Verified |
| `tests/eventbus/test_eventbus_health.py` | Modify | Assert the new snapshot key in the populated case; keep the empty-snapshot assertion that already pins the disabled case | `REQ-003`, AC-003 | Line 823 asserts `body["retention"] == {}`; the populated assertions name single keys, so no test pins the key count (checked in Step 3) | `tests/eventbus/test_eventbus_health.py` | Verified |
| `tests/eventbus/test_authz_generation_ttl.py` | Modify | Add the test that an authorization TTL expiry does not change `retention_participants` | `REQ-004`, AC-004 | The file covers TTL expiry against the in-force generation and never reads `retention_participants` (checked in Step 2 and Step 3); the claim is `adr_02_04_013_eventbus-authentication-authorization.md` Decision Detail 18 | `tests/eventbus/test_authz_generation_ttl.py` | Verified |
| `docs/24_eventbus/eventbus_10_health_endpoint.md` | Modify | Add `latest_available_seq` to the pinned `retention` key list, keeping the empty-snapshot sentence unchanged | `REQ-002`, `REQ-005`, AC-002, AC-005 | Line 102 lists exactly six keys and states the snapshot is empty while retention is disabled or the state read fails (checked in Step 2); 10388 B, under `MAX_SIZE` 32768 B | `tests/eventbus/test_eventbus_health.py` | Verified |
| `docs/24_eventbus/eventbus_11_replay_endpoint.md` | Modify | Name `get_latest_available_seq` as the implementation reference for the retained-history bounds sentence | `REQ-005`, AC-005 | Line 68 states both bounds; line 70 names `get_earliest_available_seq` in `scripts/eventbus/retention.py` as the enforcing implementation, while the upper bound has no implementation reference (re-verified in Step 3a: the citation said line 68 for the symbol, which resolves to line 70); 3902 B, under `MAX_SIZE` 32768 B | `tests/tools/test_check_docs_structure.py` | Verified |
| `registry/manifests/eventbus_api.yaml` | Modify | Regenerate from live sources so the new public symbol is listed | `REQ-005`, AC-005 | `tools/TOOL_DESCRIPTIONS.md` records that `generate_reference_table.py --manifests` writes `registry/manifests/*.yaml` and re-renders the guarded blocks, and `--check` exits 1 on drift; the manifest already lists `retention.py` symbols including `get_earliest_available_seq` (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |
| `docs/24_eventbus/eventbus_08_reference_api.md` | Modify | Regenerated guarded block: one new symbol row for `scripts/eventbus/retention.py` | `REQ-005`, AC-005 | The document states the signature table is generated from the source, and `tools/generate_reference_table.py` maps `eventbus_api` to it; 18112 B, under `MAX_SIZE` 32768 B (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |
| `registry/manifests/invariant_coverage.yaml` | Modify | Generated from the index matrix row written by the next row, so that the entry that already covers these claims (ADR-006 INV-19, participant registry) carries the new test node ids | `REQ-006`, AC-006 | Step 3a correction of the direction: `tools/generate_reference_table.py`'s `_MANIFEST_SOURCES` maps `invariant_coverage` to `docs/10_adr/adr_01_index.md`, and fact manifests including `invariant_coverage` have no guard block of their own (lines 497-500, 525, 549), so this file is not hand-edited and the citation text comes from the index row. Entries at lines 258-268 (INV-19) and 269-274 (INV-20) cite the existing `tests/eventbus/test_eventbus_retention.py` and `tests/eventbus/test_eventbus_replay_floor.py` classes; every entry carries an `invariant` field, so a new claim would require a new invariant identifier, which is an owner decision. INV-20's wording covers only the floor and the HTTP 410 response, so no new test extends it; the entry the bounds tests extend is recorded as UNK-07, and the health snapshot test has no covering entry (UNK-06) | `tests/tools/test_check_adr_invariant_matrix.py` | Verified |
| `docs/10_adr/adr_01_index.md` | Modify | Hand-edited matrix row: add the new citations to the `ADR-006 INV-19` row under the `## ADR Invariant Verification Matrix` heading, the source the manifest is generated from | `REQ-006`, AC-006 | Step 3a correction: the matrix rows are hand-authored, and this file's guard blocks are at lines 72-91, 101-134 and 140-153, none of which contains the matrix; `tools/check_adr_invariant_matrix.py` verifies that each cited node exists (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |
| `tools/_docs_size_exceptions.py` | Modify | Re-record the `adr_01_index.md` ceiling at the size the file reaches after the hand-edited matrix row grows it | `REQ-006`, AC-006 | The recorded ceiling equals the accepted size, and `adr_01_index.md` is currently 51470 B at exactly that ceiling, so any growth fails `tools/check_docs_structure.py`; the file header requires a dated comment naming the procedure that accepted a new ceiling; separately, this file is 20342 B, under the 24576 B `tools/` module-size gate (`rules/tool-gates.md` row 22, baseline `tools/check_module_size_tools_baseline.txt`, which only shrinks) and has no entry in that baseline, so the added comment does not fail that gate (checked in Step 3) | `tests/tools/test_check_docs_structure.py` | Verified |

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
| `scripts/eventbus/schema.sql` | Confirms that no DDL change is required: `retention_state` keeps its five columns and the value is read from `events`, so the schema fingerprint does not move and no archive-and-recreate is triggered | `scripts/eventbus/retention.py`, `REQ-001` |
| `scripts/eventbus/delivery_repo.py` | The approved registration path is the transaction of a Consumer's first successful ACK; this Plan must not turn it into an explicit registration | `REQ-007` |
| `scripts/eventbus/admin_route.py` | The approved decommission operation updates `retention_participants` unconditionally; this Plan leaves that behavior unchanged | `REQ-007` |
| `scripts/eventbus/replay_route.py` | The HTTP 410 body is pinned by `docs/24_eventbus/eventbus_11_replay_endpoint.md` as exactly three keys, so the new value must not be added to it | `REQ-005`, `REQ-007` |
| `scripts/eventbus/subscribe_route.py` | The resume-position comparison uses the same persisted floor; a read-path getter must not change the check order or its side-effect-free property | `REQ-001` |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Canonical owner of the bounds claim and of the invariant evidence table; read to keep the claim wording and to confirm no decision-text change is needed | `REQ-001`, `REQ-006` |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Canonical owner of Decision Detail 18, the claim the new TTL test proves; read to confirm the test asserts exactly that claim | `REQ-004`, `REQ-006` |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | `AAL-042`'s approved minimal form and its review trigger; read to confirm that this Plan changes no approved decision and writes no approval text | `REQ-007` |
| `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md` | States the bounds as a delivery rule; read to confirm its wording stays true with no change | `REQ-005` |
| `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` | Describes `retention_state` columns; read to confirm no schema section changes because no column is added | `REQ-001` |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Owns the retention threshold keys; read to confirm no configuration key is added or changed | `REQ-002` |
| `docs/24_eventbus/eventbus_02_api-reference-index.md` | Endpoint and role inventory; read to confirm it stays unchanged because this Plan adds no endpoint | `REQ-002` |
| `docs/00_index.md` | Task-scope mapping that names the documents a documentation update must go through | `REQ-005` |
| `rules/persisted-schema-change.md` | The fingerprint gate that this Plan must not trigger; read to confirm the read-only getter does not move the fingerprint | `REQ-001` |
| `rules/toolchain.md` | The validation sequence and the diff-cover threshold the Validation plan applies | `REQ-003`, `REQ-004` |
| `tools/check_db_separation.py` | The table-name inventory that lists `retention_participants` and `retention_state`; read to confirm no inventory change | `REQ-001` |
| `config/documentation_canonical_sources.toml` | Canonical-source entries for the EventBus behavior and bootstrap DDL; read to confirm the implementation stays inside the registered source path | `REQ-001` |

## Acceptance Criteria
- `AC-001` (`REQ-001`): a test shows that the value equals the highest `seq` still in `events`, that an empty store reports the documented no-purge state, and that the value moves only when a purge removes the highest retained Event.
- `AC-002` (`REQ-002`): `/health` reports `latest_available_seq` in the `retention` snapshot when retention state is readable, and the documented empty snapshot for a disabled retention task or a failed read still reports no key.
- `AC-003` (`REQ-003`): the bounds tests and the health snapshot test run in the suite and the diff-scoped coverage for the two changed `scripts/` files is at or above the threshold in `rules/toolchain.md` section 7.
- `AC-004` (`REQ-004`): a disconnect, a token expiry, an authorization TTL expiry, and a restart each leave `retention_participants` unchanged in an automated test.
- `AC-005` (`REQ-005`): `uv run python tools/generate_reference_table.py --check --type eventbus` reports no drift between the manifest, the guarded block, and the live sources, and the pinned key list in the health document matches the implementation.
- `AC-006` (`REQ-006`): the new test node ids appear in the invariant-coverage citations for the entries that already cover these claims, and `uv run python tools/check_adr_invariant_matrix.py` reports every cited node as existing.
- `AC-007` (`REQ-007`): no approval text, approver, or date is written, no approved decision is restated as changed, and the out-of-scope items remain recorded as Unknowns with options and consequences.

## Tests
- `REQ-003` bounds: unit tests in `tests/eventbus/test_eventbus_retention.py` for `MAX(seq)` over retained Events, the empty-store case, and the case where the highest retained Event is purged.
- `REQ-003` snapshot: integration test in `tests/eventbus/test_eventbus_health.py` asserting the new key in the populated snapshot; the existing assertion that the snapshot is empty while retention is disabled must still pass.
- `REQ-004` participant stability: integration tests that a subscriber disconnect, a token expiry, an authorization TTL expiry, and a service restart do not change `retention_participants`, in `tests/eventbus/test_eventbus_retention.py` and `tests/eventbus/test_authz_generation_ttl.py`.
- `REQ-005` generated outputs: `tests/tools/test_generate_reference_table.py` and `tests/tools/test_check_docs_structure.py` gates re-run after the manifest and the guarded blocks are regenerated.
- `REQ-006` evidence: `tools/check_adr_invariant_matrix.py` verifies the cited node ids after the citations are extended.
- Run the sequence in `rules/toolchain.md` through `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Yes, for the two documents whose pins this Plan changes and for the generated blocks. Through `docs/00_index.md`'s task-scope table, the affected scopes are Event Bus (HTTP API) for the health snapshot key list, Event Bus (persistence) and Event Bus (API ref) for the bounds claim and its generated signature table, and ADR Index for the invariant-coverage matrix rows. `docs/00_governance/governance_03_issue-and-uncertainty-management.md` is not updated: no Known Issue or Approval Ledger entry is created or closed from this Plan, because the out-of-scope items need the owner's decision and the AI must not draft approval text.

## Assumptions
- `latest_available_seq` is a read-path value, not persisted state, so no column is added, the schema fingerprint does not move, and the existing `eventbus.sqlite` is not archived and recreated.
- The `/health` `retention` snapshot is the reporting surface for retention state, because the health document names `scripts/eventbus/health_route.py` as the schema owner and the HTTP 410 body is pinned as exactly three keys; therefore the value is not added to a response body.
- The snapshot keeps its documented empty-when-disabled semantics, so the key is absent while `retention_enabled` is false, which is the production default in `config/eventbus.toml`.
- The new tests are at the same level as the existing EventBus tests (FastAPI `TestClient` integration tests with direct DB seeding, no stubbing), and the test files stay in the same test-taxonomy section as their modules.
- No `tools/*.py` file is added or removed, so `tools/TOOL_DESCRIPTIONS.md` needs no new row.
- The running EventBus service must be restarted for the change to take effect; that is the user's decision at deploy time.
- The overlap on `docs/10_adr/adr_01_index.md` with the plan `auditsql001` (Audit Writer process boundary) is judged compatible per Step 8b: that plan adds the ADR List and domain-authority rows for a new ADR and the invariant rows the new ADR declares, while this Plan extends the `cited:` lists of the existing ADR-006 and ADR-013 entries. The two designs do not contradict each other on that file. If both are implemented, the file's recorded size ceiling is re-recorded by whichever plan implements later, and this Plan's row covers that re-recording for its own block growth.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether this Issue should be merged into the sibling that filed the purge, replay floor, HTTP 410, and health signals | The sibling is already archived, so no merge is actionable; the decision is a user decision about record keeping | User decision; this Plan treats the Issue as a delta issue over the closed sibling, so no target row changes | False |
| UNK-02 | Whether the owner amends `AAL-042` or ADR-006 Decision Detail 18 for explicit registration, actor, reason-code and decommission-time columns, normal-versus-forced decommission, the fail-while-unprocessed rule, consumer-ID reuse, and per-event or per-consumer legal holds | No approved decision text covers these; the AI cannot draft the approval | Owner decision presented as options with consequences in `Design`; implementation stops if the answer changes a row in this Plan, which it does not | False |
| UNK-03 | Whether an ADMIN read-and-set operation for `legal_hold` is legal-hold semantics under `AAL-042`'s review trigger, or an implementation detail of the already-approved flag | The documents define the flag and its effect but name no writer; the Issue's own verification claims the operation needs no approval while `AAL-042`'s trigger covers legal-hold semantics | Owner decision; the flag currently has no production writer, so an endpoint contract would have to be written in the admin documentation before implementation | False |
| UNK-04 | Whether the HTTP 410 body should also carry `latest_available_seq`, as the Issue's proposed approach states | The documented body is pinned as exactly `{"error", "requested_seq", "earliest_available_seq"}`, so a fourth key is a contract change | Owner decision; the plan implements the health snapshot only and lists the response body as out of scope | False |
| UNK-05 | Whether one Event per retention cycle is acceptable for the backlog at the configured interval | No production backlog measurement exists; the production `eventbus.sqlite` is effectively empty at the time of analysis | Operational measurement after the value is reported; no target row depends on the answer | False |
| UNK-06 | Which invariant entry, if any, covers the `/health` `retention` snapshot reporting, so the new `tests/eventbus/test_eventbus_health.py` node id can be cited | No row in `docs/10_adr/adr_01_index.md`'s ADR Invariant Verification Matrix states the snapshot reporting claim, and every manifest entry must carry an `invariant` field | Owner decision; creating an invariant identifier is not an AI action. The procedure documents write no citation for this test, so AC-006 is met only for the entries that already cover the claims | False |
| UNK-07 | Whether the bounds tests extend the ADR-006 INV-19 row or the ADR-006 INV-20 row | INV-20's wording covers only the floor and the HTTP 410 response, while the new tests prove the upper edge of the retained history, which is the claim stated by the INV-19 row; the Plan's `Design` section names both entries | Owner decision. The procedures assume INV-19 and add nothing to INV-20; if the owner chooses otherwise the citation text changes, not the tests | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/retention.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/eventbus/health_route.py` | Modify | Medium | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_retention.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_health.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_authz_generation_ttl.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_10_health_endpoint.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_11_replay_endpoint.md` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/eventbus_api.yaml` | Modify | Low | 14 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_08_reference_api.md` | Modify | Medium | 13 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/invariant_coverage.yaml` | Modify | Medium | 18 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_01_index.md` | Modify | Medium | 30 | High (100% single author) | not applicable (rsynced) |
| `tools/_docs_size_exceptions.py` | Modify | Low | 15 | High (100% single author) | not applicable (not rsynced) |

## Design
**Path B classification.** More than three modification targets, a public response-shape
change, a generated-inventory change, and cross-module effects (implementation, tests,
documentation, generated manifests): Path B per `SKILL.md` Routing.

**Architecture and dependency direction.** `eventbus` may import `shared` only, and no other
layer may import it, per `.importlinter` (9 contracts kept, verified in Step 3). `scripts/eventbus/health_route.py`
already imports `scripts/eventbus/retention.py`, so the new getter adds no import edge and no
cycle. The getter lives in the module that already owns the retention read path, so the layer's
responsibility does not move.

**Data ownership and single writer.** `scripts/eventbus/retention.py` is the only module that writes
`retention_state` (`_record_cycle_result`) and the only module that reads the persisted floor. The
new function is read-only over `events` and does not write any row, so the single-writer model is
unchanged and no new state is created. The health route continues to read through one
`run_with_db_lock` acquisition; the value is added to that same acquisition rather than to a second
one, so lock contention and the request-local consistency rule in `docs/24_eventbus/eventbus_11_replay_endpoint.md` are
unchanged.

**Public contract.** The added key is additive to the `retention` snapshot, whose schema is named as
owned by `scripts/eventbus/health_route.py` in `docs/24_eventbus/eventbus_10_health_endpoint.md`; the pinned
key list there is the only contract text this Plan changes. The HTTP 410 body is not changed, so no
consumer that parses the error body is affected. `tests/eventbus/test_eventbus_health.py` is the
consumer that pins the snapshot, and no test pins the key count, so the addition does not break an
existing assertion.

**Consumer scan** (`tools/scan_change_consumers.py --seed latest_available_seq --seed retention_state --seed retention_participants`; testmon data 0.1 days old, candidates only, so a missing consumer is not evidence of absence):
- `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md`, `docs/24_eventbus/eventbus_11_replay_endpoint.md`, `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` — the claim consumers: one target row for the implementation reference, the others `not affected` because their wording stays true with a read-path implementation.
- `scripts/eventbus/retention.py`, `scripts/eventbus/health_route.py` — target rows.
- `scripts/eventbus/schema.sql`, `scripts/eventbus/delivery_repo.py`, `scripts/eventbus/admin_route.py`, `scripts/eventbus/replay_route.py`, `scripts/eventbus/subscribe_route.py` — reference rows; `not affected` because this Plan changes no DDL, no registration path, no decommission route, and no error body.
- `tests/eventbus/test_eventbus_retention.py`, `tests/eventbus/test_eventbus_health.py`, `tests/eventbus/test_authz_generation_ttl.py` — target rows; `tests/eventbus/test_eventbus_replay_floor.py` is `not affected` because it seeds `retention_state` directly and asserts the floor only.
- `tools/check_db_separation.py` — reference row, `not affected`: the table-name inventory does not change because no table is added.
- `tools/_docs_size_exceptions.py` — target row, because the regenerated index block exceeds its recorded ceiling.
- `docs/10_adr/adr_01_index.md` and `registry/manifests/invariant_coverage.yaml` — target rows: the guard block is generated from the manifest, so an added citation changes both.

**Predictable fallout check.**
- Module size: `scripts/eventbus/retention.py` 11361 B and `scripts/eventbus/health_route.py` 13642 B, both under the 24576 B `check_module_size.py` gate after the change, so no split row is required. `tools/_docs_size_exceptions.py` is 20342 B, under its own `tools/` gate (24576 B, `rules/tool-gates.md` row 22). `tests/` is not covered by the module-size gate, so the existing test files (28463 B and 36606 B) are not a gate finding.
- Skill size: no covered instruction file gains text; `not affected`.
- Pinned counts: `tests/eventbus/test_eventbus_health.py` pins the empty snapshot (`body["retention"] == {}`) but no test pins the populated key count; the health document's key list is the pin that changes, which is already a target row. `tools/check_db_separation.py`'s table inventory is unchanged.
- Tool inventory: no tool added or removed; `not affected`.
- Generated blocks: `registry/manifests/eventbus_api.yaml` and `registry/manifests/invariant_coverage.yaml` are fact manifests with guarded doc blocks; `generate_reference_table.py --check` compares them against live sources in CI, so the regenerated outputs are target rows.
- Docs size ceilings: `docs/10_adr/adr_01_index.md` sits at exactly its recorded ceiling, so the regenerated block needs a re-recorded ceiling; the changed EventBus documents are under `MAX_SIZE`.

**Validation quality baseline** (run once against the current content of each Python target):
- `radon cc`: `scripts/eventbus/retention.py` top function `retention_loop` B (6), with `get_earliest_available_seq` A (2); a `MAX(seq)` getter is A (2), so the module's worst function does not change. `scripts/eventbus/health_route.py` `health_check` E (39); adding one key to an already-built dictionary does not add a branch, so the grade stays E (39) and no new complexity baseline is needed.
- `vulture --min-confidence 80`: no finding in either target file. Findings at 60 confidence are FastAPI route handlers read through decorators, not this change.
- `bandit -c pyproject.toml`: no finding in either target file; the whole-`scripts/` run reports pre-existing findings unrelated to this change.
- diff-cover (`rules/toolchain.md` section 7): current coverage is 93% for `scripts/eventbus/retention.py` and 98% for `scripts/eventbus/health_route.py`; the Plan must keep the diff-scoped coverage at or above the 90% threshold, which requires the new getter and the snapshot key to be executed by the new tests.

**Historical analysis.** 30-day change counts from `tools/fill_affected_areas.py`: `docs/10_adr/adr_01_index.md` 30,
`registry/manifests/invariant_coverage.yaml` 18, `tools/_docs_size_exceptions.py` 15,
`registry/manifests/eventbus_api.yaml` 14, `docs/24_eventbus/eventbus_08_reference_api.md` 13,
`scripts/eventbus/health_route.py` 6, `docs/24_eventbus/eventbus_10_health_endpoint.md` 5,
`tests/eventbus/test_authz_generation_ttl.py` 7, `tests/eventbus/test_eventbus_health.py` 3,
`docs/24_eventbus/eventbus_11_replay_endpoint.md` 2, `scripts/eventbus/retention.py` 1,
`tests/eventbus/test_eventbus_retention.py` 1. Every file has a single author, so Bus Factor is High for each row.
The generated files churn more than the source implementation, which is why the generated blocks are target rows
rather than an assumed side effect, and the two lowest-churn files are the ones with no automated evidence.

**Operational dependency inspection.** `uv run pip-audit` reports pre-existing advisories in installed packages unrelated to the EventBus change; no dependency is added, removed, or version-changed by this Plan. Live state at analysis time: the EventBus service is listening on `127.0.0.1:8015` and holds `/opt/llm/db/eventbus.sqlite`, so the deployed change takes effect only after a service restart, which is the user's decision. No database file is opened by a second process, and no lock conflict is expected from a read-only query.

**Design decision — where the value is exposed.** Alternatives: (a) the `/health` retention snapshot, chosen, because the health document already names that snapshot as the reporting surface for retention state and the change is additive; (b) the HTTP 410 body, rejected, because `docs/24_eventbus/eventbus_11_replay_endpoint.md` pins that body as exactly three keys and adding a key is a contract change; (c) persisted state in `retention_state`, rejected, because the value is derivable from `events`, and adding a column would be a persisted-schema change with an exact fingerprint and archive-and-recreate consequences on the production database. Compatibility impact of the chosen option: consumers that read the snapshot key by key are unaffected; a consumer that assumes a fixed key set would need the same assumption relaxed, and no test in the repository makes that assumption.

**Design decision — evidence recording.** Extending the `cited:` lists of the existing INV-19 and INV-20 entries is chosen over creating a claim row, because every entry in `registry/manifests/invariant_coverage.yaml` carries an `invariant` field and assigning a new invariant identifier is a governance decision the AI cannot make. If the owner prefers separate rows for the bounds claim and for ADR-013 Decision Detail 18, that decision must be recorded in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` first.

**Owner decision options for the out-of-scope items** (recorded, not decided):
- Option 1, keep the approved minimal model: the registry stays as `consumer_id`, `status`, `registered_at`, `updated_at`, registration stays at first ACK, and the fail-closed decommission rule and audit columns are not implemented. Consequence: the Issue's Required Changes stay unmet and `AAL-042` remains the record of a minimal model.
- Option 2, amend the decision: add the actor, reason-code, and decommission-time columns, define normal-versus-forced decommission and consumer-ID reuse, and define legal-hold semantics including who may set the flag. Consequence: an additive schema change under `rules/persisted-schema-change.md`, and because EventBus uses an exact fingerprint with archive-and-recreate, an upgrade would archive the existing `eventbus.sqlite`; the owner must accept that. The AI must not draft the approval.

## Implementation steps
1. **Phase 1: Read-path implementation**
   - [ ] Add the read-path bound getter to `scripts/eventbus/retention.py` (REQ-001; row 1).
   - [ ] Report it as the `latest_available_seq` key of the `retention` snapshot in `scripts/eventbus/health_route.py`, read inside the existing single lock acquisition (REQ-002; row 2).
2. **Phase 2: Automated evidence**
   - [ ] Add the bounds tests, and the tests that disconnect, token expiry, and restart do not change `retention_participants`, to `tests/eventbus/test_eventbus_retention.py` (REQ-003, REQ-004; row 3).
   - [ ] Assert the new snapshot key in `tests/eventbus/test_eventbus_health.py` while the empty-snapshot assertion still passes (REQ-003; row 4).
   - [ ] Add the authorization TTL expiry test for ADR-013 Decision Detail 18 in `tests/eventbus/test_authz_generation_ttl.py` (REQ-004; row 5).
3. **Phase 3: Pins, generated outputs, and evidence citation**
   - [ ] Update the pinned `retention` key list in `docs/24_eventbus/eventbus_10_health_endpoint.md` (REQ-002, REQ-005; row 6).
   - [ ] Name the implementation reference for the bounds sentence in `docs/24_eventbus/eventbus_11_replay_endpoint.md` (REQ-005; row 7).
   - [ ] Regenerate `registry/manifests/eventbus_api.yaml` and the guarded block in `docs/24_eventbus/eventbus_08_reference_api.md` with `uv run python tools/generate_reference_table.py --manifests --type eventbus` (REQ-005; rows 8 and 9).
   - [ ] Write the new test node ids in the hand-authored `ADR-006 INV-19` row of `docs/10_adr/adr_01_index.md`, the source the invariant manifest is generated from, without creating a new invariant identifier (REQ-006; row 11). The entry the bounds tests extend is UNK-07, and the health snapshot test has no covering entry (UNK-06).
   - [ ] Regenerate `registry/manifests/invariant_coverage.yaml` from that row with `uv run python tools/generate_reference_table.py --manifests`, and re-record the `adr_01_index.md` ceiling in `tools/_docs_size_exceptions.py` for the growth the row causes (REQ-006; rows 10 and 12).
4. **Phase 4: Deployment and verification**
   - [ ] Hand off to `skills/deploy/SKILL.md` for `scripts/eventbus/retention.py` and `scripts/eventbus/health_route.py`, with the prerequisite that this change is committed and pushed first and that deploying and restarting the EventBus service is the user's decision (REQ-002; rows 1 and 2).
   - [ ] After deployment, confirm `/health` reports the new key with retention enabled and confirm no schema fingerprint move or archive-and-recreate occurred (REQ-001, REQ-002; rows 1 and 2).

### Release units
**Unit**: read-path change and its generated reference outputs | **Phases**: 1, 3 | **Reason**: `tools/generate_reference_table.py --check` compares the committed manifest and the guarded doc block against live sources, so Phase 1 alone leaves the manifest stale against the new public symbol and fails the CI gate until Phase 3 regenerates it.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/eventbus/retention.py` | Unit | `uv run pytest tests/eventbus/test_eventbus_retention.py -q` | Bounds tests pass; `MAX(seq)` is the reported value and an empty store reports the documented state |
| `scripts/eventbus/health_route.py` | Integration | `uv run pytest tests/eventbus/test_eventbus_health.py -q` | The populated snapshot reports the new key; the disabled-case assertion still reports an empty snapshot |
| `tests/eventbus/test_eventbus_retention.py`, `tests/eventbus/test_eventbus_health.py`, `tests/eventbus/test_authz_generation_ttl.py` | Integration, single-target then full suite | `uv run pytest tests/eventbus/ -n logical -q` and `uv run python tools/check_test_taxonomy.py` | All pass; no existing assertion is weakened; test-taxonomy gate clean |
| `registry/manifests/eventbus_api.yaml`, `docs/24_eventbus/eventbus_08_reference_api.md` | Generated-block check | `uv run python tools/generate_reference_table.py --manifests --type eventbus` then `uv run python tools/generate_reference_table.py --check --type eventbus` | The new symbol appears in the manifest and in the guarded block; `--check` reports no drift |
| `docs/24_eventbus/eventbus_10_health_endpoint.md`, `docs/24_eventbus/eventbus_11_replay_endpoint.md` | Docs gate | `uv run python tools/check_docs_structure.py docs/24_eventbus/eventbus_10_health_endpoint.md docs/24_eventbus/eventbus_11_replay_endpoint.md` | Passes; both files stay under `MAX_SIZE` |
| `registry/manifests/invariant_coverage.yaml`, `docs/10_adr/adr_01_index.md` | Docs and inventory gate | `uv run python tools/check_adr_invariant_matrix.py` and `uv run python tools/generate_reference_table.py --check` | Every cited node id exists; the guard block matches the manifest |
| `tools/_docs_size_exceptions.py`, `docs/10_adr/adr_01_index.md` | Docs size gate | `uv run python tools/check_docs_structure.py docs/10_adr/adr_01_index.md` | Passes after the ceiling is re-recorded with a dated comment |
| `scripts/` as a whole | Architecture and quality gates | `uv run lint-imports`, `uv run bandit -q -r scripts/ -c pyproject.toml`, `uv run vulture scripts/eventbus/ --min-confidence 80` | 9 contracts kept; no new finding in the target files |
| Full diff | Coverage gate | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | At or above 90% on the changed lines |
| All changed files | Combined gate entry point | `uv run python tools/run_validation_gates.py` (run `git add -N` for a new file first) | Passes with the existing baselines unchanged |

## Risks
- **Risk**: the new key changes a response shape that a consumer may treat as fixed → **Mitigation**: the change is additive, the health document's key list is updated in the same change, and no test pins the populated key count; the pinned HTTP 410 body is not touched.
- **Risk**: reading `MAX(seq)` adds work to the health request path and could increase lock contention → **Mitigation**: the read is added inside the existing single `run_with_db_lock` acquisition, so no second acquisition is created; `query_duration_high` and `lock_wait_high` thresholds continue to report it.
- **Risk**: the value is absent from the snapshot while retention is disabled, which is the production default, so the documented bound may look unimplemented in a live check → **Mitigation**: the documented empty-snapshot behavior is stated in the acceptance criterion and verified by a test with retention enabled, and the plan states that absence is the documented behavior, not a defect.
- **Risk**: extending `cited:` lists without a new invariant identifier leaves the bounds claim attached to INV-19 or INV-20, which could read as a taxonomy stretch → **Mitigation**: only entries that already cover the participant set and the retained-history floor are extended, and no new identifier is invented; if the owner wants separate rows, that decision is recorded first.
- **Risk**: the regenerated ADR index block exceeds its recorded size ceiling and fails the docs gate → **Mitigation**: the ceiling is re-recorded with a dated comment in the same change, and the block content comes from the tool rather than hand-written rows.
- **Risk**: the out-of-scope items are read as an implementation refusal → **Mitigation**: each is recorded as an Unknown with options and consequences for the owner, and no approval text is written.
- **Risk**: the deployed service keeps running the old code until restart, so `/health` does not report the new key after deployment → **Mitigation**: the deploy step states the restart prerequisite and that restarting the service is the user's decision.
- **Risk**: testmon or stale coverage data could make the coverage gate report an unrelated result → **Mitigation**: the coverage gate is run in full mode from a fresh `coverage.xml`, and the testmon data age is recorded in the consumer scan.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read-path implementation: getter in `scripts/eventbus/retention.py`, snapshot key in `scripts/eventbus/health_route.py` | Completed | — | 20261203-004042 | Phase 1; rows 1 and 2; release unit with Phase 3 |
| 2 | Automated evidence: bounds, snapshot key, and non-decommission tests | Completed | — | 20261203-004042 | Phase 2; rows 3, 4, 5 |
| 3 | Pins, generated outputs, and evidence citation | Completed | — | 20261203-004042 | Phase 3; rows 6-12; runs after Phase 1 and Phase 2 |
| 4 | Deployment and verification hand-off | Pending | — | — | Phase 4; approval gate, user decision; hand-off not executed: deploy and service restart are the user's decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker. The out-of-scope owner decisions do not gate any row in this Plan | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261202-223503_01_scripts_eventbus_retention.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261202-223503_02_scripts_eventbus_health_route.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261202-223503_03_tests_eventbus_test_eventbus_retention.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-223503_04_tests_eventbus_test_eventbus_health.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-223503_05_tests_eventbus_test_authz_generation_ttl.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-223503_06_docs_24_eventbus_eventbus_10_health_endpoint.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261202-223503_07_docs_24_eventbus_eventbus_11_replay_endpoint.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261202-223503_08_registry_manifests_eventbus_api.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261202-223503_09_docs_24_eventbus_eventbus_08_reference_api.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261202-223503_10_registry_manifests_invariant_coverage.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261202-223503_11_docs_10_adr_adr_01_index.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261202-223503_12_tools__docs_size_exceptions.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261127-085932_amem004_eventbus-retention-registry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261202-215952
- **Evidence revision**: `f7f7fcce38266111dfb769029b691db3ca98057f`
  (the HEAD at which the evidence was verified, printed by `tools/check_evidence_freshness.py record`; the annotation is kept off the field line because the tool reads that line as the field value)
- **Related target files**: `scripts/eventbus/retention.py`, `scripts/eventbus/health_route.py`,
  `tests/eventbus/test_eventbus_retention.py`, `tests/eventbus/test_eventbus_health.py`,
  `tests/eventbus/test_authz_generation_ttl.py`, `docs/24_eventbus/eventbus_10_health_endpoint.md`,
  `docs/24_eventbus/eventbus_11_replay_endpoint.md`, `registry/manifests/eventbus_api.yaml`,
  `docs/24_eventbus/eventbus_08_reference_api.md`, `registry/manifests/invariant_coverage.yaml`,
  `docs/10_adr/adr_01_index.md`, `tools/_docs_size_exceptions.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue "Problem"; `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` line 98, `docs/24_eventbus/eventbus_11_replay_endpoint.md` line 68, `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md` line 199; no match for `latest_available_seq` under `scripts/` | `scripts/eventbus/retention.py` | Phase 1 | AC-001 | Unit tests in `tests/eventbus/test_eventbus_retention.py` | Confirmed by repository evidence |
| REQ-002 | Issue "Problem"; `docs/24_eventbus/eventbus_10_health_endpoint.md` line 102 | `scripts/eventbus/health_route.py` | Phase 1 | AC-002 | Integration test in `tests/eventbus/test_eventbus_health.py` | Confirmed by repository evidence |
| REQ-002 | `docs/24_eventbus/eventbus_10_health_endpoint.md` line 102 pinned key list | `docs/24_eventbus/eventbus_10_health_endpoint.md` | Phase 3 | AC-002, AC-005 | `uv run python tools/check_docs_structure.py docs/24_eventbus/eventbus_10_health_endpoint.md` | Confirmed by repository evidence |
| REQ-003 | Issue "Required Changes" item 3 (bounded-test gap) | `tests/eventbus/test_eventbus_retention.py` | Phase 2 | AC-003 | `uv run pytest tests/eventbus/test_eventbus_retention.py -q` | Explicit in issue |
| REQ-003 | Issue "Required Changes" item 3 (bounded-test gap) | `tests/eventbus/test_eventbus_health.py` | Phase 2 | AC-003 | `uv run pytest tests/eventbus/test_eventbus_health.py -q` | Explicit in issue |
| REQ-004 | Issue "Required Changes" item 3; `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` Decision Detail 18 (line 117) | `tests/eventbus/test_eventbus_retention.py` | Phase 2 | AC-004 | `uv run pytest tests/eventbus/test_eventbus_retention.py -q` | Explicit in issue |
| REQ-004 | `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` Decision Detail 18 (line 117) | `tests/eventbus/test_authz_generation_ttl.py` | Phase 2 | AC-004 | `uv run pytest tests/eventbus/test_authz_generation_ttl.py -q` | Derived from confirmed evidence |
| REQ-005 | Issue "Required Changes" item 4 (documentation sync) | `docs/24_eventbus/eventbus_11_replay_endpoint.md` | Phase 3 | AC-005 | `uv run python tools/check_docs_structure.py docs/24_eventbus/eventbus_11_replay_endpoint.md` | Explicit in issue |
| REQ-005 | Generated inventory of public symbols in `scripts/eventbus/retention.py` | `registry/manifests/eventbus_api.yaml` | Phase 3 | AC-005 | `uv run python tools/generate_reference_table.py --check --type eventbus` | Confirmed by repository evidence |
| REQ-005 | Generated guarded block fed by `registry/manifests/eventbus_api.yaml` | `docs/24_eventbus/eventbus_08_reference_api.md` | Phase 3 | AC-005 | `uv run python tools/generate_reference_table.py --check --type eventbus` | Confirmed by repository evidence |
| REQ-006 | Issue "Required Changes" item 5 (evidence missing for documented claims) | `registry/manifests/invariant_coverage.yaml` | Phase 3 | AC-006 | `uv run python tools/check_adr_invariant_matrix.py` | Derived from confirmed evidence |
| REQ-006 | Guard block generated from `registry/manifests/invariant_coverage.yaml` | `docs/10_adr/adr_01_index.md` | Phase 3 | AC-006 | `uv run python tools/generate_reference_table.py --check` | Derived from confirmed evidence |
| REQ-006 | `tools/_docs_size_exceptions.py` line 185 ceiling equals the accepted size | `tools/_docs_size_exceptions.py` | Phase 3 | AC-006 | `uv run python tools/check_docs_structure.py docs/10_adr/adr_01_index.md` | Derived from confirmed evidence |
| REQ-007 | `AAL-042` in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`; `docs/00_governance/governance_06_contribution_workflow-quality_gates-governance.md` AI role in approval workflows | N/A: no target file; this Requirement is a decision-boundary constraint that excludes the out-of-scope items | Phase 3 (documentation only) | AC-007 | N/A: no automated test; verified by review that no approval text, approver, or date is written | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261202-223503 -->
