## Goal
- Delete the two embedding kwargs from the `_make_cfg` fixture's `RagConfigImpl(` construction so the timeout tests construct the 23-field DTO the Plan leaves behind (REQ-013).

## Scope
**Release unit**: embedding-field surface removal

## Assumptions
- Verified at HEAD 146f02001: `def _make_cfg(**overrides: object) -> RagConfig:` at `:30` and `base = RagConfigImpl(` at `:32`, whose kwargs run `:33-57` and close at `:58`: `sqlite_vec_so="/opt/llm/sqlite-vec/vec0.so"` at `:36`, `sqlite_timeout=5` at `:37`, `sqlite_busy_timeout_ms=5000` at `:38`, `embed_retry=3` at `:39`, `embed_workers=4` at `:40`, `use_search=True` at `:44`, `rrf_k=60` at `:49`, and `refiner_timeout=10.0` at `:57`; `return dataclasses.replace(base, **overrides) if overrides else base` at `:59`. Matches the row's Repository Evidence (`:39-40`).
- The fixture reaches the client through `RagLLM(client=..., llm_url=..., cfg=_make_cfg())` at `:102-106` and `:125-129` and through `def _make_llm(client: MagicMock, cfg: RagConfig) -> RagLLM:` at `:207`, called with `_make_cfg()` at `:220`, `:236`, and `_make_cfg(mqe_prompt_template=...)` at `:246`; no case anywhere in the module overrides `embed_retry` or `embed_workers` (row Related Tests).
- Baseline recorded before any edit (REQ-001): the module collects 16 cases, and `rg -n "RagDatabaseConnection" tests/rag/test_llm_client_timeout.py` returns no match, so the module is unaffected by seq 05's `RagDatabaseConnection.__enter__` change (row Related Tests).
- No cross-plan `Gated` overlap applies to this file: the Plan's nine recorded overlaps name `tests/rag/test_augment_refiner.py`, `tests/rag/test_augment_integration.py`, `tests/rag/test_stage_lifecycle.py`, the two configuration modules, `tests/rag/test_config_resolution.py`, `tests/shared/test_config_validator.py`, and the two documentation pages - not this module (Plan Assumptions, Step 8b).

## Design decisions
- Delete only the two embedding kwargs: REQ-013 names `:39-40` as this module's pair, and the surrounding `sqlite_*` kwargs at `:36-38` stay because `RagConfigImpl` still declares those fields and the fixture also supplies `use_search=True` at `:44`, the combination seq 04 makes the resolver guarantee (REQ-005, REQ-013).
- The timeout assertions themselves are untouched: this module proves that `_call_llm` and `get_embedding` forward the client's timeout verbatim, which is a different timeout surface from the SQLite knobs this Plan moves, and REQ-013 authorizes no change to that behavior (REQ-013).
- The fixture's `dataclasses.replace` tail at `:59` stays untouched: the only failure mode this row addresses is the base construction naming fields the DTO no longer declares (REQ-013).

## Alternatives considered
- Delete the fixture's `sqlite_timeout=5` and `sqlite_busy_timeout_ms=5000` kwargs because this module is about timeouts and the values are misleading: rejected - the DTO still declares those fields, AC-5 scopes the deletion to the embedding pair, and the module never opens a connection, so the values carry no assertion meaning either way (REQ-013, AC-5).
- Add a case here asserting `RagLLM` ignores an `embed_retry` override: rejected - `RagConfigImpl` has no validation, and the surviving proof of the removal is the guard module seq 15 adds (REQ-013, REQ-014).
- Rename the module's docstring requirement tags: rejected - they cite the earlier LLM-timeout plan rather than this one, and changing them is a documentation edit this Plan does not authorize (Plan Out of Scope).

## Implementation
### Target file
`tests/rag/test_llm_client_timeout.py`

### Procedure
1. In the Commit 4 commit, delete the `embed_retry=3,` and `embed_workers=4,` kwargs from the `RagConfigImpl(` construction in `_make_cfg` at `:39-40`, keeping the `sqlite_*`, `use_*`, prompt-template, and refiner-limit kwargs byte-identical and in order (REQ-013).
2. Confirm the construction still closes with a complete 23-kwarg set, i.e. no kwarg names a field `RagConfigImpl` no longer declares and no declared field is missing, by running the module suite (REQ-013).
3. Run `uv run pytest tests/rag/test_llm_client_timeout.py -q` and confirm the 16 collected cases are green, then `uv run pytest tests/rag -q` (Plan Phase 5, Validation plan).

### Method
- Two deleted kwargs in one fixture construction; the executable proof is that the real `RagConfigImpl` still constructs and every timeout case still forwards and asserts the same client values.

### Details
- The packaged-path literal at `:36` stays: test-supplied values are outside AC-1's `scripts tools` scan scope (Plan Assumptions).
- `sqlite_timeout=5` at `:37` and `sqlite_busy_timeout_ms=5000` at `:38` are fixture values for a fixture that never opens a real connection, so they are not evidence for or against AC-1 or AC-2 and must not be changed to the new db-layer values in this row (AC-2, REQ-013).
- `refiner_timeout=10.0` at `:57` is the refiner's HTTP timeout, an unrelated surface that this Plan leaves alone (REQ-013).

## Compatibility considerations
- Commit 4 internal ordering matters as elsewhere: landing this row before seq 07 leaves two inert extra kwargs, landing it after seq 07 without it leaves the fixture construction failing with `TypeError` (REQ-013).
- Blast radius is confined to this module and the rag suite; no runtime code imports it, and the module does not construct `RagDatabaseConnection`, so seq 05 and seq 10 cannot interact with this row (Affected areas).
- The module's `RagConfig` type annotations at `:30` and `:207` stay valid because seq 06 narrows the protocol rather than renaming it (REQ-007, REQ-013).

## Security considerations
- No security surface changes. The change removes two unread settings from a fixture set that timeout tests previously had to keep in sync with a protocol they never read (AC-5).

## Rollback considerations
- Revert with Commit 4: reverting this module alone while keeping seq 07 reintroduces two kwargs for fields the DTO does not declare, which fails the fixture construction loudly rather than silently (REQ-013).

## Validation plan
- `uv run pytest tests/rag/test_llm_client_timeout.py -q` collects 16 and is green with no `TypeError` (REQ-013, Validation plan).
- `rg -n "embed_retry|embed_workers" tests/rag/test_llm_client_timeout.py` returns no match after the commit (AC-5).
- `uv run pytest tests/rag -q` and `uv run mypy scripts` stay green, and `uv run python tools/check_module_size.py` still reports this module `ALL OK` (AC-5, AC-8).

## Completion criteria
- Both embedding kwargs are deleted, every remaining kwarg names a declared field, the `sqlite_*` and `refiner_timeout` fixtures are untouched, and the module collects 16 green cases with none added or deleted by this row (REQ-013; AC-5).

## Out of Scope
- The DTO field deletions (seq 07) and the protocol deletions (seq 06); the resolver's `_DTO_FIELDS` and `_DEFAULTS_FOR_ALL` entries (seq 04); the LLM and embedding HTTP timeout behavior the module asserts; `piprev007`'s `rrf_k` fixture surface (Plan Assumptions); the eight `SimpleNamespace`-shaped fixture pairs REQ-013 leaves untouched (REQ-013).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the module's 16-case collection and the two fixture kwargs before editing | Completed | 2026-12-16 | 2026-12-16 | REQ-001, REQ-013 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 2 | Delete the two embedding kwargs from the `_make_cfg` construction in the Commit 4 commit | Completed | 2026-12-16 | 2026-12-16 | REQ-013, AC-5 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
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
- **Related target files**: `tests/rag/test_llm_client_timeout.py`
## Execution Result (2026-12-16)
- Executed in Commit 4 (ecf433273) via the count-asserted strip script: the two kwargs are deleted from the `RagConfigImpl(` fixture construction; collected count unchanged, module green.
