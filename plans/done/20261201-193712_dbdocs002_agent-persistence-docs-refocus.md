## Goal
- Refocus `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` on the Agent-facing persistence access boundaries, delegate every fact another document owns to a link, and complete the editorial pass over the affected documents using the vocabulary and scoped counts defined by plan `dbdocs001`.

## Priority
Medium

## Scope
- **In-Scope**: the structural refocus of `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` (Purpose; Agent-facing persistence domains; direct and indirect access paths; ownership boundaries from the Agent perspective; Session and Episodic Memory logical ownership; Workflow execution state and `tool_call_state`; prohibited direct access; canonical DB documentation references); replacement of its duplicated inventory, DDL, configuration-key, archive-and-recreate, rotation, corruption-restore, `SQLiteHelper` PRAGMA, and Workflow lease-column content with links; scope-qualified count statements using the plan `dbdocs001` vocabulary; the confirmed source editorial defect in `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`; `related:` metadata of the documents this Plan edits; verification through the existing documentation gates.
- **Out-of-Scope**: Agent runtime, Workflow retry, `session.sqlite` schema, `tool_call_state` implementation, and Episodic Memory design changes; approval or implementation of an `audit.sqlite` domain; changes to approved architecture decisions; hand-editing generated guard blocks; editing a document for a defect that exists only in generated output; the canonical model itself (plan `dbdocs001`); new consistency tests (the user's decision: verification uses the existing gates); the documents named by the Issue whose defects were not confirmed at their source, which stay reference rows.
- **Dependencies**: depends on plan `dbdocs001`, which defines the controlled vocabulary and the scoped count wording this Plan applies; the maintenance service split and the schema reference rows of `dbdocs001` must be implemented first so this Plan can link to them rather than restate them.
  - **Depends on**: `plans/20261201-192410_dbdocs001_db-canonical-responsibility-model.md` | phase all | this Plan applies that Plan's vocabulary and scoped counts, and the four DB documents it edits are also `dbdocs001` target rows, so a re-edit here would duplicate the same wording.

## Background
`docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` mixes two kinds of content. The Agent-specific part is the ownership by `AgentSession`, `MemoryStore`, and `StateStore` (line 46), the logical ownership split inside `session.sqlite` (line 50), the RAG boundary of `AgentSession` (line 54), the Agent-level lifecycle of `tool_call_state` (line 78), and the prohibition of direct cross-database access (lines 89-95). The rest is content another document owns: the four-row inventory with purposes and schema references (lines 35-44), the unqualified count wording "the four SQLite databases used by the Agent layer" (line 29) and "operates across four SQLite databases" (line 35), configuration-source notes (line 44), the maintenance service split (lines 56-66), `StateStore` task, attempt, and idempotency detail (line 72), and the stale-attempt recovery narrative with `RecoveryReport` counts (line 102). Adversarial verification against current source confirmed the Issue's line references and confirmed that the delegated topics already have a canonical home in `agent_03_03`, `db_02`, `db_06`, `db_07`, and `db_08`, with one exception recorded below.

The Issue's suspected editorial defects were searched at their source: no joined link, no command block without a blank line, and no table column-count mismatch exists in the source Markdown of the affected documents (`docs/23_agent/` and `docs/41_db/`, 2026-12-01, `tools/check_docs_quality.py` reports no finding for these files). One confirmed defect exists outside the Issue's file list, at `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` line 53, which names `agent_04_03` as a plain file name rather than a link; the user decided it becomes a target row.

## Problem
- The Agent document maintains facts the DB documents own, so the same behavior is described in several independently edited places.
- Its count wording reads as the system-wide database count, while `docs/41_db/db_08_active_databases.md` lists six stores.
- The suspected formatting defects cannot be fixed at their source because they do not exist there; only one instance is confirmed, in a document the Issue did not list.

## Reason for Change
After `dbdocs001` fixes the canonical model, this document is the largest remaining copy of it. Doing the structural refocus and the editorial pass together touches each file once and applies the new vocabulary and scoped counts consistently. Drift returns if the copies stay, so this is the point at which the remaining duplication is worth removing.

## Implementation Intent
- Restate `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` as Agent-facing persistence access boundaries using the structure named in the Issue, and keep every Agent-specific item.
- Replace the four-database statement with scoped wording and link to the canonical inventory instead of carrying an inventory table.
- Delegate separation rationale to ADR-008 and `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`; task status, attempt leases, retries, and stale-attempt recovery to `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`; physical corruption, backup, restore, and archive-and-recreate to `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`; schema and table detail to `docs/41_db/db_02_architecture_and_schema-schema-reference.md`; configuration keys, backup, and rotation to `docs/41_db/db_08_active_databases.md` and `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`.
- Keep the maintenance service split in the Agent document: it is an Agent-layer service boundary, and `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` does not document the two services (confirmed by read, 2026-12-01), so delegating it would leave the topic without a canonical home.
- State the future-domain boundary for an approved `audit.sqlite` domain without describing its schema, recovery, retention, or capacity.
- Fix only confirmed source defects: the plain file-name reference in `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` line 53, with its `related:` entry added. Record each searched defect category as confirmed-not-present at the source, and record the origin of every defect that is fixed.
- Update `related:` metadata of the documents this Plan edits to the files they now link to.

## Requirements
- `REQ-001`: `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` is organized as Agent-facing persistence access boundaries and no longer maintains a database inventory.
- `REQ-002`: the inventory, canonical DDL sources, configuration-key lists, archive-and-recreate procedures, backup rotation, corruption restore sequences, `SQLiteHelper` PRAGMA detail, and detailed Workflow lease columns are removed from `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` and replaced with links to the document that owns each topic.
- `REQ-003`: the Agent-specific content is retained: ownership by `AgentSession`, `MemoryStore`, and `StateStore`, the logical ownership split inside `session.sqlite`, the RAG boundary, the Agent-level meaning of `tool_call_state`, the prohibited direct access, and the maintenance service split.
- `REQ-004`: every database-count statement in the documents this Plan edits names its scope, and the `dbdocs001` vocabulary is used.
- `REQ-005`: the future `audit.sqlite` boundary is stated as an access boundary only.
- `REQ-006`: every confirmed source defect is fixed in the source, and each fixed defect records its origin; a category confirmed not to exist at the source is recorded and not edited.
- `REQ-007`: every link in the documents this Plan edits resolves, is separated from adjacent text, points to the canonical document, and every inbound link to `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` still resolves.
- `REQ-008`: `related:` metadata of the documents this Plan edits matches the documents they now link to.
- `REQ-009`: verification uses the existing documentation gates only; no new test file is added.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Modify: refocus on Agent-facing persistence access boundaries, remove the inventory table and the delegated detail, replace each with a link, qualify the count statements with the `dbdocs001` scoped terms, state the future-domain boundary, update `related:` metadata | The document holds both Agent-specific content and content owned by `db_01`, `db_02`, `db_06`, `db_07`, `db_08`, and `agent_03_03`, and its count wording reads as the system-wide count | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-007`, `REQ-008`, `REQ-009`, AC-001, AC-002, AC-003, AC-004, AC-006, AC-007 | Lines 29, 35, 44, 46, 50, 54, 56-66, 72, 78, 89-95, 102 read; the link at line 102 points to `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` and names section 9.7, which is "Persistence-domain policy" and holds the stale-attempt narrative; no `PRAGMA` or lease-column detail is present in this file, so that part of the Issue's claim is not applicable; tables at lines 37-42 and 76-78 have consistent column counts (checked 2026-12-01) | `tests/docs/test_command_docs_sync.py::test_active_docs_match_registered_commands` | Verified |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify: convert the plain file-name reference at line 53 to a link, and add `agent_04_03_state-and-persistence-platform-databases.md` to the front matter `related:` list | Line 53 names `agent_04_03` as plain text while the same document links to it at line 77; it is the only confirmed editorial defect instance, added by user decision | `REQ-006`, `REQ-007`, `REQ-008`, AC-005, AC-006, AC-007 | Line 53 and line 77 read; the front matter `related:` list (key at line 8, entries lines 9-19) does not contain `agent_04_03_state-and-persistence-platform-databases.md` (checked in Step 3a, 2026-12-01; the earlier line range 10-20 was off by one) | `tests/docs/test_command_docs_sync.py::test_active_docs_match_registered_commands`, `tests/tools/test_check_command_contracts.py::test_job_usage_lines_are_documented_in_the_chapter` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Canonical home for task status, attempt leases, retries, and stale-attempt recovery; lines 166-169 confirm the content exists, so no statement needs adding | `REQ-002` |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Inspected as an editorial-pass file; no defect confirmed at its source, and its duplicated content is edited by plan `dbdocs001`; it is an inbound referrer of `agent_04_03` | `REQ-006`, `REQ-007` |
| `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md` | Same as above: inspected, no confirmed defect, inbound referrer | `REQ-006`, `REQ-007` |
| `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md` | Inbound referrer of `agent_04_03` (line 53, a resolving link); the Issue lists it as an inbound-link constraint | `REQ-007` |
| `docs/23_agent/agent_00_document-guide.md` | The `related:` target of `agent_04_03`'s front matter and the chapter index the Issue's formatting items concern; no defect found, so no edit | `REQ-008` |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Canonical home for the separation rationale; target row of plan `dbdocs001`, so this Plan only links to it | `REQ-002` |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Canonical home for schema and table detail that the inventory table at `agent_04_03` lines 37-42 points to | `REQ-002` |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Canonical home for archive-and-recreate; target row of plan `dbdocs001`; no defect confirmed here, so no edit | `REQ-002`, `REQ-006` |
| `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | Inspected editorial-pass file; no defect confirmed at its source; it is an inbound referrer of `agent_04_03` (line 56) | `REQ-006`, `REQ-007` |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Canonical home for configuration keys, backup, and rotation; confirmed that it does not document `DbMaintenanceService` or `RagMaintenanceService`, which is why the maintenance split stays in the Agent document | `REQ-002`, `REQ-003` |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Canonical home for corruption recovery and the DB Recreation Procedure; target row of plan `dbdocs001`; the suspected fence-spacing defect was checked at source and does not exist — lines 150 and 170 are closing code fences preceded by content lines inside the fence, `tools/check_docs_quality.py` reports no finding for the file, and `dbdocs001`'s row for this file contains no blank-line edit, so no edit is planned here (found in Step 3a, 2026-12-01) | `REQ-002`, `REQ-006` |
| `docs/41_db/db_08_active_databases.md` | Canonical inventory this Plan links to instead of restating; target row of plan `dbdocs001` | `REQ-001`, `REQ-002` |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Inbound referrer of `agent_04_03` (lines 31 and 205) and the source of the `tool_call_state` column contract; edited by plan `dbdocs001` | `REQ-002`, `REQ-007` |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Normative role term and the four-domain boundary the scoped count wording must match; not edited | `REQ-004` |
| `tests/docs/test_command_docs_sync.py` | Reads the content of `docs/23_agent/agent_07_07` and the Agent chapter set; must keep passing unchanged | `REQ-009` |
| `tests/tools/test_check_command_contracts.py` | Asserts that `/jobs` usage code spans are present in `docs/23_agent/agent_07_07`; must keep passing unchanged | `REQ-009` |
| `tools/generate_reference_table.py` | The only aggregate-document generator found under `tools/`; checked to confirm that no confirmed defect originates in generated output, so it is not modified | `REQ-006` |

## Acceptance Criteria
- `AC-001` (`REQ-001`): `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` no longer contains a database inventory table or a system-wide count statement.
- `AC-002` (`REQ-002`): each delegated topic in that document is reached through a link, and no delegated fact is restated.
- `AC-003` (`REQ-003`): the Agent access paths, runtime ownership, the logical ownership split inside `session.sqlite`, the Agent-level meaning of `tool_call_state`, the maintenance service split, and the prohibited direct access are still present.
- `AC-004` (`REQ-004`): every count statement in the documents this Plan edits names its scope and uses the `dbdocs001` vocabulary.
- `AC-005` (`REQ-006`): the confirmed defect in `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` is fixed in the source, and each defect category that was searched and not found is recorded as such.
- `AC-006` (`REQ-007`): every link in the documents this Plan edits resolves, is separated from adjacent text, and points to the canonical document; every inbound link to `agent_04_03` still resolves.
- `AC-007` (`REQ-008`): `related:` metadata of the two edited documents matches the documents they link to.
- `AC-008` (`REQ-005`): the future-domain statement names only the access boundary.
- `AC-009` (`REQ-009`): the documentation gates named in the Validation plan pass and no test file is added.

## Tests
- No new test file (user decision). `REQ-009` is satisfied by running the existing gates listed in the Validation plan.
- `REQ-006` / `REQ-007`: `tests/docs/test_command_docs_sync.py` and `tests/tools/test_check_command_contracts.py` must pass unchanged; they read `docs/23_agent/agent_07_07` content, so the editorial change must not remove a code span or a command reference they assert.
- `REQ-001` to `REQ-005`: no test asserts the wording of `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`; `grep -rn "agent_04_03" tests/` returned no test that reads its content (checked 2026-12-01), so the acceptance criteria are verified by the documentation gates only.

## Documentation Impact
- This Plan is itself the documentation change; its targets are the two `Implementation Target Files` rows. Per `docs/00_index.md`'s task mapping for the `agent` domain, no additional document is named, and the `db` chapter documents are reached through the rows of plan `dbdocs001`.
- No normative ADR statement changes. If a confirmed defect were found in a generator, `tools/TOOL_DESCRIPTIONS.md` would be updated in the same change; none was found, so no tool description changes.

## Assumptions
- The vocabulary and scoped counts defined by plan `dbdocs001` are final before this Plan is implemented; the four DB documents it names are `dbdocs001` target rows, so this Plan links to them and does not re-edit them (sequencing dependency recorded in `Scope`).
- The maintenance service split is an Agent-layer boundary and stays in the Agent document, because `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` does not document the two services.
- Step 3a re-verification (2026-12-01): the recorded `Evidence revision` `3bc6da9a65e44cea72458617c97930c74a4b7029` is not a commit of this repository, so it cannot be used for the unchanged-since skip; the claims were re-verified at HEAD `9eb09ed3aa68c3904026b31ea4e8fa96cb992bce`. `tools/check_evidence_freshness.py record` refuses while `plans/20261201-192410_dbdocs001_db-canonical-responsibility-model.md`, a path this Plan cites, is uncommitted, so the line is re-recorded after this cycle's commit rather than here.
- The Issue's suspected formatting defects do not exist at their source, so no edit is made for them; the only confirmed instance is `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` line 53, recorded as a target row by user decision.
- Step 2 start condition (2026-12-01): `tools/compute_plan_dependency_order.py` reported this Plan `gated` by the declared dependency on `dbdocs001`; the user decided to proceed and generate the procedure documents anyway, so every generated document's pending rows carry the gated marker. After `dbdocs001` was archived the tool reports `ready` (an archived Plan is closed), so the marker records the execution order the user chose rather than a tool-reported gate; execution still runs after `dbdocs001`'s procedures.
- Preserving the existing headings of `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` where the content is kept means no inbound anchor changes; the referrers link to the file, not to an anchor, so inbound links continue to resolve.
- The `agent` and `db` domains of `tools/check_docs_consistency.py` must pass unchanged, so no config key, port, or symbol reference may be removed in a way that breaks the claim cross-check.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which generated or aggregate document and which generator the Issue's formatting items refer to | No concatenation or aggregate-generation script under `tools/` other than `tools/generate_reference_table.py`; the joined-link and block-spacing defect categories return no match in the source Markdown (checked 2026-12-01) | Record "not found at the source" with the change and make no edit for it; the implementation pass re-runs the search and reports if a match appears | False |
| UNK-02 | Which `related:` entries `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` needs after delegation | Depends on the final link set of the refocused document, which is decided during implementation | `tools/check_docs_structure.py` front-matter coverage and internal-link check after the edit | False |
| UNK-03 | Whether the refocused structure keeps every Agent-specific item the Issue names | The target structure is prescribed by the Issue; the retained content is listed in `REQ-003` | Diff review against `AC-003` at implementation time | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Modify | Medium | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |

## Design
Path B classification: two target rows, but the change spans a document whose content is consumed by six inbound referrers and by two tests that read the file content, and it applies a vocabulary defined by another Plan.

Consumer and fallout scan (documentation scope; no Python target, so `lint-imports` and `.importlinter` are not applicable):
- Consumers of `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`: `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` line 56, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` lines 21, 31, 205, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` line 13, `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md` line 11, `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md` line 53, and `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` lines 53 and 77. All are reference rows; only the `agent_07_07` instance is a confirmed defect.
- Consumers of `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`: `tests/docs/test_command_docs_sync.py` (command-reference scan over the chapter set) and `tests/tools/test_check_command_contracts.py` (code-span assertion for `/jobs` usage lines). Both read content this Plan preserves.
- `tools/scan_change_consumers.py` is not applicable: no symbol, schema, or shared constant changes.
- Predictable fallout: module size `N/A: no Python target`; skill size `N/A: no covered instruction file changes`; pinned counts `N/A: no test pins a database count in the documents this Plan edits`; tool inventory `N/A: no tool added or removed`; generated blocks `N/A`: no `AUTO-GENERATED` guard block exists in either target row (checked by grep, 2026-12-01); validation quality baseline `N/A: no Python target`.

Design decisions:
- **D1 — maintenance service split stays in the Agent document.** Alternatives: (a) delegate it to `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, which does not document `DbMaintenanceService` or `RagMaintenanceService` (confirmed by read); (b) keep it as an Agent-layer service boundary. Chosen: (b), because (a) would leave the topic without a canonical home, which the Issue's instruction forbids, and because the services live in `scripts/agent/services/`.
- **D2 — defect fixing scope.** Alternatives: (a) edit the nine documents the Issue lists for the suspected defect categories; (b) edit only confirmed source instances. Chosen: (b), per the Issue's own instruction to confirm each defect's origin first. The search of `docs/23_agent/` and `docs/41_db/` found no joined link, no block-spacing defect, and no table column-count mismatch; `tools/check_docs_quality.py` reports no finding for these files. Only the `agent_07_07` instance is edited, and the user confirmed it as a target row.
- **D3 — count wording.** Use the scoped terms defined by `dbdocs001` (persistence role axis, operational status axis, and the scope of `platform database`), so `agent_04_03` states the Agent layer's participation in the four Agent-facing persistence domains and reaches the six-store inventory by link.
- **D4 — anchor preservation.** The refocused structure renames sections only where content is delegated away; retained Agent-specific sections keep their headings, so the inbound links, which are file-level, continue to resolve. No referrer rewrite is required beyond the `agent_07_07` line-53 link.

Historical analysis: `Churn (30d)` and `Bus Factor` are filled from `tools/fill_affected_areas.py` after the Plan is written.

Operational dependency inspection: `N/A: no runtime process, port, or database file is touched`.

## Implementation steps
1. **Phase 1: Refocus the Agent persistence document**
   - [ ] Restructure the document to the prescribed sections, keep the Agent-specific content, remove the inventory table and the delegated detail, and replace each delegated topic with a link to the canonical document named in `Reference Files` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`; `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`).
   - [ ] Apply the `dbdocs001` scoped count wording and the controlled vocabulary, and update the front matter `related:` list to the documents the refocused body links to (`REQ-004`, `REQ-008`; `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`).
2. **Phase 2: Editorial pass on the confirmed defect**
   - [ ] Convert the plain file-name reference at line 53 to a link and add `agent_04_03_state-and-persistence-platform-databases.md` to the front matter `related:` list; record the origin of the defect as the source document, and record the searched categories that were not found (`REQ-006`, `REQ-007`, `REQ-008`; `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`).
3. **Phase 3: Verification**
   - [ ] Run the gates of the Validation plan, confirm that every inbound link to `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` still resolves, and confirm that no test file is added (`REQ-007`, `REQ-009`; the two target rows).
   - [ ] `deploy.sh` is not involved: no `scripts/` or `config/` file changes, so no deploy step is required; the two tests that read the Agent chapter set are run unchanged (`REQ-009`; `tests/docs/test_command_docs_sync.py`, `tests/tools/test_check_command_contracts.py`).

### Release units
N/A: no release unit — each phase changes one document and can be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| both target rows | Gate pass over the changed docs | `uv run python tools/run_validation_gates.py`, `uv run python tools/run_validation_gates.py drift` | Pass for the docs rows |
| both target rows | Structural and link check, including `related:` format and internal-link reachability | `uv run python tools/check_docs_structure.py docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | No findings; every inbound link to `agent_04_03` resolves |
| both target rows | Content policy | `uv run python tools/check_docs_content_policy.py --strict` | No findings |
| both target rows | Formatting quality | `uv run python tools/check_docs_quality.py` | No findings |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Claim cross-check for the Agent domain | `uv run python tools/check_docs_consistency.py --domain agent` | Pass |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Claim cross-check for the DB documents it links to | `uv run python tools/check_docs_consistency.py --domain db` | Pass |
| both target rows | ADR reference check (no ADR change) | `uv run python tools/check_adr_reference.py` | Pass |
| both target rows | Front matter field policy | `uv run python tools/check_metadata_field_policy.py` | No findings |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Generated-reference check | `uv run python tools/generate_reference_table.py` in check mode | Pass; no generated block exists in either target row, so no generator change is required |
| `tests/docs/test_command_docs_sync.py`, `tests/tools/test_check_command_contracts.py` | Regression run, unchanged tests | `uv run pytest tests/docs/test_command_docs_sync.py tests/tools/test_check_command_contracts.py` | Pass |
| both target rows | Work-item structure check of this Plan | `uv run python tools/check_workitem_structure.py --file plans/20261201-193712_dbdocs002_agent-persistence-docs-refocus.md --kind plan` | No findings |

## Risks
- **Risk**: the refocus removes content that no other document owns (the maintenance service split) → **Mitigation**: decision D1 keeps it in the Agent document; the absence in `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` is recorded as evidence, and the Issue's instruction to stop when a delegation would leave a topic without a canonical home is applied.
- **Risk**: renaming headings while restructuring breaks an inbound anchor → **Mitigation**: retained Agent-specific sections keep their headings; the inbound referrers link to the file, and `tools/check_docs_structure.py` internal-link reachability is run before finishing.
- **Risk**: the editorial pass edits a document for a defect that exists only in generated output → **Mitigation**: `REQ-006` allows editing only confirmed source instances; the search of the source Markdown is recorded with the change, and no generator is modified.
- **Risk**: overlap with plan `dbdocs001` on the DB documents → **Mitigation**: those documents are reference rows in this Plan; the shared rows are owned by `dbdocs001`, and this Plan runs after it (sequencing dependency recorded in `Scope` and `Assumptions`).
- **Risk**: the two tests that read `docs/23_agent/agent_07_07` fail if the editorial change alters a code span or command reference → **Mitigation**: the change touches only one reference wording and the front matter, and both tests are run unchanged.
- **Risk**: `related:` metadata updates could diverge from the final link set → **Mitigation**: `tools/check_metadata_field_policy.py` and the internal-link check run after the edit (UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: refocus the Agent persistence document | In Progress | — | — |  |
| 2 | Phase 2: editorial pass on the confirmed defect | In Progress | — | — |  |
| 3 | Phase 3: verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-224839_01_docs_23_agent_agent_04_03_state-and-persistence-platform-databases.md.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261201-224839_02_docs_23_agent_agent_07_07_cli-and-commands-slash-commands-session-mcp.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261201-193712
- **Evidence revision**: 3bc6da9a65e44cea72458617c97930c74a4b7029
- **Related target files**: `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | issues/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md "Implementation Intent" bullet 1, "Acceptance Criteria" bullet 1 | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | 1, 3 | AC-001, AC-002, AC-003, AC-004, AC-006, AC-007 | `tests/docs/test_command_docs_sync.py::test_active_docs_match_registered_commands` | Explicit in issue |
| REQ-002 | issues/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md "Implementation Intent" bullet 3, "Required Changes" bullet 2, "Problem" bullet 1 | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | 1, 3 | AC-001, AC-002, AC-003, AC-004, AC-006, AC-007 | `tests/docs/test_command_docs_sync.py::test_active_docs_match_registered_commands` | Confirmed by repository evidence |
| REQ-003 | issues/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md "Background" bullet 1, "Implementation Intent" bullet 4, "Acceptance Criteria" bullet 2 | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | 1, 3 | AC-001, AC-002, AC-003, AC-004, AC-006, AC-007 | `tests/docs/test_command_docs_sync.py::test_active_docs_match_registered_commands` | Explicit in issue |
| REQ-004 | issues/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md "Problem" bullet 2, "Acceptance Criteria" bullet 4 | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | 1, 3 | AC-001, AC-002, AC-003, AC-004, AC-006, AC-007 | `tests/docs/test_command_docs_sync.py::test_active_docs_match_registered_commands` | Confirmed by repository evidence |
| REQ-005 | issues/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md "Implementation Intent" bullet 5, "Acceptance Criteria" bullet 2 | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | 1, 3 | AC-001, AC-002, AC-003, AC-004, AC-006, AC-007 | `tests/docs/test_command_docs_sync.py::test_active_docs_match_registered_commands` | Explicit in issue |
| REQ-007 | issues/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md "Constraints" bullet 5, "Acceptance Criteria" bullet 5; referrers enumerated by `grep -rn "agent_04_03" docs/` in Step 2 | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | 1, 3 | AC-001, AC-002, AC-003, AC-004, AC-006, AC-007 | `tests/docs/test_command_docs_sync.py::test_active_docs_match_registered_commands` | Confirmed by repository evidence |
| REQ-008 | issues/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md "Required Changes" bullet 5, "Implementation Intent" bullet 6 | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | 1, 3 | AC-001, AC-002, AC-003, AC-004, AC-006, AC-007 | `tests/docs/test_command_docs_sync.py::test_active_docs_match_registered_commands` | Explicit in issue |
| REQ-009 | issues/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md "Testing Expectations"; the no-new-test decision is a user decision recorded 2026-12-01 | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | 1, 3 | AC-001, AC-002, AC-003, AC-004, AC-006, AC-007 | `tests/docs/test_command_docs_sync.py::test_active_docs_match_registered_commands` | Explicit in issue; the no-new-test part is a user decision |
| REQ-006 | issues/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md "Implementation Intent" bullet 6, "Unresolved Questions" bullet 1; the confirmed instance at `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` line 53 was found in Step 2 and the user confirmed the row | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | 2 | AC-005, AC-006, AC-007 | `tests/docs/test_command_docs_sync.py::test_active_docs_match_registered_commands`, `tests/tools/test_check_command_contracts.py::test_job_usage_lines_are_documented_in_the_chapter` | Derived from confirmed evidence |
| REQ-007 | issues/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md "Constraints" bullet 5, "Acceptance Criteria" bullet 5; referrers enumerated by `grep -rn "agent_04_03" docs/` in Step 2 | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | 2 | AC-005, AC-006, AC-007 | `tests/docs/test_command_docs_sync.py::test_active_docs_match_registered_commands`, `tests/tools/test_check_command_contracts.py::test_job_usage_lines_are_documented_in_the_chapter` | Confirmed by repository evidence |
| REQ-008 | issues/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md "Required Changes" bullet 5, "Implementation Intent" bullet 6 | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | 2 | AC-005, AC-006, AC-007 | `tests/docs/test_command_docs_sync.py::test_active_docs_match_registered_commands`, `tests/tools/test_check_command_contracts.py::test_job_usage_lines_are_documented_in_the_chapter` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261201-224839 -->
