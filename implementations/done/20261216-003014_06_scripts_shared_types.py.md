## Goal
- Delete `embed_retry` and `embed_workers` from the `RagConfig` protocol in `scripts/shared/types.py` (`:107-108`), the two protocol-required fields no attribute reader in `scripts/` uses, without adding a replacement field (REQ-007).

## Scope
**Release unit**: embedding-field surface removal

## Assumptions
- Verified at HEAD 146f02001: `class RagConfig(Protocol):` is at `:74` under `@runtime_checkable` at `:73`, its docstring spans `:75-85` and names the two related config types (`RagPipelineConfig`, `RagConfigImpl`) without enumerating fields, and its 25 annotated fields span `:87-111` with `sqlite_busy_timeout_ms: int` at `:106`, `embed_retry: int` at `:107`, `embed_workers: int` at `:108`, and `mqe_prompt_template: str` at `:109`. Matches the row's Repository Evidence.
- `rg -n "\.embed_retry|\.embed_workers" scripts tests` returns no match at HEAD: nothing reads either attribute, and the only ingestion-side reads go through the raw dict (`scripts/rag/ingestion/ingester.py:169-170`), which does not satisfy this protocol (row Repository Evidence, Issue verification finding 19).
- The scan AC-5 states (`rg -n "embed_retry|embed_workers" scripts`) matches 8 lines across 5 files at HEAD (`scripts/shared/types.py:107-108`, `scripts/rag/models_config.py:36-37`, `scripts/rag/config_resolution.py:63-64` and `:95-96`, `scripts/shared/config_validator.py:34-35`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:72-73`, `scripts/rag/ingestion/ingester.py:169-170` and `:181`); after Commit 4 it must match only `scripts/rag/ingestion/ingester.py` and `scripts/shared/config_validator.py` (AC-5).
- No cross-plan `Gated` overlap applies to this file: the Plan's nine recorded overlaps do not include `scripts/shared/types.py` (Plan Assumptions, Step 8b).

## Design decisions
- Delete rather than make optional: a `Protocol` field is a promise every conforming object must fulfil, and neither field has a reader, so keeping them forces 25-field constructions to supply values nothing consumes (REQ-007, Reason for Change).
- No replacement field and no `int | None` variant: adding a nullable twin would keep the same unread surface while making the parity test at `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py:243-249` weaker (REQ-007, Issue Option B rejection).
- The ingestion reads and the `RagConfigValidator` minimums stay: `config/ingester.toml:53-54` ships both keys, `scripts/rag/ingestion/ingester.py:169-170` reads them from the raw dict, and `scripts/shared/config_validator.py:34-35` still bounds them, so the keys remain configuration - they simply stop being part of the query-side contract (REQ-007, AC-5).
- The docstring (`:75-85`) needs no edit: it names the related config types and never enumerates the removed keys (REQ-007).

## Alternatives considered
- Keep the fields and document them as ingestion-only: rejected - the protocol is the runtime contract `RagPipeline` accepts, and an unread required field in a `runtime_checkable` protocol advertises a query-side embedding policy that does not exist (REQ-007, Issue verification finding 19).
- Move the fields into a separate ingestion protocol: rejected as out of scope - the ingestion path reads a raw dict and does not use `RagConfig`, and a new shared protocol would add a contract this Plan's import-contract criterion (AC-8) forbids adding (Plan Scope Out-of-Scope).
- Delete the two `RagConfigValidator` minimums together with the protocol fields: rejected - they guard the ingestion-dict values the shipped TOML still states (Plan Assumptions).

## Implementation
### Target file
`scripts/shared/types.py`

### Procedure
1. In the Commit 4 commit, delete the two annotated lines `embed_retry: int` and `embed_workers: int` from the `RagConfig` field block, leaving the surrounding `sqlite_busy_timeout_ms`, `mqe_prompt_template`, `mqe_n_queries`, and `rerank_prompt_template` annotations byte-identical and in order (REQ-007).
2. Confirm the `RagConfig` docstring (`:75-85`) needs no edit because it does not enumerate the removed keys, and add no replacement annotation (REQ-007).
3. Confirm `RawHit` and the other shared types below the protocol are byte-identical, so no unrelated vocabulary moves in this commit (Plan Scope Out-of-Scope, `piprev004` ownership).
4. Run `uv run mypy scripts`, `uv run pytest tests/rag tests/shared tests/mcp_servers/rag_pipeline -q`, and `PYTHONPATH=scripts uv run lint-imports` (Plan Phase 5, Validation plan).

### Method
- Two-line deletion from a `Protocol` body; the executable proof is the guard module's `RagConfig.__annotations__` assertion (seq 15) and the MCP parity case (seq 14), because structural protocols are not checked by a scan alone.

### Details
- `@runtime_checkable` means `isinstance` checks only test method presence, not annotations, so the parity test that iterates `RagConfig.__annotations__` is the case that actually pins this field list (row Related Tests).
- The agent-layer object that satisfies the protocol (`scripts/agent/config.py`'s `AgentConfig`) does not declare either key, so the protocol was already wider than its conforming objects - which is exactly the mismatch Issue verification finding 19 records (row Repository Evidence).

## Compatibility considerations
- `RagConfig` is the cross-layer protocol the agent, rag, and mcp_servers layers all satisfy, so removing two fields narrows what a conforming object must supply - a strict widening for callers, with no reader to break (Affected areas).
- The deletion must land in the same commit as `RagConfigImpl` (seq 07), `RagPipelineConfig` (seq 08), the resolver key deletions (seq 04's `_DTO_FIELDS` edit), and the fixture edits (seq 11, seq 14 to seq 21): a half-landed commit either leaves the MCP parity test asserting fields the DTO no longer has, or leaves fixtures supplying fields the DTO does not declare (`TypeError`) (REQ-007, REQ-013).
- No API manifest or registry entry names `RagConfig`'s fields, so no generated artifact needs regeneration in this commit (Plan Reference Files).

## Security considerations
- No security surface changes. Removing unread fields narrows the configuration surface a query-side object must carry, which reduces the chance of a mistyped embedding setting reaching a query process (AC-5).

## Rollback considerations
- Commit 4 reverts the four declarations and the guard module together; reverting this file alone makes the guard module's `RagConfig.__annotations__` assertion fail, which is the intended coupling (REQ-014, Plan Implementation Intent).

## Validation plan
- `shared.types.RagConfig.__annotations__` contains neither name, asserted by the guard module case in seq 15 (AC-5).
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py:243-249` stays green, proving `RagPipelineConfig` no longer carries fields the protocol dropped (AC-5, row Related Tests).
- `rg -n "embed_retry|embed_workers" scripts` matches only `scripts/rag/ingestion/ingester.py` and `scripts/shared/config_validator.py` after Commit 4, with no query-side match; `scripts/rag/ingestion/embedding.py` never matches that scan because it names its parameters `retry_count` and `workers` (AC-5).
- `uv run mypy scripts` green over 513 source files, `uv run pytest tests/rag tests/shared tests/mcp_servers/rag_pipeline -q` green, and `PYTHONPATH=scripts uv run lint-imports` keeps 10 contracts (AC-8).

## Completion criteria
- The two annotations are gone from `RagConfig` with no replacement, the docstring is unchanged, the guard module's protocol assertion and the MCP parity case pass, and mypy plus the three-tree pytest set are green (REQ-007; AC-5, AC-8).

## Out of Scope
- `scripts/rag/models_config.py` and `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` (seq 07, seq 08); `scripts/shared/config_validator.py:34-35` and `scripts/rag/ingestion/ingester.py:169-170`, which stay (REQ-007, AC-5); the `tools/_contract_manifests.py` exclusion (seq 09); the unused query vocabulary `piprev004` owns in this module; the eight `SimpleNamespace` fixture pairs that keep the two kwargs (REQ-013, Plan Assumptions).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the AC-5 scan baseline (8 matches in 5 files) and the empty `\.` attribute-read scan before editing | Completed | 2026-12-16 | 2026-12-16 | REQ-001, AC-5 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 2 | Delete the two annotations from `RagConfig` in the Commit 4 commit with seq 07 and seq 08 | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-5 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 3 | Run mypy, the three-tree pytest set, and the import-contract gate | Completed | 2026-12-16 | 2026-12-16 | AC-5, AC-8 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-007
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `scripts/shared/types.py`
## Execution Result (2026-12-16)
- Verification at HEAD confirmed `RagConfig` as the only query-side declaration of the two keys left after seq 07/seq 08 reading: the attribute-read scan (`rg "embed_retry\.|embed_workers\." scripts tools`) is empty, and `scripts/rag/ingestion/ingester.py:169-173` plus `scripts/shared/config_validator.py:35-36` stay as the ingestion-key owners (REQ-007 boundary, UNK-04).
- Executed in Commit 4 (ecf433273): the two annotations are deleted from the protocol; mypy reports 512 source files clean and the three-tree pytest set plus `lint-imports` (10 contracts, 0 broken) are green. The step-1 AC-5 baseline scan (8 matches in 5 files) was re-run before the edit; after Commit 4 the keys survive only in the ingestion code, the validator key table, the manifest exclusion, and the guard module's string constants.
