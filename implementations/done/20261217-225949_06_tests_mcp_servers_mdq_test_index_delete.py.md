## Goal

Pin `doc_id_for_path` directly in the characterization module that already locks the rule it reproduces: one new test asserting `doc_id_for_path(p) == sha256(str(p)).hexdigest()` for a path containing spaces, unicode, and a colon (Plan `REQ-007`, `REQ-003`).

## Scope
**Release unit**: two helpers + seven call sites + two tests

- Plan steps cited: 3 (add the pinning test).

## Assumptions

- `doc_id_for_path` is created by sibling procedure 01 (earlier `seq`); this test is added after (or in the same commit as) that helper exists.
- The new test inherits the module-level `pytestmark = pytest.mark.characterization` (`:28`) — no per-test marker needed — so the `-m characterization` gate moves 342 -> 343 (plan AC-3 count correction: only this test counts in the characterization layer).
- `sha256` is already imported (`from hashlib import sha256` at `:20`); the test spells the rule independently of the helper (the witness-style independence the plan's Assumptions Q2 records for the test layer).

## Design decisions

- The assertion compares the helper against the independently spelled expression — the same pattern as the module's existing doc_id witnesses (`:126` region) — so a future change to the helper body that breaks byte-identity fails here even if every call site changes with it (Plan REQ-003).
- The input deliberately mixes the characters the storage rules must survive unchanged: a space, a multi-byte unicode character, and a colon (the state-key prefix separator character — the same collision surface the `mtime:` collision tests at `:199-200,217,236` lock from the key side).

## Alternatives considered

- New test file for the helpers — rejected per plan REQ-007: "no new test file, no taxonomy baseline line"; the pins belong to the modules whose headers already lock these rules.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_index_delete.py`

### Procedure
1. Add `from mcp_servers.mdq.index_write import doc_id_for_path` to the first-party import block (after `from mcp_servers.mdq.index_delete import delete_file_from_index` at `:26`; ruff `I` order: `index_delete` before `index_write`).
2. Append one new test class at the end of the file (after `TestServiceArgumentIsAcceptedButUnused`, def `:283`) with the single test below.

### Method
```python
class TestDocIdForPathIsTheLockedRule:
    def test_helper_matches_the_locked_derivation_for_a_path_with_spaces_unicode_and_colon(
        self, tmp_path: Path
    ) -> None:
        path = tmp_path / "sp ace \u00fcnicode:colon.md"
        assert doc_id_for_path(path) == sha256(str(path).encode()).hexdigest()
```

### Details

- Do not modify any existing test, literal, or header line: the header bullets (`:1-15`), the `mtime:` witnesses (`:126,172,175,199-200,217,236` region), and the `cast("MdqService", None)` characterization (`:66`) stay byte-identical (Plan Out-of-Scope, Assumptions Q2).
- The test asserts the exact expression form, not just determinism: `str(path)` (no `resolve()`/`as_posix()`) is part of the locked rule (Plan REQ-003).
- Module count: 12 -> 13 tests; characterization gate 342 -> 343 (plan AC-3/Verification-plan corrected counts).

## Compatibility considerations

- Test-only change; no production import or public API changes. `tmp_path` fixtures are already the module's pattern.

## Security considerations

N/A: test file; no production trust boundary touched.

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_index_delete.py -q` (12 -> 13, all pass).
- `uv run pytest tests/mcp_servers/mdq -m characterization -q` (342 -> 343, all pass — AC-3 corrected count).
- Lint: `uv run ruff check tests` (no new suppression); the test must pass before the rewiring procedures (03/04/05) execute, since it is the helper's direct coverage.

## Completion criteria

- The new test exists, inherits the characterization marker via `pytestmark`, and passes against the helper created by procedure 01.
- The 12 pre-existing tests pass unchanged; the characterization gate count rises by exactly 1 with all tests green.

## Out of Scope

- Rewiring or removing the module's own `sha256`/`mtime:` witnesses (Plan Assumptions Q2 — they stay as independent rule expressions).
- Pins for the state-key helpers — procedure 07.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-233800 | 20261217-234500 | Plan step 3 for this file Files: tests/mcp_servers/mdq/test_index_delete.py |
| 2 | Run the test/count gates per Validation plan | Completed | 20261217-234500 | 20261217-234500 | new pinning test added; module 13 passed, -m characterization 342->343 all pass (AC-3 corrected count) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-234500 | 20261217-234538 | ruff format+check clean; tests/ outside canonical mypy scope (ruff covers it) batch gates: run_validation_gates.py --full all Pass |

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
- **Requirement ID**: `REQ-003` (byte-identical doc_id rule), `REQ-007` (helper pin in the existing characterization module)
- **Source issue**: `issues/20261214-174014_mcpsrvrev014_unify-mdq-identity-rules.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-090049_mcpsrvrev014_unify-mdq-identity-rules.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-225949
- **Related target files**: `tests/mcp_servers/mdq/test_index_delete.py`
