## Goal
- Type the classification row and its classification values so mypy checks the key names and values used by the startup recovery path, with no change to the produced rows (`REQ-001`, `REQ-002`, `REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `typing` import, three module-level declarations, and the annotations of the entry, the local list and the return type of `_classify_running_attempts()`. The SQL, the three append calls, the log calls, the classification decisions and the consumers in `recover_stale_attempts()` stay textually unchanged.

## Assumptions
- Step 3a re-run at HEAD: the classifier, its three append sites and the consumers are as the Plan describes (the Plan's corrected points hold: the optional key is also present on an unparseable row caused by the lease value, and the consumers index eight distinct keys at eleven sites). Overlap judgments (Step 2): the flowrev001, 002, 003, 005, 008 and others edit other regions of the store module (imports and other methods) and the flowrev018 Plan edits its upper section afterwards; the flowrev010 Plan reads the classified rows and follows this one; compatible, locate by content.
- The flowrev005 procedures add a helper import and the flowrev002 procedures change the import block; place the new `typing` import by the sorted-import rule after those land.


## Design decisions
- Declarations stay local to this module (no `models.py` change): the classification is process-internal, not a persisted vocabulary.
- A spread of an untyped dict into a TypedDict is rejected by mypy, so the entry itself carries the base TypedDict annotation.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/state_store.py`

### Procedure
1. Add the import. 2. Add the alias and the two TypedDicts. 3. Annotate the entry, the list and the return. 4. Run mypy and the tests. 5. Apply the two scratch mutations and revert.

### Method
- Import `Literal`, `NotRequired`, `TypedDict` from `typing` in the stdlib group.
- `AttemptClassification` (new) is `Literal["stale", "live", "unparseable"]`; `AttemptEntry` (new) is a TypedDict with `attempt_id`, `task_id`, `stage_id`, `started_at`, `owner_id` as `str`, `lease_expires_at` as `str | None` and `elapsed_sec` as `NotRequired[float]`; `ClassifiedAttempt` (new) extends it with `classification: AttemptClassification`.
- Annotate `entry: AttemptEntry`, `classified: list[ClassifiedAttempt]` and `-> list[ClassifiedAttempt]`.
- Mutation proof recorded as evidence: a scratch `item["elapsed"]` and a scratch bad classification literal are each reported by mypy; revert both and confirm `git diff` shows only the declarations and annotations.

### Details
- Values read from rows are `Any`, so only the key set and the classification values are checked; no new `type: ignore` or `cast`.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run mypy scripts/agent/workflow`; `uv run pytest tests/agent/workflow -q`; `uv run pytest tests/agent -q`; `uv run ruff check scripts/agent/workflow`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The row and classification types exist, mypy passes with no suppression and the mutations are reported (`REQ-001`, `REQ-002`, `REQ-003`).

## Out of Scope
- Surfacing the recovery counts (flowrev010); a dataclass rewrite; the vocabulary in `models.py`; docs; tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import, the alias and the two TypedDicts | Completed | 20261218-183348 | 20261218-183348 | typing import added in the stdlib group; alias and two TypedDicts before the classifier. Finding: class docstrings must not carry REQ traceability markers — the Current-Specification-Only policy flags them through the generated agent_14 summary, so the markers were removed and the manifest regenerated. |
| 2 | Annotate the entry, the list and the return type | Completed | 20261218-183348 | 20261218-183348 | entry: AttemptEntry, classified: list[ClassifiedAttempt], return annotated. Finding: declaring elapsed_sec as NotRequired[float] was required by mypy (assignment error before it, green after); the append spreads infer through the annotated entry, no new suppression. |
| 3 | Run the mutation proof, mypy and the suites | Completed | 20261218-183348 | 20261218-183348 | Mutation proof: item["elapsed"] reported (typeddict-item with Did you mean) and the bad classification literal reported; both reverted, git diff shows only the declarations and annotations. mypy green; tests/agent/workflow 252 green; tests/agent 5811 green. Finding: evidence freshness flagged state_store.py as changed since generation (flowrev019); the claims hold against current source, but the consumer indexes at 10 sites, not 11 — no impact on the procedure. |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-183348 | 20261218-183348 | Validation sequence green: check_module_size, lint-imports, full suite plus diff-cover 100%, and pre-commit all-pass after the docstring markers were removed. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261214-135112_flowrev012_type-recovery-classification-rows.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-210252_flowrev012_type-recovery-classification-rows.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192629
- **Related target files**: `scripts/agent/workflow/state_store.py`
