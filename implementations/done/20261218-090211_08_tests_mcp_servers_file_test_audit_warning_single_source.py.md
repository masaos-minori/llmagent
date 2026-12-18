# Implementation Procedure: `tests/mcp_servers/file/test_audit_warning_single_source.py`

## Goal

Create `tests/mcp_servers/file/test_audit_warning_single_source.py` with one test that makes `formatters._audit_warning` the observable composition point of the no-retry warning in both families via a monkeypatched sentinel, so a future re-inline of the literal fails a test (Plan REQ-006).

## Scope
**Release unit**: new module + two deletions + two import re-points + two test retargets + two baseline rows

- One new marker-free test module; no existing test changes.

## Assumptions

- Execution order: after procedures 01-05 (the merged module must be importable from both service chains before the cross-family contract is asserted; the characterization retargets of 02-03 establish the response-construction patterns this test copies).
- The monkeypatch works because both classes resolve `_audit_warning` through module globals at call time (Plan Background: `write_formatter.py:44,:54,:56,:66,:76` call shape carried over verbatim by procedure 01) — patching the module attribute changes every call site at once.
- Importing a module-private name inside a test via `import mcp_servers.file.formatters as formatters` + `formatters._audit_warning` is established repo practice (Plan row 8 evidence: 12+ test files import `_`-prefixed names).
- Marker-free like its eleven siblings in `tests/mcp_servers/file/` (Plan Design 5): no `pytestmark`, no taxonomy baseline row created or removed.

## Design decisions

- One test class `TestAuditWarningSingleSource` (new) with one test method `test_helper_is_the_only_composition_point` (new) covering all six formatter methods plus the non-failure case — the Plan's REQ-006 prescribes a single test because the property (one composition point) is one fact.
- Sentinel `" SENTINEL"` carries the leading space so the assertion `formatted.endswith(" SENTINEL")` also pins that the classes append the helper output without adding or removing characters.

## Alternatives considered

- Asserting on the literal text of `formatters.py` source: rejected — brittle and indirect; the Plan prescribes observable behavior through patched call sites.

## Implementation
### Target file
`tests/mcp_servers/file/test_audit_warning_single_source.py` (new)

### Procedure

1. Module header: docstring naming `mcp_servers.file.formatters` and the contract (single-source warning across both families); `from __future__ import annotations`; imports: `import mcp_servers.file.formatters as formatters`; `from shared.write_outcome import APPLIED_AUDIT_FAILED`; `from mcp_servers.file.delete_models import DeleteDirectoryResponse, DeleteFileResponse`; `from mcp_servers.file.formatters import DeleteFileFormatter, WriteFileFormatter`; `from mcp_servers.file.write_models import CreateDirectoryResponse, EditFileResponse, MoveFileResponse, WriteFileResponse` (isort order: stdlib-none here, `shared` before `mcp_servers` mirrors the source modules' block order).
2. `class TestAuditWarningSingleSource` (new) with `test_helper_is_the_only_composition_point` (new), taking pytest's `monkeypatch` fixture:
   - `monkeypatch.setattr(formatters, "_audit_warning", lambda write_outcome: " SENTINEL" if write_outcome == APPLIED_AUDIT_FAILED else "")`.
   - Build one applied/failure response per method using the same keyword-construction pattern as the characterization modules (`test_delete_formatter.py:20,:27`; `test_write_formatter.py` `TestFormatAuditWarning` bodies, e.g. `WriteFileResponse(path="/tmp/a.txt", applied=True, size=5, write_outcome=APPLIED_AUDIT_FAILED)`): `format_file_result` (deleted=True), `format_directory_result` (deleted=True), `format_write_result` (applied=True), `format_edit_result` (diff="d", applied=True), `format_directory_result` (created=True, no dry_run_info), `format_move_result` (no dry_run_info). Assert each returned string `endswith(" SENTINEL")`.
   - Non-failure case: `write_outcome=""` (e.g. `DeleteFileResponse(path="/tmp/a.txt", deleted=True)` and `WriteFileResponse(path="/tmp/a.txt", applied=True, size=5, write_outcome="")`) renders without `" SENTINEL"` in either family (assert `not ...endswith(" SENTINEL")` / `" SENTINEL" not in formatted`), proving the helper's `""` branch remains the single gate.

### Method

- Copy constructor kwargs from `test_delete_formatter.py` and `test_write_formatter.py` (`TestFormatAuditWarning`) so the models validate identically; keep the test body assert-only (no fixtures beyond `monkeypatch`).

### Details

- Expected collection: `tests/mcp_servers/file` 492 -> 493; `tests/mcp_servers -k "delete or write or dry_run"` 725 -> 726 (Plan predictions 489->490 / 720->721 predate landed plans `mcpsrvrev009`-`015`; the re-measured HEAD counts are recorded in this pass's Plan Assumptions addendum).
- The two new class/method names above each carry the `(new)` marker at every citation point in this document.

## Compatibility considerations

- Marker-free file in an unclassified directory: no `tools/test_taxonomy_baseline.txt` row and no `pyproject.toml` marker registration needed (Plan Design 5).

## Security considerations

- N/A: synthetic response objects only; no filesystem or network access.

## Rollback considerations

- N/A: revert the single 016 commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_audit_warning_single_source.py -q` -> 1 passed (AC-5).
- Mutation witness (Plan Validation plan row 3): temporarily re-inline a literal in one delete method -> this test fails; then restore byte-identical content and re-run green (documented in Execution Status notes).
- `uv run pytest tests/mcp_servers/file -q` -> 493 collected, green (AC-5).
- `uv run ruff check tests/mcp_servers/file/test_audit_warning_single_source.py` -> clean.

## Completion criteria

- The single test turns green against the merged module and turns red whenever either family composes the warning anywhere but through `formatters._audit_warning`, while the non-failure outcome renders no sentinel in either family.

## Out of Scope

- The merged module (01), the deletions (02-03), the service re-points (04-05), baseline rows (09), the two characterization modules (companions of 02-03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the test module per Procedure/Method/Details | Completed | 20261218-090211 | 20261218-094255 | REQ-006; after procedures 01-05 Files: tests/mcp_servers/file/test_audit_warning_single_source.py |
| 2 | Run the new test (1), the file directory (493), and the mutation witness | Completed | 20261218-094255 | 20261218-094255 | AC-5 1 passed (randomized + no:randomly); mutation witness: re-inlined literal -> red, restored -> 33 green |
| 3 | Static gates covered by the end-of-unit run after procedure 09 | Completed | 20261218-100421 | 20261218-100421 | Batch mode: single full-suite/gates run at end of the release unit Batch mode (release unit): full-suite/gates at end of unit; end-of-unit: full suite 19919 passed/1 skipped; coverage diff-cover 100% (fail-under=90); file dir 493 collected; tests/mcp_servers 4802 collected |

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
- **Requirement ID**: REQ-006 (helper is the sole composition point, observable by test)
- **Source issue**: `issues/20261214-174016_mcpsrvrev016_merge-file-delete-formatter.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-093511_mcpsrvrev016_merge-file-delete-formatter.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-090211
- **Related target files**: `tests/mcp_servers/file/test_audit_warning_single_source.py`
