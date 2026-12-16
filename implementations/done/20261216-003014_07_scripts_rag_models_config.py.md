## Goal
- Delete `embed_retry` and `embed_workers` from the query-side DTO `RagConfigImpl` in `scripts/rag/models_config.py` (`:36-37`), the field pair every construction site must otherwise supply values nothing reads (REQ-007, REQ-013).

## Scope
**Release unit**: embedding-field surface removal

## Assumptions
- Verified at HEAD 146f02001: `@dataclass` at `:11` (not frozen) and `class RagConfigImpl:` at `:12` with the docstring "Concrete implementation of RagConfig Protocol." at `:13`; the 25 annotated fields span `:16-40` with no defaults - `sqlite_timeout: int` at `:34`, `sqlite_busy_timeout_ms: int` at `:35`, `embed_retry: int` at `:36`, `embed_workers: int` at `:37`, `mqe_prompt_template: str` at `:38`, `rerank_prompt_template: str` at `:40` (row Repository Evidence).
- Because no field carries a default, every remaining keyword that names a deleted field is a `TypeError` at construction time, and every omitted surviving field is one too: the Plan records seven `RagConfigImpl(` construction sites, of which `scripts/rag/config_resolution.py:236` needs no edit because it builds the call from the filtered mapping, and six fixture modules are edited in seq 11 and seq 16 to seq 21 (REQ-013).
- Baseline (REQ-001): `RagConfigImpl(` appears 8 times under `scripts` and `tests/rag/test_config_resolution.py`; the AC-5 scan baseline is 8 matches across 5 files, and `scripts/rag/models_config.py:36-37` are two of them (AC-5).
- `rg -n "RagConfigImpl" scripts/rag/ingestion` returns no match: no production code builds this DTO from `config/ingester.toml`, which is the finding behind the Plan's UNK-05 and the manifest exclusion in seq 09 (row Repository Evidence).
- No cross-plan `Gated` overlap applies to this file: `piprev009`'s nine recorded overlaps do not include `scripts/rag/models_config.py`, and the Frozen `piprev004` Plan records the opposite constraint for this file - its Scope Out-of-Scope row states that its own contract pair shows it must not touch the config DTOs - so the only ordering constraint here is Commit 4's internal one (Plan Assumptions, Step 8b).

## Design decisions
- Delete both fields with no replacement and no defaults: adding a default would let the DTO drift from the protocol that seq 06 narrows, and the Plan's parity criterion compares `__dataclass_fields__` against `RagConfig.__annotations__` (REQ-007, AC-5).
- `sqlite_vec_so`, `sqlite_timeout`, and `sqlite_busy_timeout_ms` stay in all three declarations, because the pipeline reads them into the connection at `scripts/rag/pipeline.py:122-125` and passes them at `:219-223` (REQ-007).
- The dataclass stays non-frozen: freezing it is a separate behavior change this Plan does not own (Plan Scope Out-of-Scope).

## Alternatives considered
- Keep the fields with `int` defaults so fixtures keep compiling: rejected - it preserves the unread surface AC-5 measures and keeps 25 required constructions supplying two dead values (REQ-007).
- Delete the fields and also delete the seven fixture kwargs in one row: rejected as a row split - the Plan's frozen target table separates the declaration row from the six fixture modules so each diff is reviewable per file (Plan Implementation Target Files, REQ-013).
- Delete the DTO and let callers pass `RagPipelineConfig`: rejected - the resolver constructs this DTO for the agent and pipeline paths, which is a larger surface than this Plan's frozen scope (Plan Scope Out-of-Scope).

## Implementation
### Target file
`scripts/rag/models_config.py`

### Procedure
1. In the Commit 4 commit, delete the `embed_retry: int` and `embed_workers: int` lines, leaving `sqlite_timeout`, `sqlite_busy_timeout_ms`, `mqe_prompt_template`, `mqe_n_queries`, and `rerank_prompt_template` byte-identical and in order (REQ-007).
2. Add no replacement field and no default to any surviving field, keeping the 23 remaining fields required (REQ-007, AC-5).
3. Confirm the module's other config DTOs and the ingestion-side types below this class are byte-identical: the ingestion path reads the raw dict and keeps its own settings (REQ-007, Plan Scope Out-of-Scope).
4. Land the six fixture-module edits (seq 11, seq 16 to seq 21) in the same commit, because a surviving kwarg becomes a `TypeError` the moment this row lands (REQ-013).
5. Run `uv run mypy scripts`, `uv run pytest tests/rag tests/agent/test_rag_get_cfg.py -q`, and `uv run python tools/check_contract_drift.py` after seq 09's exclusion lands (Plan Phase 5, Validation plan).

### Method
- Two-line deletion from a defaults-free dataclass; the executable proof is the guard module's `RagConfigImpl.__dataclass_fields__` assertion (seq 15) and the `TypeError`-free fixture suites.

### Details
- Field-count arithmetic for the commit message: 25 fields at HEAD, 23 after this row, and `scripts/rag/config_resolution.py:236` keeps filtering the mapping through `_DTO_FIELDS`, which seq 04 shrinks in step with this row (REQ-004, REQ-007).
- The DTO docstring does not enumerate fields, so it needs no edit (REQ-007).

## Compatibility considerations
- The DTO is what every rag config path constructs, so its field list is the constraint that forces six fixture modules to change in the same commit; `scripts/rag/config_resolution.py:236` is the only production construction and needs no edit because it derives its keywords from `_DTO_FIELDS` (Affected areas, REQ-013).
- `config/ingester.toml:53-54` keeps shipping both keys while this DTO no longer declares them, which is why seq 09's `excluded_keys` addition must land in the same commit or `tools/check_contract_drift.py` reports two findings (REQ-008, AC-5).
- The eight `SimpleNamespace`-shaped fixture pairs in seven modules keep their kwargs: `_apply_defaults` drops keys the DTO no longer declares, so they are inert rather than broken, and their removal is the recorded fixture-hygiene follow-up (REQ-013, Plan Assumptions).

## Security considerations
- The query-side object stops carrying embedding retry and worker settings that no query code reads, narrowing the settings surface a query process can act on; ingestion behavior is untouched because it reads the raw dict (AC-5).

## Rollback considerations
- Commit 4 reverts this row together with seq 06, seq 08, seq 09, seq 15, and the fixture edits: reverting only this file makes the guard module's DTO assertion fail and leaves the six fixture kwargs raising `TypeError`, so the coupling is loud rather than silent (REQ-013, REQ-014).

## Validation plan
- `rag.models_config.RagConfigImpl.__dataclass_fields__` contains neither name, asserted by the guard module case in seq 15 (AC-5).
- `rg -n "embed_retry|embed_workers" scripts` loses its `models_config` match and ends up matching only `scripts/rag/ingestion/ingester.py` and `scripts/shared/config_validator.py` (AC-5).
- `uv run pytest tests/rag tests/agent/test_rag_get_cfg.py -q` green with no `TypeError`, and `uv run python tools/check_contract_drift.py` reports `No drift found` once seq 09 lands (AC-5, AC-8).
- `uv run mypy scripts` green over 513 source files; `uv run python tools/check_module_size.py` still `ALL OK` (this file shrinks by two lines) (AC-8).

## Completion criteria
- Both fields are gone with no replacement and no new default, the six fixture modules construct the 23-field DTO without a `TypeError`, the guard module's DTO assertion passes, and mypy, the rag and agent suites, and the contract-drift gate are green (REQ-007, REQ-013; AC-5).

## Out of Scope
- The protocol fields (seq 06) and the MCP DTO fields (seq 08); the resolver's `_DTO_FIELDS` and `_DEFAULTS_FOR_ALL` entries (seq 04); the manifest exclusion (seq 09); `scripts/rag/ingestion/ingester.py:169-170` and `:181`, which keep reading the raw dict (REQ-007); `scripts/shared/config_validator.py:34-35` (seq 03 boundary); the eight `SimpleNamespace` fixture pairs (Plan Scope Out-of-Scope); freezing the DTO.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the AC-5 scan baseline and the eight `RagConfigImpl(` construction sites before editing | Completed | 2026-12-16 | 2026-12-16 | REQ-001, REQ-013 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 2 | Delete the two fields from `RagConfigImpl` in the Commit 4 commit with seq 06 and seq 08 | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-5 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 3 | Land the six fixture-module edits and seq 09's exclusion in the same commit | Completed | 2026-12-16 | 2026-12-16 | REQ-008, REQ-013 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 4 | Run mypy, the rag and agent suites, the contract-drift gate, and the module-size gate | Completed | 2026-12-16 | 2026-12-16 | AC-5, AC-8 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-007, REQ-013
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `scripts/rag/models_config.py`
## Execution Result (2026-12-16)
- Verification at HEAD: `RagConfigImpl` carried 25 required fields (no defaults), and the `RagConfigImpl(` construction-site count is 9, not the Plan's 8 - the extra site is `tests/rag/test_removed_pipeline_counters.py` (`_make_cfg`), added by piprev008 after the Plan baseline; it joined the Commit 4 fixture edits.
- Executed in Commit 4 (ecf433273): the two annotations are deleted and the DTO now carries 23 required fields. Commit-placement correction recorded during landing: the `config_resolution.py` `_DTO_FIELDS` deletion had to move from Commit 2 to Commit 4 because the DTO fields are all required - keeping the two embed keys in `_DTO_FIELDS` after the annotation deletion would raise `TypeError` on construction, which Commit 2 would have surfaced against the still-passing resolver tests.
