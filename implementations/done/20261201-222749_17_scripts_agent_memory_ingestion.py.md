# Exact-Hash Dedup, Near-Duplicate Rule, and No JSONL Persistence

## Goal

Make the extraction-to-persist pipeline deduplicate by normalized hash and by the approved near-duplicate rule,
increment recurrence for the same failure, and persist nothing to JSONL (`REQ-008`).

## Scope
**Release unit**: Extraction and persistence paths

- Only `scripts/agent/memory/ingestion.py` changes: the dedup decision and the persistence target.
- The relation write is the `scripts/agent/memory/write_ops.py` row; the JSONL store is not a modification target
  of this Plan.

## Assumptions

- `ingestion.py` is a recorded legacy-token owner in the fence inventory, so `JsonlMemoryStore` and
  `import_from_jsonl` stay referenced here, and the fence test passes without modification.
- The approved near-duplicate rule is not defined by this Plan beyond the threshold table already in
  `scripts/agent/memory/enums.py`; the hash-based rule is added as a separate decision, so the existing similarity
  threshold is not reinterpreted as a hash comparison.
- The factory supplies the extraction policy; this row receives it as the constructor parameter the factory row
  adds, and does not read configuration itself.
- Decision (2026-12-02, user): the exact-hash rule compares hashes in Python against the candidate rows the
  canonical read returns. The canonical column set has no hash column, so no column is added and the DDL
  fingerprint does not change.
- Decision (2026-12-02, user): the canonical path's threshold key is `CONVERSATION`, fixed. The canonical DTO has
  no `source_type` field, so the existing `source_type` lookup cannot serve it; `_get_dedup_threshold` stays as
  the legacy lookup.
- Decision (2026-12-02, user): the canonical path records the near-duplicate link through `write_relation`
  (DUPLICATE_OF). `_link_duplicates` stays unchanged as the legacy `memory_links` writer, which the fence
  inventory pins.
- Decision (2026-12-02, user): a canonical near-duplicate is persisted, then linked, because both sides of the
  relation must be event rows. The legacy `DedupAction.SKIP_NEW` discard behavior stays for the legacy entry path.
- Decision (2026-12-02, user): the exact-hash candidate window is the store accessor's default limit; this row
  does not define its own candidate limit, because the procedure does not state one.

## Design decisions

- Exact-hash dedup is added before the similarity check, so an identical normalized content cannot create a second
  event, and the near-duplicate link is still recorded through the relation write.
- Recurrence is an increment on the existing canonical event rather than a new event, so the pipeline does not
  duplicate the same failure.
- No JSONL write is added on the canonical path: the existing JSONL branch stays only as the legacy surface the
  fence inventory pins.

## Alternatives considered

- Replace the similarity threshold with hash equality: rejected, `REQ-008` requires both exact-hash dedup and the
  approved near-duplicate rule, so the two decisions are separate.
- Persist canonical events to JSONL as well as SQLite: rejected, `AC-04` requires no JSONL persistence on the
  canonical path.

## Implementation
### Target file
`scripts/agent/memory/ingestion.py`

### Procedure

- Add `_normalized_hash` (new) and the exact-hash dedup branch, and keep `_has_near_duplicate` as the
  near-duplicate decision that links through `write_relation` (new).
- Add the recurrence increment call on the same failure.
- Keep `MemoryIngestionService` construction, `_should_skip_dedup`, `_get_dedup_threshold`, `_link_duplicates`,
  `_build_manual_entry`, and the JSONL reference unchanged.
  - Step 3b deviation (2026-12-02): the procedure names only `_normalized_hash` (new) and the two calls, so the
    names this row adds are recorded: `_find_exact_hash_duplicate` (new), `_canonical_dedup_threshold` (new),
    `_canonical_neighbor_ids` (new), `_link_canonical_duplicates` (new), `_persist_event_with_dedup` (new),
    `_persist_event_with_embedding` (new). `_has_near_duplicate` stays unchanged for the legacy entry path,
    because it takes `MemoryEntry` and reads `source_type`, which the canonical DTO does not have.
  - Step 3b deviation (2026-12-02): construction gains the keyword-only `extraction_policy` parameter that the
    Assumptions line names, and `on_session_stop` passes it to `extract_memories`. "Construction unchanged" is
    read as no existing parameter, order, or default changes.
  - Step 3b deviation (2026-12-02): `_fetch_embed_result_tracked` takes `content` and `identifier` instead
    of an entry, so the stat and the log line are shared by both paths instead of duplicated. It is not in the
    keep list above.
  - Step 3b note (2026-12-02): `_canonical_neighbor_ids` (new) is the only place the canonical path reads the hit
    shape, so it is the single point that must be reconciled when the retrieval row (seq 21) changes
    `knn_search` to return `EpisodicHit` (new).

### Method

- Normalization is applied before hashing so punctuation and whitespace differences reach the same key; the
  hash is computed in this module and no external dependency is added.

### Details

- The per-session event limit is not enforced here: it is enforced by `scripts/agent/memory/extract.py`, and this
  row processes whatever extraction returns.
- The pipeline test that asserts no JSONL persistence is the companion test row for this document.
  - Step 3b note (2026-12-02): the exact-hash candidate window is the store accessor's default limit, since this
    row does not define a candidate limit; the hash comparison itself is what this row owns.

### Companion test files
- `tests/agent/memory/test_memory_layer.py`
  - Procedure: add the exact-hash, near-duplicate, recurrence, and no-JSONL-persistence cases, keeping the existing
    similarity-threshold assertions.
    - Step 3b deviation (2026-12-02): the added cases are `TestCanonicalPipeline` with 7 assertions and the
      `_make_event` fixture helper.
    - Step 3b deviation (2026-12-02): the existing cases that reached a writer through `on_session_stop` patched
      the legacy writer; they patch the canonical writer now, because extraction returns the canonical DTO. The
      two assertions written as "called or not called" are made real, and the store-error case drives the
      canonical writer.
    - Step 3b deviation (2026-12-02): the similarity-threshold assertions are kept, and the case that asserted a
      discard is driven through the unchanged legacy path directly, because the canonical path persists and
      links instead of discarding. The canonical link is asserted in the added class.
  - Validation: `uv run pytest tests/agent/memory/test_memory_layer.py`, which asserts the hash dedup, the
    near-duplicate link, the recurrence increment, and that no JSONL file is written.

## Compatibility considerations

- `tests/agent/memory/test_memory_layer.py` is the record that pins the pipeline behavior, so the assertions must
  land in the same commit as this row.
- `scripts/agent/memory/__init__.py` exports the pipeline service, so no export change is needed.

## Security considerations

- Content that carries secrets or personal data is refused before this row persists it; no redaction logic is
  added here, which stays in `scripts/agent/memory/snippet_filter.py`.

## Rollback considerations

- Revert the commit; the hash branch is additive and the JSONL branch is unchanged.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_layer.py`
- `uv run pytest tests/tools/test_legacy_memory_surface_inventory.py`
- Expected: exact-hash dedup and the near-duplicate rule apply, recurrence increments, and no JSONL persistence
  occurs; the fence enumerations still pass.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The pipeline deduplicates by normalized hash and by the approved near-duplicate rule, increments recurrence, and
  persists no canonical event to JSONL.

## Out of Scope

- Relation-write implementation (`write_ops.py`), the JSONL store retirement (amem008), and the approved
  near-duplicate threshold values.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_normalized_hash` (new) and the exact-hash dedup branch | Completed | — | 20261202-105030 | Files: scripts/agent/memory/ingestion.py; _normalized_hash (new) normalizes punctuation and whitespace, and the exact-hash branch compares hashes in Python against the candidate rows the store read returns, so no hash column is added |
| 2 | Add the recurrence increment through `write_relation` (new) | Completed | — | 20261202-105030 | Files: scripts/agent/memory/ingestion.py; the near-duplicate decision persists the canonical event and links through write_relation (DUPLICATE_OF), and an exact-hash match increments recurrence on the existing event instead of creating a second row |
| 3 | Add the canonical-pipeline cases to the companion test | Completed | — | 20261202-105030 | Files: tests/agent/memory/test_memory_layer.py; TestCanonicalPipeline adds 7 cases (hash key equality, recurrence increment, hash-before-similarity order, relation link, conversation threshold key, no JSONL write, policy reaches extract_memories) |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-144104 | 20261202-144104 | ruff/mypy/lint-imports/bandit/module-size/db-separation/test-taxonomy/docstrings/config-comment-length/reference-table pass. Targeted run 57 passed (memory layer 47, fence inventory 10); impact-selected run 50 passed with no failures, so the allowed red state from row 13 is resolved. Full-suite and diff-cover runs are deferred to the end of release unit B. End-of-unit run (release unit B): 35 failed / 17296 passed, all failures attributable to seq 47 plus the docs size ceiling re-accepted at 40860; diff-cover 90% (ingestion.py 96.4%). |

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
- **Requirement ID**: `REQ-008` (exact-hash dedup, near-duplicate relations, recurrence, and accurate relation-write reporting)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/memory/ingestion.py`, `tests/agent/memory/test_memory_layer.py`
