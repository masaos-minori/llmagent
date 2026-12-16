# Type the recovery classification rows with a TypedDict

## Priority
Medium

## Summary
`_classify_running_attempts()` returns `list[dict]` - an unparameterized dict list whose keys are built incrementally, whose `elapsed_sec` key exists only on some entries, and whose consumers index it with bare string keys. Declare a `TypedDict` for the classification row (with `elapsed_sec` marked not-required) and annotate the return, so the startup recovery path's key contract is checked instead of assumed.

## Background
- `scripts/agent/workflow/state_store.py:397` declares `def _classify_running_attempts(db: SQLiteHelper) -> list[dict]:`, with the docstring promising "All comparisons use aware UTC datetimes via `parse_iso_utc` - no host-local time anywhere (AC-2)" and "Unparseable `started_at` or `lease_expires_at` values are logged with the attempt id and raw value and classified `unparseable`".
- The row shape is built in three pieces: `entry = {"attempt_id": ..., "task_id": ..., "stage_id": ..., "started_at": ..., "owner_id": ..., "lease_expires_at": ...}` (lines 421-428), then `entry["elapsed_sec"] = (now_utc - started_dt).total_seconds()` (line 437) only on the path where `started_at` parsed, and finally `classified.append({**entry, "classification": ...})` at lines 435, 453 (`"unparseable"`, `"stale"`, `"live"`). So `elapsed_sec` is absent from every `unparseable` entry, and the declared type `dict` records none of this.
- Consumers index by bare keys inside `recover_stale_attempts()`: `r["classification"]` (lines 284, 285, 286), `item["attempt_id"]` (290), `item["started_at"]` (294), `item["elapsed_sec"]` (295), `item["owner_id"]` (305), `item["lease_expires_at"]` (306), `item["task_id"]` (311, 317), `item["stage_id"]` (317). `rg "elapsed_sec\b" scripts/agent tests/agent` finds exactly the producer at `state_store.py:437` and the single consumer at `state_store.py:295`; that consumer sits inside `for item in stale:` (line 289), where the key is guaranteed present - a correctness fact carried entirely by reading the loop.
- `_classify_running_attempts()` is referenced normatively by documentation: `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md:172` names `scripts/agent/workflow/state_store.py::_classify_running_attempts()` for the event-pair deletion rule. `rg "_classify_running_attempts" tests` finds no direct test caller - tests observe it through `StateStore.recover_stale_attempts()` and `last_recovery_report`.
- TypedDict is the established pattern in this repository for exactly this shape: `scripts/agent/workflow/workflow_loader.py:23-46` (`_RetryPolicyJson(TypedDict, total=False)`, `_WorkflowJson`, `_StageJson(TypedDict)`), `scripts/rag/stage.py:28` (`StageResult`), `scripts/rag/ingestion/chunk_splitter.py:121` (`ChunkMetadata`), and `scripts/rag/ingestion/pipeline_utils.py:14,53` uses `NotRequired` with strict TypedDicts for crawl/chunk payloads.
(Explicit in code, Confidence: High.)

## Problem
Three distinct contracts live inside an untyped dict here: which keys are always present, which appear only when a timestamp parsed, and which classification values are possible. `list[dict]` states none of them, so mypy checks nothing about the eight indexing sites in `recover_stale_attempts()` - a typo in a key name, a rename of `lease_expires_at`, or a refactor that moves `elapsed_sec` into another branch would be caught only at runtime, on the startup path that runs before any turn, in the one code path whose whole job is repairing other processes' abandoned rows.

The `elapsed_sec` case shows the concrete risk: the log call at line 291-296 formats `item["elapsed_sec"]`, and the only reason it cannot raise `KeyError` is that the loop iterates `stale`, which the classifier produces only after `elapsed_sec` was set. Nothing in the code or types states that coupling. A change as small as logging unparseable rows with their elapsed time would hit that `KeyError` directly. (The first draft said `flowrev010` proposes exactly that; after verification `flowrev010` no longer does, because unparseable rows are already logged inside `_classify_running_attempts()`. The risk is therefore latent rather than imminent, but the typing gap itself is unchanged.)

The classification value is also a three-way string union (`"stale" | "live" | "unparseable"`) that three call sites compare against string literals. `scripts/agent/workflow/models.py` already shows the repository's pattern for pinning a column vocabulary to a frozenset plus DDL; this classification vocabulary has no such declaration.

## Reason for Change
The "elapsed_sec may be missing" fact is currently latent (the sole consumer sits inside the stale loop). `flowrev010` moves the summary log outside `if stale:` and may read the classified rows there, so typing the row first means that change is checked by mypy instead of discovered in a test run. (The first draft also said `flowrev010` would log unparseable rows outside the stale branch; that part was refuted, see `flowrev010`.)

## Implementation Intent
Declare, in `scripts/agent/workflow/state_store.py` (or `models.py` if the maintainer wants the classification vocabulary next to the status vocabularies):

```
AttemptClassification = Literal["stale", "live", "unparseable"]

class ClassifiedAttempt(TypedDict):
    attempt_id: str
    task_id: str
    stage_id: str
    started_at: str
    owner_id: str
    lease_expires_at: str | None
    classification: AttemptClassification
    elapsed_sec: NotRequired[float]
```

Annotate `_classify_running_attempts() -> list[ClassifiedAttempt]` and keep the dict construction as it is, so the produced objects are unchanged. Keep the `entry` / `{**entry, ...}` build pattern; the point is the declared shape, not a rewrite into a dataclass.

## Target Files or Areas
- `scripts/agent/workflow/state_store.py` (lines 283-317 consumers, 397-455 producer)
- `scripts/agent/workflow/models.py` (only if the vocabulary is placed there)
- `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_stale_recovery_lease.py`

## Required Changes
- Add the `TypedDict` and the `Literal` classification type.
- Annotate the function return and the local `classified: list[ClassifiedAttempt]`.
- Make `owner_id` / `lease_expires_at` nullability explicit in the type (`state_store.py:32` DDL makes them NOT NULL for rows written by `begin_stage_if_new()`, but the classifier handles `lease_expires_at is None` at line 439).
- Keep every produced key and value identical; add no new key.

## Constraints
- No behavior change: the same dicts with the same keys and values, the same log messages, and the same classification decisions. `wfaudit007` and ADR `adr_02_02_001` INV-07 pin the recovery behavior.
- `uv run mypy scripts/agent/workflow` must pass without new `type: ignore` or `cast` suppressions (`rules/coding.md` suppression governance); if mypy complains about `entry` mutation, use a `NotRequired` field or build the dict in one expression - do not add an ignore.
- Do not change the SQL at lines 411-413, and do not add `updated_at` or other columns to the classification row.
- `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md:172` names this function; the name must survive unchanged.
- `tests/agent/workflow/test_stale_recovery_lease.py` asserts `store.last_recovery_report.still_live` and unparseable counts; those assertions must stay green.

## Acceptance Criteria
- `rg "list\[dict\]" scripts/agent/workflow` returns no match for `_classify_running_attempts()`, and the function's return annotation names the TypedDict.
- `uv run mypy scripts/agent/workflow` reports no error for the eight indexing sites, and a scratch typo (`item["elapsed"]`) at line 295 is reported by mypy.
- Removing the `elapsed_sec` assignment makes mypy report the consumer at line 295 (mutation proof that the coupling is now statically visible).
- `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_state_store.py`, and `tests/agent/workflow/test_stale_recovery_lease.py` pass unmodified.

## Testing Expectations
- Run `uv run pytest tests/agent/workflow/test_state_store.py tests/agent/workflow/test_stale_recovery_lease.py tests/agent/workflow/test_workflow_state_store.py` first, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- `uv run mypy scripts/agent/workflow` and `uv run ruff check scripts/agent/workflow`.
- Mutation checks described in the acceptance criteria (key typo, dropped `elapsed_sec`).

## Documentation Impact
No narrative change expected: `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md:172` describes the function's behavior, not its type, and the function name is unchanged. If the classification vocabulary is declared in `models.py`, extend the existing comment there (which already explains that the status frozensets mirror the DDL `CHECK` lists) to say the recovery classification Literal is process-internal and not a column vocabulary.

## Out of Scope
- Surfacing the recovery counts (issues/20261214-135110_flowrev010_wire-recovery-report-reader.md).
- Converting the classification row into a dataclass or attrs class; the dict shape is what the consumers and the log call already use.
- The `tool_call_state_ops._row_to_state()` typing (`issues/20261214-135113_flowrev013_type-tool-state-rows.md`).
- Recovery behavior, lease semantics, or the compare-and-swap UPDATE.

## Dependencies
- Sequence before `issues/20261214-135110_flowrev010_wire-recovery-report-reader.md`, whose summary-log change reads the classified rows outside the stale loop and therefore benefits from `elapsed_sec` being explicitly optional (a preference, not a hard dependency).
- Independent of `flowrev001`-`flowrev006`; it touches only `state_store.py`'s classify helper and its consumers.

## Unresolved Questions
- Needs confirmation: whether `owner_id` and `lease_expires_at` should be typed `str` (the DDL declares both NOT NULL with `CHECK(length(owner_id) > 0)` at `scripts/db/schema_sql.py:219`) or `str | None` (the classifier explicitly handles `lease_expires_at is None` at line 439 and the takeover UPDATE uses `owner_id IS ?`). The typing choice depends on whether the code defends against legacy rows the fingerprint gate is supposed to reject.
- Needs confirmation: whether the three classification values deserve a named `Literal` in `models.py` next to `TASK_STATUSES`/`ATTEMPT_STATUSES`/`TOOL_CALL_STATES`, or should stay local to `state_store.py` because they are not a persisted vocabulary. `不明`.

## AI Implementation Instruction
Add the TypedDict and Literal, annotate the producer and the local list, and prove the new static coverage with the two mutation checks. Do not rewrite the classifier's structure or touch recovery behavior.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135112
- **Related target files**: `scripts/agent/workflow/state_store.py`, `scripts/agent/workflow/models.py`, `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_stale_recovery_lease.py`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`
