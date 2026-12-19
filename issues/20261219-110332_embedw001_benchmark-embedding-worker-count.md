# Benchmark embedding worker count and finalize embed_workers

## Priority
Medium

## Summary
Measure embedding throughput against the embed service once the embed-llm endpoint is restored, decide the `embed_workers` value, and end the divergence between the configured value `1` in `config/ingester.toml` and the code fallback `4` in the ingester.

## Background
- `config/ingester.toml` sets `embed_workers = 1`; the ingester reads the key with a fallback default of `4`. The value sizes the worker pool of the parallel-execution owner that drives the embedding HTTP calls (Explicit in code; `docs/21_rag/rag_05_01-configuration-reference.md` already states that the code default differs from the configured value pending the value decision).
- The configured `1` traces to the owner commit `72939b553` (2026-08-02); that commit's body records an unrelated config consolidation and no reason for the value, so whether `1` is an operational decision or an artifact is not determinable from the repository (Needs confirmation).
- The ingestrev005 plan recorded the divergence as UNK-05 and deliberately changed no value: it left the decision open in `docs/21_rag/rag_05_01-configuration-reference.md` (`plans/done/20261217-180140_ingestrev005_embedding-service-dead-workers.md`).
- The 2026-12-19 deep dive found the remote embed-llm health endpoint unreachable while the agent-llm endpoint on the same host is healthy (Operationally observed), so no throughput measurement is possible today; the service restart belongs to the remote host's operator.

## Problem
The owner configuration value and the code fallback disagree with no recorded decision behind either. Any process run without the key silently gets `4`, and any change made without measurement risks either needlessly serializing ingestion or overloading the shared embed host.

## Reason for Change
The owner accepted on 2026-12-19 the recommended path of measuring after the embed service is restored and deciding from the data. The decision is otherwise unresolvable from the repository, and the pending-value sentence in the configuration reference stays open until it is made.

## Implementation Intent
Treat this as a measure-then-decide task gated on an owner decision. After the embed endpoint is reachable, run a fixed, bounded benchmark — a representative scratch corpus of chunks ingested at worker counts 1, 4, and 8 with wall time and embedding-failure counts recorded, at a load modest enough for a host that also serves agent-llm. The owner picks the value from the record. The config value and the code fallback are then brought to one direction: record the chosen value in the owner file and set the fallback to the same value, or, if the owner decides the key must always be explicit, make the key required instead. Update the pending-value sentence in the configuration reference with the recorded decision.

## Target Files or Areas
- `config/ingester.toml`
- `scripts/rag/ingestion/ingester.py` (the fallback default only)
- `docs/21_rag/rag_05_01-configuration-reference.md`
- Benchmark procedure: a one-off script under `tools/` or a scratch run, per the repository script rule (implementation choice)

## Required Changes
- Run the benchmark after the embed endpoint is restored; record wall time and failure counts per worker count and the endpoint measured.
- Write the owner-approved value into `config/ingester.toml` and align the ingester's fallback default to the same value (or make the key required, if the owner decides so).
- Replace the pending-value sentence in `docs/21_rag/rag_05_01-configuration-reference.md` with the recorded decision: value, basis, date.

## Constraints
- Blocked until the remote embed-llm service is reachable; no partial or simulated measurement counts as the decision basis.
- The benchmark runs against a scratch database and scratch corpus; it MUST NOT point at production stores or production corpus.
- Keep the load modest: the embed host also serves agent-llm.
- Do not change `embed_url`, retry, or timeout semantics, and do not touch other worker pools.

## Acceptance Criteria
- A benchmark record exists with wall time per tested worker count on a fixed input set, naming the measured endpoint.
- `config/ingester.toml` carries the owner-approved value and the code fallback equals it (or the key is required and the fallback no longer exists).
- `docs/21_rag/rag_05_01-configuration-reference.md` no longer describes the value as pending; it records the decision with its date.
- The config-validation and rag tests pass.

## Testing Expectations
- Update the config-resolution expectations only if the fallback or key-required decision changes them.
- Run the rag ingestion test set to confirm no behavior depends on the old divergence.
- No new behavior tests for the value itself; the decision evidence is the benchmark record.

## Documentation Impact
- `docs/21_rag/rag_05_01-configuration-reference.md`: replace the pending-value sentence with a concise recorded decision (value, basis, date). An operational note, not a benchmark report.

## Out of Scope
- Restoring the embed-llm service (operator task on the remote host).
- `embed_url`, retry, and timeout behavior; `ChunkFactory` responsibilities other than the embedding pool.
- Capacity keys in `config/ingester.toml` (owned by `issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md`).

## Dependencies
- Depends on: restoration of the remote embed-llm service (external operator work, no repository path); until then this issue stays unexecutable.
- Related: `issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md` edits the same configuration file; sequence the two edits, there is no semantic coupling.
- Source unknown: UNK-05 of `plans/done/20261217-180140_ingestrev005_embedding-service-dead-workers.md`.

## Unresolved Questions
- Whether the configured `1` was an intentional operational decision: Needs confirmation; only the owner can supply it.
- The concurrency the remote embed service tolerates: unknown until the benchmark runs.
- Whether to keep a code fallback default at all or make the key required: an owner decision inside this issue.

## AI Implementation Instruction
Do not fabricate or estimate benchmark numbers before the endpoint is reachable; if the embed health probe fails, stop and report instead of proceeding. Keep the benchmark workspace scratch-only and never point it at `/opt/llm` stores or corpus. Limit code edits to the fallback default; limit config edits to the one key; record the owner's stated reason for the chosen value verbatim.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261217-180140_ingestrev005_embedding-service-dead-workers.md` (UNK-05 follow-up)
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-110332
- **Related target files**: `config/ingester.toml`; `scripts/rag/ingestion/ingester.py`; `docs/21_rag/rag_05_01-configuration-reference.md`
