# Report failed summary reads in `session_summaries` as skipped sections, not as zeros

## Priority
Medium

## Summary
`SessionPersister._workflow_counts()` and `_rag_summary()` return zero counts with `skipped=False` when the underlying read fails, while `persist_session_diagnostics()` records only deadline-driven skips in `partial_sections`. A failed read is therefore stored as a genuine "no workflows, no RAG queries" fact. Make every bounded step report what it did not read, whichever reason stopped it.

## Background
Both helpers document the contract they are supposed to honor: `_workflow_counts()` states "`skipped` is True when the deadline had already passed: the counts are then absent, not zero, and the summary says which sections it does not hold. The deadline is checked before the read group starts, never inside a query." `_rag_summary()` states "`skipped` is True when the deadline had already passed, exactly as in `_workflow_counts`: a bounded step reports what it did not read."
Both also contain a failure branch that does not honor it: `_workflow_counts()` wraps its `StateStore` reads in `except (RuntimeError, sqlite3.Error): pass` and returns `skipped=False`; `_rag_summary()` wraps `DiagnosticStore.fetch()` the same way. `persist_session_diagnostics()` builds `partial_sections` from `workflow_skipped` and `rag_skipped` only, so a swallowed exception produces a summary with empty `partial_sections`.
The same helpers show the intended style elsewhere: `_workflow_counts()` logs a warning when `get_execute_attempt_count()` returns `None`, and the store-close path logs through `format_sqlite_error()`.
Related record: `plans/done/20261124-095950_cliplc004_bounded-shutdown-machine.md` and `plans/done/20261126-210258_cliplc009_redaction-stderr-diagnostics.md` own the bounded-read deadline and the SQLite message masking used on this path.
(Explicit in code, Confidence: High.)

## Problem
`session_summaries` cannot distinguish three states that the shutdown path explicitly tries to separate: the step was not read because the deadline was spent, the step was read and found nothing, and the step failed. Only the first is recorded. An operator reading a session summary sees `workflow_count: 0` and `rag_query_count: 0` for a session whose stores were unreachable, and the inner `except (orjson.JSONDecodeError, KeyError): pass` in `_rag_summary()` drops unreadable diagnostic payloads while the same entries still count toward `rag_query_count` — so a count can be right while the stage outcomes it summarizes are silently short.

## Reason for Change
The summary is the only durable record of what a session did, and the bounded-shutdown design already carries an "absent versus zero" notion in `partial_sections`. Closing this gap is a small change to the value that flag takes, and it makes future bounded steps follow one rule instead of copying the deadline-only version.

## Implementation Intent
`skipped` means "this section was not read", independent of why: deadline spent, store unavailable, or read error. Each bounded helper logs the failure once with the masked SQLite/error summary, returns its zero-valued fallback, and reports `skipped=True` with a reason the summary can name. `partial_sections` lists every section that is absent, so the stored summary says what it does not assert. Malformed payload handling stays distinguishable from "no entries": a payload that could not be parsed is reported, not silently omitted from the outcome list.

## Target Files or Areas
- `scripts/agent/session_persister.py`
- `tests/agent/test_session_persister.py`
- `scripts/agent/services/session_transition.py` (caller of `persist_session_diagnostics()`)

## Required Changes
- Set `skipped=True` (and log once) in the `except (RuntimeError, sqlite3.Error)` branches of `_workflow_counts()` and `_rag_summary()`.
- Extend `partial_sections` to cover read failures, not only deadline skips, keeping the existing section names for deadline skips distinguishable if a reader needs the reason.
- Log the malformed-payload case in `_rag_summary()` instead of dropping it silently, and state whether such an entry counts toward `rag_query_count`.
- Use `format_sqlite_error()` for any new log line on this path.

## Constraints
- SQLite error text must stay masked in logs and user-facing warnings (`plans/done/20261126-210258_cliplc009_redaction-stderr-diagnostics.md`); use `format_sqlite_error()` rather than `str(exc)`.
- The deadline check must stay before the read group, never inside a query (documented rule of `_workflow_counts()`).
- `session_summaries` is an appended report, not a schema contract: adding a field or a new `partial_sections` value needs the reader side checked first.
- The summary write must remain best-effort — a failed read must not make `persist_session_diagnostics()` raise and abort shutdown or finalization.

## Acceptance Criteria
- A `StateStore` or `DiagnosticStore` read failure produces a stored summary whose `partial_sections` names the failed section.
- Each failure logs exactly one warning with a masked error summary.
- The deadline-skip behavior and its existing tests are unchanged.
- A malformed diagnostic payload is reported and its effect on `rag_query_count` is documented in the helper docstring.

## Testing Expectations
- New tests in `tests/agent/test_session_persister.py`: inject a `sqlite3.Error` and a `RuntimeError` from the store read and assert the stored summary names the skipped section; assert exactly one warning line.
- A test asserting a malformed diagnostic payload is reported while the count behavior stays as documented.
- Existing deadline-skip tests in the same module stay green.
- `uv run pytest tests/agent/test_session_persister.py tests/agent/services/test_session_transition.py`, then the full suite; `uv run ruff check scripts/agent` including the suppression-justification gate.

## Documentation Impact
Update required: the session-summary section of `docs/23_agent/agent_09_01_data-layer-session-db.md` (or the persistence state-model document) should state that a section is marked absent for both deadline and read-failure skips. State the rule, not a per-exception handling table.

## Out of Scope
- Retrying failed reads or adding a store health check.
- The bounded-shutdown deadline model itself.
- `session_diagnostics` row contents and `DiagnosticStore` storage policy.

## Dependencies
- `plans/done/20261124-095950_cliplc004_bounded-shutdown-machine.md` (In Progress) — verify the deadline semantics against current source after that plan closes; this issue changes only what a skip means, not when a deadline is spent.

## Unresolved Questions
- Needs confirmation: whether `session_summaries` consumers (the `/db health`-style readers, export tooling, and any dashboard reader) tolerate an additional `partial_sections` value or a new field. Inspect the readers before choosing between reusing `partial_sections` and adding a distinct field.
- Needs confirmation: whether `rag_query_count` should count entries whose payload could not be parsed. Confirm the intended semantic with `docs/23_agent/agent_09_01_data-layer-session-db.md` and the RAG summary documentation.

## AI Implementation Instruction
Change what `skipped` means and make every swallow visible; do not restructure the helpers or the shutdown ordering. Log once per failed section, with `format_sqlite_error()`. Keep the persisted summary's existing field names. Write the failing test first for each injected failure. If adding a `partial_sections` value breaks a reader, stop and report the reader rather than reusing an existing value to hide it.

## Adversarial Verification (2026-12-15)
Verified against HEAD `e18fd3440`. The two failure branches and the deadline-only accounting exist exactly as described.

- Confirmed in `scripts/agent/session_persister.py`: `_workflow_counts()` (`:200-247`) — docstring contract at `:205-207`, `except (RuntimeError, sqlite3.Error): pass` at `:234-235`, unconditional `return ..., False` at `:247`, masked close-failure log via `format_sqlite_error()` at `:240-245`, `None`-attempt warning at `:227-231`. `_rag_summary()` (`:249-278`) — inner `except (orjson.JSONDecodeError, KeyError): pass` at `:274-275` (after `rag_query_count = len(rag_entries)` at `:268`, so malformed payloads stay counted), outer `except (sqlite3.Error, RuntimeError): pass` at `:276-277`, unconditional `return ..., False` at `:278`. `persist_session_diagnostics()` (`:362-459`) builds `partial_sections` from the two flags only (`:399-406`), writes `summary["partial_sections"]` and one operator warning (`:433-439`), and stores the summary via `DiagnosticStore.save(kind="session_summary")` best-effort (`:449-459`).
- Naming correction: there is no `session_summaries` table. The summary is a `session_diagnostics` row with `kind="session_summary"` (`session_persister.py:453`). "Session-summary readers" are documentation-driven sqlite queries (`docs/23_agent/agent_10_05_operations-and-observability-monitoring.md:96-123`) — no in-repo programmatic reader exists (`rg partial_sections` finds only the producer's four sites), so Unresolved Question 1 resolves as: reuse `partial_sections` with the existing section names `workflow_counts` / `rag_summary`; no new field is needed and nothing breaks.
- Pinned deadline tests confirmed and must stay byte-identical: `test_spent_deadline_skips_both_read_groups_and_labels_the_summary` asserts `summary["partial_sections"] == ["workflow_counts", "rag_summary"]` (`tests/agent/test_session_persister.py:509-525`) and the live-deadline test asserts the key is absent (`:533-547`). No existing test pins the failure-swallow shape: `test_closes_store_when_a_query_raises_sqlite_error` (`:270-276`) asserts only `close()` and never reads the summary, so new failure tests extend rather than rewrite coverage.
- Dependency satisfied, stale wording: `plans/done/20261124-095950_cliplc004_bounded-shutdown-machine.md` is implemented (commits `7394a0cd3`, `652511997`, `b89abda16`); the deadline gate before each read group is present (`:210`, `:256`, gate test at `test_session_persister.py:554-574`). `plans/done/20261126-210258_cliplc009_redaction-stderr-diagnostics.md` supplies `format_sqlite_error()`, already used at `:244` and `:454`.
- Unresolved Question 2 resolved with a recommendation: `rag_query_count` is documented as the count of `rag_query`-kind entries aggregated into the summary (`docs/23_agent/agent_10_05_...md:119`), and `len(rag_entries)` is computed before parsing. Recommendation: malformed-payload entries keep counting toward `rag_query_count`; the change adds one `logger.warning` naming the unparseable entry and a docstring sentence "an entry whose payload cannot be parsed counts toward `rag_query_count` but contributes no stage outcomes". Do not append synthetic outcome placeholders.
- Scope note for the "exactly one warning" AC: it bounds the new read-failure warning per section. The pre-existing store-close failure warning (`:240-245`) is a separate event; a scenario where both the read and the close fail legitimately logs two lines. The plan should word the AC as "exactly one warning per failed section" to avoid contradicting the pinned close-failure test (`:287-296`).

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-111829
- **Related target files**: `scripts/agent/session_persister.py`, `tests/agent/test_session_persister.py`, `scripts/agent/services/session_transition.py`
