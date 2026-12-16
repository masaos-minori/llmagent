## Goal
- Delete the two embedding kwargs from the `_make_cfg` fixture's `RagConfigImpl(` construction so the augment integration tests construct the 23-field DTO the Plan leaves behind (REQ-013).

## Scope
**Release unit**: embedding-field surface removal

## Assumptions
- `Gated`: `plans/done/20261215-075115_piprev003_refiner-concern-split.md` phase 2 and phase 3 - that Plan deletes the `search_diagnostics` handling and updates the constructor fixture blocks in this module and in `tests/rag/test_augment_refiner.py`, the same two fixture modules this Plan edits in its phase 5, so this row's two fixture lines must be re-located by content after those edits land (Plan Assumptions, `Depends on` bullet at plan line 12). The gated Plan's procedures are written but its phases are not executed, so the overlap is live at execution time.
- Verified at HEAD 146f02001: `def _make_cfg(**overrides: object) -> RagConfig:` at `:21` and `base = RagConfigImpl(` at `:23`, whose kwargs run `:24-48` and close at `:49`: `sqlite_vec_so="/opt/llm/sqlite-vec/vec0.so"` at `:27`, `sqlite_timeout=5` at `:28`, `sqlite_busy_timeout_ms=5000` at `:29`, `embed_retry=3` at `:30`, `embed_workers=4` at `:31`, `use_search=True` at `:35`, `rrf_k=60` at `:40`, and `refiner_timeout=10.0` at `:48`; `_make_refiner` at `:55` feeds that fixture to `AugmentRefiner` at `:57`. Matches the row's Repository Evidence (`:30-31`).
- Baseline recorded before any edit (REQ-001): the module collects 5 cases, and `rg -n "RagDatabaseConnection" tests/rag/test_augment_integration.py` returns no match, so the module is unaffected by seq 05's `RagDatabaseConnection.__enter__` change (row Related Tests).
- The `dataclasses.replace(base, **{k: v for k, v in overrides.items()})` call at `:51` and the `# type: ignore[return-value]` comment at `:52` are existing override plumbing that this row does not change (REQ-013).

## Design decisions
- Delete only the two embedding kwargs: REQ-013 names `:30-31` as this module's pair, and the surrounding `sqlite_*` kwargs at `:27-29` stay because `RagConfigImpl` still declares those fields and the fixture also supplies `use_search=True` at `:35`, the combination seq 04 makes the resolver guarantee (REQ-005, REQ-013).
- The fixture's override plumbing stays untouched: `:51` already spreads unknown keys, so the only failure mode this row addresses is the base construction naming fields the DTO no longer declares (REQ-013).
- No new case is added here even though this module is the closest thing the Plan has to an end-to-end refiner path: REQ-014 places the removal proof in the new guard module (seq 15), and REQ-013 for the seven fixture modules is a deletion with no replacement case (REQ-013, REQ-014).

## Alternatives considered
- Edit the fixture in the same commit as `piprev003`'s `search_diagnostics` deletion: rejected - the two Plans are separate release units and the Plan records this file as a gated overlap rather than a merged step, so this procedure keeps its own commit (Plan Assumptions, Step 8b).
- Add a case here asserting the DTO rejects an `embed_retry` override: rejected - `RagConfigImpl` has no validation, and the surviving proof of the removal is the guard module's scan plus `TypeError` on construction, which seq 15 covers (REQ-013, REQ-014).
- Delete `sqlite_timeout` and `sqlite_busy_timeout_ms` too because this module never opens a database: rejected - the DTO still declares them, and AC-5 scopes the deletion to the embedding pair (REQ-013, AC-5).

## Implementation
### Target file
`tests/rag/test_augment_integration.py`

### Procedure
1. In the Commit 4 commit, after `piprev003` phases 2 and 3 have landed, re-locate the `RagConfigImpl(` construction in `_make_cfg` by content and delete its `embed_retry=3,` and `embed_workers=4,` kwargs, keeping the `sqlite_*`, `use_*`, refiner-limit, and prompt-template kwargs byte-identical and in order (REQ-013; Gated gate applied).
2. Confirm the construction still closes with a complete 23-kwarg set, i.e. no kwarg names a field `RagConfigImpl` no longer declares and no declared field is missing, by running the module suite (REQ-013).
3. Run `uv run pytest tests/rag/test_augment_integration.py -q` and confirm every collected case is green, then `uv run pytest tests/rag -q` (Plan Phase 5, Validation plan).

### Method
- Two deleted kwargs in one fixture construction; the executable proof is that the real `RagConfigImpl` still constructs and every integration case still passes.

### Details
- The packaged-path literal at `:27` stays: test-supplied values are outside AC-1's `scripts tools` scan scope (Plan Assumptions).
- `sqlite_timeout=5` at `:28` and `sqlite_busy_timeout_ms=5000` at `:29` are fixture values for a fixture that never opens a real connection, so they are not evidence for or against AC-1 or AC-2 and must not be changed to the new db-layer values in this row (AC-2, REQ-013).
- The `rrf_k=60` kwarg at `:40` is the `piprev007` Plan's key surface rather than this Plan's, and this row changes nothing about it (Plan Assumptions).

## Compatibility considerations
- Commit 4 internal ordering matters as elsewhere: landing this row before seq 07 leaves two inert extra kwargs, landing it after seq 07 without it leaves the fixture construction failing with `TypeError` (REQ-013).
- Blast radius is confined to this module and the rag suite; no runtime code imports it, and the module does not construct `RagDatabaseConnection`, so seq 05 and seq 10 cannot interact with this row (Affected areas).
- Because the gated `piprev003` edits touch this module's constructor fixture blocks, a re-located edit rather than a line-numbered patch is what keeps both Plans' changes intact (Plan Assumptions, Step 8b).

## Security considerations
- No security surface changes. The change removes two unread settings from a fixture set that integration tests previously had to keep in sync with a protocol they never read (AC-5).

## Rollback considerations
- Revert with Commit 4: reverting this module alone while keeping seq 07 reintroduces two kwargs for fields the DTO does not declare, which fails the fixture construction loudly rather than silently (REQ-013).

## Validation plan
- `uv run pytest tests/rag/test_augment_integration.py -q` collects 5 and is green with no `TypeError` (REQ-013, Validation plan).
- `rg -n "embed_retry|embed_workers" tests/rag/test_augment_integration.py` returns no match after the commit (AC-5).
- `uv run pytest tests/rag -q` and `uv run mypy scripts` stay green, and `uv run python tools/check_module_size.py` still reports this module `ALL OK` (AC-5, AC-8).

## Completion criteria
- Both embedding kwargs are deleted, every remaining kwarg names a declared field, the `sqlite_*` fixtures are untouched, and the module's cases are all green with none added or deleted by this row (REQ-013; AC-5).

## Out of Scope
- The DTO field deletions (seq 07) and the protocol deletions (seq 06); the resolver's `_DTO_FIELDS` and `_DEFAULTS_FOR_ALL` entries (seq 04); `piprev003`'s `search_diagnostics` deletion and constructor-fixture rewrite (the gate for this file); `piprev007`'s `rrf_k` fixture surface (Plan Assumptions); the eight `SimpleNamespace`-shaped fixture pairs REQ-013 leaves untouched (REQ-013).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm the gated `piprev003` phases have landed and record the module's fixture construction and case count | Completed | 2026-12-16 | 2026-12-16 | REQ-001, REQ-013 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 2 | Delete the two embedding kwargs from the `_make_cfg` construction in the Commit 4 commit | Completed | 2026-12-16 | 2026-12-16 | REQ-013, AC-5; Gated: plans/done/20261215-075115_piprev003_refiner-concern-split.md phase 2 and phase 3 - both edit this module's fixture block ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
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
- **Related target files**: `tests/rag/test_augment_integration.py`
## Execution Result (2026-12-16)
- Executed in Commit 4 (ecf433273) via the count-asserted strip script: the two kwargs are deleted from the `RagConfigImpl(` fixture construction; collected count unchanged, module green.
