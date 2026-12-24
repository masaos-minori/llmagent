---
title: "RAG Ingestion Pipeline - Supporting Components"
area: rag
tags:
  - etag-manager
  - ingestion-configuration
  - rag
related:
  - rag_00_document-guide.md
  - rag_01_system_overview.md
  - rag_02_01_ingestion_pipeline-overview.md
  - rag_02_02_ingestion_pipeline-crawler.md
  - rag_02_03_ingestion_pipeline-chunksplitter.md
  - rag_02_04_ingestion_pipeline-ingester.md
  - rag_02_07_ingestion_pipeline-utils.md
  - rag_02_05_ingestion_pipeline-document-manager.md
  - rag_05_01-configuration-reference.md
  - rag_05_04-error-handling-reference.md
---


# RAG Ingestion Pipeline

- System Overview → [rag_01_system_overview.md](rag_01_system_overview.md)
- Configuration → [rag_05_01-configuration-reference.md](rag_05_01-configuration-reference.md)

---

## 4.9 ETagManager (`scripts/rag/ingestion/etag_manager.py`)

`ETagManager` decides document freshness for existing documents; it never writes. It provides freshness guards: if `new_fetched_at` is older than the stored `fetched_at`, the input data is considered stale and the existing DB values are preserved. `TransactionManager.commit` calls the guard through `is_stale_incoming()` (skip a stale non-forced HTTP replace) and `resolve_incoming()` (return the winning `etag`/`last_modified`/`fetched_at` values without writing); the chosen freshness persists through the document re-insert inside the commit transaction. **Known gap:** `commit` deletes the existing row before calling `resolve_incoming()`, so no stored value is read there and the incoming values are always written; stale input is stopped only by the pre-embedding check and `is_stale_incoming()`. The skip/replace decision in `DocumentManager` and the resolution in `ETagManager` share one stored-freshness read: `read_stored_freshness()` owns the module's single freshness `SELECT`, and every decision call reads the row at most once. The `DocumentManager` decision carries the staleness verdict computed from that same read, and `RagIngester` uses it to skip stale replace candidates before paying the embedding step; `TransactionManager.commit`'s `is_stale_incoming()` guard remains the authority when the stored row changes between the decision and the commit, so the pre-check is an optimization, not a replacement.


### 4.9.1 Freshness Comparison: Edge Cases and Error Handling

- **Timestamp format:** both the incoming and stored `fetched_at` are parsed via
  `datetime.fromisoformat()` after replacing a trailing `Z` with `+00:00`; a
  timezone-naive value is accepted and normalized to UTC (`replace(tzinfo=UTC)`).
- **Invalid incoming timestamp:** if the incoming `fetched_at` fails to parse,
  `ETagManager._parse_incoming()` or `DocumentManager._stale_candidate()` raises `InvalidIncomingTimestampError(f"Invalid incoming timestamp: {value}")`.
- **Invalid stored timestamp:** if the stored `fetched_at` fails to parse,
  `_is_stale_update()` (or `_stale_candidate()`) raises `InvalidStoredTimestampError(f"Invalid stored timestamp: {value}")`.
  Both error classes subclass `ValueError`; the message text (`Invalid incoming timestamp: …` vs `Invalid stored timestamp: …`) distinguishes the two at the call site.
- **Equal timestamps:** the staleness check is a strict `new_dt < stored_dt` — an
  incoming `fetched_at` equal to the stored value is **not** treated as stale, so the
  incoming values win in the commit path.
- **Missing/empty stored `fetched_at`:** if no `documents` row exists for the
  `doc_id`, or its stored `fetched_at` is empty or absent,
  `_is_stale_update()` finds no stored value (returns `None`) without attempting to
  parse it, which the guards read as "not stale" — the incoming value always wins in
  this case.
- **Both `etag` and `last_modified` absent:** no staleness check occurs —
  `is_stale_incoming()` returns `False`, and `resolve_incoming()` keeps the stored
  `etag`/`last_modified` when a stored row exists, or the incoming values otherwise (in the commit path the row is already deleted, see section 4.9).

The write entry point `update()` has been retired: freshness now persists only
through `TransactionManager.commit` (`scripts/rag/ingestion/transaction_commit.py`).

See [rag_02_04_ingestion_pipeline-ingester.md](rag_02_04_ingestion_pipeline-ingester.md)
and [rag_02_05_ingestion_pipeline-document-manager.md](rag_02_05_ingestion_pipeline-document-manager.md)
for how callers rely on this contract, and
[rag_05_04-error-handling-reference.md](rag_05_04-error-handling-reference.md) for
the `ValueError` conditions in the shared error-handling reference table.

### 4.9.2 Stale Payload Skips the Replace

The freshness guard above governs the stored `etag`/`last_modified`/`fetched_at`
values; the same staleness decision also controls whether the replacement happens
at all. In `TransactionManager.commit`, when a non-`file://` HTTP document is
re-ingested with `replace=True` and `force=False`, a stale incoming generation
skips the entire replacement: the stored document, its `chunks`, and its
`chunks_vec` rows are left untouched, and the freshly fetched files are routed as
a skip rather than embedded. The stored generation is neither deleted nor
rewritten, so a stale crawl can never regress stored content or freshness.

`TransactionManager.commit` reports this outcome with a `CommitResult`
(`scripts/rag/ingestion/transaction_commit.py`, a frozen dataclass): `doc_id`
is the `documents` row id the commit wrote, and `aborted_stale=True` marks
exactly the skip above (`aborted_stale=False` means the group was committed).
This is commit's own contract; the registered/skip/replace decision commit
executes is owned by `DocumentStore.decide_existing_document()`
(`scripts/rag/ingestion/document_manager.py`), whose decision tuple
`TransactionManager.commit` does not mirror.

Two classes of replacement bypass this skip and let the incoming generation
always win, persisting its own metadata alongside the new content:

- **`file://` sources:** the file content hash is the change signal, not the
  fetch timestamp. An older `fetched_at` does not block replacement — a changed
  hash re-ingests — and the incoming validators are persisted verbatim.
- **`force=True`:** operator intent overrides freshness. A forced re-ingest
  replaces regardless of staleness and persists the incoming metadata.

Each ingested chunk file is validated once per run at the single strict point
`read_chunk_json` (`scripts/rag/ingestion/pipeline_utils.py`), reached through
the run-scoped `ChunkReadCache`; the `.error.json` sidecar `FileRouter` writes
into `failed/` reuses that same read result, so a rejected file is not parsed
again for its sidecar.

## 4.10 Configuration (`config/ingester.toml`)

See [rag_05_01-configuration-reference.md, `config/ingester.toml`](rag_05_01-configuration-reference.md).

---

## Keywords

- etag-manager
- ingestion-configuration
- rag
