# Procedure: scripts/rag/ingestion/ingester.py

## Goal

Align the `embed_workers` fallback default with the owner-approved value so code and config no longer disagree (Plan REQ-006, Decision D1), or — if the owner decides the key must always be explicit — remove the fallback.

## Scope
**Release unit**: value-finalization
- In scope: the fallback default in the config-read expression of `RagIngester` in `scripts/rag/ingestion/ingester.py`.
- Out of this document: the benchmark run (Plan Phase 2), the config value (Plan row 4), the docs decision (Plan row 6).

## Assumptions

- Gated sequence: the alignment target is the Phase 3 approved value; this document cannot be executed before Plan Phase 2 completes (currently gated on the embed-llm 501 blocker, Plan Blocker Log).
- The current code reads the key with a fallback of `4` (`Explicit in code`, re-verified 2026-12-20); the worker count flows only to `ChunkFactory`, whose construction site passes the ingester's resolved value — that call site is unchanged by this row.
- Decision D1 default: align the fallback to the approved value. The alternative (remove the fallback, key required) is chosen only by the owner (UNK-02 outcome) and then revalidates the config-resolution expectations under REQ-008.
- Verification finding (2026-12-20, no change made): no test omits `embed_workers`, so the fallback branch is not exercised by any assertion and no test states the divergence; the re-run is confirmation only. Under the key-required alternative, `docs/21_rag/rag_05_01-configuration-reference.md:70` says `embed_retry` and `embed_workers` are "validated when present", which would stop being true, so that alternative needs a docs edit beyond row 6's single `embed_workers` bullet.

## Design decisions

- Preferred edit: change only the fallback constant in the config-read expression to the approved value. Keeping `ChunkFactory` as the sole worker-count owner is unchanged (`Verified by test`, `tests/rag/ingestion/test_rag_ingester.py`).
- If the key-required alternative is chosen: drop the fallback (a missing key must then fail at config resolution rather than silently defaulting), and re-run the whole rag ingestion test set; tests that build config dicts without the key get the key added explicitly.

## Alternatives considered

- Aligning in `scripts/shared/config_validator.py` instead: rejected — the validator only enforces `_INT_MINIMUMS` ranges and holds no default value for the key; the divergence lives in the ingester fallback (Explicit in code).

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`

### Procedure
1. In the config-read expression that resolves `embed_workers`, replace the fallback value `4` with the owner-approved value (same value written into `config/ingester.toml` by Plan row 4).

### Method
One-line edit in the existing config resolution of `RagIngester`; no signature or call-site changes.

### Details
- The value is read once during construction and passed to `ChunkFactory` at its construction site; neither path shape changes.
- The module stays under the 32768 B module-size gate (a one-line edit, Plan Predictable fallout).

## Compatibility considerations

- Step 2 test scan: every ingestion test supplies `embed_workers` explicitly (Explicit in code), so no test asserts the divergence; the re-run (REQ-008) is confirmation, not modification. Under the key-required alternative, `tests/rag/test_removed_rag_config_fields.py` and config-resolution expectations need review first.
- Lands together with Plan rows 4 and 6 (value-finalization unit) so config, code, and docs state the same outcome.

## Security considerations

N/A: no boundary or secret changes.

## Rollback considerations

- Revert the single line restores the previous fallback; keep it paired with the row 4 revert to preserve alignment.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | Integration re-run (REQ-008) | `uv run pytest tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_rag_ingester.py` | Green; no test depended on the divergence |
| Config resolution | Unit | `uv run pytest tests/rag/test_config_resolution.py` | Fallback equals the approved value; expectations unchanged (unless the key-required alternative was chosen) |

## Completion criteria

- The fallback and the owner file agree on the approved value (AC-2), and the re-run test set is green (REQ-008).

## Out of Scope

- `config/ingester.toml` (row 4), `docs/21_rag/rag_05_01-configuration-reference.md` (row 6), the benchmark run, and any change to `ChunkFactory` or `EmbeddingService`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Gated: plans/20261219-162036_embedw001_benchmark-embedding-worker-count.md phase 2 - the alignment target is the Phase 3 approved value; the embed host answers 501 on embeddings (Plan Blocker Log) verification 2026-12-20, no edit: fallback 4 confirmed at scripts/rag/ingestion/ingester.py:178, the ChunkFactory call site at :437 receives the resolved value and is unchanged, module size 30660 B under the 32768 B gate. No test omits the key, so the fallback branch is not exercised by any assertion; the key-required alternative would also make the docs sentence at docs/21_rag/rag_05_01-configuration-reference.md:70 (validated when present) false, recorded in Assumptions. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Tests re-run for confirmation (REQ-008); only the key-required alternative would touch them |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Gated: plans/20261219-162036_embedw001_benchmark-embedding-worker-count.md phase 2 - same gate as step 1 pre-change evidence 2026-12-20: tests/rag/ingestion/test_ingester.py, tests/rag/ingestion/test_rag_ingester.py, tests/rag/ingestion/test_rag_ingestion_pipeline.py, tests/rag/test_config_resolution.py and tests/rag/test_removed_rag_config_fields.py green in one pass (133 passed), tests/shared/test_config_validator.py 98 passed; no test asserts the divergence, so the REQ-008 re-run is confirmation. Full gate run still owed after the alignment edit lands with rows 4 and 6. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs decision is row 6's document |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Gated through the Plan Blocker Log: the embed host answers 501 on the embedding endpoint because the running llama.cpp process carries no embedding flag (re-probed 2026-12-20, `/v1/models` reports capabilities `[completion]` only); the alignment target is the value only the Phase 2 record can produce, and no local action can lift the gate (ssh to the host is refused from this workstation, `skills/deploy/workflow.md` Phase 3 excludes LLM inference servers from restart outcomes) Re-probe 2026-12-20 (this cycle): host answers 200 on /v1/models, 501 on POST /v1/embeddings; no llama-server binary on this workstation and /opt/llm/models is on the remote host, so no local instance can run the Phase 2 benchmark. Gate still open; operator restart with --embeddings required. Re-verification 2026-12-21 (memo3 batch): POST http://192.168.11.228:8081/embedding (the composed URL) still answers 501; citations ingester.py:178 (fallback 4), :437 (ChunkFactory call site), module size 30660 B still accurate. Gate still open. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-006`, `REQ-008`
- **Source issue**: issues/20261219-110332_embedw001_benchmark-embedding-worker-count.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-162036_embedw001_benchmark-embedding-worker-count.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-135214
- **Related target files**: `scripts/rag/ingestion/ingester.py`
