## Goal

- Make both bounded read helpers report their own failures: the `except (RuntimeError, sqlite3.Error)` branch of `_workflow_counts()` (scripts/agent/session_persister.py:235-236) and the outer `except (sqlite3.Error, RuntimeError)` branch of `_rag_summary()` (:271-272) set a local skipped flag True after exactly one masked `logger.warning` naming the section and session, the inner `except (orjson.JSONDecodeError, KeyError)` branch (:269-270) replaces `pass` with one warning naming the entry by `e.get("id")`/`e.get("kind")`, and both docstrings restate `skipped` as "the section was not read: the deadline had already passed or the read failed" (REQ-001, REQ-002, REQ-003).

## Scope

**Release unit**: labeling change with its fixture swap and failing-first tests

## Assumptions

- Verified at HEAD 146f02001 (466 lines), unchanged since e18fd3440: `_workflow_counts()` is :200-247 (gate :209-210, read group :216-234 with the None-attempt warning :227-231, branch :235-236, finally-close :237-246 with the masked close warning :242-246, return :247); `_rag_summary()` is :249-273 (gate :257-258, fetch/filter/count :261-264 with `rag_query_count = len(rag_entries)` at :264 before parsing, per-entry try :265-268, payload branch :269-270, outer branch :271-272, return :273); `persist_session_diagnostics()` is :362-470 (flag consumption and `partial_sections` build :391-406, summary write + "captured partially" warning :433-439, save :450-459 with `kind="session_summary"` at :453, containment `except Exception` at :462); `format_sqlite_error` import at :47.
- The skipped values are currently literal `False` in both returns (:247, :273); the minimal change is a local flag initialized False before each try and set True in the read-failure branches, reported at completion (REQ-008 forbids restructuring the helpers).
- The warning text must go through `format_sqlite_error(exc)` - `scripts/agent/wal_checkpoint_manager.py:62-69` renders `TypeName: masked message` for any BaseException (verified at HEAD), satisfying the cliplc009 masking rule the Issue requires.
- Commit order is the Plan's Release units: commit 1 combines phases 1-2 (the four failing-first tests plus the fixture swap and the helper semantics) because the new tests are red against the unmodified helpers and the fixture swap is required for the existing suite to stay green under the new semantics; commit 2 (phase 3) is the two doc sentences. Phase 4 is the gate run.
- Verified at HEAD 146f02001: both code/test target files are unchanged since evidence revision e18fd3440 (git log shows no commits touching them), but 65 plan citation anchors were off at HEAD and were fixed during revalidation - the `_rag_summary()` body ends at :273 (not :278), its branches are :269-270 (inner payload) and :271-272 (outer read), the count line is :264, the gates are :209-210 and :257-258; in the test file the db fixture is :73-80 (StateStore patch :78), _mock_store is :238-244, the ErrorText class starts :176, test_close_failure_log_is_masked is :220, and the gate test starts :551.

## Design decisions

- Read failures reuse the deadline flag and its section names (Plan Design decision 1): `partial_sections` keeps producing only `workflow_counts` / `rag_summary` (:399-406 logic unchanged, REQ-004); the reason distinction lives in the WARNING line.
- Each new log statement sits inside the existing `except` blocks and none changes the `except` tuples (REQ-002, REQ-008); the finally-close path and its masked warning (:237-246) stay untouched, so a combined read+close failure legitimately logs two lines (AC-1 scoping).
- Malformed payloads keep counting (Plan Design decision 3): :264 stays before parsing; the `_rag_summary()` docstring gains the sentence that a `rag_query` entry whose payload cannot be parsed counts toward `rag_query_count` but contributes no stage outcomes (REQ-003, AC-3).

## Alternatives considered

- New `failed_sections` (new) field or reason-suffixed values (rejected in Plan Design decision 1 - no programmatic consumer exists and the pinned deadline list assertions pin the two existing values).
- Excluding malformed entries from `rag_query_count` (rejected - redefines a stored field's meaning, Constraint bullet 3).
- Adding the skipped flag to the return tuples of the branches themselves (rejected as restructuring - the local-flag form keeps the single return point, REQ-008).

## Implementation

### Target file
`scripts/agent/session_persister.py`

### Procedure

1. In commit 1 (Plan phase 2): in `_workflow_counts()`, initialize `skipped = False` beside the counters, set it True in the :235-236 branch after one `logger.warning` naming the section and `session_id` with `format_sqlite_error(exc)`, and return it at :247. In `_rag_summary()`, initialize `skipped = False`, set it True in the :271-272 branch after one `logger.warning` naming the section and session, and replace the :269-270 `pass` with one `logger.warning` naming the entry (`e.get("id")`, `e.get("kind")`, session id, `format_sqlite_error(exc)`) without logging `content`.
2. Update both docstrings to the redefined `skipped` sentence, keep the deadline-before-query rule sentence in `_workflow_counts()`'s docstring, and add the count-without-outcomes sentence to `_rag_summary()`'s (REQ-003, AC-3).
3. Run `uv run pytest tests/agent/test_session_persister.py -q` together with the sibling test-file edits in the same commit: 42 collected, all green.

### Method

- Two branch bodies, one payload branch body, two local flags, three docstring edits; no signature, tuple, gate, close-path, or `partial_sections`-logic changes.

### Details

- UNK-02: `decrypt_failed` rows carry `content=None` (scripts/agent/diagnostic_store.py:173-195, verified); `orjson.loads(None)` raises TypeError, which the inner tuple does not catch, so such an entry currently escapes the inner scope only into the outer read group if it were in `rag_entries`; the tuple stays as-is (REQ-002) and the completion report records whether `decrypt_failed` entries surface as payload defects.
- `e.get(...)` (not `e[...]`) is used in the warning so naming an entry can never raise.

## Compatibility considerations

- `persist_session_diagnostics()`'s signature, return type, and best-effort contract do not move; the callers scripts/agent/services/session_transition.py:173 and scripts/agent/repl.py:126 (verified at HEAD) need no edit (REQ-008, AC-8 diff check).
- The stored JSON keeps every field name; `partial_sections` is an existing optional key with the same two values (REQ-004).

## Security considerations

- Every new log line is masked through `format_sqlite_error()` and the payload warning names entries by id/kind only - no content, path, or secret surfaces (REQ-002, AC-2).

## Rollback considerations

- Commit 1 reverts as one unit (with the sibling test-file changes).

## Validation plan

- `rg -n "except \(RuntimeError, sqlite3.Error\): pass|except \(sqlite3.Error, RuntimeError\): pass|except \(orjson.JSONDecodeError, KeyError\): pass" scripts/agent/session_persister.py`: no match (AC-2).
- `rg -n "partial_sections" scripts/agent/session_persister.py`: exactly four sites (:399, :433, :436, :439) unchanged (AC-4).
- New tests a-c (sibling procedure 02) assert the labeling and masking; caplog shows exactly one new WARNING per failed section with the exception type name and neither SECRETVALUE nor /opt/llm (AC-1, AC-2).

## Completion criteria

- A failed bounded read labels its section and logs itself once instead of storing a false zero-count fact (REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3).

## Out of Scope

- the deadline gate lines (:209-210, :257-258), the finally-close path and its warning, the `except` tuples, the `partial_sections` build and save logic (:399-459), the outer containment (:462), and the callers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Flip the failure branches and payload branch to skipped=True + masked warnings, update both docstrings | Completed | — | 2026-12-17 | REQ-001, REQ-002, REQ-003, REQ-008; commit 1; Plan step 2; non-conflicting overlap with plans/done/20261215-181516_sessrev009_recheck-stale-lazy-imports.md phase 2 recorded by the Plan (adjacent lazy-import rows in this file, not edited by 005) |
| 2 | Run the module suite with the sibling test edits; 42 collected, green | Completed | — | 2026-12-17 | AC-1, AC-2, AC-3, AC-6 |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-008
- **Source issue**: issues/20261214-111829_sessrev005_report-summary-read-failures.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-191157_sessrev005_report-summary-read-failures.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-070058
- **Related target files**: `scripts/agent/session_persister.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 7998a0097: the file grew 466 to 468 lines after the doc was generated (sessrev009 commit fc4ae69d6 added a comment in `_workflow_counts`), so every code anchor sits +2 lines down: `_workflow_counts()` :202-249 (gate :211-212, read-failure branch :237-238, finally-close :239-248, return :249), `_rag_summary()` :251-275 (gate :259-260, count :266, payload branch :271-272, outer branch :273-274, return :275), `persist_session_diagnostics()` :364-469 (`partial_sections` sites :401/:435/:438/:441, save :452-458, containment :465), `format_sqlite_error` import :47 unchanged; all body content matched the doc's shape.
- Executed in commit ef15c648d: both read-failure branches set a local `skipped = True` after exactly one `logger.warning` naming the section (`workflow_counts` / `rag_summary`) and the session id via `format_sqlite_error(exc)`; the payload branch replaced `pass` with one warning naming the entry by `e.get("id")`/`e.get("kind")` (never `content`); both docstrings gained the redefined `skipped` sentence, `_rag_summary`'s gained the count-without-outcomes sentence, and the deadline-before-query sentence survived in `_workflow_counts`'s (AC-3). The gate lines, the finally-close path, the `except` tuples, the `partial_sections` build, and the containment wrapper are untouched (REQ-008). UNK-02 outcome: `decrypt_failed` rows (`content=None`) raise `TypeError` in `orjson.loads`, which neither `except` tuple catches, so they land in `persist_session_diagnostics()`'s `except Exception` containment as "Session persistence failed" - byte-identical to the pre-change behavior (the payload warning only names rows whose JSON parse actually failed); the inner tuple stayed as-is per REQ-002.
- Gates in the commit: the three swallow greps report no match (AC-2); `partial_sections` still appears at exactly four sites (AC-4). Full gates Pass at base 7998a0097942ae1a4422d54a75b451fdf928771b (tests/agent 5783 = 5779 + 4 new tests; ruff/mypy/pre-commit/reference-drift green).
