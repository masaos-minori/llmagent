## Goal
- Define `audit.sqlite` as the seventh SQLite store (the fifth platform-domain store) and the single Audit Writer process as its only write owner, and record that decision set in the ADR layer and the canonical DB inventory; documentation only, no implementation.

## Priority
High

## Scope
- **In-Scope**: the ADR-008 amendment from six stores to seven stores; a new process-boundary ADR for the Audit Writer (ownership, IPC contract, caller authentication, file-permission separation, availability and failure behavior, logging separation); one new `audit.sqlite` store section in the canonical inventory; the Recovery Policy Matrix entry for `audit.sqlite`; the ADR index entry for the new ADR; the Needs-Confirmation registration for the two owner decisions this Plan cannot decide; the plan-generation structure and path gates.
- **Out-of-Scope**: the Writer process, IPC code, DDL, client code, configuration files, systemd or service-unit files, `DbConfig` and `SQLiteHelper`, removal of legacy JSON Lines audit code or data, runtime behavior change, and any test implementation; implementation belongs to the five later audit issues.
- **Dependencies**: none open. The closed predecessor that established the inventory vocabulary and the scoped-count rule has landed in `docs/41_db/db_08_active_databases.md` — the two axes and the future-approved-store rule are present in its `Classification` section as of 2026-12-02 (re-verified in Step 3a; the source issue's earlier finding that the vocabulary was absent no longer holds), so this Plan adds one store section in that vocabulary. The five later audit issues depend on this Plan's decisions, so this Plan runs first among the audit work package.
  - **Depends on**: N/A: no open Plan or Issue dependency; the vocabulary and scoped-count source is closed.

## Background
The repository owner confirmed the audit decisions in the source memo: a dedicated `audit.sqlite` is the system of record for audit evidence, ordinary application logs stay file output, legacy JSON Lines audit data and its functionality are deleted with no migration or retention, and a single Audit Writer process is the only write owner of that store. `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` is `Accepted` and covers six stores; `docs/41_db/db_08_active_databases.md` is the single maintained inventory with the persistence-role and operational-status axes. Audit evidence has no domain, no owner, no recovery classification, and no write boundary, so every later audit issue needs the decisions recorded here.

## Problem
Architecture documents assume six stores with per-store owner, schema authority, lifecycle, backup, recovery, retention, capacity, and health policy. Audit evidence across the Agent and all MCP servers has no such domain. Several processes opening one SQLite file would split ownership of connection policy, transaction ordering, schema validation, retention, shutdown, and failure classification, and a shared library cannot give one authoritative durable acknowledgment before a side-effecting dispatch. `DbConfig` and `SQLiteHelper` serve the platform stores; adding an audit target there would blur domain ownership, and `scripts/db/helper.py` applies `PRAGMA synchronous=NORMAL` to every write connection, so the audit store needs its own connection policy statement.

## Reason for Change
Every later audit issue encodes the decisions made here: the event contract, emission migration, intent-before-dispatch, operations and query, and legacy removal. Implementing before deciding would fix inconsistent ownership into schema and code. This issue gates the other five audit issues.

## Implementation Intent
Decide and document one coherent set of decisions, keep each decision text in its canonical owner document, and link to it from the other documents instead of duplicating it. Record the two decisions that only the repository owner can make as Needs-Confirmation entries instead of inventing an approval. Write current-specification wording in English, with no migration narrative.

## Requirements
- `REQ-001`: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` states seven stores: the four existing platform domains plus `audit.sqlite` as the fifth platform domain, plus the two stores outside the platform scope. The filename keeps `six`; the title, summary, and count wording change only.
- `REQ-002`: `audit.sqlite` is defined as an authoritative system of record store whose only write owner is the single Audit Writer process; Agent and MCP processes have no SQL access and operate only as IPC clients.
- `REQ-003`: a new ADR is the canonical decision owner for the Audit Writer process boundary: process ownership, startup order before the Agent and every MCP server, shutdown order after them, the IPC transport and its request and response contracts, frame size limits, per-request timeout, bounded queue behavior, caller authentication, and file-permission separation.
- `REQ-004`: the new ADR states the availability rule for READ tools and side-effecting tools when the Writer is unavailable, and the behavior for a missing database, a refused identity stamp, schema drift, corruption, and Writer outage, with automatic migration, automatic empty recreation, and JSON Lines fallback prohibited.
- `REQ-005`: `docs/41_db/db_08_active_databases.md` gains one `audit.sqlite` store section with the five per-store attributes plus its persistence-role and operational-status lines, and the scoped inventory count in that document reads seven stores.
- `REQ-006`: the Recovery Policy Matrix in `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` gains a column for `audit.sqlite`, and `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` names `audit.sqlite` as a store whose recovery policy is the new ADR's and the inventory's, reached by link.
- `REQ-007`: the new architecture document owns the audit store's DDL authority, store identity, lifecycle, and the operator resolution runbook, and the inventory section links to it; `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` and `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` state the audit store's relation to `DbConfig` and the shared fingerprint by link only, because the scoped count wording in those documents changes.
- `REQ-008`: configuration ownership for the audit store is stated in one place: `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` records that `audit.sqlite` has no `DbConfig` path key and is configured by the Audit Writer's own configuration file, registered by the config-ownership manifest.
- `REQ-009`: application logging and audit evidence have separated responsibilities: `shared/logger.py` carries application logging only and no audit evidence, stated in the new ADR.
- `REQ-010`: the two decisions that require the repository owner are registered as Needs-Confirmation entries in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, and `docs/10_adr/adr_01_index.md` gains the new ADR row; no unapproved decision text is written into an `Accepted` ADR.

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
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Modify | Six-store title, summary, taxonomy wording, scoped count, and the Recovery Policy Matrix column for `audit.sqlite`; the filename is unchanged | `REQ-001`, `REQ-006`, AC-001, AC-003 | Title says six stores and the file is `Accepted`; `check_db_count_claim` compares a count claim with the `DbConfig` field count, so the platform-scope wording must stay qualified (checked in Step 2 and Step 3) | `tests/agent/repository_context/test_selector.py`, `tests/tools/test_legacy_memory_surface_inventory.py` | Verified |
| `docs/10_adr/adr_01_index.md` | Modify | Add the new ADR row to the ADR List, the domain-authority graph section, and the invariant-matrix rows when the new ADR declares invariants | `REQ-003`, `REQ-010`, AC-005, AC-006 | The ADR List has no process-boundary row and the highest assigned number is `ADR-017`; `tools/generate_adr_authority.py` regenerates the three guarded sections (checked in Step 2 and Step 3) | N/A: no test file pins the ADR List; the gate is `tools/generate_adr_authority.py --check` and `tools/check_adr_invariant_matrix.py` | Verified |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Create (new file) | New file in the existing `docs/10_adr/` directory; canonical decision owner for the Audit Writer boundary, IPC contract, caller authentication, permission separation, availability and failure behavior, and logging separation | `REQ-002`, `REQ-003`, `REQ-004`, `REQ-009`, AC-002, AC-004, AC-006 | No ADR titled for process separation exists; only `adr_02_05_008_db-six-sqlite-store-separation.md` and `adr_02_06_009_rag-fts5-text-separation.md` matched the search, and `adr_00_document-guide.md` requires a group from its registry, group `01 platform` whose registry word is `platform`, so the filename uses `platform`, not `governance` (re-verified 2026-12-02, Step 3a) | `tests/tools/test_check_adr_structure.py` | Verified |
| `docs/41_db/db_08_active_databases.md` | Modify | One new `## audit.sqlite` section with the five attributes plus role and status lines, and the scoped inventory count in the `Classification` section becomes seven stores | `REQ-005`, AC-003 | The `Classification` section already defines the persistence-role and operational-status axes and the scope of `platform database`, and states that a future approved store is one new section here with no new inventory statement elsewhere (checked in Step 2) | `tests/deploy/test_init_db_schema_gate.py` | Verified |
| `docs/41_db/db_10_audit_store.md` | Create (new) | Architecture document for audit DDL authority, store identity, lifecycle, operator resolution runbook, and the link from the inventory section | `REQ-007`, AC-003 | `db_08` has no audit section and `db_09` covers only the dedup and snapshot store; the identity pattern to mirror is the `mcp_dedup` section's existing wording (checked in Step 2 and Step 3) | `tests/tools/test_check_docs_structure.py` | Verified |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify | Name `audit.sqlite` as a store whose recovery policy comes from the new ADR and the inventory, reached by link, without restating the matrix | `REQ-006`, AC-003 | Section 9 already delegates the per-domain policy comparison to ADR-008's Recovery Policy Matrix; its delegation sentence names only the four platform databases by the `db_08` scope link, not six stores, so `audit.sqlite` must be added to the store naming by link (narrowed in Step 3a, 2026-12-02) | N/A: no test pins this section's store list | Verified |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify | State that `audit.sqlite` has no `DbConfig` path key and is configured by the Audit Writer's own configuration file, and qualify the platform-database count wording for it by link | `REQ-007`, `REQ-008`, AC-003 | The document already delegates the inventory to `db_08` by link and lists only the four platform path keys (checked in Step 2) | `tests/tools/test_check_db_separation.py` | Verified |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Modify | Qualify the current scoped rule sentence so that the audit store's schema-mismatch behavior is stated by the new ADR, not by the shared-fingerprint list | `REQ-007`, AC-004 | The scoped-rule sentence names the six stores and the shared fingerprint, and an audit store outside `DbConfig` is not covered by it (checked in Step 2) | `tests/tools/test_check_db_separation.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Register the two Needs-Confirmation items for the owner decisions this Plan cannot decide, and update the existing audit-boundary entry when the decision is recorded | `REQ-010`, AC-005 | NC-004 records the audit-destination question and names `auditsql001` and `auditsql005` as open; `tools/check_docs_consistency.py` reports an unregistered Needs-Confirmation marker (checked in Step 2) | `tests/tools/test_check_needs_confirmation_inventory.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/skill-runtime.md` | Output language, the Change-impact table, the analysis-only phase constraint, and the tool availability guard applied to this Plan | whole Plan |
| `docs/00_governance/governance_01_documentation-policy.md` | The ADR Pending Amendment Form and the requirement that an amendment to an `Accepted` ADR cites its approval-ledger entry | `REQ-001`, `REQ-010` |
| `docs/10_adr/adr_00_document-guide.md` | The file-naming rule, the group registry, and the ADR List that the new ADR must match | `REQ-003` |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | The reserved Agent-to-Audit-Writer boundary that this Plan approves; it already states that only that boundary may be described after approval | `REQ-002` |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | The health document that delegates audit query guidance by reference until NC-004 is resolved | `REQ-010` |
| `scripts/db/helper.py` | Confirms that the shared write path applies `PRAGMA synchronous=NORMAL` to every connection, so the audit store cannot inherit the shared helper's connection policy | `REQ-002`, `REQ-007` |
| `scripts/agent/factory.py` | Confirms the current audit writer writes JSON-lines records through the configured `audit_log_file`, the legacy surface the later issue removes | `REQ-004`, `REQ-009` |
| `scripts/agent/tool_audit.py` | The current audit writing functions whose availability rule `REQ-004` defines | `REQ-004` |
| `scripts/shared/mcp_dedup.py` | The `mcp_dedup` store identity pattern (installation marker, `store_meta` generation, `PRAGMA user_version`) that the audit identity model mirrors; `scripts/mcp_servers/dispatch.py` only imports `DedupStore` from this module, so the pattern's owner is this file (corrected in Step 3a, 2026-12-02) | `REQ-004`, `REQ-007` |
| `scripts/eventbus/schema.sql` | The single-DDL-owner pattern for a service-owned store, referenced as the shape precedent for the audit DDL authority | `REQ-007` |
| `scripts/eventbus/db_tools.py` | The service-owned retention and rotation surface; read only to confirm that no audit runtime behavior is asserted | `REQ-006` |
| `scripts/agent/http_lifecycle.py` | The real process-lifecycle surface that the two memo-named paths do not represent; read to state startup and shutdown ordering against the actual order | `REQ-003` |
| `scripts/agent/resource_shutdown_coordinator.py` | The current shutdown ordering that cites ADR-008; the audit shutdown order must be stated against it | `REQ-003` |
| `config/agent.toml` | Confirms that `config/agent.toml` records no audit configuration key; the current `audit_log_file` value is the code default in `scripts/agent/config_dataclasses.py` read by `scripts/agent/config_builders.py`, not a key recorded in this file, and no audit store path key exists (corrected in Step 3a, 2026-12-02) | `REQ-008` |
| `registry/manifests/config_ownership.yaml` | Confirms that configuration ownership is recorded as one entry per configuration field with its owning section (no `audit` section exists); the audit writer's own configuration file needs its own entries in the later implementation issue (corrected in Step 3a, 2026-12-02) | `REQ-008` |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | The existing single-document ownership pattern for one store's schema and identity detail | `REQ-007` |

## Acceptance Criteria
- AC-001: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` states seven stores with `audit.sqlite` as the fifth platform domain and keeps its filename unchanged (REQ-001).
- AC-002: the Audit Writer is named as the only write owner of `audit.sqlite`, and Agent and MCP processes are described only as IPC clients with no SQL API (REQ-002).
- AC-003: the canonical inventory has one `audit.sqlite` section with role, status, owner, config source, schema authority, and lifecycle, and the Recovery Policy Matrix has an `audit.sqlite` column (REQ-005, REQ-006).
- AC-004: missing database, refused identity stamp, schema drift, corruption, empty recreation, and Writer outage are each stated in one unambiguous sentence, and automatic migration, automatic empty recreation, and JSON Lines fallback are prohibited (REQ-004).
- AC-005: application logging and audit evidence are separated, and the two owner decisions are registered as Needs-Confirmation entries rather than recorded as approvals (REQ-009, REQ-010).
- AC-006: the structure, preservation, authority, invariant-matrix, reference, and docs-consistency checks report no findings for the changed documents (REQ-001, REQ-003, REQ-005, REQ-006, REQ-010).

## Tests
- No behavior test is required: this Plan changes documentation only (all requirements). The validation is the checker set in the Validation plan.
- Requirement IDs must not change between the Plan and the implementation phase; the checks that read document structure are the test surface: `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_adr_invariant_matrix.py`, `tests/tools/test_check_needs_confirmation_inventory.py`, `tests/tools/test_check_db_separation.py`, `tests/agent/repository_context/test_selector.py`, `tests/deploy/test_init_db_schema_gate.py`, `tests/tools/test_check_docs_structure.py`. No test file exists for `tools/check_adr_authority.py`, so that gate runs as a checker, not as a test.

## Documentation Impact
This Plan is the documentation change. The ADR document group owns the decisions: the amended store-separation document, the new process-boundary document, and the ADR index row. The DB document group owns the inventory section, the recovery-policy reference, and the audit architecture document. The governance document group owns the Needs-Confirmation registration. Decision text lives in one canonical document and every other document reaches it by link. The later audit issues cannot write documentation against these documents until this Plan lands. The requirement IDs that drive the change are `REQ-001`, `REQ-003`, `REQ-005`, `REQ-006`, `REQ-007`, `REQ-008`, `REQ-009`, and `REQ-010`.

## Assumptions
- The new ADR takes the next free number, `ADR-018`, in the existing `01 platform` group, because the decision is a process boundary rather than a store-scoped decision; the group choice is a judgment call recorded here. The filename uses the group registry word `platform` per `adr_00_document-guide.md`; the earlier `governance-` filename form was corrected in Step 3a (2026-12-02).
- Keeping the store-separation ADR's filename is assumed, because two test fixtures name the current filename and a rename repeats the reference-update cost recorded by the earlier ADR-008 rename.
- The audit store is a platform-domain store in the inventory taxonomy and has no `DbConfig` path key, so the `platform database` scope definition in `docs/41_db/db_08_active_databases.md` must state that the audit store's path key is not in the DB-layer configuration.
- The identity model mirrors the `mcp_dedup` store's existing recorded states (`lost`, `replaced`, `legacy_or_unverified`, `schema_mismatch`) and does not introduce new state names.
- The IPC transport is a Unix domain stream socket with length-prefixed frames; no existing Unix domain socket server or client exists in `scripts/`, so this is a new design, not a reuse.
- `docs/` changes are rsynced to the deployment documentation directory, so no `deploy.sh` line changes.
- The Plan is generated by `tools/generate_workitem.py --kind plan` and validated by `tools/finalize_plan.py --apply`; the structure checker run is recorded in the Execution Status table.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether file-permission separation can be stated as enforced: the repository shows no per-service OS user separation in `init.d`, `conf.d`, or `deploy`, so `0700` and `0600` modes cannot prevent an Agent or MCP process from opening the file while all services share one user | A deployment fact only the repository owner has: which OS user each service runs as, or the decision to introduce a dedicated Writer user | Filed as `issues/20261202-210752_unknowns.md`. The owner decides between (a) a dedicated Writer user plus a client group, recorded as an enforced boundary, or (b) convention plus a no-SQL API only, recorded with the weakened acceptance criterion stated. The plan must not claim OS-level prevention under (b) | True |
| UNK-02 | Whether the Agent may start in read-only mode when the Audit Writer is unavailable | The owner's acceptance of unaudited READ calls; no repository evidence decides it | The owner decides; the recommendation is that read-only start is allowed with health reported as degraded, otherwise Agent start is refused and READ tools are also unavailable | True |
| UNK-03 | Which approval-ledger entry an amendment to the already `Accepted` store-separation ADR cites, and whether the new ADR's decision can be recorded without an owner approval | A named owner approval; an AI cannot record one | Record the amendment as pending in the Pending Amendment Form and stop when the governance process requires an approval that cannot be recorded | True |
| UNK-04 | Whether the audit store's configuration belongs to a dedicated audit-writer configuration file or to an existing component configuration | The config-ownership manifest has no audit writer component, and `config/` is out of this Plan's scope | Record the ownership statement in `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` in the form the manifest requires, and let the later implementation issue add the file and the manifest row | False |
| UNK-05 | Whether `docs/41_db/db_10_audit_store.md` is the correct filename for the new architecture document | The `docs/` numbering convention for a new store document in `docs/41_db/` | Confirm the next free number in `docs/41_db/` at implementation time; the plan records `db_10` as the assumed value; confirmed on 2026-12-02 that `db_10` is the next free number in `docs/41_db/` | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Modify | High — 39 documents reference it and two tools cite it as the rule source | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_01_index.md` | Modify | High — generated graph sections and cited test paths are gated by tools | 30 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Create | Medium — inbound links only at creation; the structure and authority gates read every ADR file | N/A (new) | N/A (new) | not applicable (rsynced) |
| `docs/41_db/db_08_active_databases.md` | Modify | High — the single canonical inventory, referenced by 13 documents and three `deploy/init_db.sh` lines | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_10_audit_store.md` | Create | Medium — inbound links from the inventory and the recovery reference | N/A (new) | N/A (new) | not applicable (rsynced) |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify | High — recovery wording is compared against the ADR matrix by the docs-consistency gate | 24 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify | High — the `DbConfig` boundary statement and the db-domain count claim read by the docs-consistency gate | 13 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Modify | High — the scoped schema-mismatch rule sentence is compared with the ADR matrix | 17 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | High — Needs-Confirmation entries are read by the docs-consistency gate | 39 | High (100% single author) | not applicable (rsynced) |

## Design
Path B classification (Step 3): nine target rows, a new ADR, a new architecture document, an amendment to an `Accepted` ADR, and a Recovery Policy Matrix change beyond three lines.

Architecture analysis. No Python target exists, so the import-graph and layering tools are not applicable; the dependency graphing was performed as a reference scan. `tools/scan_change_consumers.py` over the two canonical documents returned: 17 governance references to the store-separation ADR, one `scripts/` citation in `scripts/agent/resource_shutdown_coordinator.py`, four test candidates (`tests/agent/repository_context/test_selector.py` twice, `tests/tools/test_legacy_memory_surface_inventory.py`, `tests/deploy/test_init_db_schema_gate.py`), two tool citations (`tools/check_adr_preservation.py`, `tools/check_db_separation.py`), three `deploy/init_db.sh` citations of the inventory document, and eight inventory-history candidates. Testmon state: used, `.testmondata` 0.2 days old. Every candidate is recorded as a target row, a reference row, or `not affected`.

- `tests/agent/repository_context/test_selector.py`: not affected — the fixture names the ADR filename as a path string; keeping the filename keeps the fixture valid. This is the evidence for keeping the filename.
- `tests/tools/test_legacy_memory_surface_inventory.py`: not affected — the citation names the filename and a line number inside the Decision section; the amendment must not move or remove Decision Detail 27's citation line, so the Plan's step keeps Decision Detail numbering unchanged and adds the audit store as a new detail after it.
- `tests/deploy/test_init_db_schema_gate.py`: not affected — it asserts the inventory document name appears in a `deploy/init_db.sh` message; the filename is unchanged.
- `tools/check_db_separation.py`: not affected in this Plan — its scope is the six stores and its rule citation names the ADR; changing the checker is a code change, out of this Plan's scope, and is recorded as a risk.
- `tools/check_docs_consistency.py` db-domain count check: not affected as code, but its claim check reads the count wording in the affected documents, which is why `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` and the inventory's scoped count are target rows.
- `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`: reference row only — the reserved Agent-to-Audit-Writer boundary; this Plan approves the domain, and the boundary sentence stays as written.

Predictable fallout check. Module size: no `scripts/` or `tools/` file gains code. Skill size: no covered instruction file gains text; the new ADR and the new architecture document are `docs/` files, not skill files. Pinned counts: no test asserts a store count; the two count occurrences in `tests/` are fixture strings and a docstring citation, so no test row is added. Tool inventory: no tool is added or removed. Generated blocks: no guarded `AUTO-GENERATED` block changes; the ADR index graph sections are regenerated by `tools/generate_adr_authority.py`, which is why `docs/10_adr/adr_01_index.md` is a target row.

Operational dependency inspection. `ss` showed no listener and no established connection relevant to a store that does not exist yet, and no process holds a lock on any `/opt/llm/*.sqlite` file (`fuser`, all paths checked, no holder found). `pip-audit` is not installed; no dependency upgrade is planned, so the check is not required. Persisted schema check: not applicable — this Plan writes no DDL, changes no schema version, and migrates no store.

Design decisions (Path B).
- Decision 1, canonical decision ownership. The store separation and recovery policy stay with the store-separation ADR; the process boundary, IPC contract, caller authentication, permission separation, availability, and failure behavior move to a new process-boundary ADR, because the store-separation ADR is `Accepted` and its decision scope is data separation, not process identity. Alternatives considered: extending the store-separation ADR with an IPC section — rejected because an `Accepted` ADR carries no amendment section and the decision owner for a process boundary is a different authority.
- Decision 2, inventory shape. One new store section in `docs/41_db/db_08_active_databases.md` using the existing two-axis vocabulary, and a separate architecture document for DDL authority, identity, lifecycle, and the operator runbook, matching the pattern `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` uses for one store. Alternatives considered: restating the audit inventory in `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` — rejected, the inventory is owned by one document.
- Decision 3, IPC transport. Unix domain stream socket, length-prefixed frames with a hard maximum frame size, one request and one commit acknowledgment per event, per-request timeout, and a bounded server queue with a typed `queue_full` reply instead of a silent drop. Alternatives considered: reuse of an existing Unix domain socket implementation — rejected, no such implementation exists in `scripts/`; local HTTP — rejected for the record, it duplicates the EventBus transport without providing kernel-supplied caller identity. Caller identity comes from `SO_PEERCRED` and is checked against a configured allow-list; no caller-supplied identity is trusted.
- Decision 4, identity model. The audit store mirrors the `mcp_dedup` states recorded in `docs/41_db/db_08_active_databases.md`: `lost`, `replaced`, `legacy_or_unverified`, `schema_mismatch`, refused rather than recreated, with an explicit operator command as the only path to an empty store. Alternative considered: the shared fingerprint used by the platform stores — rejected because the audit store is outside `DbConfig` and needs a first-install rule that the shared fingerprint does not define.
- Decision 5, availability. Side-effecting tools are unavailable whenever the Writer is down, the queue is full, or the store is refused. READ tools leave no side effect; their audit events are dropped when the Writer is unavailable. The choice stays open as UNK-02.
- Decision 6, permission separation. File modes are stated only under the OS-user condition; the choice stays open as UNK-01, which is blocking.

## Implementation steps

1. **Phase 1: ADR decision text (runs only after the owner records the amendment approval and decides UNK-01)**
   - [ ] Write the seven-store wording in the status, summary, taxonomy, and scoped-count sentences of `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, keep the filename, add the `audit.sqlite` column to the Recovery Policy Matrix, and add the audit store as a new Decision Detail after Decision Detail 27 without renumbering existing details (REQ-001, REQ-006; row 1)
   - [ ] Record the amendment in the Pending Amendment Form and cite the owner's approval-ledger entry; stop and report when an approval that this workflow cannot record is required (REQ-010; row 1)
   - [ ] Add the new ADR row to the ADR List in `docs/10_adr/adr_01_index.md` and regenerate the three guarded graph sections with `uv run python tools/generate_adr_authority.py` (REQ-003, REQ-010; row 2)
   - [ ] Create `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` with process ownership, startup and shutdown ordering, the IPC contract, caller authentication, permission separation, availability and failure behavior, logging separation, and the invariants the new ADR declares (REQ-002, REQ-003, REQ-004, REQ-009; row 3)
2. **Phase 2: Canonical inventory, architecture document, and cross-references**
   - [ ] Add one `## audit.sqlite` section to `docs/41_db/db_08_active_databases.md` with the five attributes plus role and status lines, the operator-runbook link, and the scoped inventory count of seven stores; write only the permission sentence that UNK-01's decision supports (REQ-005, REQ-007; row 4)
   - [ ] Create `docs/41_db/db_10_audit_store.md` with DDL authority, store identity, lifecycle, and the operator resolution runbook in the recorded state vocabulary (REQ-007; row 5)
   - [ ] Name `audit.sqlite` in the recovery-policy reference sentence of `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` by link only (REQ-006; row 6)
   - [ ] State the audit store's `DbConfig` boundary and configuration ownership in `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` (REQ-007, REQ-008; row 7)
   - [ ] Qualify the scoped schema-mismatch sentence in `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` so the audit store's behavior is stated by the new ADR rather than by the shared-fingerprint list (REQ-007; row 8)
3. **Phase 3: Governance registration and verification**
   - [ ] Register the two owner decisions as Needs-Confirmation entries in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` with source, section, line, question, evidence, impact, and required action, and update the existing audit-boundary entry when a decision is recorded (REQ-010; row 9)
   - [ ] Run the validation plan commands for the changed files and confirm the plan-structure gate reports no findings; no `deploy.sh` change is required because `docs/` is rsynced, and deploying is the user's decision after the commit and push (REQ-001, REQ-003, REQ-005, REQ-006, REQ-008, REQ-010; rows 1, 2, 4, 6, 7, 9)

### Release units
**Unit**: ADR decision set | **Phases**: 1 | **Reason**: the store-separation ADR title, the ADR index row, and the regenerated index graph sections must land together, because the structure and authority checks compare the ADR title against the index row and the guarded graph sections in the same run; N/A for Phases 2 and 3, which validate alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Static document check against the change report | `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_preservation.py` | Structure sections complete; the preservation check reports ERROR only for an unintended decision, invariant, reference, or approval change, so the intended decision change is recorded in the change report |
| `docs/10_adr/adr_01_index.md` | Static check of the index and the cited test paths | `uv run python tools/generate_adr_authority.py --check`, `uv run python tools/check_adr_invariant_matrix.py` | No drift; the new ADR row and the graph sections match, and no cited test is missing |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Static check of authority model and references | `uv run python tools/check_adr_authority.py`, `uv run python tools/check_adr_reference.py` | No `DUP_PRIMARY`, `DANGLING_ADR`, `AUTHORITY_CYCLE`, `ASSUMPTION_DRIFT`, or front-matter divergence finding |
| `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Docs consistency, structure, quality, and Japanese-language gates | `uv run python tools/check_docs_consistency.py --domain db`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_japanese.py`, `uv run python tools/check_canonical_source_registry.py` | No finding; the count claim matches the `DbConfig` field count in its stated scope, and the Needs-Confirmation markers are registered |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/41_db/db_10_audit_store.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | New-file structure and metadata gates | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_metadata_field_policy.py`, `uv run python tools/check_known_deviation_sync.py` | Front matter complete, no duplicate list entries, no unsanctioned Metadata or Status field, Known Deviations in sync with the governance issue list |
| all changed files | Plan and workitem gates | `uv run python tools/check_workitem_structure.py --file <changed files>`, `uv run python tools/run_validation_gates.py` | No finding; the plan's required sections and Execution Status values are in the sanctioned vocabulary |

## Risks
- **Risk**: an amendment to an `Accepted` ADR requires a named owner approval that this workflow cannot record, so the ADR decision text cannot be written as approved. → **Mitigation**: write the decision set as a Pending Amendment Form entry and stop and report when an approval is required; the plan's Phase 1 runs only after the owner records the approval.
- **Risk**: file-permission separation is stated as enforced while the deployment runs all services under one OS user, which would make the acceptance criterion unmeasurable. → **Mitigation**: keep UNK-01 blocking, present the two alternatives, and state no OS-level prevention claim until the owner decides; likelihood is high because no per-service user separation was found in `init.d`, `conf.d`, or `deploy`.
- **Risk**: the store-separation ADR rename that the issue raises would break the two test fixtures that name the current filename and repeat the reference-update cost of the earlier rename. → **Mitigation**: keep the filename and change only the title and content wording, per the consumer scan.
- **Risk**: `tools/check_db_separation.py` verifies six stores and its rule citation names the store-separation ADR; a seven-store decision makes the checker's scope stale without changing the checker in this Plan. → **Mitigation**: record the checker as out of scope here and state the seventh store's separation rule as a decision that the later implementation issue carries into the checker.
- **Risk**: the scoped count wording in `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` and the inventory can read contradictory after the count becomes seven, because the `platform database` scope is defined as the four stores with DB-layer path keys. → **Mitigation**: state the audit store as a platform-domain store without a `DbConfig` path key in the same sentence that qualifies the count, and run the db-domain claim check.
- **Risk**: the availability rule for READ tools depends on an owner decision about unaudited READ calls. → **Mitigation**: keep UNK-02 blocking with a recorded recommendation, and write no availability sentence that assumes the answer.
- **Risk**: the audit store's configuration ownership cannot be registered without a configuration file, which is out of this Plan's scope. → **Mitigation**: record the ownership statement in the documentation only, and let the later implementation issue add the file and the manifest row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | ADR decision text: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/10_adr/adr_01_index.md` | Blocked | 20261202-210050 | — | Blocked on UNK-01, UNK-02, and UNK-03, all still unresolved as of 2026-12-02: NC-004 remains `open` in `governance_03`, `issues/20261202-210752_unknowns.md` records no owner decision, and no approval-ledger entry for the audit decision set exists in Part 5 |
| 2 | Canonical inventory and architecture documents: `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Pending | — | — | Cannot start before step 1, because the permission sentence in the inventory section depends on UNK-01 |
| 3 | Governance registration and verification: `docs/00_governance/governance_03_issue-and-uncertainty-management.md` plus the validation plan commands | Pending | — | — | The Needs-Confirmation registration is the deliverable this Plan can complete without an owner decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Owner approval of the decision set (UNK-03) and the OS-user decision for permission separation (UNK-01) required before ADR decision text is written | No | — |
| 1 | Availability rule for READ tools (UNK-02) requires the owner's decision about unaudited READ calls | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261201-182226_auditsql001_audit-domain-writer-boundary.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261202-210050
- **Evidence revision**: `9940ee2557eb40c359b03f7aabf8d547fb25be6e`
- **Evidence revision note**: full Step 3a adversarial verification of every claim was completed at this HEAD on 2026-12-02; the previous revision `822d83ff55f85ffdc0cb584f78d4877c26ac9b06` was not parseable by `tools/check_evidence_freshness.py` because trailing text followed the hex on its line, so all claims were verified in full per `skills/plan-to-implementation-procedure/workflow.md` Step 3.
- **Related target files**: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, `docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Adversarial Verification (rename risk, `c412f44bf`) | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | 1 | AC-001, AC-003 | `tests/agent/repository_context/test_selector.py`, `tests/tools/test_legacy_memory_surface_inventory.py`, `tools/check_adr_structure.py`, `tools/check_adr_preservation.py` | Confirmed by repository evidence |
| REQ-002 | Implementation Intent; Acceptance Criteria | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 1 | AC-002 | `tests/tools/test_check_adr_structure.py` | Explicit in issue |
| REQ-003 | Required Changes; Adversarial Verification (no process-separation ADR); Assumptions (group `01 platform`, next free number) | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 1 | AC-002, AC-004 | `tests/tools/test_check_adr_structure.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; Proposed Realization Approach item 6 | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 1 | AC-004 | `tests/tools/test_check_adr_structure.py` | Needs confirmation (UNK-01, UNK-02) |
| REQ-003 | Required Changes; ADR List and group registry read in Step 2 | `docs/10_adr/adr_01_index.md` | 1 | AC-006 | `tools/generate_adr_authority.py --check`, `tools/check_adr_invariant_matrix.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes; `docs/41_db/db_08_active_databases.md` Classification section | `docs/41_db/db_08_active_databases.md` | 2 | AC-003 | `tests/deploy/test_init_db_schema_gate.py`, `tools/check_docs_consistency.py --domain db` | Confirmed by repository evidence |
| REQ-007 | Proposed Realization Approach item 1c; `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` pattern | `docs/41_db/db_10_audit_store.md` | 2 | AC-003 | `tests/tools/test_check_docs_structure.py` | Derived from confirmed evidence |
| REQ-006 | Required Changes; ADR-008 Recovery Policy Matrix; `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` section 9 | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | 1 | AC-003 | `tools/check_docs_consistency.py --domain db` | Confirmed by repository evidence |
| REQ-006 | Required Changes; `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` section 9 delegation sentence | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 2 | AC-003 | N/A: no test pins the store list; `tools/check_docs_consistency.py --domain db` | Confirmed by repository evidence |
| REQ-007 | Required Changes; `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` scoped rule sentence | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 2 | AC-004 | `tests/tools/test_check_db_separation.py` | Confirmed by repository evidence |
| REQ-007 | Required Changes; Assumptions (audit store has no `DbConfig` path key) | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 2 | AC-003 | `tests/tools/test_check_db_separation.py` | Derived from confirmed evidence |
| REQ-008 | Implementation Intent; `registry/manifests/config_ownership.yaml`, `config/agent.toml` read in Step 2 | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 2 | AC-003 | `tools/check_canonical_source_registry.py`, `tools/check_docs_consistency.py --domain db` | Derived from confirmed evidence |
| REQ-009 | Required Changes; Confirmed decisions (memo); `scripts/agent/tool_audit.py`, `scripts/agent/factory.py` read in Step 2 | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 1 | AC-005 | `tests/tools/test_check_adr_structure.py` | Confirmed by repository evidence |
| REQ-010 | AI Implementation Instruction; Testing Expectations; NC-004 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 3 | AC-005 | `tests/tools/test_check_needs_confirmation_inventory.py` | Explicit in issue |
| REQ-010 | Governance process constraint; ADR List gate | `docs/10_adr/adr_01_index.md` | 1 | AC-005, AC-006 | `tools/generate_adr_authority.py --check` | Confirmed by repository evidence |
