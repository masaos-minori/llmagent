## Goal
- Replace the append-failure tolerance contract test in `tests/eventbus/test_eventbus_publish_contract.py` with a test asserting that no JSONL path is taken, so the contract suite no longer pins the behavior ADR-006 INV-18 forbids (REQ-003: the removed append-failure tests are replaced, not kept).

## Scope
**Release unit**: jsonl-removal
- Test-only change landing in the same commit as procedure 01 (Plan Release unit `jsonl-removal`, Phases 1-2).

## Assumptions
- The removed test name `test_publish_succeeds_if_jsonl_append_fails` is referenced only in a comment in `tests/test_run_cited_adr_tests.py:152`, not in a citation list, and no ADR or manifest cites it (grep 2026-11-29), so its removal is safe.

## Design decisions
- Keep the replacement inside the existing `TestPublishContract` class so the contract-suite structure and fixtures stay unchanged.

## Alternatives considered
- Keep the test asserting 200 without the JSONL patch: rejected — with no append there is no failure to tolerate; the test would assert nothing contract-relevant.

## Compatibility considerations
- The test's Japanese docstring is removed with the test; all remaining text in the file stays as-is.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Implementation
### Target file
`tests/eventbus/test_eventbus_publish_contract.py`
### Procedure
1. Delete `test_publish_succeeds_if_jsonl_append_fails` in `TestPublishContract` (`:265`) together with its `Path.open` patch body (the `events.jsonl` patch string is at `:272`) and its trailing replay assertions.
2. Add a method `test_publish_creates_no_events_jsonl` (new) in the same class: post a valid `_event()`, assert HTTP 200, and assert `(tmp_path / "storage" / "events.jsonl")` does not exist; take `tmp_path: Path` as a test parameter.
### Method
- Replace the one test body in place; verify with the file-wide grep that no `Path.open` patch against `events.jsonl` remains.
### Details
- Import handling (corrected by adversarial verification 2026-11-29): the `Path` import (`:10`) stays — it is used outside the deleted test at `:20`, `:34`, `:160`. The `patch` import (`from unittest.mock import patch`, `:11`) is used only at `:276` inside the deleted test (`patch.object(Path, "open", failing_open)`); the `monkeypatch` at `:20`, `:32`, `:36` is a pytest fixture argument, not this import. Deleting the test therefore leaves `patch` unused (ruff F401), so the import line must be deleted in the same edit.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Contract suite | `uv run pytest tests/eventbus/test_eventbus_publish_contract.py -q` | All pass, including the new no-file test |
| Lint | `uv run ruff check tests/eventbus/test_eventbus_publish_contract.py` | Clean |

## Completion criteria
- The file contains no test that patches or reads `events.jsonl`; the new contract test passes asserting 200 plus file absence (AC-3).

## Out of Scope
- The publish route deletion (procedure 01) and the other test files (procedures 01 companion, 03, 05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the append-failure contract test per Implementation > Procedure | Completed | 2026-11-29 | 2026-11-29 | Lands with the jsonl-removal commit |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-11-29 | 2026-11-29 |  |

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
- **Requirement ID**: `REQ-003` (append-failure tests replaced, not kept)
- **Source issue**: issues/20261125-103311_adrr005_eventbus-jsonl-removal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-183615_adrr005_eventbus-jsonl-removal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-132519
- **Related target files**: `tests/eventbus/test_eventbus_publish_contract.py`