## Goal

Pin the state-key construct/parse pair directly: one new contract test asserting `path_from_index_state_key(index_state_key_for_path(p)) == str(p)` and `path_from_index_state_key("other:key") is None` (Plan `REQ-007`, `REQ-003`).

## Scope
**Release unit**: two helpers + seven call sites + two tests

- Plan steps cited: 3 (add the pinning test).

## Assumptions

- `index_state_key_for_path` and `path_from_index_state_key` are created by sibling procedure 02 (earlier `seq`); this test is added after (or in the same commit as) those helpers exist.
- The new test inherits the module-level `pytestmark = pytest.mark.contract` (`:29`) — it counts in the contract layer, not `-m characterization` (plan AC-3 corrected counts: characterization 342 -> 343; this test moves the direct module run 4 -> 5 and the `-k "incremental or refresh or stale or state"` run 150 -> 151 because the module filename contains `state`).
- The module's `_key` helper (`def :52`, literal `f"mtime:{str(path)}"` at `:54`) stays as an independent witness and is not reused by the new test (Plan Assumptions Q2: test-side literals are independent expressions of the rule).

## Design decisions

- One test function holding both asserts (round-trip + `None` case): the plan words the addition as "one contract test" asserting both facts, and the single function keeps the module count arithmetic (4 -> 5) exact for the AC-3 gates.
- The `None` case pins the contract `indexer.py`'s guard depends on (procedure 04's unreachable-`None` comment cites this behavior): a non-prefixed key is not a file record (Plan Problem bullet 3 — today the `None` behavior is only implied by `is_stale_index_key`).
- The round-trip input is a plain `tmp_path` file path: the equality target is `str(p)` — the exact stored form, no canonicalization (Plan REQ-003).

## Alternatives considered

- Splitting into two test functions — rejected: the plan's count arithmetic (342 -> 343, module 4 -> 5) and its "one contract test" wording assume a single function; splitting would change the recorded gate counts without adding coverage.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_index_state_consistency.py`

### Procedure
1. Add `from mcp_servers.mdq.index_state import index_state_key_for_path, path_from_index_state_key` to the first-party import block (after `from mcp_servers.mdq.index_delete import delete_file_from_index` at `:22`; ruff `I` order: `index_delete` before `index_state`).
2. Append one new test class at the end of the file (after `TestForcedRefreshLeavesIncrementalState`, def `:122`) with the single test below.

### Method
```python
class TestKeyConstructorAndParserPair:
    def test_construct_then_parse_round_trips_and_a_non_file_key_is_none(
        self, tmp_path: Path
    ) -> None:
        path = tmp_path / "note.md"
        assert path_from_index_state_key(index_state_key_for_path(path)) == str(path)
        assert path_from_index_state_key("other:key") is None
```

### Details

- Do not modify existing tests, the `_key` helper (`:52-54`), or any `mtime:` literal: the 4 pre-existing tests stay byte-identical (Plan Out-of-Scope, Assumptions Q2).
- The parse side is checked against `str(path)` (a string), matching `path_from_index_state_key`'s `str | None` return (procedure 02 Method); no `Path` comparison is introduced.
- `Path` is already imported (`:19`); `tmp_path` is the module's existing fixture pattern.

## Compatibility considerations

- Test-only change; no production import or public API changes.

## Security considerations

N/A: test file; no production trust boundary touched.

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_mdq_index_state_consistency.py -q` (4 -> 5, all pass).
- `uv run pytest tests/mcp_servers/mdq -k "incremental or refresh or stale or state" -q` (150 -> 151, all pass — AC-3 corrected count).
- `uv run pytest tests/mcp_servers/mdq -m contract -q` gains this test in the contract layer.
- Lint: `uv run ruff check tests` (no new suppression).

## Completion criteria

- The new test exists, inherits the contract marker via `pytestmark`, and passes against the helpers created by procedure 02.
- The 4 pre-existing tests pass unchanged; the direct module run is 5 and the `-k` run is 151 with all tests green.

## Out of Scope

- Rewiring the module's `_key` helper or `mtime:` literals (Plan Assumptions Q2).
- Pins for `doc_id_for_path` — procedure 06.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-234700 | 20261217-234800 | Plan step 3 for this file Files: tests/mcp_servers/mdq/test_mdq_index_state_consistency.py; import wrapped by ruff format (94-col line) |
| 2 | Run the test/count gates per Validation plan | Completed | 20261217-234800 | 20261217-234800 | new contract pin added; module 4->5 all pass, -k 150->151 all pass (AC-3 corrected count) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-234800 | 20261217-234538 | ruff format+check clean; batch-level full suite/diff-cover run once after this member per Batch mode (release unit) batch gates: run_validation_gates.py --full all Pass |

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
- **Requirement ID**: `REQ-003` (byte-identical state-key rule), `REQ-007` (helper pin in the existing contract module)
- **Source issue**: `issues/20261214-174014_mcpsrvrev014_unify-mdq-identity-rules.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-090049_mcpsrvrev014_unify-mdq-identity-rules.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-225949
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_index_state_consistency.py`
