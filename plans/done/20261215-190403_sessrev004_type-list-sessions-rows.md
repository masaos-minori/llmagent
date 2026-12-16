## Goal
- Make the persistence boundary return typed rows: `AgentSession.list_sessions()` returns `list[SessionRow]` built at the point where the statement owner's raw rows are read (the facade injects `is_current` from the live session id), `cmd_session.py`'s manual conversion loop, `int(...)`/`bool(...)` coercions, and `created_at` `TypeError` guard are deleted, the eight fixture dicts in `tests/agent/commands/test_agent_cmd_session.py` become `SessionRow` constructions, `tests/agent/test_agent_session.py` switches to attribute access, and `agent_09_01` states the boundary rule in one sentence.

## Priority
Medium

## Scope
- **In-Scope**: `scripts/agent/session.py` (`list_sessions()` return type `list[SessionRow]`, DTO construction at the boundary, docstring update, extending the `agent.services.models` import); `scripts/agent/commands/cmd_session.py` (`_session_list` consumes `SessionRow` attributes directly: delete the conversion loop `:118-134`, the `TypeError` guard `:121-124`, the `bool(r.get("is_current", False))` / `int(r.get("message_count", 0))` coercions `:131-132`, and the `created_at` `None`-to-`""` default `:130`); `tests/agent/test_agent_session.py` (dict-index assertions to attribute access); `tests/agent/commands/test_agent_cmd_session.py` (8 fixture row dicts to `SessionRow(...)` constructions, fixture annotation); one boundary sentence in `docs/23_agent/agent_09_01_data-layer-session-db.md`.
- **Out-of-Scope**: where the `sessions`-table `SELECT` lives (owned by `sessrev003`, already Frozen - this Plan consumes its raw-row output); `/session list` output layout, column order, and limit parsing (Issue Out-of-Scope); `SessionRow`'s field set (stays frozen, no display-only fields); the different `SessionRow` in `scripts/db/models.py:62` (exported at `scripts/db/__init__.py:45`) - a distinct maintenance-layer type that must not be merged (verification omission); other `list[dict]`-returning persistence methods; `except (ValueError, TypeError)` at `scripts/agent/commands/cmd_session.py:72` (unrelated handler path).
- **Dependencies**: one ordering dependency on an already Frozen Plan, recorded as the `Depends on` bullet below; no dependency on a non-Frozen plan.
  - **Depends on**: `plans/20261215-185245_sessrev003_extract-sessions-table-sql.md` | shared target rows | `scripts/agent/session.py` (`list_sessions()` body), `scripts/agent/commands/cmd_session.py` (`_session_list`), `tests/agent/test_agent_session.py`, `tests/agent/commands/test_agent_cmd_session.py`, `docs/23_agent/agent_09_01_data-layer-session-db.md`: `sessrev003` moves the `SELECT` into `agent.session_store_repo` (raw rows) and repoints this Plan's two test files' patch targets; the Issue's Dependencies line pins the order ("if the statement owner moves first, produce `SessionRow` there instead of in `scripts/agent/session.py`"). This Plan types the boundary above 003's raw-row owner and lands after it.

## Background
- Producer at HEAD `e18fd3440`: `AgentSession.list_sessions(self, limit: int = 20) -> list[dict]` (`scripts/agent/session.py:361-383`) runs the `LEFT JOIN messages` aggregate and returns dicts with `session_id`, `created_at`, `title`, `is_current`, `message_count`; the only production consumer is `scripts/agent/commands/cmd_session.py:115` (`raw_rows = self._ctx.session.list_sessions(limit)`). Verification confirmed no other production caller.
- Consumer at `scripts/agent/commands/cmd_session.py:115-155`: no-data early return (`:116-118`), conversion loop (`:119-134`) that raises `TypeError` for a non-`str` `created_at` (`:121-125`), defaults a missing `created_at` to `""` (`:130`), coerces `bool(r.get("is_current", False))` and `int(r.get("message_count", 0))` (`:131-132`), then a formatting loop that renders `sr.session_id` with `*` for `is_current`, `(generating...)` / truncated title / `(no title)` (`:136-149`, truncation at `SESSION_TITLE_TRUNCATE_AT` / `SESSION_TITLE_DISPLAY_MAX_CHARS` from `agent.commands.session_title`, lazy import `:102-105`), and `write_table(["ID  ", "Title", "Created", "Messages"], ...)` (`:150-155`). The second loop already consumes `SessionRow` attributes - only the conversion half is deleted.
- `SessionRow` (`scripts/agent/services/models.py:418-427`): frozen dataclass, fields `session_id: int`, `title: str | None`, `created_at: str`, `is_current: bool`, `message_count: int`, docstring "One row from session.list_sessions(): ...". `session.py` already imports `agent.services.models` (`:20`; after `sessrev009` + `sessrev003` this is `from agent.services.models import DeletedRow, SessionTarget`) - the DTO is reachable from the producer today.
- Name collision (verification omission): `scripts/db/models.py:62` defines a **different** `SessionRow` ("One row from the sessions table (session_list query result)", fields `session_id`, `created_at`, `title`) exported from `scripts/db/__init__.py:45`. `rg -n "SessionRow" scripts/agent/session.py` is empty at HEAD; all imports in the agent path must come from `agent.services.models` (`scripts/agent/commands/cmd_session.py:47` already does).
- Unresolved Question resolved (verification): the DDL at `scripts/db/schema_sql.py:85-90` declares `created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))`, so a `NULL created_at` is not producible under the current schema. Decision carried into this Plan: keep `created_at: str`, pass `r["created_at"]` through, and delete both the `None` fallback and the `TypeError` guard instead of relocating them.
- Test shapes (verification omission + re-verified at HEAD): `tests/agent/commands/test_agent_cmd_session.py` feeds the consumer through a `MagicMock` session (`:45` `s.list_sessions.return_value = list_return or []`, fixture kwarg `list_return: list | None` at `:39`); eight dict rows in seven blocks at `:201-208`, `:237-244`, `:254-261`, `:271-281`, `:288-296` (roundtrip, the only block with `message_count`), `:464-471` (two rows), `:492-494`; the truncation test asserts `"X" * 29 + "..." in out` (`:497-499`) and the roundtrip test reads the printed id back (`:298-305`) - all assertions stay, only fixture values change. `tests/agent/test_agent_session.py` dict-index assertions: `TestSetTitle` `:494`, `:513`, `:523` and `TestListSessions` `:579` (`"session_id" in rows[0]`), `:595`, `:600-607`; its `FakeDB`/`_FakeSQLiteHelper` fakes produce column-indexable row objects consumed inside the producer (after `sessrev003` inside `agent.session_store_repo`), so the row-factory constraint is satisfied without rewriting the fakes. `assert rows == []` (`:596`) survives unchanged.
- Docs: `docs/23_agent/agent_12_reference-api.md:182` (AgentSession Primary API line) does not list `list_sessions()` (verification correction - it lists `start()`, `save()`, `save_diagnostic()`, `fetch_messages()`; the `save_diagnostic` half is removed by `sessrev001`); the generated index `docs/23_agent/agent_14_reference-api-subpackages-generated.md:232` renders `SessionRow`'s own docstring (manifests record class-level signatures, not methods), so with `SessionRow` unchanged no regeneration is expected; the real docs work is the one sentence in `agent_09_01`.
- Baselines (HEAD `e18fd3440`, `pytest --collect-only`): `tests/agent/test_agent_session.py` 68 (67 after `sessrev001`), `tests/agent/commands/test_agent_cmd_session.py` 84, `tests/agent` 5746; re-captured at execution time. `uv run ruff check scripts/agent` and `uv run mypy scripts/agent` green at HEAD.

## Problem
- The untyped dict crosses the persistence-to-UI boundary: the consumer coerces values the producer already typed (silently accepting wrong types), raises `TypeError` for a database-shape problem from a command handler, and hides missing keys behind `.get(key, default)` - so a renamed column becomes a silently empty field in the table the user reads.

## Reason for Change
- `sessrev003` (Frozen) moves the `SELECT` to the statement owner; typing the boundary now means the row shape and its SQL change in one place, and the command handler formats instead of validates.

## Implementation Intent
- The persistence boundary returns `SessionRow` values built where the rows are read (the facade, which is also the layer that knows the live session id for the `is_current` comparison - `sessrev003`'s Question 2 decision keeps `is_current` injection on the facade); `/session list` keeps the display formatting (truncation, table rows, "No sessions found") and stops validating field types. `SessionRow` stays the single vocabulary for "one listed session" and stays frozen.

## Requirements
- `REQ-001`: `AgentSession.list_sessions(self, limit: int = 20) -> list[SessionRow]` in `scripts/agent/session.py`: for each raw row returned by the `sessrev003` owner's `list_sessions(limit)`, construct `SessionRow(session_id=r["session_id"], title=r["title"], created_at=r["created_at"], is_current=r["session_id"] == self.session_id, message_count=r["message_count"])`; `created_at` passes through with no `None` fallback (DDL is `NOT NULL`, REQ-003); the `is_current` comparison stays in the facade; the docstring states the return contract; the `agent.services.models` import line gains `SessionRow`. No field-table or validation helper is added (Issue AI Implementation Instruction: "Do not widen the DTO or add validation helpers").
- `REQ-002`: `cmd_session.py`'s `_session_list` consumes the returned `SessionRow` values directly: the conversion loop (`:119-134`), the `raise TypeError` guard (`:121-125`), the `.get(...)` defaults, and the `int(...)`/`bool(...)` coercions (`:131-132`) are deleted; the formatting loop (`:136-149`) and `write_table` call (`:150-155`) keep their HEAD logic byte-identical apart from iterating the returned list instead of a rebuilt one; the no-data path (`:116-118`), limit parsing (`:108-114`), and the `SESSION_TITLE_DISPLAY_MAX_CHARS`/`SESSION_TITLE_TRUNCATE_AT` truncation (`:138-143`) stay (Issue Required Changes bullet 3, Testing Expectations bullet 1, AI Implementation Instruction: "Preserve `/session list` output byte-for-byte, and preserve the 'No sessions found' path"). `except (ValueError, TypeError)` at `:72` (unrelated path) is untouched.
- `REQ-003`: the `created_at` representation is decided from the schema, not per row: `scripts/db/schema_sql.py:85-90` declares `created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))`, so `SessionRow.created_at: str` is kept and both the consumer's `None`-to-`""` default and its `TypeError` guard are deleted, not relocated (Issue Constraint bullet 1, Unresolved Question, verification recommendation).
- `REQ-004`: `SessionRow` (`scripts/agent/services/models.py:418-427`) stays frozen with the same five fields and no display-only field; the maintenance-layer `SessionRow` in `scripts/db/models.py:62` (exported at `scripts/db/__init__.py:45`) is a distinct type that is not merged, imported, or referenced from the agent path - the only `SessionRow` import in the changed files comes from `agent.services.models` (`scripts/agent/commands/cmd_session.py:47` today, `session.py`'s extended models import).
- `REQ-005`: tests: `tests/agent/commands/test_agent_cmd_session.py` - the eight fixture rows in the seven blocks (`:201`, `:237`, `:254`, `:271`, `:288`, `:464` two rows, `:492`) become `SessionRow(...)` constructions (blocks that today omit `message_count` gain `message_count=0`; the roundtrip block keeps `message_count=3`), the fixture kwarg `list_return: list | None` (`:39`) is typed `list[SessionRow] | None`, and a `SessionRow` import from `agent.services.models` is added; every assertion (including the roundtrip printed-id read-back `:298-305` and the truncation assertions `:497-499`) stays byte-identical. `tests/agent/test_agent_session.py` - the `list_sessions()` dict-index assertions (`TestSetTitle` `:494`, `:513`, `:523`; `TestListSessions` `:579`, `:595`, `:600-607`) become attribute access (`r.title`, `r.session_id`, `r.is_current`, `r.message_count`; `:579` becomes an attribute-presence check such as `rows[0].session_id is not None`); fakes are not rewritten (Issue Constraint bullet 3; the row-factory fake is consumed inside the owner, which produces `SessionRow` before the test sees it).
- `REQ-006`: `docs/23_agent/agent_09_01_data-layer-session-db.md` gains one sentence stating the boundary rule - the persistence layer returns the `SessionRow` DTO and command handlers format it without re-validating field types; no field table (Issue Documentation Impact as corrected by verification: `agent_12` does not list `list_sessions()` and is not edited; `agent_13`/`agent_14` regenerate only if `tools/generate_reference_table.py --check` reports drift - `SessionRow` is unchanged, so a no-op is expected and reported).
- `REQ-007`: the completion report records: the `created_at` decision and its DDL evidence, the fixture census (8 rows / 7 blocks + the `list_return` annotation), the single-production-consumer confirmation (`scripts/agent/commands/cmd_session.py:115` only), and the two-`SessionRow`-types collision guard result.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/session.py` | Modify: `list_sessions()` returns `list[SessionRow]` constructed at the boundary with facade-injected `is_current`; extend the models import; update the docstring | The boundary must emit the DTO the generated index already documents | REQ-001, REQ-003 | `scripts/agent/session.py:20`, `:361-383` (after `sessrev003`: delegation + DTO construction) | `tests/agent/test_agent_session.py` | Pending |
| `scripts/agent/commands/cmd_session.py` | Modify: delete the conversion loop, coercions, and `TypeError` guard from `_session_list`; format the returned DTOs directly | The consumer must format, not validate | REQ-002 | `scripts/agent/commands/cmd_session.py:115-155` | `tests/agent/commands/test_agent_cmd_session.py` | Pending |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify: 8 fixture rows across 7 blocks become `SessionRow(...)`; type `list_return`; add the import | Fixtures must match the new boundary type; assertions unchanged | REQ-005 | `tests/agent/commands/test_agent_cmd_session.py:39`, `:45`, `:201`, `:237`, `:254`, `:271`, `:288`, `:464`, `:492` | itself | Pending |
| `tests/agent/test_agent_session.py` | Modify: `list_sessions()` assertions move from dict indexing to attribute access | The boundary type changes; the Issue pins this move | REQ-005 | `tests/agent/test_agent_session.py:494`, `:513`, `:523`, `:577-607` | itself | Pending |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify: one boundary-rule sentence (persistence returns the DTO, commands format it) | Issue Documentation Impact | REQ-006 | `docs/23_agent/agent_09_01_data-layer-session-db.md:27-96` (session-table prose - insertion point) | docs gates | Pending |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/models.py` | `:418-427` `SessionRow` definition - stays frozen and unchanged; the Plan must not widen it | REQ-004 |
| `scripts/db/models.py` | `:62` the distinct maintenance-layer `SessionRow` (exported at `scripts/db/__init__.py:45`) - must stay unmerged and unreferenced from the agent path | REQ-004, AC-6 |
| `scripts/db/schema_sql.py` | `:85-90` the `created_at TEXT NOT NULL DEFAULT ...` DDL - the evidence for the pass-through decision | REQ-003 |
| `plans/20261215-185245_sessrev003_extract-sessions-table-sql.md` | The declared predecessor: its `session_store_repo.list_sessions()` raw-row shape (`session_id`, `created_at`, `title`, `message_count`) is the input this Plan maps into `SessionRow` | REQ-001, Dependencies |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | `:232` renders `SessionRow`'s docstring; confirms the generated index changes only if `SessionRow` changes | REQ-006 |
| `docs/23_agent/agent_12_reference-api.md` | `:182` Primary API line - verification corrected that it does not list `list_sessions()`; read to confirm no edit is needed (its `save_diagnostic` half is `sessrev001`'s row) | REQ-006 |
| `scripts/agent/commands/session_title.py` | `:19` `SESSION_TITLE_TRUNCATE_AT` and the display cap the formatting loop keeps using | REQ-002 |

## Acceptance Criteria
- AC-1 (REQ-001): `rg -n "def list_sessions" scripts/agent/session.py` shows `-> list[SessionRow]`; `rg -n "from agent.services.models import" scripts/agent/session.py` includes `SessionRow`; `uv run mypy scripts/agent` is clean with no `Any`-typed boundary on this path (no `list[dict]` return remains for `list_sessions`).
- AC-2 (REQ-002): inside `_session_list`, `rg -n "\.get\(|int\(r\.|bool\(r\.|raise TypeError" scripts/agent/commands/cmd_session.py` reports no match (the `except (ValueError, TypeError)` at `:72` remains, it is not a `raise`); the truncation constants still appear in the formatting loop.
- AC-3 (REQ-003): no `None`-to-`""` `created_at` fallback exists in the agent path (`rg -n 'created_at.*""' scripts/agent/commands/cmd_session.py` reports no match); `SessionRow.created_at` remains `str` (diff review of `services/models.py`: byte-identical).
- AC-4 (REQ-005): `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q` collects 84 and passes with byte-identical assertions (only fixture values and the fixture annotation changed); `uv run pytest tests/agent/test_agent_session.py -q` collects its execution-time baseline (67 after `sessrev001`/`sessrev003`) and passes; the roundtrip read-back and truncation tests pass unchanged.
- AC-5 (REQ-004): `rg -n "SessionRow" scripts/agent/` shows imports from `agent.services.models` only (`cmd_session.py`, `session.py`); nothing in the diff imports `db.models.SessionRow` or the `db` package's `SessionRow` re-export.
- AC-6 (REQ-006): `agent_09_01` contains the one boundary sentence and no field table; `agent_12` and `agent_14` are absent from the diff unless `uv run python tools/generate_reference_table.py --check` reports drift (expected no-op; the check result is recorded); `uv run python tools/check_docs_quality.py` green.
- AC-7 (REQ-007, all): `uv run pytest tests/agent -q` and full `uv run pytest` pass at execution-time baselines (no test-count delta), `uv run ruff check scripts/agent` green, `uv run python tools/run_validation_gates.py --full` green; the completion report contains the `created_at` decision, fixture census, census of production consumers, and collision guard result.

## Tests
- No new or deleted tests: the Plan changes fixture types and assertion style, keeping every count. Expected collections at execution time (after `sessrev013`, `sessrev009`, `sessrev010`, `sessrev011`, `sessrev001`, `sessrev002`, `sessrev003` land): `test_agent_session.py` 67 (`sessrev001` -2+1, `sessrev003` +0), `test_agent_cmd_session.py` 84, plus the new `test_session_store_repo.py` from `sessrev003` (>= 8) in the whole-suite count; re-captured at execution time with `uv run pytest <file> -q --collect-only` (`grep -c` undercounts parameterized tests - `test_agent_cmd_session.py` has the `test_list_rejects_invalid_limit` parametr trio).
- Behavior locks (must pass byte-identical): the eight `/session list` tests in `test_agent_cmd_session.py` (`:195` no-data, `:201` shows sessions, `:216`/`:222`/`:229` limit handling, `:237` generating marker, `:254`/`:271` no-title cases, `:288` roundtrip load+delete read-back, `:464` per-session pending, `:492` display truncation at 29+`...`), `TestSetTitle`'s storage pins (`:494-527`), `TestListSessions` (`:575-607`).
- Whole suite: `uv run pytest tests/agent -q`, then full `uv run pytest`.
- Static: `uv run ruff check scripts/agent`, `uv run mypy scripts/agent` (Testing Expectations bullet 3: no new `Any` leak on this path).

## Documentation Impact
Required, one file. `docs/23_agent/agent_09_01_data-layer-session-db.md` gains one sentence stating the boundary rule (the persistence layer returns the `SessionRow` DTO; command handlers format it without re-validating types) - no field table (Issue Documentation Impact). Verification correction applied: `docs/23_agent/agent_12_reference-api.md` does not list `list_sessions()` (`:182` lists other methods) and is not edited; the generated index `agent_14:232` renders `SessionRow`'s unchanged docstring, so regeneration is expected to be a no-op - the gate step runs `tools/generate_reference_table.py --check` and regenerates with `--manifests` only on drift, recording the result. (Any regeneration would also touch `agent_13`; both are tool-owned.)

## Assumptions
- Owner-confirmed decision (Issue Needs-confirmation, per the batch recommendation policy): `created_at` keeps the `str` representation. Evidence: the sessions DDL at `scripts/db/schema_sql.py:85-90` is `TEXT NOT NULL DEFAULT (strftime(...))`, so a `NULL created_at` is not producible under the current schema; `str | None` would invent a state the schema forbids and push the nullability into every consumer. The producer passes the value through; both consumer-side fallbacks are deleted rather than relocated.
- Layering over `sessrev003`'s pinned contract: 003's AC-2 pins `list_sessions()` returning `list[dict]` because 003 must not change behavior while moving statements; this Plan is the designated follow-up that changes exactly that return type (Issue Dependencies and Required Changes bullet 1). 003's Question 2 decision ("the owner returns raw rows and the facade injects `is_current`") is kept: the DTO is constructed in the facade, which is also the layer the Issue's Implementation Intent names for the `is_current` comparison. The alternative (owner returns `SessionRow` with a passed-in current id) was rejected because it moves an identity rule into the repository, against `sessrev003` Constraint bullet 2 and its REQ-002.
- The four fixture blocks that omit `message_count` (`:201`, `:237`, `:254`, `:271`, `:464`, `:492`) gain `message_count=0` in their `SessionRow(...)` form; the formatting loop reads the value today via `int(r.get("message_count", 0))`, so `0` reproduces the current output exactly - no assertion changes.
- Step 8b overlap judgment (sequencing): `tools/finalize_plan.py --stage post-freeze` reported 5 overlaps, all against declared predecessors or non-conflicting rows: `scripts/agent/session.py` (with Frozen `sessrev009` - import-block widening and `SessionTarget` handling, `sessrev001` - facade method deletion, `sessrev003` - delegation bodies and moved definitions; 004 edits only the `list_sessions()` return mapping and the models-import line - declared order 009 -> 001 -> 003 -> 004); `scripts/agent/commands/cmd_session.py` (with 003's import-site edit at `:380` - 004 edits `_session_list` `:115-155`, different rows); `tests/agent/test_agent_session.py` (with 013 fixture swaps, 009 import split, 001 test-class deletion, 003 patch-target swaps - 004 edits assertion lines only); `tests/agent/commands/test_agent_cmd_session.py` (with 009 import split, 011 title-call rewrites, 003 patch-target swap - 004 edits fixture blocks and the `list_return` annotation); `docs/23_agent/agent_09_01_data-layer-session-db.md` (with 002's accounting prose and 003's repository-layer prose - three distinct sentences in the same section). All are sequencing, not design conflicts; each lands in its own commit in the declared order.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `generate_reference_table.py --check` reports drift after `session.py`'s models-import edit (manifests record class-level signatures; `list_sessions` is a method, so a no-op is expected) | Check output at execution time | Gate step runs `--check`; regenerate with `--manifests` only on drift and report the changed rows | False |
| UNK-02 | The exact attribute-presence replacement for `tests/agent/test_agent_session.py:579` (`assert "session_id" in rows[0]`) | Style choice, no pinned contract | Use `rows[0].session_id is not None` (or equivalent attribute check) at implementation; report the chosen form | False |
| UNK-03 | Whether deployed databases contain `created_at` values written before the `NOT NULL` DDL existed | Deployed DB rows are not inspectable from the repo | The DDL has been the schema since `schema_sql.py` unification; if an execution-time migration audit shows legacy NULLs, stop and report before deleting the fallback (the Issue's Constraint bullet 1 exists for exactly this contingency) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/session.py` | Modify | High: return type of list_sessions() changes; the single production consumer must move in the same commit | 3 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_session.py` | Modify | High: consumer-side conversion block deleted; _session_list output must stay byte-identical | 8 | High (94% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low: fixture values and one annotation change; every assertion stays byte-identical | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_session.py` | Modify | Low: dict-index assertions become attribute access; no behavior change | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify | Low: one prose sentence added | 9 | High (100% single author) | not applicable (rsynced) |

## Design

This task is classified as **Path A**. It types one boundary, deletes a consumer-side conversion block, and updates two test files' fixture/assertion style with zero test-count delta and byte-pinned output. Path B was rejected: no module is created or merged, no public method signature changes except the one return annotation the Issue demands, and the DTO already exists unchanged.

**Design decision 1 (produce the DTO in the facade, not the statement owner).**
- **Decision**: `SessionStoreRepository.list_sessions()` keeps returning raw rows (003's frozen contract); `AgentSession.list_sessions()` maps them into `SessionRow` and injects `is_current` from the live session id.
- **Alternatives considered**: owner returns `SessionRow` given `current_session_id` (rejected - moves an identity rule into the repository, against 003's REQ-002 and Constraint bullet 2, and re-edits a just-frozen signature); facade keeps returning dicts and the command builds the DTO (rejected - the Issue's whole Problem is validation at the wrong end).
- **Compatibility impact**: the only production consumer (`scripts/agent/commands/cmd_session.py:115`) is edited in the same commit; no other caller exists (verified census).

**Design decision 2 (`str` `created_at`, no relocated fallback).**
- **Decision**: pass `r["created_at"]` through; delete the `None` fallback and the `TypeError` guard.
- **Alternatives considered**: `created_at: str | None` (rejected - the DDL is `NOT NULL DEFAULT`, so the null state is unproducible and the union would burden every consumer); moving the guard into the producer (rejected - a guard for an unproducible state is dead validation the Issue explicitly stops at: "Do not ... add validation helpers").
- **Compatibility impact**: output identical for every producible row (the truncation/no-title/table pins prove the formatting half is untouched); UNK-03 keeps a legacy-NULL contingency as stop-and-report.

**Design decision 3 (fakes stay, fixtures change).**
- **Decision**: the `SQLiteHelper` row-factory fakes in `test_agent_session.py` are not rewritten (the producer consumes column-indexable rows before `SessionRow` exists); only the `MagicMock` fixture values in the command tests become `SessionRow` instances.
- **Alternatives considered**: making the fakes produce `SessionRow` (rejected - they emulate the DB driver, not the DTO layer, and the Issue's AI instruction anticipates exactly this: if a fake cannot produce DTO-compatible rows, report rather than loosen the annotation - not needed here).
- **Compatibility impact**: zero fake rewrites; 8 fixture row constructions + 1 annotation.

**Consumer scan.** `list_sessions()` consumers: `scripts/agent/commands/cmd_session.py:115` (production, edited here), `test_agent_session.py` (attribute edits), `test_agent_cmd_session.py` (fixture edits). `SessionRow` consumers: `scripts/agent/commands/cmd_session.py:47/:127` (import kept, construction moved to the producer). `db.models.SessionRow` consumers: the maintenance/db layer only (`scripts/db/__init__.py:45` export, `/db` command paths) - untouched and kept distinct (REQ-004). The raw-row dict shape from 003 (`session_id`, `created_at`, `title`, `message_count`) has exactly one consumer: the facade mapper.

**Predictable fallout check.** mypy: the boundary chain is `list[dict]` (owner, 003) -> `list[SessionRow]` (facade) -> attribute access (command); the only `Any` exposure is the dict indexing inside the facade mapper, which is the 003 owner's existing shape, not new leakage (AC-1: no `list[dict]` return annotation remains on the boundary). `agent_13`/`agent_14` unchanged (method-level signatures are not manifest entries; `SessionRow` unchanged). No new module, no manifest class additions (contrast `sessrev003`). No count deltas in any test file. `SESSION_TITLE_DISPLAY_MAX_CHARS` remains exported from `agent.session` (003's decision - only the storage cap moved).

**Architecture analysis.** No import edges change layer: `agent.session -> agent.services.models` already exists (009 widened it to `DeletedRow, SessionTarget`; this Plan adds `SessionRow` to the same line); `agent.commands.cmd_session -> agent.services.models` already exists (`:47`). No new edge is added anywhere, so `PYTHONPATH=scripts uv run lint-imports` is unchanged by construction (reported anyway). The DTO direction stays producer-side (models is below session), matching the import-layer contract.

**Dependency graphing.** Inside the Plan: one commit (mapper + consumer + fixtures/assertions) - the suite must be green at the commit, and a half-move (typed producer, dict fixtures) reddens the command tests; docs sentence second with the gates. Cross-plan: after `sessrev003` (declared); sequencing overlaps with `sessrev013`, `sessrev009`, `sessrev001`, `sessrev002`, `sessrev010`, `sessrev011` on shared rows in `test_agent_session.py`, `test_agent_cmd_session.py`, `cmd_session.py`, `agent_09_01`. `compute_plan_dependency_order.py` re-derives the batch order after all 13 `sessrev` plans freeze. Verified that no file outside the target rows needs an edit (consumer scan).

**Historical analysis.** Churn and bus factor come from `tools/fill_affected_areas.py`, recorded in the `Affected areas` table. The DTO predates this issue (`services/models.py` "Agent-layer-only DTOs" section) but was never wired to the producer - the issue's "it already has" phrasing. `sessrev003` (Frozen) is the deliberate precursor this Plan completes; `cliplc010` (commit `1ea69ed7f`) touched adjacent command contracts but not `list_sessions`.

**Validation quality baseline.** The boundary is today validated only by output-level assertions in the command tests (the roundtrip read-back and truncation pins) and dict-key assertions in `test_agent_session.py`; no test pins the `TypeError` guard itself (grep confirms no `TypeError` assertion in the command tests), so deleting it breaks no assertion. `ruff`/`mypy` green at HEAD.

**Operational dependency inspection.** `deploy/deploy.sh` rsyncs `scripts/` and `docs/`; no config key, no migration, no service restart beyond the standard cycle. Output is byte-identical for producible rows, so no operator-visible change.

**Persisted schema check**: N/A. No table or stored-format change; the `sessions` DDL (`scripts/db/schema_sql.py:85-90`) is untouched and is used only as evidence. The read path (the `SELECT`) is byte-identical.

## Implementation steps
1. **Phase 1: Re-capture baselines, confirm the owner row shape, spot-audit `created_at`**
   - [ ] Re-capture the `## Tests` baselines against the then-current tree (after `sessrev013`, `sessrev009`, `sessrev010`, `sessrev011`, `sessrev001`, `sessrev002`, `sessrev003` land); confirm `sessrev003`'s owner shape (`session_store_repo.list_sessions()` raw-row keys) matches REQ-001's mapper input, and spot-audit one live DB row's `created_at` for UNK-03. (REQ-003 precondition)
2. **Phase 2: Type the producer boundary in `session.py`**
   - [ ] Edit `scripts/agent/session.py`: extend the models import with `SessionRow`, map the owner's raw rows into `SessionRow` with facade-injected `is_current`, `created_at` pass-through, updated docstring, `-> list[SessionRow]`. Run `uv run mypy scripts/agent` - expect `tests/agent/test_agent_session.py` and `tests/agent/commands/test_agent_cmd_session.py` to fail on the type change until phase 3 lands; keep phases 2-3 in one commit. (REQ-001)
   - [ ] Target files edited by this commit: `scripts/agent/session.py`.
3. **Phase 3: Simplify `_session_list` and update both test files**
   - [ ] Edit `scripts/agent/commands/cmd_session.py` `_session_list` (delete conversion loop, guard, coercions) and both test files (fixture `SessionRow(...)` values + annotation + import; attribute-access assertions; `UNK-02` resolved here). Run `uv run pytest tests/agent/commands/test_agent_cmd_session.py tests/agent/test_agent_session.py -q` at their baselines. (REQ-002, REQ-005)
   - [ ] Target files edited by this commit: `scripts/agent/commands/cmd_session.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/test_agent_session.py`.
4. **Phase 4: Add the `agent_09_01` boundary sentence and docs gates**
   - [ ] Add the one boundary sentence to `agent_09_01`. Run `uv run python tools/check_docs_quality.py` and `uv run python tools/generate_reference_table.py --check` (regenerate only on drift, `UNK-01`). (REQ-006)
   - [ ] Target files edited by this commit: `docs/23_agent/agent_09_01_data-layer-session-db.md`.
5. **Phase 5: Run the gates and report the census**
   - [ ] Run the full gate sequence in `## Validation plan`, verify AC-2/AC-5 greps and AC-3/AC-4, confirm `scripts/agent/services/models.py` and `scripts/db/models.py` are absent from the diff, and report the REQ-007 census plus `UNK-01`/`UNK-03` outcomes. (REQ-007)

### Release units
**Unit**: boundary typing with its fixtures | **Phases**: 2, 3 | **Reason**: a typed producer with dict fixtures reddens the command tests; the mapper, consumer, and fixture changes are one atomic behavior-preserving move.
**Unit**: docs and gates | **Phases**: 4, 5 | **Reason**: the sentence describes the boundary the code commit creates; the gate run and census are the completion hand-off.

## Validation plan
| Target | What to Run | Expected Result |
|---|---|---|
| Typed boundary | `rg -n "def list_sessions" scripts/agent/session.py`; `uv run mypy scripts/agent` | `-> list[SessionRow]`; mypy clean, no `list[dict]` return on the path |
| Consumer clean | `rg -n "\.get\(|int\(r\.|bool\(r\.|raise TypeError" scripts/agent/commands/cmd_session.py` (scoped to `_session_list`), `rg -n "SESSION_TITLE_TRUNCATE_AT" scripts/agent/commands/cmd_session.py` | No coercion or `raise TypeError` matches; truncation constants present |
| DTO untouched | `git diff -- scripts/agent/services/models.py scripts/db/models.py scripts/db/__init__.py scripts/db/schema_sql.py` | Empty |
| Collision guard | `rg -rn "db\.models import.*SessionRow\|from db import.*SessionRow" scripts/agent/ tests/agent/` | No match (the two `SessionRow` types stay distinct) |
| Command suite | `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q` | 84 collected (re-captured), all pass, assertions byte-identical |
| Facade suite | `uv run pytest tests/agent/test_agent_session.py -q` | Execution-time baseline (67 after `sessrev001`/`sessrev003`), all pass |
| Static gates | `uv run ruff check scripts/agent`, `uv run mypy scripts/agent`, `uv run python tools/check_module_size.py` | All green |
| Docs | `uv run python tools/check_docs_quality.py`, `uv run python tools/generate_reference_table.py --check` | Green; regeneration only on drift (`UNK-01`) |
| Whole batch | `uv run pytest tests/agent -q` then full `uv run pytest`, `uv run python tools/run_validation_gates.py --full` | Execution-time baselines, all green, no test-count delta |

## Risks
- **Risk**: a legacy deployed row has a `NULL created_at` (pre-`NOT NULL` schema), turning the deleted fallback into an operator-visible crash. **Mitigation**: step 1's spot audit (UNK-03) and the stop-and-report rule; the DDL default has been in `schema_sql.py` since the init unification, and `test_list_shows_no_title_when_title_is_none`-style row formatting is exercised with every producible value.
- **Risk**: fixture edits accidentally change output (e.g. wrong `message_count` for blocks that used the `int(r.get(..., 0))` default). **Mitigation**: the added `message_count=0` reproduces the old default exactly; every assertion stays byte-identical, including the roundtrip read-back and truncation pins (AC-4).
- **Risk**: mypy flags `Any` from the owner's dict rows at the facade mapper, read as "new Any leak". **Mitigation**: the boundary annotations stay typed end to end; the dict indexing is confined to the mapper (003's existing owner shape), and AC-1 checks the return annotations, not the mapper internals. If the team prefers, the mapper can annotate the row dict as `dict[str, object]` - a style choice, reported.
- **Residual**: `UNK-01`/`UNK-02` are reported choices; no open owner question remains.

## Execution Status
**Status**: Completed

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-capture baselines, confirm the owner row shape, spot-audit `created_at` | Completed | 2026-12-15T21:56:06Z | 2026-12-17 | Baselines 68/85 (Plan quotes 67/84 stale); owner raw-row shape confirmed; UNK-03 audit: production session.sqlite 1 row, 0 NULL created_at |
| 2 | Type the producer boundary in `session.py` | Completed | 2026-12-15T21:56:06Z | 2026-12-17 | REQ-001, REQ-003, REQ-004; AC-1, AC-3 |
| 3 | Simplify `_session_list` and update both test files | Completed | 2026-12-15T21:56:06Z | 2026-12-17 | Deviation: cmd_session.py:47 SessionRow import deleted (unused after construction moved producer-side, ruff F401); AC-5 holds - no db-layer SessionRow in scripts/agent |
| 4 | Add the `agent_09_01` boundary sentence and docs gates | Completed | 2026-12-15T21:56:06Z | 2026-12-17 | REQ-006; AC-6; UNK-01 |
| 5 | Run the gates and report the census | Completed | 2026-12-15T21:56:06Z | 2026-12-17 | REQ-007 report: created_at stays str (schema_sql.py NOT NULL DEFAULT + 0 legacy NULLs); fixture census 8 rows / 7 blocks + list_return annotation; single production consumer cmd_session.py:115 confirmed; collision guard clean; UNK-02 form rows[0].session_id is not None; UNK-01 no drift (no regeneration) |

### Blocker Log
| Date | Blocker | Impact | Resolution / Status |
|---|---|---|---|
| - | None recorded | - | - |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| Follow-up: none - the Needs-confirmation question was resolved by adversarial verification with DDL evidence (keep `str`, delete both fallbacks) | 5 | Issue candidate | Not created - resolved | — | — |
| implementations/20261216-065325_01_scripts_agent_session.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261216-065325_02_scripts_agent_commands_cmd_session.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261216-065325_03_tests_agent_commands_test_agent_cmd_session.py.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261216-065325_04_tests_agent_test_agent_session.py.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261216-065325_05_docs_23_agent_agent_09_01_data-layer-session-db.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-111828_sessrev004_type-list-sessions-rows.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-190403
- **Evidence revision**: e18fd344008ca18b8eae989dfe809b1ca66fe823 - the 40-hex HEAD at which the evidence was verified
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/commands/cmd_session.py`, `tests/agent/test_agent_session.py`, `tests/agent/commands/test_agent_cmd_session.py`, `docs/23_agent/agent_09_01_data-layer-session-db.md`
- **Source verification**: the Issue's `## Adversarial Verification (2026-12-15)` confirmed the producer/consumer split and the single production caller, surfaced the `db/models.py` `SessionRow` name collision, resolved the `created_at` question from the `NOT NULL` DDL (`scripts/db/schema_sql.py:85-90`), pinned the command-test fixture shapes (dict `return_value` at `tests/agent/commands/test_agent_cmd_session.py:45`, roundtrip `:285-306`), and corrected the doc scope (`agent_12` does not list `list_sessions()`; the only generated hit is `agent_14:232`)

- Finding: the `list_sessions()` boundary carries an untyped dict that the command handler re-validates with coercions and a `TypeError` guard, so column-shape mistakes surface as handler errors or silently empty table cells - fixed by producing the already-existing frozen `SessionRow` at the facade boundary (raw rows from `sessrev003`'s statement owner, facade-injected `is_current`) and reducing the command to formatting.
- Evidence: `scripts/agent/session.py:20`, `:361-383`, `scripts/agent/commands/cmd_session.py:47`, `:115-155`, `scripts/agent/services/models.py:418-427`, `scripts/db/models.py:62`, `scripts/db/__init__.py:45`, `scripts/db/schema_sql.py:85-90`, `tests/agent/test_agent_session.py:494-527`, `:575-607`, `tests/agent/commands/test_agent_cmd_session.py:39`, `:45`, `:201-306`, `:464-499`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md:232`, `docs/23_agent/agent_12_reference-api.md:182`, `plans/20261215-185245_sessrev003_extract-sessions-table-sql.md`; collected-count baselines recorded in `## Tests`
- Related done work: `plans/20261215-185245_sessrev003_extract-sessions-table-sql.md` (declared predecessor providing the raw-row owner).
- Related open issues: none - this Plan is the typed consumer of `sessrev003`'s owner; no other open Plan targets `list_sessions()`.

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes bullet 1 and Intent | `scripts/agent/session.py` | 2 | AC-1 | Typed boundary row | Explicit in issue |
| REQ-002 | Issue Required Changes bullet 2, AC bullets 2 and 4 | `scripts/agent/commands/cmd_session.py` | 3 | AC-2, AC-4 | Consumer clean row | Explicit in issue |
| REQ-003 | Issue Constraint bullet 1 and Unresolved Question, resolved by verification's DDL evidence | `scripts/agent/session.py` | 1, 2 | AC-3 | DTO untouched row | Confirmed by repository evidence |
| REQ-004 | Issue Constraint bullet 2; verification's name-collision omission | `scripts/agent/session.py`, `scripts/agent/commands/cmd_session.py` (import choice) | 2, 3 | AC-5 | Collision guard row | Derived from confirmed evidence |
| REQ-005 | Issue Required Changes bullet 4 and Testing Expectations bullets 1-2; verification's fixture-shape omission | `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/test_agent_session.py` | 3 | AC-4 | Command/facade suite rows | Explicit in issue |
| REQ-006 | Issue Documentation Impact as corrected by verification | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 4 | AC-6 | Docs validation row | Explicit in issue |
| REQ-007 | Issue AI Implementation Instruction (report, not loosen) and Consumer census | N/A: report step | 1, 5 | AC-7 | Completion report | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261216-065325 -->
