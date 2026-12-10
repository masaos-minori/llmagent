## Goal

Correct `docs/23_agent/agent_11_03_memory-module-reference.md`: fix the retired-table name, the `embed_dim` ownership claim, the retired semantic-count statement and the retired-module list, and remove the file-level inventory the generated reference already holds (`REQ-001`, `REQ-002`, `REQ-005`; `AC-001`, `AC-002`, `AC-005`).

## Scope
**Release unit**: N/A: not part of a release unit

One curated page: `docs/23_agent/agent_11_03_memory-module-reference.md`. Documentation-only: no code, config or ledger change.

## Assumptions

- Verified 20261210: line 46 names `memories_vec` as the table whose absence raises `OperationalError`; the live table name is `episodic_events_vec`, and the gate contract itself is owned by `agent_11_02` (Plan row 2), which this line already links to.
- Verified 20261210: `scripts/agent/memory/store.py` declares the `embed_dim` constructor argument (line 29) and the `embed_dim` property, while `scripts/agent/factory.py` contains no memory reference and `rg "MemoryStore("` finds no construction site in `scripts/`. Line 51 therefore states the opposite of the code on both halves.
- Verified 20261210: `scripts/agent/memory/` holds 20 `.py` files. `write_ops.py` is present and live: `scripts/agent/memory/ingestion.py` line 142 calls `save_event`. None of `jsonl_store.py`, `import_ops.py`, `rebuild_ops.py`, `pin_ops.py` exists.
- Verified 20261210: the "Retired by ADR-008" section of the target document (lines 87-95) is wrong on both counts.
- Verified 20261210: line 56 says the semantic count and the importance threshold belong to the retired dual model. After the dependency Plan removes `memory_max_inject_semantic` from `MemoryConfig`, only the importance threshold remains defined, and Plan UNK-03 resolved it as defined-and-displayed with no retrieval-side consumer (`scripts/agent/config_section_builders.py` lines 262-263, `scripts/agent/commands/cmd_config_display.py` line 150).
- 3b corrections 20261210 (execution-time re-verification): the cited line numbers drifted after the dependency Plan landed — `MemoryStore.__init__` is `scripts/agent/memory/store.py` line 32 and the `embed_dim` property line 45 (not 29/29-44); `memory_min_importance` is at `scripts/agent/config_section_builders.py` lines 259-260 (not 262-263) and displayed at `scripts/agent/commands/cmd_config_display.py` line 149 (not 150); the dedup statement the Method names "at line 68" is page line 80 (line 68 is the `## Operational Notes` heading). `scripts/agent/memory/` holds 19 `.py` files, not 20; the edits do not depend on the count.
- 3b addition 20261210 (REQ-003 scope): page line 72 states "period values undecided, SHARED-005", the same ledger contradiction Procedure 1 corrected on `agent_11_01`; `REQ-003` applies to this row-3 page as well, so line 72 is corrected to the three-item retention split (`NC-013`, `NC-014`) in Step 2.
- Execution precondition (Plan Blocker Log, Step 2): do not execute before the embedding/dedup Plan's steps 1-6 are `Completed`; the retired-class list and the accessor names this page must match are what that Plan implements.
- The page is curated; the generated page `docs/23_agent/agent_11_04_memory-module-reference-generated.md` is regenerated from the manifests by the dependency Plan and is read-only here.

## Design decisions

- Replace the module inventory with a pointer to the generated reference (Plan Design, per `skills/DESIGN.md`): the curated page states responsibilities and contracts, and the signature list lives in `docs/23_agent/agent_11_04_memory-module-reference-generated.md`.
- Restate the retired-module block as a historical record, not as a file inventory: `docs/00_governance/governance_01_documentation-policy.md` (Retain row) keeps decisions and constraints, and `tests/tools/test_removed_memory_surface_scan.py` plus the `check_docs_consistency.py` `removedfiles` historical exemption require documentation to name the historical identifiers as historical record rather than as present code.
- Keep the contract links instead of duplicating them: the gate behavior sentence at line 46 keeps its link to `agent_11_02`, and the fallback and score semantics are not restated here.

## Alternatives considered

- Keep the module list and annotate each entry with present/absent status: rejected, the list is exactly the mechanical inventory `REQ-005` removes, and its present/absent status is derivable from the repository and from the generated reference.
- Move `write_ops.py` into a "live modules" table on this page: rejected, that recreates the inventory; the page states the write path's role in prose and the generated reference carries the signatures.

## Implementation
### Target file
`docs/23_agent/agent_11_03_memory-module-reference.md`

### Procedure
- Line 46: replace `memories_vec` with `episodic_events_vec` and shorten the parenthetical to a link to the cause-aware fallback contract on `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` (Plan row 2), which this Plan rewrites; do not restate the contract here.
- Line 51: state that `embed_dim` is owned by `MemoryStore` as its constructor argument and exposed as a read-only accessor (`scripts/agent/memory/store.py` lines 29-44), that the value comes from `scripts/db/store_protocols.py::get_embedding_dims()` rather than a configuration field, and that the caller supplies it at construction. Delete the `agent/factory.py` claim outright: no construction site exists, and per UNK-04 the page must not assert wiring in either direction.
- Line 56: after the dependency Plan lands, name only the retired semantic injection count and describe the importance threshold as a defined, displayed key with no retrieval-side consumer, grouped with the retired dual-model keys and pointing to `docs/23_agent/agent_08_03_configuration-tools-memory.md` (Plan row 5), which carries the same wording. Keep the SHARED-003 reference.
- Lines 87-95: rewrite the "Retired by ADR-008" section. State that the manual-write path is live and used by session-end extraction (`save_event`, called from `scripts/agent/memory/ingestion.py` line 142) and is not retired. State that the JSONL store, JSONL import, rebuild and pin operations are historical record under SHARED-003 and are not present in `scripts/agent/memory/`, without presenting a list of files as if they existed. Keep the ADR-008 reference.
- Remove the file-level inventory content the generated reference already holds: where the page enumerates modules or signatures, replace the enumeration with a pointer to `docs/23_agent/agent_11_04_memory-module-reference-generated.md`. Keep every contract, caution, ownership statement and Known Limitation bullet.

### Method
- Line-and-section-level edits; the `### Ops and Scoring`, `## Operational Notes` and `## Known Limitations` content stays, because those are contracts and cautions rather than inventories.
- Verify each surviving statement against code at execution time (`AC-004`), including the dedup statement at line 68 (duplicate detection applies the repository and branch filters), which must match the dedup scope the dependency Plan implements.

### Details
- The `embed_dim` note at line 51 also carries the "fixed code-level constant, not a config key" claim; that half stays correct and is kept, matching `docs/23_agent/agent_08_03_configuration-tools-memory.md`, which this Plan does not change at that line.
- Line 55 (`MemoryStore.search_events()` semantics) must be re-read after the dependency Plan adds the batched accessor: the page should describe the read-accessor contract (canonical events, exact filters, ordering by event time, ranking belongs to retrieval) without naming a capped list where the new accessor has no cap.
- `scripts/agent/memory/models.py` no longer carries the two maintenance DTOs after the dependency Plan's rows 6 and 7; if this page names either class, remove the mention rather than describing a retired DTO.

## Compatibility considerations

- The dependency Plan regenerates `docs/23_agent/agent_11_04_memory-module-reference-generated.md` and `registry/manifests/memory_api.yaml`; this page only links to them, so it never duplicates their content and cannot drift from them.
- The `agent_11_02` gate-contract link at line 46 and the `agent_11_01` links stay valid: those pages keep their titles and headings, which is why this document edits wording rather than renaming sections.

## Security considerations

- N/A: documentation-only edit. The filter and snippet-caution bullets under `### Retrieval and Injection` (repository and branch exact comparison, PII filtering) stay unchanged.

## Rollback considerations

- Revert this file alone (`git checkout -- docs/23_agent/agent_11_03_memory-module-reference.md`); no generated artifact depends on it.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain agent` exits 0; its `removedfiles` historical exemption is the check that keeps the historical naming correct.
- `uv run python tools/run_validation_gates.py` exits 0.
- `uv run python tools/generate_reference_table.py --check` exits 0, confirming the generated reference this page points to is current.
- `git diff --stat` shows only the five curated pages changed across the Plan.
- Manual read for terminology, typos and fence integrity (`REQ-006`).

## Completion criteria

- No statement on the page says `embed_dim` is outside `MemoryStore`, no statement names `agent/factory.py` as the memory caller, no statement names `memories_vec` as a live table, and no statement lists `write_ops.py` as retired.
- The page lists no module that does not exist in `scripts/agent/memory/` as existing, and the signature inventory is replaced by a pointer to the generated reference.
- Both documentation commands and the reference check exit 0, with commands and exit codes recorded.

## Out of Scope

- The generated reference body and its manifest (`registry/manifests/memory_api.yaml`), regenerated by the dependency Plan.
- The fallback and score-semantics wording, owned by `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` (Plan row 2).
- The configuration-key statements, owned by `docs/23_agent/agent_08_03_configuration-tools-memory.md` (Plan row 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-verify lines 46, 51, 56 and 87-95 against current code (precondition: dependency Plan steps 1-6 `Completed`) | Completed | — | 20261210-112038 | re-verify: Pass; store.py:32/45 embed_dim, no MemoryStore( construction site in scripts/, factory.py has no memory reference; write_ops live via save_event called at ingestion.py:142; jsonl_store/import_ops/rebuild_ops/pin_ops absent; memory_max_inject_semantic removed, memory_min_importance at config_section_builders.py:259-260 + cmd_config_display.py:149 with no retrieval-side consumer; iter_events/get_event/search_events present; 3b: line drifts + REQ-003 line-72 addition recorded |
| 2 | Apply the Procedure edits to the page | Completed | 20261210-112038 | 20261210-112155 | edits: Files: docs/23_agent/agent_11_03_memory-module-reference.md; Purpose + gate link + read accessors + embed_dim + fallback link + importance key + retention 3-item + Retired section rewrite |
| 3 | Run the documentation checks and record commands and exit codes | Completed | — | 20261210-112155 | checks: check_docs_consistency.py --domain agent Pass exit 0; generate_reference_table.py --check Pass exit 0 (No drift found); run_validation_gates.py Pass exit 0 |
| 4 | Read the per-file diff and report it | Completed | — | 20261210-112155 | diff: 1 file, +12/-14 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Dependency Plan memc002 procedures are not executed yet; the retired-class and accessor statements must be re-verified after they land | Yes | 20261210-112135 (memc002 steps 1-6 Completed, commit cacd6aa6f) |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005`
- **Source issue**: issues/20261207-160243_memc005_memory-design-reconcile.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-110410_memc005_memory-design-reconcile.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-082637
- **Related target files**: `docs/23_agent/agent_11_03_memory-module-reference.md`
