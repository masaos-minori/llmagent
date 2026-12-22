## Goal
Record the owner decision that `is_trusted_source` and `get_allowed_ephemeral_keys` stay as an intentional contract, naming the two real enforcement points (`REQ-001`; `REQ-004`).

## Scope
**Release unit**: unowned-surfaces-removal

## Assumptions
- Plan UNK-03 recommendation applies: the pair stays. The enforcement trace (Plan Background) shows the append-time gate is `validate_message` over `TRUSTED_SOURCES` and the persistence-time rule is the filter in `scripts/agent/session_message_repo.py:223-234`; the pair wraps the same dict and is on neither path.
- Docstring only; no behavior change.

## Design decisions
- Extend the module docstring (keep the first line) with one short paragraph; do not rewire the helpers into any path (the repository filter's rule is source-independent).

## Alternatives considered
N/A: the Plan records the per-member decisions and the owner-decision recommendations (UNK-01 to UNK-04); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/message_schema.py`

### Procedure
- Add to the module docstring at `scripts/agent/message_schema.py:1-8` a paragraph: ephemeral keys are enforced at append time by `validate_message()` through `TRUSTED_SOURCES`, and at persistence time by the repository's source-independent filter; `is_trusted_source()` and `get_allowed_ephemeral_keys()` are kept as the public read API of `TRUSTED_SOURCES` (an intentional contract owned by this module, pinned by the security suite) and are not on either enforcement path.

### Method
- Edit the docstring only.

### Details


### Companion test files
- `tests/agent/test_ephemeral_filtering_security.py`
  - Procedure: Add `TestPersistenceFilterEnforcement` (new) at the end of the file with one test `test_replace_messages_drops_ephemeral_and_injected_rows` (new): build an in-memory database as the `repo` fixture of `tests/agent/test_history_compression_consistency.py:45-56` does (`session_ddl()` from `tests.agent._session_test_store`, `FakeSQLiteHelper`, `MIN_DB_CONFIG`, a patched `agent.session_message_repo.SQLiteHelper`), call `repo.replace_messages(1, [...])` with a plain user row, a system row carrying `_ephemeral`, a system row carrying `_memory_injected`, and a plain assistant row, then read back with `repo.fetch_messages(1)` and assert only the two plain rows remain, in order. Add the needed imports at the top of the file; keep the existing cases unchanged.
  - Validation: `uv run pytest tests/agent/test_ephemeral_filtering_security.py -q`.

## Compatibility considerations
N/A: no production caller of any deleted member exists (re-verified in each procedure); the public inventory change is regenerated in the same release unit.

## Security considerations
N/A: no enforcement path changes; the ephemeral-key pair is kept and documented, and one persistence-filter test is added.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_ephemeral_filtering_security.py -q`
- `uv run python tools/check_docstrings.py`, ruff, mypy, fast gates.

## Completion criteria
- The docstring names both enforcement points and the new case proves the persistence filter.

## Out of Scope
- Deleting the pair; wiring the pair anywhere.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the module docstring | Completed | 20261222-162746 | 20261222-162746 |  |
| 2 | Add the persistence-filter test | Completed | 20261222-162746 | 20261222-162746 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-162746 | 20261222-162746 | code landed in ff583880a before this run; tests/agent 5963 passed; check_docs_consistency --domain agent pass |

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
- **Requirement ID**: `REQ-001` (recorded decision), `REQ-004` (enforcement proven)
- **Source issue**: issues/20261221-010544_replrev007_unowned-public-surfaces.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-103831_replrev007_unowned-public-surfaces.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-110744
- **Related target files**: `scripts/agent/message_schema.py`, `tests/agent/test_ephemeral_filtering_security.py`
