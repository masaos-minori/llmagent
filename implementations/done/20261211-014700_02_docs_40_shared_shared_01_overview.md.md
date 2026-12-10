## Goal
- Make `docs/40_shared/shared_01_overview.md` state no store inventory and no store count: replace the section 7 store table and the "four platform databases" paragraph with a boundary statement that points to the canonical inventory owner, keep the active refusal line, and leave the page free of the non-canonical service spelling.

## Scope
**Release unit**: N/A: not part of a release unit

- The marker classification for this page (`REQ-001`, `AC-01`), the kept active refusal (`REQ-002`, `AC-02`), the inventory delegation and count removal (`REQ-003`), the spelling criterion (`REQ-004`), the delegation of the inventory rule to its owner (`REQ-006`) and link resolution (`REQ-010`).

## Assumptions
- The Step 3a note re-verified at HEAD `21ba64110` that the table occupies `docs/40_shared/shared_01_overview.md:127-133`, the only "Event Bus" occurrence in either owned page is the table cell at `:132`, the count sentence is `:135`, and the active refusal line is `:146` — the issue's line 144 is stale and the Plan already records the correction.
- `docs/41_db/db_08_active_databases.md:35` states that a future approved store needs no new inventory statement elsewhere in `docs/`, so deleting this page's table follows the canonical rule rather than weakening it.
- The store-mode and extension facts in the `:135` paragraph (WAL, the vec0-loading targets) are stated by the canonical inventory document's store sections and by section 8's own WAL constraint bullet on this page, so deleting the paragraph loses no constraint.

## Design decisions
- Section 7 keeps a heading and a boundary paragraph, not a table (`REQ-003`): the paragraph names `docs/41_db/db_08_active_databases.md` as the single owner of the store inventory, the platform-database term and every count, and keeps the existing ADR-008 link for the separation decision. No replacement paragraph names individual stores — a named list would be an inventory in prose, which AC-03 forbids.
- The refusal line at `:146` stays byte-for-byte (`REQ-002`, `AC-02`): it states the active validation refusal for a configuration naming the removed per-tool maps, which the Plan classifies as a kept constraint, not history.
- The spelling criterion is met on this page by the removal itself: the page's one "Event Bus" cell is inside the deleted table, and the boundary paragraph names no service, so the page introduces no new occurrence and holds none after the edit (`REQ-004`, `AC-04`).
- The mdq row's existing pointer to `db_08_active_databases.md` is deleted with the table rather than relocated: the boundary paragraph carries the pointer once (`REQ-006`).

## Alternatives considered
- Keep the five-row table and fix its count to seven: rejected because the overview would then compete with the canonical inventory owner a second time, and the Plan's whole point is that no inventory statement exists outside `docs/41_db/db_08_active_databases.md` (`REQ-003`).
- Keep the table but strip the mdq row and the count sentence: rejected because the remaining four rows are still an inventory and the count is still restated by implication; AC-03 requires neither page to state an inventory or a count.
- Move the WAL and vec0 sentences into section 8: rejected because section 8 already states the WAL constraint and the vec0 ownership belongs to the store sections of the canonical inventory document; moving them would create a second home for store facts.
- Edit the refusal line's wording to the present tense: rejected because the line is an active constraint and `REQ-002` requires it kept; wording it differently is its owner-free edit with no benefit.

## Implementation
### Target file
`docs/40_shared/shared_01_overview.md`

### Procedure
- Delete the section 7 store table (`:127-133`) and the following paragraph (`:135`), and write in their place one boundary paragraph: the store inventory, the platform-database term and every store count live in [db_08_active_databases.md](../41_db/db_08_active_databases.md); this page states no inventory or count; the separation decision remains [ADR-008](../10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md) (`AC-03`).
- Keep the refusal line at `:146` byte-for-byte and keep the rest of section 8 unchanged (`AC-02`).
- Introduce no store file names and no service-name spelling in the new paragraph; the page's only `EventBus`-relevant fact after the edit is the absence of any non-canonical form (`AC-04`).
- Keep the section 7 heading, the `## Keywords` tail section, and every other section of the page unchanged (`AC-05` of the guide row does not apply here; this page keeps its structure).

### Method
- One table-plus-paragraph deletion replaced by one boundary paragraph. All other text byte-for-byte unchanged.

### Details
- Marker classification for this page (`AC-01`): one hit, `:146`, classified kept as an active refusal with its evidence line; no hit is removed from this page, so no removal carries a classification.
- The deleted paragraph's vec0 fact named the two databases that own a vec0 table; the canonical inventory document's store sections already carry per-store role and status lines, so the fact keeps exactly one home after the deletion (`REQ-006`).
- The count disagreement this row removes is the fact the Plan's Problem records: the page counted four while the canonical document counts seven stores; after the edit neither number appears on this page (`AC-12` context).

## Compatibility considerations
- 5 documents link to this page and none anchors section 7 (`Plan affected-areas`), so deleting the table and paragraph breaks no inbound anchor; the page's links to `db_08_active_databases.md` and the ADR are retained in the boundary paragraph and all remaining links resolve (`AC-11`).
- No test asserts the table shape, the store list or the counts: the only test naming `40_shared` reads the domain mapping at `tests/tools/test_check_docs_consistency_checks.py:145`, and the `Event Bus` string assertions in `tests/deploy/` read `deploy/setup_services.sh` output, not this page (`Plan Design`, Not affected).
- The embedding-vector contract paragraph at `:89` is a current contract statement named by `docs/00_index.md` and stays unchanged (`Documentation Impact`).

## Security considerations
- One inventory owner removes the stale-count failure mode: a reader can no longer take a shared-area four-count as the system's store census, which matters because store separation is a durability decision recorded in ADR-008.
- Keeping the refusal line keeps the recorded validation refusal visible to a contributor wiring configuration.

## Rollback considerations
- Text-only edit: restoring the table, the deleted paragraph and the old sentence restores the page; no other page links the deleted table and no behavior depends on it.

## Validation plan
- `uv run python tools/check_docs_structure.py` scoped to `docs/40_shared` — passes; headings, links and the `## Keywords` tail section stay valid (`AC-11`).
- `uv run python tools/check_docs_content_policy.py` and `uv run python tools/check_docs_quality.py` — no finding on this page; the boundary paragraph states no inventory (`AC-03`).
- `uv run python tools/check_docs_consistency.py --domain shared` — no finding; the page no longer carries a count that disagrees with the canonical inventory (`REQ-008`).
- Link check over the page: all remaining links, including the two in the boundary paragraph, resolve (`AC-11`).
- `uv run python tools/run_validation_gates.py` — applicable gates pass; the pre-existing whole-docs size finding on the store-separation ADR is reported to its owner, not fixed here (`UNK-06`).

## Completion criteria
- AC-01: the page's single marker hit at `:146` carries a recorded keep classification with its evidence line.
- AC-02: the refusal line remains in place, byte-for-byte.
- AC-03: neither this page nor the guide states a store inventory or a store count, and the boundary paragraph points to `docs/41_db/db_08_active_databases.md` for both.
- AC-04: the page holds no "Event Bus" spelling after the edit.
- AC-06: the inventory rule is delegated as a pointer, and the page keeps no restated store facts.
- AC-11: all links on the page resolve, reported with exact results.

## Out of Scope
- `docs/41_db/db_08_active_databases.md` and `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`: read-only canonical owners (`REQ-003`).
- The shared pages owned by the five earlier plans, including the refused-key line in `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` whose wording classification is that owner's handoff (`REQ-007`).
- The whole-docs structure finding on the store-separation ADR, reported to its owner (`UNK-06`).
- The ADR-018 implementation status, reported as an open question to the audit-store owner (`UNK-04`).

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-006`, `REQ-010`
- **Source issue**: `issues/done/20261204-102137_shared006_shared-docs-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-182530_shared006_shared-docs-cleanup.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-014700
- **Related target files**: `docs/40_shared/shared_01_overview.md`
