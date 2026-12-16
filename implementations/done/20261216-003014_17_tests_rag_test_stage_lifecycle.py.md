## Goal
- Delete the two embedding kwargs from the `mock_cfg` fixture's `RagConfigImpl(` construction so the stage-lifecycle fixtures construct the 23-field DTO the Plan leaves behind (REQ-013).

## Scope
**Release unit**: embedding-field surface removal

## Assumptions
- `Gated`: `plans/done/20261215-101408_piprev008_unread-cross-run-counters.md` phase 2 and phase 3 - that Plan deletes the cross-run growth test in this module and adds its replacement per-run diagnostic test in the same module, which this Plan also edits because the module holds one of the seven `RagConfigImpl(` fixture sites, so this row's four fixture lines must be re-located by content after those edits land (Plan Assumptions, `Depends on` bullet at plan line 14). The gated Plan's procedures are written but its phases are not executed, so the overlap is live at execution time.
- Verified at HEAD 146f02001: `@pytest.fixture` at `:28`, `def mock_cfg():` at `:29`, and the construction `return RagConfigImpl(` at `:31`, whose kwargs run `:32-56` and close at `:57`: `rrf_k=60` at `:40`, `use_search=True` at `:41`, `rag_db_path=":memory:"` at `:48`, `sqlite_vec_so="/opt/llm/sqlite-vec/vec0.so"` at `:49`, `sqlite_timeout=5` at `:50`, `sqlite_busy_timeout_ms=5000` at `:51`, `embed_retry=3` at `:52`, `embed_workers=4` at `:53`, and `rerank_prompt_template=...` at `:56`. Matches the row's Repository Evidence.
- Baseline recorded before any edit (REQ-001): the module collects 42 cases, and `rg -n "RagDatabaseConnection" tests/rag/test_stage_lifecycle.py` returns no match, so the module is unaffected by seq 05's `RagDatabaseConnection.__enter__` change (row Related Tests).
- `tests/rag/test_stage_lifecycle.py` is one of the nine cross-plan overlaps the Plan records; for this file the gate is `piprev008` phases 2 and 3, and no other Plan touches this module (Plan Assumptions, Step 8b).

## Design decisions
- Delete only the two embedding kwargs and leave the `sqlite_*` kwargs in place: REQ-013 names `:52-53` as this module's pair, `RagConfigImpl` still declares `sqlite_vec_so`, `sqlite_timeout`, and `sqlite_busy_timeout_ms`, and the fixture also supplies `use_search=True` at `:41`, the combination seq 04 makes the resolver guarantee (REQ-005, REQ-013).
- No new case is added here: REQ-009 and REQ-010 place the new connection assertions in `tests/rag/test_db_connection.py` and `tests/rag/test_config_resolution.py`, and REQ-013 for the fixture modules is a deletion with no replacement case, because the removal guard lives in `tests/rag/test_removed_rag_config_fields.py` (seq 15) (REQ-013, REQ-014).
- The fixture stays a literal-value construction rather than importing the new db-layer constants: this module tests stage construction and status behavior, not the resolver contract, and only seq 11 and seq 13 bind the constants into assertions (REQ-010, REQ-013).

## Alternatives considered
- Edit the fixture in the same commit as `piprev008`'s counter-test rewrite: rejected - the two Plans are separate release units and the Plan records this file as a gated overlap rather than a merged step, so this procedure keeps its own commit (Plan Assumptions, Step 8b).
- Delete `use_search=True` together with the embedding kwargs because the fixture is "minimal": rejected - the DTO still declares `use_search`, and `:41` is what makes this fixture exercise the search-enabled construction path that seq 04's required-key rule protects (REQ-005, REQ-013).
- Convert `mock_cfg` to a `SimpleNamespace`: rejected - the fixture's value is that it is a real `RagConfigImpl`, which is why REQ-013 counts it as a construction site and why the eight `SimpleNamespace` sites that REQ-013 leaves untouched are treated as residue rather than targets (REQ-013).

## Implementation
### Target file
`tests/rag/test_stage_lifecycle.py`

### Procedure
1. In the Commit 4 commit, after `piprev008` phases 2 and 3 have landed, re-locate the `RagConfigImpl(` construction in `mock_cfg` by content and delete its `embed_retry=3,` and `embed_workers=4,` kwargs, keeping the `sqlite_*`, `use_search=`, and prompt-template kwargs byte-identical and in order (REQ-013; Gated gate applied).
2. Confirm the construction still closes with a complete 23-kwarg set, i.e. no kwarg names a field `RagConfigImpl` no longer declares and no declared field is missing, by running the module suite (REQ-013).
3. Run `uv run pytest tests/rag/test_stage_lifecycle.py -q` and confirm every collected case is green, then `uv run pytest tests/rag -q` (Plan Phase 5, Validation plan).

### Method
- Two deleted kwargs in one fixture construction; the executable proof is that the real `RagConfigImpl` still constructs and every stage-lifecycle case still passes.

### Details
- The packaged-path literal at `:49` stays: test-supplied values are outside AC-1's `scripts tools` scan scope (Plan Assumptions).
- `sqlite_timeout=5` at `:50` and `sqlite_busy_timeout_ms=5000` at `:51` are fixture values for a fixture that never opens a real connection, so they are not evidence for or against AC-1 or AC-2 and must not be changed to the new db-layer values in this row (AC-2, REQ-013).
- The `rrf_k=60` kwarg at `:40` is the `piprev007` Plan's key surface rather than this Plan's, and this row changes nothing about it (Plan Assumptions).

## Compatibility considerations
- Commit 4 internal ordering matters as elsewhere: landing this row before seq 07 leaves two inert extra kwargs, landing it after seq 07 without it leaves the fixture construction failing with `TypeError` (REQ-013).
- Blast radius is confined to this module and the rag suite; no runtime code imports it, and the module does not construct `RagDatabaseConnection`, so seq 05 and seq 10 cannot interact with this row (Affected areas).
- Because the gated `piprev008` edits touch the same module's test set, a re-located edit rather than a line-numbered patch is what keeps both Plans' changes intact (Plan Assumptions, Step 8b).

## Security considerations
- No security surface changes. The change removes two unread settings from a fixture set that stage tests previously had to keep in sync with a protocol they never read (AC-5).

## Rollback considerations
- Revert with Commit 4: reverting this module alone while keeping seq 07 reintroduces two kwargs for fields the DTO does not declare, which fails the fixture construction loudly rather than silently (REQ-013).

## Validation plan
- `uv run pytest tests/rag/test_stage_lifecycle.py -q` is green with no `TypeError` (REQ-013, Validation plan).
- `rg -n "embed_retry|embed_workers" tests/rag/test_stage_lifecycle.py` returns no match after the commit (AC-5).
- `uv run pytest tests/rag -q` and `uv run mypy scripts` stay green, and `uv run python tools/check_module_size.py` still reports this module `ALL OK` (AC-5, AC-8).

## Completion criteria
- Both embedding kwargs are deleted, every remaining kwarg names a declared field, the `sqlite_*` fixtures are untouched, and the module's cases are all green with none added or deleted by this row (REQ-013; AC-5).

## Out of Scope
- The DTO field deletions (seq 07) and the protocol deletions (seq 06); the resolver's `_DTO_FIELDS` and `_DEFAULTS_FOR_ALL` entries (seq 04); `piprev008`'s cross-run counter test deletion and replacement case (the gate for this file); `piprev007`'s `rrf_k` fixture surface (Plan Assumptions); the eight `SimpleNamespace`-shaped fixture pairs REQ-013 leaves untouched (REQ-013).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm the gated `piprev008` phases have landed and record the module's fixture construction and case count | Completed | 2026-12-16 | 2026-12-16 | REQ-001, REQ-013 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 2 | Delete the two embedding kwargs from the `mock_cfg` construction in the Commit 4 commit | Completed | 2026-12-16 | 2026-12-16 | REQ-013, AC-5; Gated: plans/done/20261215-101408_piprev008_unread-cross-run-counters.md phase 2 and phase 3 - both edit this module's fixture block ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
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
- **Related target files**: `tests/rag/test_stage_lifecycle.py`
## Execution Result (2026-12-16)
- Executed in Commit 4 (ecf433273) via the count-asserted strip script: the two kwargs are deleted from the `RagConfigImpl(` fixture construction; collected count unchanged, module green in the `tests/rag` set.
