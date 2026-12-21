# Procedure: docs/21_rag/rag_05_01-configuration-reference.md

## Goal

Replace the pending-value sentence for `embed_workers` with the recorded decision — value, basis, date, and the owner's stated reason verbatim (Plan REQ-007) — once the benchmark record and owner decision exist.

## Scope
**Release unit**: value-finalization
- In scope: one sentence replacement in the `config/ingester.toml` section of `docs/21_rag/rag_05_01-configuration-reference.md`.
- Out of this document: the config value (Plan row 4), the fallback alignment (Plan row 5), the benchmark run (Plan Phase 2).

## Assumptions

- Gated sequence: the recorded decision needs the Phase 2 benchmark record and the owner's reason (UNK-02); this document cannot be executed before Plan Phase 2 completes (currently gated on the embed-llm 501 blocker, Plan Blocker Log).
- The current sentence ends the `embed_workers` bullet with "the code default differs from the configured value pending the value decision" (Explicit in code, re-verified 2026-12-20); the preceding clause (read once, by `ChunkFactory`) stays.
- The capacity-keys bullet in the same section was rewritten by the capthr001 cycle (`implementations/done/20261219-180910_28_docs_21_rag_rag_05_01-configuration-reference.md.md`); this row touches only the `embed_workers` bullet — the carried overlap judgment is sequencing, not conflict.
- Tool finding, report-only (2026-12-20): no automated checker enforces the "no pending-value wording remains" criterion — `tools/check_docs_content_policy.py` carries no pending-wording policy and `tools/check_docs_consistency.py` has no `config/ingester.toml` value mapping — so AC-3 is enforced by human review plus the domain run, which is green at the current state (`uv run python tools/check_docs_consistency.py --domain rag`: No issues found). The size claim holds: this file is 13684 B against `MAX_SIZE` 65536 with no entry in `tools/_docs_size_exceptions.py`. `docs/00_index.md` rows 185 and 192 map this file to the ingestion-run and RAG-configuration task scopes.

## Design decisions

- One concise sentence (or short clause pair): approved value, measured basis (name the benchmark record under /tmp/opencode/ and its endpoint), decision date, and the owner's reason quoted verbatim. An operational note, not a benchmark report (Plan Decision D4).

## Alternatives considered

- Adding a new subsection for the decision: rejected — the Plan's Documentation Impact says "Required. ... replace the pending-value sentence"; a new heading would grow a size-gated document for one note.

## Implementation
### Target file
`docs/21_rag/rag_05_01-configuration-reference.md`

### Procedure
1. In the `config/ingester.toml` section, replace the trailing clause "the code default differs from the configured value pending the value decision" with the recorded decision per the Design decisions above, keeping the bullet's existing structure.

### Method
Single bullet edit; no heading or front matter changes.

### Details
- The recorded value must equal the shipped `config/ingester.toml` value and the aligned fallback (rows 4-5 land first in the unit; the docs gate checks consistency claims).

## Compatibility considerations

- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` is a consistency neighbor the docs gate checks; unchanged by design (Plan Documentation Impact).
- The document is under the docs size gate (`tools/check_docs_structure.py` ceilings); a one-bullet replacement does not approach a ceiling.

## Security considerations

N/A: documentation-only edit.

## Rollback considerations

- Restore the pending-value sentence if the decision is re-opened; pair with row 4/5 reverts.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `docs/21_rag/rag_05_01-configuration-reference.md` | Docs gate | `uv run python tools/run_validation_gates.py` | Pass: no pending-value sentence remains; consistency checks green (AC-3) |

## Completion criteria

- The bullet states the approved value, its measured basis, the decision date, and the owner's reason verbatim; no pending-value wording remains (AC-3).

## Out of Scope

- `config/ingester.toml` (row 4), `scripts/rag/ingestion/ingester.py` (row 5), the benchmark run, and the capacity-keys bullet.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Gated: plans/20261219-162036_embedw001_benchmark-embedding-worker-count.md phase 2 - the recorded decision needs the Phase 2 record and the owner reason (UNK-02); the embed host answers 501 on embeddings (Plan Blocker Log) verification 2026-12-20, no edit: the pending-value clause is confirmed at docs/21_rag/rag_05_01-configuration-reference.md:55 in the embed_workers bullet (read once, by ChunkFactory, the clause to replace); neighbor claim confirmed at docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:59; the capacity-keys bullet belongs to the capthr001 cycle and stays untouched. Sentence not replaced: no Phase 2 record and no owner reason (UNK-02). |
| 2 | Add or update tests per Validation plan | N/A | — | — | Row 6 Related Tests are the docs gate itself |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Gated: plans/20261219-162036_embedw001_benchmark-embedding-worker-count.md phase 2 - same gate as step 1 pre-change evidence 2026-12-20: uv run python tools/check_docs_consistency.py --domain rag reports No issues found; file size 13684 B against MAX_SIZE 65536 with no entry in tools/_docs_size_exceptions.py. Recorded as a finding: no automated checker enforces the no-pending-wording criterion (no pending-wording policy in tools/check_docs_content_policy.py, no config/ingester.toml value mapping in tools/check_docs_consistency.py), so AC-3 is human review plus the domain run. Docs gate run still owed after the edit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This row is the documentation |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Gated through the Plan Blocker Log: the embed host answers 501 on the embedding endpoint because the running llama.cpp process carries no embedding flag (re-probed 2026-12-20, `/v1/models` reports capabilities `[completion]` only); the recorded decision needs the Phase 2 record plus the owner's verbatim reason (UNK-02), and no local action can lift the gate (ssh to the host is refused from this workstation, `skills/deploy/workflow.md` Phase 3 excludes LLM inference servers from restart outcomes) Re-probe 2026-12-20 (this cycle): host answers 200 on /v1/models, 501 on POST /v1/embeddings; no llama-server binary on this workstation and /opt/llm/models is on the remote host, so no local instance can run the Phase 2 benchmark. Gate still open; operator restart with --embeddings required. Re-verification 2026-12-21 (memo3 batch): POST http://192.168.11.228:8081/embedding (the composed URL) still answers 501; citations docs/21_rag/rag_05_01-configuration-reference.md:55 (pending-value clause) and docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:59 (neighbor claim) still accurate; file 13684 B, no size-exception entry. Gate still open. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-007`
- **Source issue**: issues/20261219-110332_embedw001_benchmark-embedding-worker-count.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-162036_embedw001_benchmark-embedding-worker-count.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-135214
- **Related target files**: `docs/21_rag/rag_05_01-configuration-reference.md`
