## Goal
- Delete the two embedding kwargs from the module's `RagConfigImpl(` fixture construction and from the module's unused local `_RagCfg` dataclass mirror, so the stage fixtures construct the 23-field DTO the Plan leaves behind (REQ-013).

## Scope
**Release unit**: embedding-field surface removal

## Assumptions
- Verified at HEAD 146f02001: `@dataclasses.dataclass` at `:22` and `class _RagCfg:` at `:23`, whose annotated fields span `:24-48` with defaults - `sqlite_vec_so: str = "/opt/llm/sqlite-vec/vec0.so"` at `:39`, `sqlite_timeout: int = 5` at `:40`, `sqlite_busy_timeout_ms: int = 5000` at `:41`, `embed_retry: int = 3` at `:42`, `embed_workers: int = 4` at `:43`, and `embed_url: str = ...` at `:48`; `rg -n "_RagCfg" tests/rag/test_rag_pipeline_stage.py` returns one match, the class statement at `:23`, so the dataclass has no consumer in the module. Matches the row's Repository Evidence (`:42-43,71-72`).
- `def _make_rag_cfg(**overrides) -> RagConfigImpl:` spans `:51` with a `RagConfigImpl(` construction that supplies `rag_db_path=":memory:"` at `:67`, `sqlite_vec_so` at `:68`, `sqlite_timeout=5` at `:69`, `sqlite_busy_timeout_ms=5000` at `:70`, `embed_retry=3` at `:71`, and `embed_workers=4` at `:72`; `_make_rag_cfg` is called by the stage cases at `:112`, `:121`, `:132`, `:146`, `:154`, `:181`, `:214`, `:278`, `:304`, `:326`, and `:437`.
- Baseline recorded before any edit (REQ-001): the module collects 28 cases, and the module's two `RagPipeline(http, _make_rag_cfg())` constructions at `:437` and `:469` patch `rag.stage_lifecycle.MqeStage` through `AugmentStage` and pass `mock_db`, so they never construct a `RagDatabaseConnection` and are unaffected by seq 05's signature change (row Related Tests).
- No cross-plan `Gated` overlap applies to this file: the Plan's nine recorded overlaps name `tests/rag/test_augment_refiner.py`, `tests/rag/test_augment_integration.py`, `tests/rag/test_stage_lifecycle.py`, the two configuration modules, `tests/rag/test_config_resolution.py`, `tests/shared/test_config_validator.py`, and the two documentation pages - not this module (Plan Assumptions, Step 8b).

## Design decisions
- Delete both kwargs from the `_make_rag_cfg` construction and both fields from `_RagCfg`: REQ-013 names `:42-43` and `:71-72` as this module's two pairs, and `_RagCfg` is a field-for-field mirror of the DTO with no consumer, so leaving its embedding fields would preserve exactly the unread surface AC-5 measures (REQ-013, AC-5).
- The sqlite knob values (`sqlite_vec_so`, `5`, `5000`) stay in both shapes: this Plan deletes only the embedding pair, and `scripts/rag/pipeline.py:219-223` passes the DTO's three connection values to `RagDatabaseConnection`, so a stage fixture that still supplies them is what keeps the pipeline path constructible after seq 05 (REQ-006, REQ-013).
- The values are not re-pointed at the db-layer constants: this is a stage-behavior module, not the resolver contract surface, and only seq 11 and seq 13 import the constants (REQ-010, REQ-013).

## Alternatives considered
- Delete `_RagCfg` outright because nothing uses it: rejected - removing an unused class is a separate cleanup this Plan's frozen row does not authorize, and the row names only its two field lines (Plan Implementation Target Files, `:42-43`).
- Keep the kwargs with `0` values to minimize the diff: rejected - `RagConfigImpl` declares no defaults, so a kwarg for a deleted field raises `TypeError` regardless of value (REQ-013).
- Delete the sqlite knob values together with the embedding pair because they are also fixture values: rejected - the DTO still declares them and the pipeline reads them, and AC-5 scopes the deletion to the embedding pair (REQ-006, AC-5).

## Implementation
### Target file
`tests/rag/test_rag_pipeline_stage.py`

### Procedure
1. In the Commit 4 commit, delete the `embed_retry: int = 3` and `embed_workers: int = 4` lines from the `_RagCfg` field block at `:42-43`, keeping `sqlite_timeout`, `sqlite_busy_timeout_ms`, `mqe_prompt_template`, and `mqe_n_queries` byte-identical and in order (REQ-013).
2. In the same commit, delete the `embed_retry=3,` and `embed_workers=4,` kwargs from the `RagConfigImpl(` construction in `_make_rag_cfg` at `:71-72`, keeping the `sqlite_*` kwargs and the prompt-template kwargs byte-identical (REQ-013).
3. Confirm `_RagCfg` still needs no consumer-side edit and that `dataclasses` remains imported for the decorator at `:22`, so no import block change is needed (REQ-013).
4. Run `uv run pytest tests/rag/test_rag_pipeline_stage.py -q` and confirm the module still collects 28 green cases, then `uv run pytest tests/rag -q` (Plan Phase 5, Validation plan).

### Method
- Four deleted lines across two fixture shapes in one module; the executable proof is that the 23-field DTO constructs without `TypeError` and the stage suites stay green.

### Details
- The packaged path literals at `:39` and `:68` stay: they are test-supplied values, which is why AC-1's scan is scoped to `scripts tools` (Plan Assumptions).
- `_RagCfg`'s `sqlite_timeout: int = 5` and `sqlite_busy_timeout_ms: int = 5000` at `:40-41` are fixture values, not rag-side defaults, and are not evidence for or against AC-1 or AC-2 (AC-2).
- `tests/rag/test_rag_pipeline_stage.py:437` and `:469` construct a real `RagPipeline` with the fixture DTO, which proves the 23-field DTO satisfies `RagPipeline.__init__`'s `RagConfig` protocol expectation after seq 06 narrows it (REQ-007, REQ-013).

## Compatibility considerations
- The module is a consumer of the DTO, not of the resolver, so its only coupling is Commit 4's internal one: landing this row before seq 07 leaves two inert extra kwargs, landing it after without seq 07 leaves them required (REQ-013).
- The `sqlite_*` fixture values are what let `RagPipeline`'s search path remain valid in the pipeline-side cases, so they must not be deleted even though they duplicate rag-side numbers that seq 04 replaces with constants (REQ-006, REQ-013).
- Blast radius is confined to this module and the rag suite; no runtime code imports it (Affected areas).

## Security considerations
- No security surface changes. The change removes two unread settings from a fixture set that stage tests previously had to keep in sync with a protocol they never read (AC-5).

## Rollback considerations
- Revert with Commit 4: reverting this module alone while keeping seq 07 reintroduces two kwargs for fields the DTO does not declare, which fails the module's fixture construction loudly rather than silently (REQ-013).

## Validation plan
- `uv run pytest tests/rag/test_rag_pipeline_stage.py -q` collects 28 and is green with no `TypeError` (REQ-013, Validation plan).
- `rg -n "embed_retry|embed_workers" tests/rag/test_rag_pipeline_stage.py` returns no match after the commit (AC-5).
- `uv run pytest tests/rag -q` and `uv run mypy scripts` stay green, and `uv run python tools/check_module_size.py` still reports this module `ALL OK` (AC-5, AC-8).

## Completion criteria
- The four lines are deleted, no surviving kwarg names a removed field, the sqlite knob fixtures are untouched, and the module collects 28 green cases with no case added or deleted (REQ-013; AC-5).

## Out of Scope
- The DTO field deletions (seq 07) and the protocol deletions (seq 06); the resolver's `_DTO_FIELDS` and `_DEFAULTS_FOR_ALL` entries (seq 04); the packaged-path literals this module supplies as test values (AC-1 scope); the `rrf_k` fixture cases the Frozen `piprev007` Plan adds elsewhere; the eight `SimpleNamespace`-shaped fixture pairs in the seven modules REQ-013 leaves untouched (REQ-013).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the 28-case collection and the two fixture pairs before editing | Completed | 2026-12-16 | 2026-12-16 | REQ-001, REQ-013 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 2 | Delete the `_RagCfg` fields and the `_make_rag_cfg` kwargs in the Commit 4 commit | Completed | 2026-12-16 | 2026-12-16 | REQ-013, AC-5 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 3 | Run the module suite and the rag regression set | Completed | 2026-12-16 | 2026-12-16 | AC-5, AC-8 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-013
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `tests/rag/test_rag_pipeline_stage.py`
## Execution Result (2026-12-16)
- Executed in Commit 4 (ecf433273) via the count-asserted strip script: the two kwargs are deleted from the `RagConfigImpl(` fixture construction and from the module's unused `_RagCfg` dataclass mirror, which the procedure's residue inventory names. The module collects 28 with zero case-count delta and is green.
