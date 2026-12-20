# Plan: Benchmark embedding worker count and finalize embed_workers

## Goal
- Measure embedding throughput against the live embed service with a scratch-only benchmark tool, let the owner pick the `embed_workers` value from the recorded data, and end the divergence between the configured `1` and the code fallback `4`.

## Priority
Medium

## Scope
- **In-Scope**: a committed benchmark tool under `tools/` with unit tests and its `tools/TOOL_DESCRIPTIONS.md` registration; the live benchmark run (worker counts 1, 4, 8; wall time and embedding-failure counts per count; measured endpoint named) after the embed endpoint is restored; the owner-approved value written into `config/ingester.toml`; the `scripts/rag/ingestion/ingester.py` fallback default aligned to the same value; the decision record (value, basis, date) in the configuration reference.
- **Out-of-Scope**: restoring the remote embed-llm service (operator task on the remote host); `embed_url`, retry, and timeout semantics; other worker pools and `ChunkFactory` responsibilities beyond the worker count; the capacity keys in `config/ingester.toml` (owned by the capthr001 plan); benchmark measurement against production stores or corpus.
- **Dependencies**: restoration of the remote embed-llm service — reopened 2026-12-20: `GET /health` answers 200 `{"status":"ok"}` but `POST /v1/embeddings` (the configured `embed_url`, `config/ingester.toml:54`) answers 501 `This server does not support embeddings. Start it with --embeddings` (Operationally observed); the operator must restart the service with embeddings enabled before Phase 2 can measure (UNK-01). The capthr001 plan edits the same configuration file and the same ingestion module in disjoint regions; the shared-file edits here are sequenced after that plan's shared-file phases — resolved 2026-12-20: that plan is archived in `plans/done/` with phases 1-7 Completed and phase 4 landed as `f57033105` (UNK-05). The value decision continues the open question UNK-05 recorded by the completed ingestrev005 plan.
  - **Depends on**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md | phase 4 | applies to this Plan's Phases 3 and 4 (shared-file edits in `config/ingester.toml` and `scripts/rag/ingestion/ingester.py`); this Plan's Phases 1 and 2 touch no file the capthr001 Plan targets (UNK-05). Resolved: phase 4 Completed 2026-12-19.

## Background
- `config/ingester.toml:57` sets `embed_workers` = 1; `scripts/rag/ingestion/ingester.py:178` reads the key with a fallback default of `4` (`int(cfg.get("embed_workers", 4))`). The worker count is consumed by `ChunkFactory` (`scripts/rag/ingestion/embedding.py:167`, `workers` parameter at line 173), the only collaborator that receives it (verified at HEAD `23e9375d569b1e6e7556eb7ab9b0b45b260e54e9`, Step 2; re-verified 2026-12-20 at `8d4e49e40`: the divergence is unchanged, the fallback moved from line 175 to 178 and the `ChunkFactory` construction from 434 to 437 through the capthr001 phase 4 commit `f57033105`, and no commit since `23e9375d5` touches `embed_workers`).
- The configured `1` traces to commit `72939b553` (2026-08-02); its message records an unrelated config consolidation and no reason for the value (verified with `git log`, Step 2), so whether `1` is an operational decision or an artifact is not determinable from the repository.
- The completed ingestrev005 plan recorded the divergence as UNK-05 and changed no value (`plans/done/20261217-180140_ingestrev005_embedding-service-dead-workers.md:111`).
- Live probe 2026-12-19 (this cycle): `http://192.168.11.228:8081/health` and `/v1/models` are connection-refused while `http://192.168.11.228:8080/health` answers 200 — the embed-llm service is still down, matching the Issue's operational observation. Re-probed 2026-12-19 19:00 in the procedure-generation cycle: same result (8081 connection-refused, 8080 answers 200). Re-probed 2026-12-20 (adversarial re-verification cycle): `GET /health` answers `{"status":"ok"}` and `GET /v1/models` answers 200 — the service is restored (Operationally observed). Re-probed 2026-12-20 again (deploy-verification cycle at revision f7ba8a227): `/health` still answers ok, but `POST /v1/embeddings` answers 501 `This server does not support embeddings. Start it with --embeddings`, and production `/opt/llm/logs/search.log` records the same 501 on embedding calls — the service is reachable but its embedding endpoints are disabled until it is restarted with the embeddings flag (Operationally observed).
- `scripts/shared/config_validator.py:36` lists `embed_workers` with an integer minimum of 1, checked only when the key is present; no test pins the fallback `4` (Step 2 consumer scan: every ingestion test supplies `embed_workers` explicitly).

## Problem
The owner configuration value and the code fallback disagree with no recorded decision behind either. Any process run without the key silently gets `4`, and any change made without measurement risks either needlessly serializing ingestion or overloading the shared embed host.

## Reason for Change
The owner accepted on 2026-12-19 the recommended path of measuring after the embed service is restored and deciding from the data. The decision is otherwise unresolvable from the repository, and the pending-value sentence in the configuration reference stays open until it is made.

## Implementation Intent
Measure-then-decide, gated on the external service restoration. Phase 1 builds a scratch-only benchmark tool (deterministic seeded chunk corpus, `ChunkFactory`/`EmbeddingService` reused unchanged, endpoint probe first with hard abort), its unit tests against a mocked HTTP layer, and its tool registration — all implementable before restoration. Phase 2 runs the live benchmark after the endpoint is reachable, recording wall time and failure counts per worker count and the measured endpoint. Phase 3 writes the owner-approved value into the owner file and aligns the code fallback to the same value (Decision D1). Phase 4 replaces the pending-value sentence with the recorded decision and re-runs the affected test sets. No number is fabricated before the endpoint is reachable; a failed probe stops the run.

## Requirements
- `REQ-001`: Create `tools/run_embed_workers_benchmark.py`: probe the configured embed endpoint first and exit non-zero with a named reason when unreachable; measure a fixed deterministic scratch chunk corpus at worker counts 1, 4, and 8 through `ChunkFactory` and `EmbeddingService` unchanged; record wall time, embedding-failure counts, and the measured endpoint per worker count; reject scratch paths under `/opt/llm` and never open the production `rag_db_path`.
- `REQ-002`: Register the tool in `tools/TOOL_DESCRIPTIONS.md` (Index entry and description) so `tools/check_tool_descriptions_sync.py` passes with the new file.
- `REQ-003`: Create `tests/tools/test_run_embed_workers_benchmark.py` unit tests: probe-abort behavior, scratch-path rejection, and record shape, exercised with a mocked HTTP layer and no live endpoint.
- `REQ-004`: After the endpoint is restored, run the benchmark and store the record (per-count wall time, failure counts, endpoint, date); reference it from this Plan's Execution Status notes.
- `REQ-005`: Write the owner-approved value into `config/ingester.toml`, limited to the `embed_workers` key.
- `REQ-006`: Align the fallback default in `scripts/rag/ingestion/ingester.py:178` to the approved value (Decision D1); if the owner instead decides the key must always be explicit, remove the fallback and revalidate the config-resolution expectations under REQ-008.
- `REQ-007`: Replace the pending-value sentence in `docs/21_rag/rag_05_01-configuration-reference.md` with the recorded decision: value, basis, date, and the owner's stated reason verbatim.
- `REQ-008`: Re-run the config validation and the rag ingestion test set to confirm no behavior depended on the divergence; update config-resolution expectations only if the fallback or key-required decision changes them.

## Implementation Target Files
**Freeze status**: Frozen
Amended 2026-12-20 (fallout): added tools/check_tool_descriptions_sync.py — additional target file discovered in Step 3a (2026-12-20): the naming gate fails a first word not in ALLOWED_VERBS unless the tool is listed in WEAK_VERB_TOOLS with a reason; required to keep the existing checker passing with the row 1 tool
Amended 2026-12-20 (Step 3a correction): rows 1-2 target paths renamed from `tools/embed_workers_benchmark.py` / `tests/tools/test_embed_workers_benchmark.py` to `tools/run_embed_workers_benchmark.py` / `tests/tools/test_run_embed_workers_benchmark.py` — the original first word `embed` is not in `ALLOWED_VERBS` in `tools/check_tool_descriptions_sync.py`, so the naming gate would fail the new file; `run` follows the documented weak-verb precedent (`run_tests_*`), whose `WEAK_VERB_TOOLS` registration is row 7

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/run_embed_workers_benchmark.py` | Create: scratch-only benchmark tool (probe-first abort, seeded corpus, worker counts 1/4/8, per-count record) | Divergence `config/ingester.toml:57` (`embed_workers` = 1) vs `scripts/rag/ingestion/ingester.py:178` (fallback `4`); consumer is `ChunkFactory` (`scripts/rag/ingestion/embedding.py:167`) (checked in Step 2, line numbers re-verified 2026-12-20); New file, confirmed absent from `tools/` at the 2026-12-20 revalidation | REQ-001, REQ-004 / AC-1 | `scripts/rag/ingestion/ingester.py:178`, `scripts/rag/ingestion/embedding.py:167-187` | `tests/tools/test_run_embed_workers_benchmark.py` | Verified |
| `tests/tools/test_run_embed_workers_benchmark.py` | Create: unit tests for probe-abort, scratch guard, and record shape with a mocked HTTP layer | The Issue forbids simulated measurement; the committed tool needs offline validation of its failure paths (checked in Step 2); New file, confirmed absent from `tests/tools/` at the 2026-12-20 revalidation | REQ-003 / AC-4 | `tools/run_embed_workers_benchmark.py` (new), `tests/tools/` convention | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: add the Index entry and description for the new tool | Adding a file to `tools/` requires the same-change documentation (`rules/tool-gates.md:26`; hook `tools/check_tool_descriptions_sync`, hook id `tool-descriptions-sync` in `.pre-commit-config.yaml`) (checked in Step 2) | REQ-002 / AC-4 | `tools/TOOL_DESCRIPTIONS.md` (Index at line 78), hook id `tool-descriptions-sync` in `.pre-commit-config.yaml` | `uv run python tools/check_tool_descriptions_sync.py` | Verified |
| `config/ingester.toml` | Modify: set `embed_workers` to the owner-approved benchmark value (one key only) | The owner file carries `embed_workers` = 1 with no recorded decision (`config/ingester.toml:57`; commit `72939b553` body records no reason, checked in Step 2) | REQ-005 / AC-2 | `config/ingester.toml:54-57`, `scripts/shared/config_validator.py:34-45` (integer minimum 1, satisfied by any tested count) | `tests/rag/test_config_resolution.py` | Verified |
| `scripts/rag/ingestion/ingester.py` | Modify: align the `embed_workers` fallback default at line 178 to the approved value (or make the key required per the owner decision) | The code fallback `4` silently disagrees with the configured value for any run without the key (`scripts/rag/ingestion/ingester.py:178`, checked in Step 2, line re-verified 2026-12-20) | REQ-006 / AC-2 | `scripts/rag/ingestion/ingester.py:178`, `scripts/rag/ingestion/ingester.py:437` | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py` | Verified |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify: replace the pending-value sentence with the recorded decision (value, basis, date, owner reason) | The doc states "the code default differs from the configured value pending the value decision" (`docs/21_rag/rag_05_01-configuration-reference.md:55`, checked in Step 2) | REQ-007 / AC-3 | `docs/21_rag/rag_05_01-configuration-reference.md:55` | N/A: docs gate via `tools/check_docs_consistency.py` | Verified |
| `tools/check_tool_descriptions_sync.py` | Modify: add the WEAK_VERB_TOOLS entry for the renamed row 1 tool so the naming gate accepts it | additional target file discovered in Step 3a (2026-12-20): the naming gate fails a first word not in ALLOWED_VERBS unless the tool is listed in WEAK_VERB_TOOLS with a reason; required to keep the existing checker passing with the row 1 tool | REQ-002 / AC-4 | tools/check_tool_descriptions_sync.py (find_naming_violations, WEAK_VERB_TOOLS) (checked in Step 3a 2026-12-20) | `tests/tools/test_check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/embedding.py` | `ChunkFactory` and `EmbeddingService` are reused unchanged by the benchmark tool; `EmbeddingService` owns the URL, retry, and HTTP behavior the tool must not alter | REQ-001, Constraints |
| `tests/rag/ingestion/test_ingester.py` | Provides the ingestion-config dict shape and `ChunkFactory` construction pattern the tool and its tests follow; supplies `embed_workers` explicitly today | REQ-001, REQ-008 |
| `tests/rag/ingestion/test_rag_ingester.py` | Ingestion test set re-run under REQ-008; pins `ChunkFactory` as the sole worker-count owner (`tests/rag/ingestion/test_ingester.py:281` pattern) | REQ-008 |
| `scripts/shared/config_validator.py` | `_INT_MINIMUMS` integer-minimum rule (`embed_workers >= 1`) that the new value must satisfy; unchanged | REQ-005, REQ-008 |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Asserts `embed_workers` is an ingestion-dict key with no query-side DTO field; must stay passing unchanged | REQ-008 |
| `tests/agent/services/test_config_reload_parity.py` | Not affected (Agent config); listed only to record it was checked | N/A: consumer-scan completeness |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | States the parallel-embedding worker-count ownership that the docs row must stay consistent with; unchanged unless the docs gate flags it | REQ-007 |

## Acceptance Criteria
- AC-1: A benchmark record exists with wall time per tested worker count (1, 4, 8) on a fixed input set, naming the measured endpoint (`REQ-001`, `REQ-004`).
- AC-2: `config/ingester.toml` carries the owner-approved value and the code fallback equals it (`REQ-005`, `REQ-006`).
- AC-3: `docs/21_rag/rag_05_01-configuration-reference.md` no longer describes the value as pending; it records the decision with its date (`REQ-007`).
- AC-4: The config validation, the tool-documentation gate, and the rag ingestion tests pass (`REQ-002`, `REQ-003`, `REQ-008`).

## Tests
- `tests/tools/test_run_embed_workers_benchmark.py` (new): probe-abort, scratch-path rejection, and record shape against a mocked HTTP layer; no live endpoint (REQ-003, AC-4).
- `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py`, `tests/rag/ingestion/test_rag_ingester_callback.py`: re-run after the fallback alignment to confirm no behavior depended on the divergence (REQ-008, AC-4).
- `tests/rag/test_config_resolution.py` and `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`: re-run after the config edit; expectations updated only if the fallback or key-required decision changes them (REQ-008, AC-4).
- `uv run python tools/check_tool_descriptions_sync.py`: passes with the new tool file and its registration (REQ-002).

## Documentation Impact
- Required. `docs/21_rag/rag_05_01-configuration-reference.md`: replace the pending-value sentence with a concise recorded decision (value, basis, date, owner reason verbatim). An operational note, not a benchmark report. Named via `docs/00_index.md` task mapping; `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` is a consistency neighbor checked by the docs gate, unchanged by design.

## Assumptions
- The benchmark is measure-then-decide: no value is written before a real measured record exists against the restored endpoint; a failed probe stops the run (issue Constraint and AI Implementation Instruction).
- Keeping an optional key with the fallback aligned to the approved value (Decision D1) is the recommended option over making the key required; every existing ingestion test supplies the key explicitly and the validator already checks it when present, so alignment fixes the divergence with the smallest change (verified in Step 2).
- Scratch-only execution: the tool measures the embedding stage through `ChunkFactory` and `EmbeddingService` only and writes no SQLite store, so production databases and corpus are structurally out of its reach; the scratch path guard rejects any path under `/opt/llm`.
- The embed host also serves agent-llm; benchmark runs stay sequential per worker count, modest corpus size, counts capped at 8, with the existing retry semantics unchanged (issue Constraint).
- Target-file overlap with the capthr001 plan is a sequencing dependency, not a conflict: the two Plans edit `config/ingester.toml` (capacity keys vs `embed_workers`) and `scripts/rag/ingestion/ingester.py` (`main()`/docstrings vs the line 178 fallback) and the same docs file (capacity paragraph vs the embed_workers sentence) in disjoint regions; this Plan's Phase 1 and 2 touch none of those files (Step 8b judgment, UNK-05). Resolved 2026-12-20: capthr001 is archived in `plans/done/` and its shared-file phases landed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? |
|---|---|---|---|---|
| UNK-01 | The embed-llm endpoint (`192.168.11.228:8081`) is unreachable, so the benchmark (Phase 2) and every value decision after it cannot run | Any repository path to restore it; it is remote-host operator work | Re-probe `GET /health` on the restored endpoint before Phase 2; Phase 1 is implementable before restoration (its tests mock the HTTP layer, REQ-003), Phases 3-4 stay gated behind the record (issue Constraint: no partial or simulated measurement counts) | Reopened 2026-12-20 (deploy verification): `GET /health` answers 200 but `POST /v1/embeddings` answers 501 (`Start it with --embeddings`); Phase 2 stays gated on an operator restart with embeddings enabled (Phase-2-only gate, as originally recorded); Phase 1 stays ungated |
| UNK-02 | Whether the configured `1` was an intentional operational decision or an artifact (Needs confirmation from Step 2; commit `72939b553` records no reason) | Owner knowledge only | Benchmark data plus the owner's stated reason, recorded verbatim in the docs decision (REQ-007) | False |
| UNK-03 | The concurrency the remote embed service tolerates | Measured data | Resolved by the Phase 2 benchmark record (counts 1, 4, 8) | False |
| UNK-04 | Keep a code fallback aligned to the value, or make the key required | Owner decision (issue Unresolved Question 3) | Resolved by the owner's 2026-12-19 directive to proceed with the recommended option: Decision D1 (aligned fallback); the owner may switch to key-required at benchmark review (REQ-006 alternative) | False |
| UNK-05 | The capthr001 plan is open (all its Execution Status rows Pending) and targets the same config file, ingestion module, and docs file in disjoint regions | That plan's shared-file rows landing | Found by `rg -l -F embedw001 plans/` and its Execution Status rows read (Step 6): this Plan's Phases 3-4 are sequenced after that plan's phase 4; Phases 1-2 need no ordering | Resolved 2026-12-20: capthr001 archived in `plans/done/`, phases 1-7 Completed, phase 4 landed as `f57033105` |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/run_embed_workers_benchmark.py` | Create | Low (new, offline tool) | N/A (new) | N/A (new) | N/A: not deployed |
| `tests/tools/test_run_embed_workers_benchmark.py` | Create | Low (new test) | N/A (new) | N/A (new) | N/A: not deployed |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low (documentation) | 142 | High | N/A: not deployed |
| `config/ingester.toml` | Modify | Medium (RAG owner value applies on next ingest run) | 2 | High | `cp` line already in `deploy/deploy.sh` (line 175); no deploy.sh edit |
| `scripts/rag/ingestion/ingester.py` | Modify | Medium (fallback line only; entry-point behavior unchanged) | 13 | High | rsynced by `deploy/deploy.sh`; no deploy.sh edit |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Medium (operator-facing value claim) | 13 | High | N/A: not deployed |
| `tools/check_tool_descriptions_sync.py` | Modify | Not assessed (amendment 2026-12-20) | N/A | N/A | Not assessed (amendment 2026-12-20) |

## Design
Architecture (Path B, Step 5):

- Decision D1 (fallback alignment, REQ-006): keep `embed_workers` optional and set the `cfg.get("embed_workers", 4)` default to the approved value. Alternatives considered: making the key required — rejected as the recommended option because every ingestion test and the shipped file already supply the key, the validator enforces the integer minimum only when present (`scripts/shared/config_validator.py:34-45`), and a required-key decision would widen edits into config-resolution error handling with no measured benefit. The owner can flip to key-required at benchmark review (UNK-04).
- Decision D2 (benchmark scope, REQ-001): the tool measures only the embedding stage: it generates a deterministic seeded scratch chunk corpus (roughly 200 chunk JSON files of typical size), builds `EmbeddingService` from the configured `embed_url` and `embed_retry` unchanged, and times `ChunkFactory.prepare` per URL group at worker counts 1, 4, and 8 run sequentially, recording wall time and per-chunk embedding-failure counts from the prepare results. No SQLite store is opened at all, so no scratch database or production store is reachable, which satisfies the scratch-only constraint structurally rather than by convention.
- Decision D3 (probe-first abort, REQ-001): the tool connects to the configured endpoint before generating the corpus and exits non-zero with a named reason on any connection or health failure, matching the Issue's "stop and report instead of proceeding" instruction; a failure never falls back to simulation.
- Decision D4 (committed tool vs scratch run, REQ-001/REQ-002): a committed script under `tools/` with unit tests and a `TOOL_DESCRIPTIONS.md` entry, per the repository script rule and because AC-1's record must be reproducible for a future re-measurement; the record itself is kept outside the repository (benchmark log under `/tmp/opencode/`) and summarized in the docs decision and the Execution Status notes, per the Issue's "operational note, not a benchmark report" documentation intent.
- Decision D5 (tool name, Step 3a correction 2026-12-20): `run_embed_workers_benchmark.py` — the naming gate (`tools/check_tool_descriptions_sync.py` `ALLOWED_VERBS`, documented in `tools/TOOL_DESCRIPTIONS.md` Naming convention) rejects the original `embed_` prefix; `run` is the documented weak verb with `run_tests_*` precedent, registered in `WEAK_VERB_TOOLS` with a reason (row 7); renaming to an `ALLOWED_VERBS` verb like `generate` would misdescribe a measurement tool that only generates its record.

Consumer scan (Step 3, `tools/scan_change_consumers.py`, seeds `ChunkFactory`, `embed_workers`): direct script consumers are `scripts/rag/ingestion/ingester.py:178,437` and `scripts/rag/ingestion/embedding.py` (target/reference rows above); test consumers all supply `embed_workers` explicitly (25 candidates, e.g. `tests/rag/ingestion/test_rag_ingester.py:81`), so the fallback change reaches no existing test; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py:315-319` asserts the key has no DTO field and must stay passing; docs candidates are the two RAG docs named in target/reference rows. No symbol is removed or renamed and no persisted schema changes, so `rules/persisted-schema-change.md` does not apply. `scripts/shared/config_validator.py` `_INT_MINIMUMS` reaches the new value (any tested count is >= 1) with no code change.

Predictable fallout (Step 3): module size — `scripts/rag/ingestion/ingester.py` is 28343 B against the 32768 B gate (`tools/check_module_size.py`) and the edit is one line; the new tool file stays well under the gate. Skill size: N/A (no covered instruction file gains text). Pinned counts: N/A (no snapshot test pins `embed_workers`; Step 2 scan shows every test supplies it explicitly). Tool inventory: one tool added, covered by the `TOOL_DESCRIPTIONS.md` target row and `tools/check_tool_descriptions_sync.py` (pre-commit hook `tool-descriptions-sync`). Generated blocks: N/A (no generated-reference domain touched).

Validation quality baseline (Step 5): `scripts/rag/ingestion/ingester.py` already carries a same-day recorded baseline from the capthr001 cycle (radon worst rating A (4), bandit clean; `/tmp/opencode/capthr002_baseline.log`); the new tool and its tests get radon/bandit at their phase gate; the full-suite `--cov` run plus `diff-cover --fail-under=90` (`rules/toolchain.md` section 7) apply to the whole Plan via `tools/run_validation_gates.py --full`.

## Implementation steps
1. **Phase 1: Build the benchmark tool, its tests, and its registration**
   - [ ] Create `tools/run_embed_workers_benchmark.py` implementing REQ-001 (probe-first abort, seeded scratch corpus, worker counts 1/4/8 through `ChunkFactory`/`EmbeddingService` unchanged, per-count record, `/opt/llm` scratch guard, no store opened), `tests/tools/test_run_embed_workers_benchmark.py` implementing REQ-003, and the `tools/TOOL_DESCRIPTIONS.md` entry implementing REQ-002.
   - [ ] Modify: add the WEAK_VERB_TOOLS entry for the renamed row 1 tool so the naming gate accepts it (REQ-002; `tools/check_tool_descriptions_sync.py`) — amendment 2026-12-20
2. **Phase 2: Run the live benchmark (gated on UNK-01)**
   - [ ] Run `tools/run_embed_workers_benchmark.py` against the configured endpoint (its probe-first abort against the composed embedding URL — `build_embed_url` appends `/embedding` to the config base — is the gate, not the health endpoint; see Blocker Log) and store the benchmark record (per-count wall time, failure counts, endpoint, date) under `/tmp/opencode/`, referencing it in this Plan's Execution Status notes (REQ-004). Stop and report if the probe fails.
3. **Phase 3: Write the approved value**
   - [ ] Write the owner-approved `embed_workers` value into `config/ingester.toml` (REQ-005) and align the fallback default in `scripts/rag/ingestion/ingester.py` to the same value (REQ-006, Decision D1; the key-required alternative revalidates REQ-008 expectations).
4. **Phase 4: Record the decision and re-run the affected tests**
   - [ ] Replace the pending-value sentence in `docs/21_rag/rag_05_01-configuration-reference.md` with the recorded decision: value, basis, date, owner reason verbatim (REQ-007).
   - [ ] Re-run the rag ingestion test set and the config-resolution expectations, updating them only if the fallback or key-required decision changed them (REQ-008).

### Release units
**Unit**: benchmark-tooling | **Phases**: 1 | **Reason**: the tool, its unit tests, and its `TOOL_DESCRIPTIONS.md` entry land together; the documentation-sync gate and the tool's own validation pass only when all three are present.
**Unit**: value-finalization | **Phases**: 2, 3, 4 | **Reason**: the benchmark run, the config value, the fallback alignment, and the docs decision all state the same measured outcome; landing any of them alone re-opens the divergence or leaves a false docs claim.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/run_embed_workers_benchmark.py` | Unit (mocked HTTP) | `uv run pytest tests/tools/test_run_embed_workers_benchmark.py` | Probe failure aborts with a named reason; scratch guard rejects `/opt/llm` paths; record holds per-count wall time, failure counts, endpoint |
| `tools/TOOL_DESCRIPTIONS.md` | Docs/tool inventory gate | `uv run python tools/check_tool_descriptions_sync.py` | New tool registered; no drift finding |
| `config/ingester.toml`, `scripts/rag/ingestion/ingester.py` | Config validation + re-run | `uv run pytest tests/rag/test_config_resolution.py tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_rag_ingester.py tests/rag/ingestion/test_rag_ingestion_pipeline.py tests/rag/ingestion/test_rag_ingester_callback.py` | Approved value parsed; fallback equals it; no test depended on the divergence |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Docs gate | `uv run python tools/run_validation_gates.py` (includes `check_docs_consistency.py`) | Recorded decision consistent with the shipped config and code; no pending-value sentence |
| `tools/check_tool_descriptions_sync.py` | Unit (existing checker tests) | `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` | Naming gate passes with the new tool via its `WEAK_VERB_TOOLS` entry; no stale-entry finding |
| Whole Plan | Full suite + coverage gate | `uv run python tools/run_validation_gates.py --full`, then `diff-cover --fail-under=90` per `rules/toolchain.md` section 7 | Suite passes; diff coverage over `scripts/` and `tools/` changes >= 90 |

## Risks
- **Risk**: the benchmark load overloads the embed host that also serves agent-llm → **Mitigation**: sequential runs per worker count, counts capped at 8, a fixed modest corpus, existing retry semantics unchanged, immediate abort on any failure (issue Constraint).
- **Risk**: a scratch-isolation mistake reaches a production store or corpus → **Mitigation**: the tool opens no SQLite store at all and structurally cannot reach `rag_db_path`; the scratch-path guard rejects `/opt/llm` and a unit test asserts the rejection (REQ-001, REQ-003).
- **Risk**: the blocked endpoint delays the value decision indefinitely, tempting an unmeasured guess → **Mitigation**: Phases 1 is fully implementable today (tool plus mocked tests); Phase 2 gates everything value-bearing, and the issue constraint forbids simulated basis (UNK-01, AC-1).
- **Risk**: an aligned fallback hides a future missing-key mistake → **Mitigation**: the validator's integer-minimum check on present keys stays unchanged and the docs decision names the value and its basis (REQ-007); the owner can choose key-required instead (UNK-04).
- **Risk**: the measured value stops fitting a much larger future corpus → **Mitigation**: the committed tool plus the dated record and revision basis in the docs make re-measurement cheap (REQ-001, REQ-007).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Build the benchmark tool, its tests, and its registration | Completed | — | 20261220-152744 |  |
| 2 | Phase 2: Run the live benchmark (gated on UNK-01) | Pending | — | — | Gate not lifted: 2026-12-20 deploy verification found 501 (see Blocker Log); the same day the `config/ingester.toml` `embed_url` suffix defect was fixed, and the tool probe now aborts with the named 501 reason (exit 1, `error: probe abort: embeddings not supported`); the run waits on an operator restart with embeddings enabled re-probe 2026-12-20 (owner approved the restart): /health still {"status":"ok"}, POST /v1/embeddings still 501 with 'Start it with --embeddings'; Server header is llama.cpp and GET /v1/models reports the loaded model Qwen3-Embedding-0.6B-Q8_0.gguf with capabilities [completion] only, so the server process is running without the embedding flag. The restart cannot be executed from this workstation: ssh to 192.168.11.228 is refused (publickey,password) and skills/deploy/workflow.md Phase 3 excludes LLM inference servers from restart outcomes, so the action belongs to the operator on that host (docs/90_deployment/deployment_01_deployment.md section 2.2a: llama-server --model <embedding gguf> --embedding --host <bind> --port 8081). Gate stays open; benchmark record still absent. |
| 3 | Phase 3: Write the approved value | In Progress | — | — | Requires the Phase 2 record |
| 4 | Phase 4: Record the decision and re-run the affected tests | In Progress | — | — | Requires Phase 3 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | embed-llm endpoint `192.168.11.228:8081` connection-refused (probed 20261219); remote operator must restore it | Yes | 2026-12-20 |
| 2 | embed-llm `/health` answers ok but `POST /v1/embeddings` answers 501 `This server does not support embeddings. Start it with --embeddings` (observed 2026-12-20, deploy verification at revision f7ba8a227); operator must restart the service with embeddings enabled | No | — |
| 2 | `config/ingester.toml` `embed_url` carried the `/v1/embeddings` suffix while `86e6a3018` (2026-07-12) moved the endpoint path to code (`EMBEDDING_PATH = "/embedding"`, appended by `build_embed_url`), so the composed production URL answered 404 (live-probed 2026-12-20); the suffix carried in was introduced by `72939b553` (2026-08-02), which never touched the code contract | Yes | 2026-12-20: value corrected to the base `http://192.168.11.228:8081` (aligned with `config/agent.toml` and `config/rag_pipeline_mcp_server.toml`); the composed probe now answers 501, matching the remaining blocker above. The deployed copy `/opt/llm/config/ingester.toml` was synced the same day with the deploy.sh line 175 `cp` (no drift found before the sync) |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-135214_01_tools_run_embed_workers_benchmark.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261220-135214_03_tools_TOOL_DESCRIPTIONS.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-135214_04_config_ingester.toml.md | 3 | Procedure | Pending | — | — |
| implementations/20261220-135214_05_scripts_rag_ingestion_ingester.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261220-135214_06_docs_21_rag_rag_05_01-configuration-reference.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261220-135214_07_tools_check_tool_descriptions_sync.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-110332_embedw001_benchmark-embedding-worker-count.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261217-180140_ingestrev005_embedding-service-dead-workers.md` (UNK-05 follow-up)
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-162036
- **Evidence revision**: 23e9375d569b1e6e7556eb7ab9b0b45b260e54e9
- **Re-verified at**: 20261220 at `8d4e49e40` (memo1 adversarial re-verification pass: all Step-2 claims still hold; line drift 175->178 and 434->437 recorded; UNK-01 and UNK-05 resolved; embed endpoint restored)
- **Related target files**: `tools/run_embed_workers_benchmark.py`, `tests/tools/test_run_embed_workers_benchmark.py`, `tools/TOOL_DESCRIPTIONS.md`, `config/ingester.toml`, `scripts/rag/ingestion/ingester.py`, `docs/21_rag/rag_05_01-configuration-reference.md`, `tools/check_tool_descriptions_sync.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes item 1; AI Implementation Instruction (probe abort, scratch-only) | `tools/run_embed_workers_benchmark.py` | Phase 1 | AC-1 | `tests/tools/test_run_embed_workers_benchmark.py` | Explicit in issue |
| REQ-002 | Repository script rule and tool-gates documentation rule (Step 2) | `tools/TOOL_DESCRIPTIONS.md` | Phase 1 | AC-4 | `tools/check_tool_descriptions_sync.py` | Derived from confirmed evidence |
| REQ-003 | Testing Expectations (offline validation of the tool) | `tests/tools/test_run_embed_workers_benchmark.py` | Phase 1 | AC-4 | itself | Derived from confirmed evidence |
| REQ-004 | Required Changes item 1 (record per worker count and endpoint) | `tools/run_embed_workers_benchmark.py` | Phase 2 | AC-1 | benchmark record referenced in Execution Status | Explicit in issue |
| REQ-005 | Required Changes item 2 | `config/ingester.toml` | Phase 3 | AC-2 | `tests/rag/test_config_resolution.py` | Explicit in issue |
| REQ-006 | Required Changes item 2 (align or make required) | `scripts/rag/ingestion/ingester.py` | Phase 3 | AC-2 | `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-007 | Required Changes item 3; Documentation Impact | `docs/21_rag/rag_05_01-configuration-reference.md` | Phase 4 | AC-3 | `tools/check_docs_consistency.py` via gates | Explicit in issue |
| REQ-008 | Testing Expectations (re-run sets) | `config/ingester.toml` | Phase 4 | AC-4 | `tests/rag/test_config_resolution.py` | Explicit in issue |
| REQ-008 | Testing Expectations | `scripts/rag/ingestion/ingester.py` | Phase 4 | AC-4 | `tests/rag/ingestion/test_rag_ingester.py` | Explicit in issue |
| REQ-002 | Amendment 2026-12-20: additional target file discovered in Step 3a (2026-12-20): the naming gate fails a first word not in ALLOWED_VERBS unless the tool is listed in WEAK_VERB_TOOLS with a reason; required to keep the existing checker passing with the row 1 tool | tools/check_tool_descriptions_sync.py | Phase 1 | AC-4 | tests/tools/test_check_tool_descriptions_sync.py | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-135214 -->
