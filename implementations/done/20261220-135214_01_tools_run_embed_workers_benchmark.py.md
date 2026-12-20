# Procedure: tools/run_embed_workers_benchmark.py

## Goal

Create the scratch-only embedding worker-count benchmark tool (Plan REQ-001, probe-first abort, seeded corpus, worker counts 1/4/8) so the live measurement (Plan Phase 2) and every value decision after it become reproducible.

## Scope

**Release unit**: benchmark-tooling
- In scope: one new tool file with probe-first abort, deterministic seeded scratch corpus, measurement through `ChunkFactory` and `EmbeddingService` unchanged, per-count record, scratch guard, and its companion unit tests.
- Out of this document: the live benchmark run (Plan Phase 2), the config value (Plan row 4), the fallback alignment (Plan row 5), the docs decision (Plan row 6), the `tools/TOOL_DESCRIPTIONS.md` entry (Plan row 3), the `WEAK_VERB_TOOLS` registration (Plan row 7).

## Assumptions

- The tool is implementable and testable offline; the live run stays gated: the 2026-12-20 deploy verification found `POST /v1/embeddings` on the embed host answering 501 `This server does not support embeddings. Start it with --embeddings` while the health endpoint answers ok (Operationally observed; Plan Blocker Log row for Step 2). A probe of the embed URL, not of the health endpoint, is therefore the gate that matters (see Design decisions).
- `EmbeddingService` owns the URL, retry, and HTTP behavior and MUST NOT be altered (Plan Constraint); its request shape (`POST` json `content` -> response json `embedding`) is the contract the tool reuses unchanged.
- `ChunkFactory.prepare` opens no database: `EmbeddingService.embed_and_store` performs no DB access (Explicit in code in `scripts/rag/ingestion/embedding.py`), so the tool structurally cannot reach `rag_db_path`.
- Step 3a verification finding (2026-12-20): the URL the ingester actually posts to is not the raw config value. `scripts/rag/ingestion/ingester.py` composes it as `build_embed_url(cfg["embed_url"])` (`scripts/shared/llm_client.py`, `EMBEDDING_PATH = "/embedding"`, moved from config to code in commit `86e6a3018`), while `config/ingester.toml` still carries the stale suffix `.../v1/embeddings`, so the live production URL is `http://192.168.11.228:8081/v1/embeddings/embedding`, which answers 404 `File Not Found` (Operationally observed 2026-12-20; `/v1/embeddings` and `/embedding` both answer 501). The tool therefore probes and measures the composed production URL, so a benchmark record can never describe an endpoint production ingestion cannot reach; repairing the config/code mismatch is an owner decision outside this document's scope (Plan rows 4-6 are `Gated` and their Out of Scope sections forbid changing `embed_url`).

## Design decisions

- Probe first against the embed URL the ingester actually uses (Plan Decision D3, sharpened by the 2026-12-20 findings): one `POST` with a tiny probe payload through a short-timeout `httpx.Client` to `build_embed_url(cfg["embed_url"])`, the same composition as `scripts/rag/ingestion/ingester.py`; exit non-zero with a named reason on connect failure (`endpoint unreachable`), on any non-2xx status (the reason names the status, e.g. `embeddings not supported (501, server started without --embeddings)`), or on a malformed probe response payload. Probing the health endpoint alone would pass while embeddings return 501 (Operationally observed 2026-12-20), so it MUST NOT be the probe; probing the raw config value instead of the composed URL would let a record describe traffic production never performs (see Assumptions).
- Corpus is generated scratch JSON chunk files whose key set exactly matches the accepted set of `scripts/rag/ingestion/pipeline_utils.py::read_chunk_json` (required keys plus envelope keys), content deterministic under a fixed seed (`random.Random` seeded from a `--seed` default constant), roughly 200 files of typical size (Plan Decision D2).
- Measurement reuses the production objects unchanged: `EmbeddingService(embed_url, embed_retry, httpx.Client())` and `ChunkFactory(service, workers)`; per worker count run sequentially over the same corpus with one `prepare(doc_id=0, chunk_files)` call, timing wall clock around `prepare`, and recording `workers`, `wall_time_s` (new), `prepared_count` (new), `embed_failed_count` (the fourth element of the `prepare` tuple), `other_failed_count` (new), `endpoint`, and an ISO date per count (Plan REQ-004).
- Scratch guard (Plan REQ-001): every writable path the tool uses (corpus dir, record file) is resolved with `Path.resolve()` and rejected with a non-zero exit naming the offending path when it is inside the production root /opt/llm; corpus defaults to a fresh `tempfile.mkdtemp()` under /tmp/opencode/ and the record to /tmp/opencode/embed_workers_benchmark_record.json, both overridable by CLI flags. The tool MUST NOT read `rag_db_path` or open any SQLite file.

## Alternatives considered

- Probe via the health endpoint (Plan Decision D3 wording): rejected in favor of probing the embed URL itself — 2026-12-20 production evidence shows the health endpoint answering ok while the embed endpoint answers 501, so only the embed-URL probe aborts on the actual failure mode.
- Measuring against production corpus or store: rejected per the Plan Scope (scratch-only; structurally unreachable by design, see Assumptions).
- Simulated or canned measurement when the probe fails: forbidden by the Plan Constraint (no partial or simulated measurement counts); a failed probe ends the run.

## Implementation

### Target file
`tools/run_embed_workers_benchmark.py`

### Procedure

1. Module header docstring naming purpose and the Plan/Issue provenance; follow the repository tool bootstrap pattern: resolve `REPO_ROOT` from `__file__`, insert `REPO_ROOT / "scripts"` into `sys.path` before importing `shared.*` / `rag.*` (pattern used by `tools/check_component_mandatoriness.py`).
2. Load config with `scripts/shared/config_loader.py::ConfigLoader` `.load("ingester.toml")` and read only `embed_url` and `embed_retry`; never read `rag_db_path`. Compose the measured endpoint with `scripts/shared/llm_client.py::build_embed_url`, the same composition `scripts/rag/ingestion/ingester.py` applies (see Assumptions).
3. Implement `probe_endpoint()` (new) (named-reason abort, short timeout), `build_scratch_corpus()` (new) (seeded corpus whose files pass `read_chunk_json`), `measure_one()` (new) (one sequential `ChunkFactory.prepare` pass, wall time, counts from the prepare tuple), `guard_scratch_paths()` (new) (/opt/llm rejection), `write_record()` (new) (JSON record with per-count rows plus probe summary and endpoint), and an `argparse` main returning 0 only on a full successful run.
4. CLI: `--config` (default `config/ingester.toml` relative path resolution), `--workers` (default `1,4,8`), `--corpus-size` (default 200), `--seed` (default fixed constant), `--corpus-dir`, `--record`; print a human-readable per-count summary to stdout in addition to the JSON record.

### Method

Single file, function-level decomposition per the Procedure list; no classes. Imports used: `argparse`, `datetime`, `tempfile`, `time`, `dataclasses`, `pathlib`, `sys`, `random`, `httpx`, `orjson` (JSON per `rules/coding.md` Key library choices), plus (after the `sys.path` bootstrap) `shared.config_loader.ConfigLoader`, `shared.llm_client.build_embed_url`, `rag.ingestion.embedding.EmbeddingService`, `rag.ingestion.embedding.ChunkFactory`. Exit codes: 0 success; 1 probe abort; 2 scratch-guard rejection (each printing one named-reason line to stderr).

### Details

- The probe payload reuses the service request shape (`{"content": "..."}`) so the 501 failure mode is caught at the same endpoint and body shape the measurement uses.
- `prepare` doc_id: pass a constant `0` (the value only feeds log context; no store is touched).
- Per-count isolation: rebuild `ChunkFactory` (fresh `ThreadPoolExecutor` sizing) per worker count; do not parallelize counts (Plan Risk mitigation: sequential runs to avoid overloading the shared embed host).
- Record JSON top level: `{"endpoint", "date", "workers_tested", "corpus_size", "seed", "probe", "results": [per-count rows]}`; the record path is created only after the guard check.

### Companion test files

- `tests/tools/test_run_embed_workers_benchmark.py`
  - Procedure: unit tests for probe-abort (non-zero exit and named reason with `httpx.MockTransport` returning connect error / 501 / malformed payload), scratch-path rejection (corpus dir and record under /opt/llm rejected), and record shape (per-count keys present, seeded corpus passes `read_chunk_json`), using a small `--corpus-size` override and `MockTransport`-injected clients; no live endpoint.
  - Validation: `uv run pytest tests/tools/test_run_embed_workers_benchmark.py`.

## Compatibility considerations

- No existing module, config key, or public contract changes; existing tests are untouched (the Plan's consumer scan shows every ingestion test supplies `embed_workers` explicitly).
- `tools/TOOL_DESCRIPTIONS.md` registration is a separate Plan row (`implementations/20261220-135214_03_tools_TOOL_DESCRIPTIONS.md.md`) and the tool's `WEAK_VERB_TOOLS` entry in `tools/check_tool_descriptions_sync.py` is another (Plan row 7, `implementations/20261220-135214_07_tools_check_tool_descriptions_sync.py.md`); `tools/check_tool_descriptions_sync.py` (pre-commit hook `tool-descriptions-sync`) only passes when the tool file, its Index entry, and its `WEAK_VERB_TOOLS` entry land in the same commit — the release unit covers that.
- The tool is dev/ops-side only: `deploy/deploy.sh` does not deploy `tools/`.

## Security considerations

- Scratch guard against the production root is a security-relevant invariant, unit-tested (see Companion test files).
- No secrets: the tool reads only the configured endpoint URL; no credentials are involved. HTTP calls target the configured internal embed host only when run live; unit tests mock transport.

## Rollback considerations

- New file plus new test file only: revert the single commit removes the tool cleanly; nothing else references it.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/run_embed_workers_benchmark.py` | Unit (mocked HTTP) | `uv run pytest tests/tools/test_run_embed_workers_benchmark.py` | Probe abort exits non-zero with a named reason; scratch guard rejects /opt/llm paths; record holds per-count wall time, failure counts, endpoint, date |
| New tool file | Static gates at the implementation phase | `uv run python tools/run_validation_gates.py` (fast mode) then the Plan's full gate set | No findings; tool inventory gate passes once the row 3 and row 7 documents have landed |
| Whole Plan re-run | `uv run python tools/run_validation_gates.py --full` per Plan Validation plan | Suite passes; diff coverage >= 90 | |

## Completion criteria

- `tools/run_embed_workers_benchmark.py` exists and passes its unit tests offline (no live endpoint).
- A failed probe (unreachable, 501, malformed payload) ends the run non-zero with a named reason; a successful probe precedes any corpus generation.
- The written record contains per-count `workers`, `wall_time_s` (new), `embed_failed_count`, `endpoint`, `date`, and names the measured endpoint (Plan AC-1 basis for Phase 2).
- Scratch-path inputs under /opt/llm are rejected non-zero.

## Out of Scope

- The live benchmark run itself (Plan Phase 2, gated on the embed-llm 501 blocker).
- `config/ingester.toml`, `scripts/rag/ingestion/ingester.py`, `tools/TOOL_DESCRIPTIONS.md`, and `docs/21_rag/rag_05_01-configuration-reference.md` (separate Plan rows with their own procedure documents).
- Changing `EmbeddingService`, `ChunkFactory`, retry semantics, or `embed_url`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-152706 | 20261220-152706 | Tool built offline; live measurement is Plan Phase 2 and stays gated on the embed-llm 501 blocker (Plan Blocker Log) |
| 2 | Add or update tests per Validation plan (companion `tests/tools/test_run_embed_workers_benchmark.py`) | Completed | 20261220-152706 | 20261220-152706 | Mocked HTTP only (httpx.MockTransport); 10 tests, no live endpoint |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-152706 | 20261220-152706 | ruff format/check, mypy (tools scope), targeted pytest, bandit (2 findings suppressed with reasons), fast gates pass, full pytest gate pass (20198 passed) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is covered by sibling procedure documents (seq 03, 06) |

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
- **Requirement ID**: `REQ-001` (scratch-only benchmark tool with probe-first abort), `REQ-004` (record per worker count and endpoint)
- **Source issue**: issues/20261219-110332_embedw001_benchmark-embedding-worker-count.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-162036_embedw001_benchmark-embedding-worker-count.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-135214
- **Related target files**: `tools/run_embed_workers_benchmark.py`, `tests/tools/test_run_embed_workers_benchmark.py`
