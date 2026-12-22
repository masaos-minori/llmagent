## Goal
Pin the seam: a source scan that `turn_persistence.py` has no `_message_repo` reach, and the written-count returns of the public wrappers (`REQ-004`: regression pin for the seam).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Depends on `seq` 01 and `seq` 02.
- The module builds a real `AgentSession` and patches methods on `session._message_repo` (`:97`, `:678`, `:703`); those patches keep working through delegation and are not edited.

## Design decisions
- Use `ast` to find `Attribute` nodes named `_message_repo` in `scripts/agent/turn_persistence.py`; the docstring mention is a string, not an attribute, so an AST scan avoids a false hit.
- Assert the written counts through the real repository fixture of the module, not mocks.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`tests/agent/test_turn_persistence.py`

### Procedure
- Add `test_turn_persistence_has_no_private_repo_reach` (new): parse the module source of `agent.turn_persistence` and assert no `ast.Attribute` has `attr == "_message_repo"`.
- Add `test_session_wrappers_return_written_counts` (new): with the module's real-session helper, assert `session.save(...)` returns `1`, `session.save_many([...])` returns the row count, and `session.save_phase_grouped([...])` returns the row count.

### Method
- Append both tests to the existing test class or module section that already uses the real-session helper (`:97`).

### Details
- The scan must fail on the pre-fix module (eight reaches) and pass after `seq` 02.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run pytest tests/agent/test_turn_persistence.py -q`
- `uv run ruff check tests/agent/test_turn_persistence.py` and the fast gates.

## Completion criteria
- Both new tests exist, pass on the migrated code, and the scan fails when a `_message_repo` access is reintroduced.

## Out of Scope
- Editing existing tests; any production change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the source scan and the written-count test | Completed | 20261222-161400 | 20261222-161600 | Files: tests/agent/test_turn_persistence.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-162532 | 20261222-162532 | Step 3e passed: ruff format/check, mypy 707 files, run_validation_gates (all listed gates Pass incl. check_test_taxonomy; 3 gates need a runtime argument). One test-data failure fixed on attempt 1 (save_many needs 4-element tuples); mypy skipped in the re-run (test-only data fix, passed earlier). Step 4 targeted run: 31 passed on tests/agent/test_turn_persistence.py (3 new tests: AST no-private-reach scan, written counts, replace_session_messages boundary). Row held In Progress for the batch-end full-suite run (batch mode). End-of-batch filtered full suite: pytest rc=0, 20273 passed, 1 skipped (156 deselected of 20430 collected) at 20261222-161554; coverage measured at the release-unit end diff-cover run. |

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
- **Requirement ID**: `REQ-004` (seam pinned by test)
- **Source issue**: issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101129_replrev004_explicit-turn-persistence-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-103203
- **Related target files**: `tests/agent/test_turn_persistence.py`
