## Goal
- Give `SessionMessageRepository` one private row-building step - role validation, content normalization, and `(session_id, role, content, tool_calls_json, tool_call_id)` construction - used by `save()`, `save_many()`, `replace_messages()`, and `save_phase_grouped()`, so every entry point accounts for a skipped invalid-role row the same way (counter plus warning), with `save_phase_grouped()`'s silent skip closed by a failing-first test, and the default-role rule stated once in a docstring.

## Priority
Medium

## Scope
- **In-Scope**: extracting the shared validation/row-construction step inside `scripts/agent/session_message_repo.py` (covering only the four named entry points); adding skipped-row accounting (counter plus aggregate warning, computed before opening the DB connection) to `save_phase_grouped()` (`:390-427`); stating the default-role rule in the helper's docstring; adding one test to `tests/agent/test_session_message_repo.py` (a `save_phase_grouped()` group with one invalid role asserts counter + warning + returned row count); stating the skipped-row accounting rule and the default-role rule as repository behavior in `docs/23_agent/agent_09_01_data-layer-session-db.md`.
- **Out-of-Scope**: `TurnPersistence._validate_phase_group` (`scripts/agent/turn_persistence.py:130-146`) - read-only boundary verification (Issue Out-of-Scope); the duplicate `user` default at `scripts/agent/turn_persistence.py:233` (verification: boundary side, stays); `MessageRoleConfig` and the valid-role set definition; `strict_mode` configuration and the per-entry-point strict-raise semantics; `restore_session_image()` (`:284-337`), which writes trusted rows with explicit ids through `_INSERT_MESSAGE_SQL_WITH_IDS` with no role validation - the shared helper must not cover it (verification omitted-facts row); `replace_messages()`'s `_memory_injected` / `_ephemeral` filter semantics (filter itself unchanged).
- **Dependencies**: one ordering dependency on an already Frozen Plan, recorded as the `Depends on` bullet below; no dependency on a non-Frozen plan.
  - **Depends on**: `plans/20261215-180605_sessrev013_build-session-test-schemas.md` | shared target row | `tests/agent/test_session_message_repo.py`: `sessrev013` replaces this file's `_SCHEMA_SQL` literal and its `_FakeSQLiteHelper` definition (the `_guard`/`fail_next` fault-injection fake) with imports from the shared fixture module; this Plan adds a test class that consumes the same fixtures. Landing after `sessrev013` keeps the fixture migration and the new accounting test in separate, independently revertable commits.

## Background
- The four variants at HEAD (verification confirmed, `scripts/agent/session_message_repo.py`): `save()` (`:74-112`) - invalid role increments `stat_skipped_invalid_role`, logs `Invalid role %r; message not saved`, raises `Cannot save message with invalid role {role!r} (strict mode)` under strict mode, returns 0/1; `save_many()` (`:114-166`) - `invalid_count = sum(...)` over the group, one aggregate warning `Persistence skipped: %d messages had invalid roles`, counter add, no raise on invalid role, `executemany`, returns `len(rows)`; `replace_messages()` (`:168-216`) - `role = msg.get("role", "user")`, strict raise with `Cannot replace messages with invalid role {role!r} (strict mode)` wording, per-row warning `replace_messages: skipping invalid role %r`, then a separate uncounted `continue` for `_memory_injected` / `_ephemeral`, DELETE + `executemany` + `UPDATE sessions`, returns boundary or `None` when nothing persists; `save_phase_grouped()` (`:390-427`) - filters invalid roles in the comprehension with no counter and no log (docstring says "Invalid roles are skipped"), `begin_immediate` all-or-none transaction, returns `len(rows)`. All four build the 5-tuple inline with identical `content if content is not None else ""` normalization and `_tool_calls_json` (`:42`).
- Dependency wording stale, plan closed: `plans/done/20261126-211240_cliplc010_strict-turn-persistence.md` is implemented (commit `1ea69ed7f`, 10 procedures in `implementations/done/20261127-103439_*`). Decision D2 (non-strict skip-and-warn for non-turn callers) and D3 (inserted-row counts) are live; the `TurnPersistence._validate_phase_group` pre-check (`scripts/agent/turn_persistence.py:130-146`) rejects invalid-role groups before dispatch, so turn-path callers cannot reach `save_phase_grouped()`'s silent skip (verification: only non-turn callers can).
- Unresolved Question 1 evidence: the silent skip is documented nowhere (`agent_04_01` has no `save_phase_grouped` invalid-role sentence; cliplc010 AC-005 covers only the all-or-none transaction). Recommendation carried into this Plan: treat it as an oversight - report (counter plus warning), do not raise (raising would break D2's pinned contract at `tests/agent/test_session_message_repo.py:260-307`).
- Unresolved Question 2 evidence: `LLMMessage` requires `role` (`scripts/shared/types.py:19-20`), `scripts/agent/history.py` reads `m["role"]` directly, and `fetch_messages()` always sets `role`, so `replace_messages()`'s `user` default is defensive only; the same default is duplicated at the boundary (`scripts/agent/turn_persistence.py:233`, out of scope).
- Pinned tests (verification + read at HEAD): `test_save_increments_invalid_role_counter` (`tests/agent/test_session_message_repo.py:266`), `test_save_many_increments_invalid_role_counter` (`:277`), strict-mode raise trio (`:290-307`), `test_non_strict_mode_does_not_raise` (`:303-307`), the `replace_messages` `None` contract (`~:626-660`), `test_all_invalid_roles_returns_without_write` (`:1014-1018` - patches `agent.session_message_repo.SQLiteHelper` and asserts no connection opened), the all-or-none and error-propagation tests (`:1020-1041`), and `TestInsertedRowCounts` (`:1042-1099`). No test pins `save_phase_grouped()`'s counters staying flat or the absence of its log, so adding accounting breaks no assertion - but the no-connection property and all-or-none tests must keep passing, so filtering and counting must happen before opening the connection.

## Problem
- Four entry points express one rule four ways; a `save_phase_grouped()` write from a non-turn caller drops invalid-role rows with a flat counter and no log, making a dropped row indistinguishable from a legitimately smaller group, and the `user` default-role rule exists in exactly one entry point while three others assume it away.

## Reason for Change
- cliplc010 made inserted-row counts part of the persistence contract; the skipped-row account is the other half and is currently inconsistent. Unifying now prevents a fifth entry point from copying one of the four variants.

## Implementation Intent
- One private step owns role validation, content normalization, `tool_calls_json` conversion, and insert-tuple construction for the four entry points, returning the rows to write plus the invalid-role skip account. Each entry point keeps its own transaction shape, strict-mode decision and wording, return contract, and log wording; the shared step centralizes only construction and counting. `stat_skipped_invalid_role` becomes the single skipped-row account for every entry point; `_memory_injected` / `_ephemeral` skips stay uncounted and entry-point specific.

## Requirements
- `REQ-001`: `scripts/agent/session_message_repo.py` gains one private helper (working name `_build_message_rows(session_id, entries, *, log_context)`, exact name at implementation) that validates each entry's role against `self._valid_roles`, normalizes `content` (`None` to `""`), converts `tool_calls` via `_tool_calls_json`, and returns `(rows: list[tuple], invalid_roles: tuple[str, ...])`; no public entry point (`save()`, `save_many()`, `replace_messages()`, `save_phase_grouped()`) builds the insert tuple inline afterwards (Issue AC bullet 1). `restore_session_image()` (`:284-337`) is not converted (verification: trusted rows with explicit ids, different SQL variant, no role validation).
- `REQ-002`: each entry point applies its own decision on `invalid_roles` with its current wording unchanged: `save()` - counter + `Invalid role %r; message not saved` log, or strict-mode raise `Cannot save message with invalid role {role!r} (strict mode)`; `save_many()` - counter + `Persistence skipped: %d messages had invalid roles` aggregate warning (no raise); `replace_messages()` - counter + per-row `replace_messages: skipping invalid role %r` warning, or strict-mode raise `Cannot replace messages with invalid role {role!r} (strict mode)`; `save_phase_grouped()` - counter + the same aggregate warning shape as `save_many()`. Every role rejected by any entry point increments `stat_skipped_invalid_role` and produces a log line (Issue AC bullet 2); cliplc010 D2's non-strict skip-and-warn contract and the strict-mode raise wordings are byte-identical in behavior (Constraints bullets 1 and 3).
- `REQ-003`: `save_phase_grouped()` filters, counts, and warns before opening the DB connection, keeping `test_all_invalid_roles_returns_without_write`'s no-connection property (`tests/agent/test_session_message_repo.py:1014-1018`) and its single `begin_immediate` all-or-none transaction (`:1020-1041`, cliplc010 AC-005, Constraint bullet 2).
- `REQ-004`: the `_memory_injected` / `_ephemeral` filter stays in `replace_messages()`, entry-point specific and uncounted: the helper never filters on those keys and `stat_skipped_invalid_role` never counts them (verification omitted-facts row). Order consequence recorded: `replace_messages()` applies the ephemeral/memory-injected filter first (uncounted), then the shared role validation, so a row carrying both an invalid role and `_ephemeral` changes from "counted and warned" to "uncounted silent skip" - the row's skip outcome is unchanged (still not written), only its accounting reason; the Issue's Constraint pins the filter behavior (which rows are skipped), not the accounting of the pathological overlap, and the overlap cannot occur for valid-role messages.
- `REQ-005`: the default-role rule is decided and stated: the `user` default stays confined to `replace_messages()` (the only dict-shaped entry point; `LLMMessage` requires `role` per `scripts/shared/types.py:19-20`, and `history.py` / `fetch_messages()` already assume `role` is present), the other three entry points take `role` positionally and apply no default; the helper's docstring states this rule and that `stat_skipped_invalid_role` counts invalid-role skips only (Issue Required Changes bullet 3, AC bullet 4; verification's Unresolved Question 2 resolution).
- `REQ-006`: `tests/agent/test_session_message_repo.py` gains exactly one test `test_save_phase_grouped_counts_and_logs_invalid_role`: a group `[("tool", "t", None, "x"), ("bogus", "b", None, None)]` against the existing fake asserts `stat_skipped_invalid_role == 1`, `len(rows written) == 1` via the returned count and the DB rows, and a caplog warning naming the invalid count (same wording shape as `save_many()`); it must fail on the pre-change code (no counter, no log) - landed before the `save_phase_grouped()` change (Issue AI Implementation Instruction: failing test first). The existing 79 tests stay green with no assertion edits.
- `REQ-007`: `docs/23_agent/agent_09_01_data-layer-session-db.md` states, as repository behavior in prose (no per-method table): every entry point accounts for a skipped invalid-role row in `stat_skipped_invalid_role` with a warning, and the repository's default-role rule is confined to the snapshot-replacement path. `scripts/agent/turn_persistence.py` is read-only (Issue Target Areas) and byte-identical in the diff.
- `REQ-008`: the report records: the Question 1 decision (silent skip was an undocumented oversight - now reported, not raised, with the D2 evidence), the Question 2 decision (default role stays entry-point specific), and the REQ-004 accounting consequence for invalid+ephemeral overlap rows.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/session_message_repo.py` | Modify: add the private row-building helper; route `save()`, `save_many()`, `replace_messages()`, `save_phase_grouped()` through it; add counter-plus-warning to `save_phase_grouped()` before its connection opens | The four inline variants of one rule are the finding | REQ-001 to REQ-005 | `scripts/agent/session_message_repo.py:74-112`, `:114-166`, `:168-216`, `:390-427`, `:42` (`_tool_calls_json`), `:23` (`_INSERT_MESSAGE_SQL`) | `tests/agent/test_session_message_repo.py` | Pending |
| `tests/agent/test_session_message_repo.py` | Modify: add `test_save_phase_grouped_counts_and_logs_invalid_role` (failing-first); no edits to the 79 existing tests | Verification confirmed no test pins the silent skip, and the Issue requires the accounting change to land with a failing-first test | REQ-006 | `tests/agent/test_session_message_repo.py:260-307` (counter/strict pins to keep), `:1014-1018` (no-connection property), `:1042-1099` (`TestInsertedRowCounts`) | itself | Pending |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify: prose sentences for the skipped-row accounting rule and the default-role rule | Issue Documentation Impact | REQ-007 | `docs/23_agent/agent_09_01_data-layer-session-db.md:27-96` (messages/diagnostics table behavior prose - insertion point) | docs gates | Pending |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/turn_persistence.py` | `:130-146` (pre-write group validation) and `:233` (boundary-side `user` default) prove the turn path cannot reach the silent skip and stay untouched (Issue Target Areas read-only) | Out-of-Scope, REQ-008 |
| `scripts/shared/types.py` | `:19-20` (`role` always required) is the evidence that the `user` default is defensive only | REQ-005 |
| `scripts/agent/history.py` | reads `m["role"]` directly - confirms the compression path does not depend on the repository default (Unresolved Question 2) | REQ-005 |
| `plans/done/20261126-211240_cliplc010_strict-turn-persistence.md` | decisions D2 (skip-and-warn stays) and D3 (inserted counts) and AC-005 bound what may change | REQ-002, REQ-003, Constraints |
| `scripts/agent/session_message_repo.py` `restore_session_image()` (`:284-337`) | must stay outside the helper's coverage (verification omitted-facts row); read to confirm the helper does not leak into it | REQ-001 |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | verification confirmed it has no `save_phase_grouped` invalid-role sentence; read once to confirm nothing there contradicts the new accounting prose | REQ-008 |

## Acceptance Criteria
- AC-1 (REQ-001): one private helper builds every `session_messages` insert row of the four entry points; `rg -n "_INSERT_MESSAGE_SQL" scripts/agent/session_message_repo.py` shows the SQL constant plus the call sites, and no entry-point body contains an inline 5-tuple construction (`save()`'s single-row call passes through the helper); `restore_session_image()` still uses `_INSERT_MESSAGE_SQL_WITH_IDS` unchanged.
- AC-2 (REQ-002, REQ-003): the new test passes (counter 1, one warning, one written row); the existing counter tests (`:266`, `:277`), strict-raise tests (`:290-307`), `TestInsertedRowCounts` (`:1042-1099`), the no-connection test (`:1014-1018`), and the all-or-none tests (`:1020-1041`) pass byte-identical; `uv run pytest tests/agent/test_session_message_repo.py -q` collects 80 (79 at HEAD + 1; re-captured at execution after `sessrev013`, which changes this file's fixtures but not its test count).
- AC-3 (REQ-004): a diff review shows the ephemeral/memory-injected filter exists only in `replace_messages()`, is uncounted, and the helper contains no `_ephemeral` / `_memory_injected` reference; the REQ-004 accounting consequence is recorded in the helper docstring or module docstring.
- AC-4 (REQ-005): the helper or module docstring states the default-role rule and the counter's single-purpose account (Issue AC bullet 4).
- AC-5 (REQ-007, Documentation Impact): `agent_09_01` states both rules in prose with no per-method table; `git diff -- scripts/agent/turn_persistence.py` is empty; `uv run python tools/check_docs_quality.py` green; `tools/generate_reference_table.py --check` reports no drift (a private helper changes no listed public signature - regeneration expected to be a no-op, reported either way).
- AC-6 (REQ-008): the completion report records the two Question resolutions and the accounting consequence.
- AC-7 (all): `uv run ruff check scripts/agent`, `uv run mypy scripts/agent` (helper fully annotated: `tuple[list[tuple[int, str, str, str | None, str | None]], tuple[str, ...]]` or a named type alias decided at implementation), `uv run pytest tests/agent/test_session_message_repo.py tests/agent/test_turn_persistence.py tests/agent/test_regression_undo_artifact.py -q` (Issue Testing Expectations), then `uv run pytest tests/agent -q` and full `uv run pytest` at execution-time baselines + 1, and `uv run python tools/run_validation_gates.py --full` green.

## Tests
- New (one, failing-first): `test_save_phase_grouped_counts_and_logs_invalid_role` in `tests/agent/test_session_message_repo.py` using the existing `grouped_repo` fixture pattern (`:1020-1041`): asserts `stat_skipped_invalid_role == 1`, a caplog warning naming the invalid count, returned count `1`, and exactly one written row. Written and confirmed failing (counter flat, no log) before the `save_phase_grouped()` change (Issue AI Implementation Instruction).
- Existing suites that must stay green without edits: `tests/agent/test_session_message_repo.py` 79 at HEAD (80 after; re-captured after `sessrev013`'s fixture migration, which adds no tests), `tests/agent/test_turn_persistence.py` 27, `tests/agent/test_regression_undo_artifact.py` 6, `tests/agent/test_llm_turn_runner.py` 63 and `tests/agent/test_tool_round_completion.py` 12 (the `save_phase_grouped()` callers through `TurnPersistence`), `tests/agent/test_history_compression_consistency.py` 18 and `tests/agent/test_undo_db_memory_parity.py` 7 (the `replace_messages()` contract users). Baselines recorded at HEAD `e18fd3440`; re-captured at execution time.
- Whole suite: `uv run pytest tests/agent -q` at execution-time baseline + 1, then full `uv run pytest`.
- Static: `uv run ruff check scripts/agent`, `uv run mypy scripts/agent`.

## Documentation Impact
Required, one file. `docs/23_agent/agent_09_01_data-layer-session-db.md` gains prose stating the skipped-row accounting rule (`stat_skipped_invalid_role` counts every entry point's invalid-role skips, with a warning) and the default-role rule (confined to the snapshot-replacement path), describing the policy without a per-method handling table (Issue Documentation Impact). Generated indexes: the helper is private, so `tools/generate_reference_table.py --check` is expected to report no drift (verification pattern: manifests record public class-level signatures); the gate step runs the check and regenerates with `--manifests` only on drift. `agent_04_01` needs no edit (it documents the turn-persistence boundary, not repository accounting; confirmed during verification).

## Assumptions
- Owner-confirmed decision (Question 1, resolved with evidence per the batch policy): `save_phase_grouped()`'s silent skip is an undocumented oversight - it becomes reported (counter plus warning), not a raise. Evidence: no documentation records it (`agent_04_01` has no such sentence), cliplc010 AC-005 covers only the transaction property, D2 pins non-strict skip-and-warn, and turn-path callers cannot reach it because `TurnPersistence._validate_phase_group` (`scripts/agent/turn_persistence.py:130-146`) rejects the whole group first. The raise alternative was rejected on the pinned D2 contract (`tests/agent/test_session_message_repo.py:260-307`).
- Owner-confirmed decision (Question 2): the `user` default stays entry-point specific (only `replace_messages()`), because `LLMMessage` requires `role` and every producer sets it; extending the default to the other entry points would invent a role for positional callers that today pass `str`.
- REQ-004 order consequence accepted: filtering ephemeral/memory-injected rows before role validation changes only the accounting of rows carrying both an invalid role and `_ephemeral` (uncounted instead of counted, still not written). No production message carries `_ephemeral` with an invalid role (`_ephemeral` is set by the history layer for injected system context, whose role is always valid); no test pins the overlap; the change is recorded in the docstring per Issue Required Changes bullet 4.
- Step 8b overlap judgment (sequencing): `tools/finalize_plan.py --stage post-freeze` is expected to report an overlap with the Frozen `sessrev013` Plan on `tests/agent/test_session_message_repo.py` (013 replaces the `_SCHEMA_SQL` literal and the `_FakeSQLiteHelper` definition; this Plan adds a test class consuming them) - a declared `Depends on` bullet, sequencing not conflict. `scripts/agent/session_message_repo.py` is not targeted by any other Frozen `sessrev` Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The exact helper name, signature, and whether a `MessageRow` type alias improves readability (the four entry points pass 4-tuples or dict-mapped 4-tuples) | Naming choice is an implementation detail; no pinned contract names it | Decide at implementation inside the one helper commit; mypy AC-7 pins the typing quality | False |
| UNK-02 | Whether the `save_phase_grouped()` warning wording should exactly reuse `save_many()`'s `"Persistence skipped: %d messages had invalid roles"` string or a grouped variant | No test pins `save_phase_grouped()`'s (absent) log wording today | Prefer the exact shared wording so one rule reads as one line; report the choice; the new test asserts on a stable substring (`invalid roles`) rather than the whole sentence | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/session_message_repo.py` | Modify | Medium: internal step shared by every message write path | 2 | High (90% single author) | not applicable (rsynced) |
| `tests/agent/test_session_message_repo.py` | Modify | Low: one added test | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify | Low: two prose sentences | 9 | High (100% single author) | not applicable (rsynced) |

## Design

This task is classified as **Path A**. It is a within-class extraction with every public signature, return contract, transaction shape, strict-mode semantics, and log wording pinned by tests; the only behavior delta is `save_phase_grouped()` gaining an account and a log (the finding itself), landed failing-first. Path B was rejected: no module boundaries move, no public API changes, and the two owner questions were already resolved with evidence during adversarial verification.

**Design decision 1 (report, do not raise, for `save_phase_grouped()`'s invalid roles - Question 1).**
- **Decision**: counter plus aggregate warning before the connection opens.
- **Alternatives considered**: raise (rejected - breaks D2's pinned non-strict contract at `tests/agent/test_session_message_repo.py:260-307` and would newly fail non-turn callers whose group validation is the caller's job); leave silent and document the silence (rejected - verification found no documentation or plan decision making the silence intentional, and the Issue's whole Problem is the indistinguishable dropped row).
- **Compatibility impact**: turn-path callers unaffected (pre-validated at `scripts/agent/turn_persistence.py:130-146`); non-turn callers gain a log line and a counter movement no test forbids; the return value is unchanged (already `len(rows)`).

**Design decision 2 (helper covers four entry points, not all row construction).**
- **Decision**: one helper for validation + 5-tuple construction over the 4-tuple entry shape (`role, content, tool_calls, tool_call_id`); `replace_messages()` maps its `LLMMessage` dicts to that shape first (its `user` default stays there); `restore_session_image()` stays untouched.
- **Alternatives considered**: one helper including the dict mapping - rejected (the dict shape with `_memory_injected` / `_ephemeral` flags is entry-point specific per verification, and pulling dict semantics into the shared step would leak the ephemeral rule into `save()` paths); including `restore_session_image()` - rejected (verification: trusted re-inserted rows with explicit ids and no validation are a different contract; forcing validation there would change a restore path).
- **Compatibility impact**: no public signature changes; `_tool_calls_json` and `_INSERT_MESSAGE_SQL` stay as they are.

**Design decision 3 (accounting order in `replace_messages()`).**
- **Decision**: ephemeral/memory-injected filter first (uncounted), then shared role validation.
- **Alternatives considered**: role validation first (current order) - kept for valid ephemeral rows but requires threading the ephemeral flag through the helper, re-opening the leak the Issue forbids; preserving the exact overlap-row accounting was judged not worth the coupling (Assumptions records the consequence).
- **Compatibility impact**: identical written rows in every case; only the accounting of the impossible invalid+ephemeral overlap changes, recorded in the docstring.

**Consumer scan.** `save_phase_grouped()` consumers: `TurnPersistence` (`turn_persistence.py`, pre-validated groups) and its tests (`test_turn_persistence.py` 27, `test_llm_turn_runner.py` 63, `test_tool_round_completion.py` 12). `replace_messages()` consumers: `HistoryManager`/compression paths (`test_history_compression_consistency.py` 18, `test_undo_db_memory_parity.py` 7). `save()`/`save_many()` consumers: the session facade and command paths - all exercise behavior this Plan preserves. `stat_skipped_invalid_role` readers: stats reporting surfaces - the counter gains movements only on paths that today drop rows silently.

**Predictable fallout check.** `scripts/agent/turn_persistence.py` and `scripts/agent/session.py` stay out of the diff; `restore_session_image()` untouched; the `agent_13`/`agent_14` generated indexes list public class-level signatures only (private helper invisible - UNK check at the gate). Baselines: `test_session_message_repo.py` 79, `test_turn_persistence.py` 27, `test_regression_undo_artifact.py` 6, `tests/agent` 5746; re-captured at execution (after `sessrev013`, `sessrev009`, `sessrev010`, `sessrev011`, `sessrev001` land).

**Architecture analysis.** No import changes (helper is a method of `SessionMessageRepository`); no `.importlinter` edge added or removed; `PYTHONPATH=scripts uv run lint-imports` unchanged by construction (reported anyway). Module size: `session_message_repo.py` shrinks slightly (four inline tuple blocks replaced by one helper); headroom printed by `tools/fill_affected_areas.py`.

**Dependency graphing.** Inside the Plan: failing test first (REQ-006), then the helper + four call-site routings + `save_phase_grouped()` accounting in one commit (suite green), doc last. Cross-plan: after `sessrev013` (declared `Depends on` on the shared test file); no other Frozen `sessrev` Plan targets `scripts/agent/session_message_repo.py`. `compute_plan_dependency_order.py` re-derives the batch order after all 13 `sessrev` plans freeze. Verified that no file outside the target rows needs an edit (see the predictable fallout check).

**Historical analysis.** Churn and bus factor come from `tools/fill_affected_areas.py`, recorded in the `Affected areas` table. cliplc010 (`plans/done/20261126-211240_*`, commit `1ea69ed7f`) unified pre-write group validation at the boundary and added inserted-count returns but deliberately left the repository-internal role/tuple duplication (decision D2) - this Plan is the repository-side completion of that work.

**Validation quality baseline.** `save_phase_grouped()`'s invalid-role path has zero accounting coverage today (verification: no test pins counter flatness because none exists); the counter/strict/return pins listed in Background are the behavior locks. `ruff` and `mypy` are green at HEAD; `tests/agent/test_session_message_repo.py` collects 79.

**Operational dependency inspection.** `deploy/deploy.sh` rsyncs `scripts/` and `docs/`; no config key, no migration, no service restart beyond the standard cycle. The counter is in-process state already read by stats surfaces; new movements reflect previously invisible drops.

**Persisted schema check**: N/A. No table or stored format changes; identical rows are written in every path (the `messages` rows and the `/undo` boundary update are byte-identical contracts pinned by `TestInsertedRowCounts` and the `replace_messages` pins). No manifest under `registry/manifests/` names a private helper.

## Implementation steps
1. **Phase 1: Re-capture baselines and confirm the boundary pre-validation**
   - [ ] Re-capture the `## Tests` baselines against the then-current tree (after `sessrev013` and the other landed `sessrev` plans) and confirm `scripts/agent/turn_persistence.py:130-146` still pre-validates turn groups (the REQ-008 fact). (REQ-008)
2. **Phase 2: Add the failing save_phase_grouped() accounting test**
   - [ ] In `tests/agent/test_session_message_repo.py`: add `test_save_phase_grouped_counts_and_logs_invalid_role` and confirm it fails on HEAD code (counter flat, no log); record the failure mode in the commit message. (REQ-006)
   - [ ] Target files edited by this commit: `tests/agent/test_session_message_repo.py`.
3. **Phase 3: Extract the helper, route the four entry points, add the accounting**
   - [ ] In `scripts/agent/session_message_repo.py`: extract the helper and route all four entry points through it, keeping each one's wording, strict behavior, and transaction shape; add the counter-plus-warning to `save_phase_grouped()` before its connection opens; write the default-role and counter-scope sentences into the helper/module docstring (`UNK-01`, `UNK-02` decided here). Run `uv run pytest tests/agent/test_session_message_repo.py -q` (baseline + 1) plus the boundary suites. (REQ-001 to REQ-005)
   - [ ] Target files edited by this commit: `scripts/agent/session_message_repo.py`.
4. **Phase 4: Add the agent_09_01 prose**
   - [ ] Add the two prose sentences to `docs/23_agent/agent_09_01_data-layer-session-db.md`. Run `uv run python tools/check_docs_quality.py` and `uv run python tools/generate_reference_table.py --check`. (REQ-007)
   - [ ] Target files edited by this commit: `docs/23_agent/agent_09_01_data-layer-session-db.md`.
5. **Phase 5: Run the gates and report the Question resolutions**
   - [ ] Run the full gate sequence in `## Validation plan`, confirm AC-3/AC-4 by diff review, confirm `scripts/agent/turn_persistence.py` is absent from the diff, and report the two Question resolutions plus the REQ-004 consequence. (REQ-007, REQ-008, AC-3 to AC-7)

### Release units
**Unit**: failing test + helper extraction + accounting change | **Phases**: 2, 3 | **Reason**: the test defines the new accounting rule, the helper is its mechanism, and the `save_phase_grouped()` change is what turns the test green - splitting them leaves either a red suite or an untested behavior change.

**Unit**: doc prose and gates | **Phases**: 4, 5 | **Reason**: the prose describes the repository behavior the code commit establishes; the gate run and question resolutions are the completion hand-off.

## Validation plan
| Target | What to Run | Expected Result |
|---|---|---|
| Failing-first evidence | `uv run pytest tests/agent/test_session_message_repo.py::TestSavePhaseGroupedAccounting -q` before the code change (class name as landed) | Test fails on HEAD code (counter flat, no log); passes after step 3 |
| Repo suite | `uv run pytest tests/agent/test_session_message_repo.py -q` | Execution-time baseline + 1 (79 at HEAD, 80 after), all pass |
| Boundary and consumer suites | `uv run pytest tests/agent/test_turn_persistence.py tests/agent/test_regression_undo_artifact.py tests/agent/test_llm_turn_runner.py tests/agent/test_tool_round_completion.py tests/agent/test_history_compression_consistency.py tests/agent/test_undo_db_memory_parity.py -q` | Execution-time baselines, all pass, byte-identical |
| No-connection property | `uv run pytest tests/agent/test_session_message_repo.py -k "all_invalid_roles" -q` | Passes (counting happens before the connection opens) |
| Helper coverage | `rg -n "_INSERT_MESSAGE_SQL" scripts/agent/session_message_repo.py`; diff review | Four entry points build rows via the helper; `restore_session_image()` unchanged on `_INSERT_MESSAGE_SQL_WITH_IDS` |
| Static gates | `uv run ruff check scripts/agent`, `uv run mypy scripts/agent`, `uv run python tools/check_module_size.py` | All green |
| Docs | `uv run python tools/check_docs_quality.py`, `uv run python tools/generate_reference_table.py --check` | Gates green; regeneration only on reported drift |
| Untouchable paths | `git diff -- scripts/agent/turn_persistence.py scripts/agent/session.py` | Empty |
| Whole batch | `uv run pytest tests/agent -q` then full `uv run pytest`, `uv run python tools/run_validation_gates.py --full` | Execution-time baselines, all green |

## Risks
- **Risk**: routing `replace_messages()` through the helper changes its per-row warning timing or the `None` return contract. **Mitigation**: the `~:626-660` `None` pins and the strict-raise tests stay byte-identical; the helper returns data, the entry point keeps its own logging statements, so wording cannot drift silently.
- **Risk**: `save_phase_grouped()`'s new counter movements surprise a stats consumer that assumed the counter counted only `save()`/`save_many()` skips. **Mitigation**: the counter's documented meaning is "invalid-role skips" (the Issue's AC bullet 2), the doc prose states it, and `TestInsertedRowCounts` plus the stats tests pin the observable surface; any consumer relying on the old blind spot was relying on the bug.
- **Risk**: the invalid+ephemeral accounting consequence (REQ-004) is discovered as a behavior complaint later. **Mitigation**: recorded in the helper docstring, the Assumptions here, and the completion report; reversing it only requires moving the filter back behind validation, a one-line swap.
- **Residual**: `UNK-01` / `UNK-02` are implementation-time choices, reported.

## Execution Status
**Status**: Completed

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-capture baselines and confirm the boundary pre-validation | Completed | 2026-12-15T21:20:48Z | 2026-12-16 | Baselines re-captured at 3aafab2ae: repo suite 79, boundary suites 133 (27/6/63/12/18/7), tests/agent 5770; turn_persistence.py:130-146 pre-validation and :233 boundary default confirmed |
| 2 | Add the failing `save_phase_grouped()` accounting test | Completed | 2026-12-15T21:20:48Z | 2026-12-16 | REQ-006; commit 02ec312d8; recorded failure mode: counter flat (assert 0 == 1), no log line |
| 3 | Extract the helper, route the four entry points, add the accounting | Completed | 2026-12-15T21:20:48Z | 2026-12-16 | REQ-001 to REQ-005; commit 1d9068ba5; UNK-01: no log_context parameter, MessageRow alias; UNK-02: exact save_many wording shared; replace_messages counter gap closed |
| 4 | Add the `agent_09_01` prose | Completed | 2026-12-15T21:20:48Z | 2026-12-16 | REQ-007; commit 2a86ef71a; two prose sentences at the :33 paragraph; docs gates + reference-table check clean (no drift) |
| 5 | Run the gates and report the Question resolutions | Completed | 2026-12-15T21:20:48Z | 2026-12-16 | Full gates Pass at base 3aafab2aeda9942b5888d529c068e228b07597ef; tests/agent 5771 = baseline + 1; turn_persistence.py/session.py absent from all three diffs; REQ-008: Question 1 oversight-now-reported (not raised, D2 pins), Question 2 default confined to replace_messages, REQ-004 overlap consequence in the module docstring |

### Blocker Log
| Date | Blocker | Impact | Resolution / Status |
|---|---|---|---|
| - | None recorded | - | - |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| Follow-up: none - both Issue Needs-confirmation questions were resolved by adversarial verification with documented evidence (oversight, not AC-005 design; default role defensive only) | 5 | Issue candidate | Not created - resolved | — | — |
| implementations/20261216-061802_01_scripts_agent_session_message_repo.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261216-061802_02_tests_agent_test_session_message_repo.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261216-061802_03_docs_23_agent_agent_09_01_data-layer-session-db.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-111826_sessrev002_single-owner-message-writes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-184155
- **Evidence revision**: e18fd344008ca18b8eae989dfe809b1ca66fe823 - the 40-hex HEAD at which the evidence was verified
- **Related target files**: `scripts/agent/session_message_repo.py`, `tests/agent/test_session_message_repo.py`, `docs/23_agent/agent_09_01_data-layer-session-db.md`
- **Source verification**: the Issue's `## Adversarial Verification (2026-12-15)` confirmed the four variants and their line ranges, resolved Question 1 (undocumented oversight; report, do not raise) and Question 2 (default role defensive, entry-point specific), confirmed cliplc010 is closed (commit `1ea69ed7f`) with D2/D3 live, and added the `restore_session_image()` and ephemeral-counting constraints the Issue omitted

- Finding: one repository rule (validate the role, build the insert row, count the skip) exists as four divergent implementations, and the fourth (`save_phase_grouped()`) drops rows with a flat counter and no log - fixed by extracting one private row-building step, giving every entry point the same account, and pinning the fix with a failing-first test.
- Evidence: `scripts/agent/session_message_repo.py:74-112`, `:114-166`, `:168-216`, `:284-337`, `:390-427`, `scripts/agent/turn_persistence.py:130-146`, `:233`, `scripts/shared/types.py:19-20`, `scripts/agent/history.py`, `tests/agent/test_session_message_repo.py:260-307`, `:1014-1018`, `:1020-1041`, `:1042-1099`, `plans/done/20261126-211240_cliplc010_strict-turn-persistence.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md:27-96`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`; collected-count baselines recorded in `## Tests`
- Related done work: `plans/done/20261126-211240_cliplc010_strict-turn-persistence.md` (boundary-side validation and inserted-count returns this Plan completes repository-side); `plans/20261215-180605_sessrev013_build-session-test-schemas.md` (declared predecessor for the shared test file).
- Related open issues: no other `sessrev` Plan targets `scripts/agent/session_message_repo.py`.

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes bullet 1 and Acceptance Criteria bullet 1 | `scripts/agent/session_message_repo.py` | 3 | AC-1 | Validation "Helper coverage" | Explicit in issue |
| REQ-002 | Issue Required Changes bullet 2 and Acceptance Criteria bullet 2 | `scripts/agent/session_message_repo.py` | 3 | AC-2 | Repo suite row | Explicit in issue |
| REQ-003 | Verification omitted-facts row (no-connection property) and Constraint bullet 2 | `scripts/agent/session_message_repo.py` | 3 | AC-2 | Validation "No-connection property" | Derived from confirmed evidence |
| REQ-004 | Verification omitted-facts row (ephemeral skips uncounted) and Issue Required Changes bullet 4 | `scripts/agent/session_message_repo.py` | 3 | AC-3 | Diff review | Derived from confirmed evidence |
| REQ-005 | Issue Required Changes bullet 3 and Acceptance Criteria bullet 4, resolved by verification's Question 2 evidence | `scripts/agent/session_message_repo.py` | 3 | AC-4 | Docstring review | Confirmed by repository evidence |
| REQ-006 | Issue Testing Expectations bullet 1 and AI Implementation Instruction (failing first) | `tests/agent/test_session_message_repo.py` | 2, 3 | AC-2 | The new test | Explicit in issue |
| REQ-007 | Issue Documentation Impact | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 4 | AC-5 | Docs validation row | Explicit in issue |
| REQ-008 | Issue Unresolved Questions, resolved by verification | N/A: report step | 1, 5 | AC-6 | Completion report | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261216-061802 -->
