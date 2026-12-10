## Goal
- Reduce `docs/40_shared/shared_00_document-guide.md` to navigation: one reading order instead of two, the FTS trigger statement replaced by a pointer to its canonical owner, the Canonical Sources and Known Issues pointers kept, and the canonical service spelling used wherever the page names the service.

## Scope
**Release unit**: N/A: not part of a release unit

- The marker classification for this page (`REQ-001`, `AC-01`), the keep-only-irrelevant-history rule (`REQ-002`), the spelling alignment (`REQ-004`), the navigation reduction and pointer retention (`REQ-005`), the FTS delegation (`REQ-006`) and link resolution (`REQ-010`).

## Assumptions
- The Step 3a note re-verified at HEAD `21ba64110` that this page carries no `removed` or `resolved` marker hit: its only classification candidate is the Known Issues line at `docs/40_shared/shared_00_document-guide.md:77`, and the page holds no `Event Bus` occurrence, so the spelling criterion is met by writing no new non-canonical occurrence.
- The earlier Shared plans have landed as procedure documents and none has changed a page this row reads, so the routing-table links at `:67-70` still name the current pages.
- `## Keywords` stays: the structure checker requires the tail section (Plan Design).

## Design decisions
- The duplicated index is removed, not reworded (`REQ-005`): the `## File Index` section at `:87-89` restates the `:47-52` reading order and its `41_db` link duplicates the routing-table links at `:67-70`; deleting the section leaves one reading order and loses no navigation target, because every group it named remains in the AI Query Routing table.
- The FTS item at `:106` becomes a pointer sentence naming `docs/41_db/db_02_architecture_and_schema-schema-reference.md` as the rule's owner (`REQ-006`): the guide keeps the fact that the rule exists and where it lives, and drops the trigger mechanics a restatement would duplicate.
- The Known Issues line at `:77` keeps its governance_03 pointer and loses its second sentence (`UNK-03` recommended option): the register no longer lists the `ArtifactEvent` note as an active item, and the data-only boundary stays stated once, as the Guidance bullet at `:105`.
- `AC-04` is met on this page by absence and by forward spelling: the page names the service only through links today, and any sentence this row writes uses `EventBus` (`docs/00_governance/governance_02_documentation-metadata.md:115`).

## Alternatives considered
- Keep `## File Index` and delete the `:47-52` block instead: rejected because the reading-order block is the human navigation the Design keeps and the index restates it in weaker form; removing the restatement is the smaller edit.
- Reword the index as a shorter restatement of the order: rejected because the Plan's Design says the duplicated index is removed, not reworded, and a shorter restatement is still a second statement of one rule.
- Delete both `:77`'s second sentence and the `:105` bullet as redundant: rejected because `:105` is the active boundary statement (the data-only fact) while only the register-specific framing at `:77` is stale (UNK-03).
- Inline the FTS rule with a link and keep the trigger sentence: rejected because a pointer plus a restatement is exactly the competition `REQ-006` removes; the canonical owner states the mechanics.

## Implementation
### Target file
`docs/40_shared/shared_00_document-guide.md`

### Procedure
- Delete the `## File Index` heading and its body (`:87-89`), confirming the `41_db` group links it carried already exist in the AI Query Routing table rows at `:67-70` (`AC-05`).
- Replace the FTS guidance item at `:106` with a pointer sentence: the manual-INSERT prohibition on the FTS table is stated by `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, linked with the group's relative-link style, and the guide states no trigger mechanics (`AC-06`).
- At `:77`, keep the governance_03 Known Issues pointer sentence and delete the register-specific second sentence; keep the data-only boundary bullet in the Guidance section unchanged (`AC-01`, UNK-03).
- Keep the Canonical Sources section (`:81-83`), the AI Query Routing table, the Governance section, the `## Keywords` section, and the Process Separation and `ArtifactEvent` bullets of the Guidance section unchanged (`AC-02`, `AC-05`).
- If any sentence this row writes names the event-bus service, spell it `EventBus`; introduce no `Event Bus` occurrence (`AC-04`).

### Method
- Two deletions (one section, one sentence), one pointer rewrite, everything else byte-for-byte unchanged. No heading renumbering, no frontmatter change.

### Details
- Marker classification for this page (`AC-01`): zero `removed`/`resolved` hits; the one candidate at `:77` is classified kept-with-edit — the pointer is an active navigation statement, the register-specific framing is irrelevant history (the register no longer lists the item, `docs/00_governance/governance_03_issue-and-uncertainty-management.md` read-only).
- The `ArtifactEvent` boundary survives in exactly one place on the page, the Guidance bullet at `:105`, matching the DTO owner page's own note at `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:78` (read-only, another plan's row).

## Compatibility considerations
- 14 documents link to this guide and none reads its content mechanically; the deletion of `## File Index` removes no anchor other than the removed heading itself, and no document anchors that heading (`Plan affected-areas`).
- The links the guide keeps — governance pointers, routing table, Canonical Sources registry anchor — all resolve after the edit; the removed `41_db` link loses no target because the routing table retains the group links (`AC-11`, `REQ-010`).
- No test asserts the guide's file index or section list; the documentation gates read front matter, links, headings and tail sections only (`Plan Design`, Not affected).

## Security considerations
- Delegating the FTS rule keeps one authority for a data-integrity rule: a reader who follows the pointer reaches the trigger contract itself instead of a copy that can drift from the schema.
- Keeping the Canonical Sources and Known Issues pointers preserves the governance path a contributor uses to find which statement is authoritative.

## Rollback considerations
- Text-only edit: restoring the deleted section, the deleted sentence and the pre-edit guidance item restores the page; the page changes no behavior and no other page depends on its removed heading.

## Validation plan
- `uv run python tools/check_docs_structure.py` scoped to `docs/40_shared` — passes; `## Keywords` and the tail sections remain valid (`AC-11`).
- `uv run python tools/check_docs_content_policy.py` and `uv run python tools/check_docs_quality.py` — no finding on this page; the FTS item loses duplication rather than gaining it (`AC-06`).
- `uv run python tools/check_docs_consistency.py --domain shared` — no finding (`REQ-008`).
- Link check over the page: every remaining link resolves, including the new `41_db` pointer (`AC-11`).
- `uv run python tools/run_validation_gates.py` — applicable documentation gates pass; the pre-existing whole-docs size finding on the store-separation ADR is reported, not fixed here (`UNK-06`).

## Completion criteria
- AC-01: the page's single marker candidate carries a recorded classification (kept pointer, removed register-specific framing) with its evidence line.
- AC-04: the page introduces no `Event Bus` spelling.
- AC-05: one reading order remains, the Canonical Sources and Known Issues pointers remain, and no file index restates the order.
- AC-06: the FTS rule on this page is a pointer to `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, not a restatement.
- AC-11: all remaining links resolve, reported with exact results.

## Out of Scope
- `docs/41_db/db_02_architecture_and_schema-schema-reference.md` and `docs/41_db/db_08_active_databases.md`: read-only owners (`REQ-006`).
- The other seven `docs/40_shared/` pages, owned by the five earlier Shared plans; hits there are handoffs (`REQ-007`).
- The whole-docs structure finding on `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, reported to its owner (`UNK-06`).
- Any change to the documentation gates or the sweep tool (`REQ-008`, `REQ-009`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-040719 | 20261211-040719 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-040719 | 20261211-040719 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-040719 | 20261211-040719 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-040719 | 20261211-040719 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-010`
- **Source issue**: `issues/done/20261204-102137_shared006_shared-docs-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-182530_shared006_shared-docs-cleanup.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-014700
- **Related target files**: `docs/40_shared/shared_00_document-guide.md`
