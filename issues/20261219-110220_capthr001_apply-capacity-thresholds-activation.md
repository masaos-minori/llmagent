# Apply the approved capacity thresholds and activate the store capacity guards

## Priority
High

## Summary
Write the interim capacity threshold pairs recommended in the 2026-12-19 owner deep-dive into the five capacity configuration files, and wire the capacity measurement and revalidation tracker into each store-owning process, so the ADR-008 write-admission and readiness guards actually operate for `session.sqlite`, `workflow.sqlite`, `rag.sqlite`, and `mdq.sqlite`. Then remove the SHARED-006 and NC-006 to NC-010 register entries.

## Background
- ADR-008 (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`) requires per-store configured thresholds with warning and critical levels, write admission, and readiness reporting. The vocabulary, config resolution, write gates, and health reporting are implemented (amem006 plan, `plans/done/20261203-155954_amem006_sqlite-capacity-policies.md`).
- Two independent dormancy conditions remain (both Explicit in code):
  - No value is written in the five owner/copy configuration files (`config/agent.toml`, `config/ingester.toml`, `config/crawler.toml`, `config/rag_pipeline_mcp_server.toml`, `config/mdq_mcp_server.toml`); `scripts/db/config.py` resolves an absent key to `None`, which assigns no level. Recorded as SHARED-006 and NC-006 to NC-010 in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`.
  - Even with values, no deployed process constructs a tracker for these stores: the DB-layer capacity collector is constructed only in tests; the ingester entry point passes no tracker (`scripts/rag/ingestion/ingester.py` docstrings); the MDQ health code states nothing wires a tracker (`scripts/mcp_servers/mdq/health_check.py`); the Agent builds `AgentConfig.capacity` but no production consumer reads it. The ingestrev006 plan (`plans/done/20261217-180311_ingestrev006_capacity-guard-inactive-production.md`) documented both conditions and left activation (its Option A) to the owner.
- Production measurement at deploy 7997039ca on 2026-12-19 (Operationally observed): `mdq.sqlite` 11.2 MB (2403 chunks, 172 documents); `rag`, `session`, `workflow`, `eventbus` stores 53-127 KB each; 331 GB of 464 GB free. The owner directed filing this issue from the accepted recommendation built on these figures.
- The audit store already runs its own tracker and thresholds (Explicit in code) and the EventBus thresholds are configured; both are out of scope here.

## Problem
ADR-008 and the configuration comments describe an operational guarantee — a write refused at critical capacity, with reported levels — that no deployed run can reach for the four production stores: no threshold is configured and no process measures or records a level. An operator who assumes the protection is active can run a full-corpus ingest on the shared host with no capacity guard.

## Reason for Change
The owner confirmed the direction and the interim numeric pairs on 2026-12-19; SHARED-006 and NC-006 to NC-010 stay open until the values are written. A corpus ingest far larger than the current 2403 chunks is the next expected workload and the first event that could drive a store toward a capacity condition.

## Implementation Intent
Two coupled phases, values first, then activation.
- Values: write the approved interim pairs into the capacity keys each owner file declares, in `config/agent.toml` (session, workflow), `config/ingester.toml` (RAG owner), `config/crawler.toml` and `config/rag_pipeline_mcp_server.toml` (copies that must equal the owner), and `config/mdq_mcp_server.toml` (mdq owner); remove the inline Needs-confirmation markers. Owner-copy equality is already validated by `scripts/shared/config_validator.py` and `tests/rag/test_config_resolution.py`.
- Activation: at each owning process's startup, construct the DB-layer capacity collector from that process's typed configuration and pass its tracker to the store's write gates and capacity report. The sampling cadence (per health read, per write batch, or a periodic task) is an implementation decision; the EventBus and audit-writer samplers are the precedents. Revise the dormant-contract statements together with the wiring: the ingestrev006 plan pinned the dormancy in docstrings, the owner comment, two docs, and one entry-point test; update all of them and invert the test rather than delete it.
Keep the capacity vocabulary (`scripts/shared/capacity_metrics.py`) unchanged.

## Target Files or Areas
- `config/agent.toml`, `config/ingester.toml`, `config/crawler.toml`, `config/rag_pipeline_mcp_server.toml`, `config/mdq_mcp_server.toml`
- Agent startup assembly and the session, workflow, and memory write gates under `scripts/agent/`
- `scripts/rag/ingestion/ingester.py` entry point
- `scripts/mcp_servers/mdq/` assembly, health, and write admission
- `scripts/db/maintenance.py` (used; edited only if the wiring requires it)
- Tests: `tests/rag/test_config_resolution.py`, `tests/mcp_servers/mdq/`, `tests/db/`, `tests/agent/`, the ingestrev006 entry-point contract test, `tests/integration/test_capacity_policy_invariant.py`
- `docs/41_db/db_08_active_databases.md`, `docs/21_rag/rag_05_01-configuration-reference.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

## Required Changes
- Configure the four interim pairs in all five files: db size 200/500 MB, WAL 50/150 MB, free disk warning 20000 MB with critical 5000 MB, growth rate 100/300 MB per hour; keep each capacity comment block short (`tools/check_config_comment_length.py` bounds it).
- Remove the inline Needs-confirmation marker from each capacity block.
- Construct the capacity collector in each owning process and pass its tracker to that store's write gates and capacity report; behavior is unchanged while the level is not critical.
- Update the docstrings and owner comment that state the dormancy, invert the pinned dormant-contract test, and update the two docs that describe the dormancy.
- Remove the SHARED-006 entry and the NC-006 to NC-010 entries from the governance register; resolved entries are removed, not marked closed.

## Constraints
- The four pairs are the recommended interim values; if the owner revises the numbers at plan freeze, the revised values apply. Record in the capacity policy's operational documentation that the values are interim and subject to revision against measured corpus growth.
- The severity-direction rule is enforced at config load: warning must be below critical for high-water metrics and above critical for free disk; validate the pairs before writing them.
- Each threshold must stay expressible as one key in a `/reload` payload (the Agent config field registry contract).
- The ingestrev006 dormant-contract test is revised with the wiring, not removed.
- No schema change or database migration is involved.

## Acceptance Criteria
- All four pairs are configured in each of the five files, and the config validation plus `tests/rag/test_config_resolution.py` prove the RAG owner-copy equality.
- For each of the four stores, a test shows the owning process passes its tracker to the write gates: a configured critical level refuses the write and an ok level admits it.
- At least one owning process's health or readiness body reports a capacity level for its store after the wiring (verified on the live service).
- The SHARED-006 entry and NC-006 to NC-010 no longer exist in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, and no Needs-confirmation marker remains in the five config files.
- The validation gates and the full test suite pass.

## Testing Expectations
- Config tests updated to the new values: `tests/rag/test_config_resolution.py`, `tests/mcp_servers/mdq/test_mdq_config.py`, the Agent config tests.
- Per-process wiring tests proving the tracker reaches the write gates, plus an entry-point integration case extending `tests/integration/test_capacity_policy_invariant.py`.
- The inverted dormant-contract test from the ingestrev006 plan.
- Targeted pytest runs, then the full suite, then lint and type gates.

## Documentation Impact
- `docs/41_db/db_08_active_databases.md` and `docs/21_rag/rag_05_01-configuration-reference.md`: replace the dormancy statements with the activated behavior, the interim status of the values, and the revision trigger (measured corpus growth). Intent and operational notes only; no key tables or implementation-location mapping.
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md`: removal of resolved register entries only.

## Out of Scope
- EventBus and audit-store thresholds, samplers, and trackers (configured and live today).
- The `[dedup]` threshold keys in the MCP server configurations (report-only; held by a separate owner decision).
- Any change to `scripts/shared/capacity_metrics.py` vocabulary, `CapacityLevel`, or classification semantics.
- The `embed_workers` value (separate issue: `issues/20261219-110332_embedw001_benchmark-embedding-worker-count.md`).
- `backup_age` and `retention_lag` keys: they stay unconfigured.

## Dependencies
- Depends on: `plans/done/20261217-180311_ingestrev006_capacity-guard-inactive-production.md` — its dormant-contract statements and pinned test are the revision target; that plan's Step 4 hand-off row belongs to its own session and this issue must not close it.
- Blocks: SHARED-006 and NC-006 to NC-010 in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`; this issue resolves them.
- Related: `issues/20261219-110332_embedw001_benchmark-embedding-worker-count.md` edits the same file (`config/ingester.toml`); sequence the two edits, no semantic coupling.

## Unresolved Questions
- Sampling cadence and lifecycle for each owning process (per write, per health read, or a periodic task): Needs confirmation at plan time; the EventBus and audit-writer samplers are the precedents to compare.
- Free-disk measurement is at the database directory; confirm the interim pair (20000/5000 MB) is appropriate for a host with 331 GB free rather than a store-relative value.
- The numeric pairs are interim until the owner confirms them at plan freeze.

## AI Implementation Instruction
Apply the values before the wiring and keep edits inside the listed config, wiring, test, and doc files. Make no change to `scripts/shared/capacity_metrics.py`. Invert the ingestrev006 dormant-contract test instead of deleting it. Remove governance register entries outright per that file's policy; do not leave closed-out entries. If a write path cannot reach the tracker without adding a new plumbing layer beyond the owning process's assembly, stop and report instead of inventing the layer. Do not touch `embed_workers` or `[dedup]` keys.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan (referenced plans are cited in Background and Dependencies)
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-110220
- **Related target files**: `config/agent.toml`, `config/ingester.toml`, `config/crawler.toml`, `config/rag_pipeline_mcp_server.toml`, `config/mdq_mcp_server.toml`; `scripts/agent/`; `scripts/rag/ingestion/ingester.py`; `scripts/mcp_servers/mdq/`; `scripts/db/maintenance.py`; `tests/rag/test_config_resolution.py`, `tests/mcp_servers/mdq/`, `tests/db/`, `tests/agent/`, `tests/integration/test_capacity_policy_invariant.py`; `docs/41_db/db_08_active_databases.md`, `docs/21_rag/rag_05_01-configuration-reference.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
