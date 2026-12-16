## Goal
- Amend the existing comment above `config/rag_pipeline_mcp_server.toml`'s `rrf_k = 60` in place so it states the accepted range (`>= 1`) and the rag-layer owner (`rag/config_resolution.py` `_DEFAULTS_FOR_ALL`), keeping the value and the key unchanged (REQ-006).

## Scope
**Release unit**: single-owner declarations

## Assumptions
- Verified at HEAD 146f02001: the comment `# RRF smoothing constant (literature recommended value: 60)` at `:68` sits directly above `rrf_k = 60` at `:69`; `use_rrf = true` at `:64`; `rg -n "rrf_k" config` matches only this file at `:69`. Matches the Plan's recorded evidence.
- The Issue's "add a one-line comment" instruction was replaced by "amend the existing comment" because the `:68` line already states the literature value, so adding a second line would duplicate it (Plan Assumptions; the Issue's first `不明` resolved).
- No gate on this row: none of the five gated Frozen Plans edits this file. Forward overlap with the open `plans/20261215-110742_piprev009_sqlite-default-conflict.md`, which targets this file later in the execution order for the sqlite keys; the `rrf_k` comment region is content-stable against that edit.
- Adversarial verification 2026-12-16 at HEAD f00ed6e33: all five gated Plans have landed; `:68` comment and `:69 rrf_k = 60` re-confirmed byte-identical, `use_rrf = true` at `:64`. Correction (same as seq 01): `rg -n "rrf_k" config` also matches `config/agent.toml:148` (`memory_rrf_k = 60`, memory-side, Out-of-Scope); the rag-pipeline file's single `rrf_k` line is unchanged.

## Design decisions
- In-place single-line amendment (REQ-006): one comment line above one `key = value` line, so `rg -n "rrf_k" config` keeps reporting exactly one line and the file stays parse-clean.
- The shipped `60` stays (UNK-04): any retuning needs benchmark data - `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` records that no recall@k or precision@k benchmark exists in this repository - and its own change (Plan Scope Out-of-Scope).

## Alternatives considered
- Adding a new comment line instead of amending - rejected: duplicates the existing statement (Plan Assumptions).
- Removing the key to let the resolver default apply - rejected: the shipped file is the MCP process's documented tuning surface and its value must override the code default per the precedence rule at `docs/21_rag/rag_05_01-configuration-reference.md` (REQ-006; Plan Design decision 2).

## Implementation
### Target file
`config/rag_pipeline_mcp_server.toml`

### Procedure
1. Plan Phase 4 (commit 2): rewrite the single comment line above `rrf_k = 60` so it keeps the literature-recommendation fact and adds the accepted range (`>= 1`, enforced at config resolution by `RagConfigValidator`) and the rag-layer owner (`rag/config_resolution.py` `_DEFAULTS_FOR_ALL` is the rag-layer default; this file is the MCP process's own value), in one line (REQ-006; AC-6).
2. Change nothing else in the file: `rrf_k = 60` stays on its own line, the key stays, and every other key and comment stays (REQ-006, REQ-009).

### Method
- One anchored comment rewrite; after the commit run `rg -n "rrf_k" config` (exactly one match) and `uv run pytest tests/mcp_servers/rag_pipeline tests/integration/test_standard_config_integration.py -q` (green unchanged) - the integration test validates the real file through `RagConfigValidator().validate(own)` (Plan Validation plan).

### Details
- The comment must not claim the value equals the rag-layer default as a parity fact: the two layers already disagree for seven other keys and the precedence rule says the file wins for the MCP process (Plan Assumptions, no-parity-gate decision).
- Keep the comment within the width style the file already uses (single line, `#` prefix).

## Compatibility considerations
- Zero runtime effect for the shipped value: `60` passes the new `>= 1` bound from commit 1, so the server keeps starting unchanged; the restart described in `skills/deploy/SKILL.md` is where the amended comment takes effect for readers (Plan Operational dependency inspection).
- `uv run python tools/check_contract_drift.py` and `uv run python tools/generate_reference_table.py --check` report nothing new: key presence is unchanged (AC-7; Plan Persisted schema check).
- The deploy path needs no `deploy.sh` edit: the file is already rsynced by the existing cp line (`deploy/deploy.sh:166`) (Plan Affected areas row).

## Security considerations
- A production file that supplied `rrf_k < 1` would now fail process start rather than degrade mid-request; the amended comment publishes the accepted range at the tuning surface itself (REQ-006).

## Rollback considerations
- One comment line reverts as text, in the same commit as the declarations it describes; reverting the commit restores the old comment together with the two defaults (Plan Implementation Intent).

## Validation plan
- `rg -n "rrf_k" config` returns exactly one `rrf_k = 60` line with one amended comment above it (AC-6).
- `uv run pytest tests/mcp_servers/rag_pipeline tests/integration/test_standard_config_integration.py -q` passes unchanged, including the five `rrf_k` assertions in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` (Plan Validation plan; REQ-009).
- `uv run python tools/check_contract_drift.py` and `uv run python tools/generate_reference_table.py --check` report no drift (AC-7).

## Completion criteria
- The file keeps `rrf_k = 60` on one line with one amended comment naming the `>= 1` range and the rag-layer owner; no second comment line was added and no other line changed (REQ-006; AC-6, AC-7).

## Out of Scope
- The value `60` itself and any retuning (Plan Scope Out-of-Scope); `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`'s `:57` and `:94` defaults (follow-up issue per UNK-03); the sqlite and refiner keys of this file (`piprev009`, `piprev003`); the four documentation pages (seq 11-14).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Amend the comment above `rrf_k = 60` in place in the commit-2 commit (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | REQ-006; AC-6 executed in commit 0e57129b3; gates green at Plan Phase 6 |
| 2 | Run the rg count, MCP and integration suites, contract-drift, and reference-table gates (Plan Phases 4, 6) | Completed | 2026-12-16 | 2026-12-16 | AC-6, AC-7 executed in commit 0e57129b3; gates green at Plan Phase 6 |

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
- **Requirement ID**: REQ-006, REQ-009
- **Source issue**: issues/20261214-204007_piprev007_single-source-rrf-k.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-094805_piprev007_single-source-rrf-k.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-233030
- **Related target files**: `config/rag_pipeline_mcp_server.toml`
