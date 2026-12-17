## Goal
Make `test_the_default_stamp_is_the_shared_iso_format` independent of the wall clock (`REQ-003`: the stamp `create_hold` writes and the expected value come from one pinned clock) and record its characterization and mechanism (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: `tests/audit_store/test_retention.py` only; `scripts/audit_store/retention.py` MUST NOT change.

## Assumptions
- Mechanism: `create_hold` reads `now_iso()` at insert time (`scripts/audit_store/retention.py:182`) and the assertion reads `now_iso()` again (`tests/audit_store/test_retention.py:578`); `now_iso` has one-second resolution (`scripts/shared/json_utils.py:45-51`), so a boundary between the reads fails the equality. Label: `Explicit in code`; attribution to the two recorded failures `Strongly implied by code`, Confidence High.
- `retention.py` imports `now_iso` by name, so the patch target is `audit_store.retention.now_iso` (the test module's `mod`). The procedure MUST confirm this with `rg -n "now_iso" scripts/audit_store/retention.py` before editing; if the name is not module-level, stop and report `Needs confirmation`.

## Design decisions
- Patch `mod.now_iso` with `monkeypatch.setattr` to return one fixed `YYYY-MM-DDTHH:MM:SSZ` string; assert the stored stamp equals it.
- Keep the test name; its meaning (the default stamp is the shared function's output) is preserved because the sentinel proves delegation to `now_iso`.

## Alternatives considered
- Bracketing (`before <= stamp <= after`): deterministic, but compares strings of a time format and still reads the clock; rejected in favor of a pinned value.

## Implementation
### Target file
`tests/audit_store/test_retention.py`

### Procedure
1. Before editing, run the node with `--rerun-alone`; record the label.
2. Add the `monkeypatch` fixture parameter to `test_the_default_stamp_is_the_shared_iso_format` (`tests/audit_store/test_retention.py:574`).

### Method
- Add `monkeypatch.setattr(mod, "now_iso", lambda: _PINNED_STAMP)` before `create_hold` is called; define `_PINNED_STAMP = "2026-12-07T00:00:00Z"` (new) as a module constant near the other fixed stamps.

### Details
- Replace the assertion with `assert _holds(maintenance) == [("h1", _PINNED_STAMP, "all")]`.
- The module-level `from shared.json_utils import now_iso` (`:26`) stays if other tests use it; remove it only if the lint gate reports it unused.

## Compatibility considerations
N/A: test-only change.

## Security considerations
N/A: test-only change; no runtime, credential or trust-boundary effect.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_retention.py -p no:randomly -q`.
- A check that the node still fails if `create_hold` stopped delegating to `mod.now_iso` (temporarily call `datetime.now` in a scratch copy, not in the repository, or reason from the pinned-value assertion).
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on the file.

## Completion criteria
- The node reads no wall clock and asserts the pinned value.
- `scripts/audit_store/retention.py` is unchanged.

## Out of Scope
- Changing `now_iso`, other hold tests, the five-run series.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Characterize `test_the_default_stamp_is_the_shared_iso_format` with `--rerun-alone`; record the label | Completed | 20261217-111727 | 20261217-111727 |  |
| 2 | Pin `now_iso` in `audit_store.retention` for the node and assert the pinned value | Completed | 20261217-111727 | 20261217-111727 |  |
| 3 | Run the targeted validation commands and ruff/mypy on the file | Completed | 20261217-111727 | 20261217-111727 |  |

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
- **Requirement ID**: `REQ-003`, `REQ-001`
- **Source issue**: issues/done/20261215-064740_flaky001_flaky-full-suite-nodes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-100628_flaky001_flaky-full-suite-nodes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-102731
- **Related target files**: `tests/audit_store/test_retention.py`
