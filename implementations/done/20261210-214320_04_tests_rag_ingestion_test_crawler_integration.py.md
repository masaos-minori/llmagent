## Goal
- Remove the local `stub_dns` (new) fixture from `tests/rag/ingestion/test_crawler_integration.py` and point
  its 17 pins at the shared fixture from `tests/conftest.py`.

## Scope
**Release unit**: fixture-and-modules
- In scope: the module's `stub_dns` (new) definition (line 29 block) and the map-write form of the 17 pins
  that request it.
- Out of scope: the shared fixture (procedure 01); the module's 13 pins that do not request
  `stub_dns` (new); all assertions.

## Assumptions
- Pin usage AST-verified at the evidence revision: 30 `def test_` definitions, 17 requesting
  `stub_dns` (new); the fixture body is identical to `tests/rag/ingestion/test_crawler_redirects.py`'s copy
  except the docstring, so the shared body preserves behavior.
- No pin in this module has a semantically different stub body (the Plan names only two such pins
  across the five modules, both in other modules).
- Map-write conversion follows the shared fixture's object shape (procedure 01, UNK-02); the fallback
  form is recorded there.

## Design decisions
- Same deletion-plus-rewrite as procedure 02: pins keep the `stub_dns` (new) parameter name; only
  `stub_dns[host]` accesses become `stub_dns.dns[host]`.
- The module's `len(...)` assertions count files and HTTP calls, not pins (Plan Design: consumer
  scan), so no count assertion needs an edit.

## Alternatives considered
- Keeping the local copy because the module is large (1040 lines): rejected — the module is one of
  the five duplicates the Plan consolidates, and a sixth owner defeats the Goal.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_integration.py`

### Procedure
- Deletion of one fixture block, then a bounded rewrite over the requesting pins.

### Method
1. Delete the `@pytest.fixture def stub_dns(monkeypatch): ... return dns` block (from line 29 to its
   `return dns`; re-derive the exact span before editing).
2. In the 17 requesting pins, rewrite `stub_dns["host"]` -> `stub_dns.dns["host"]` (writes and reads).
3. Remove imports that only the deleted fixture used only after a grep confirms no remaining
   reference (the module keeps its own `asyncio`/`socket` usages; verify).
4. Touch no assertion, pin name, marker, or class name.

### Details
- Invariant: 30 `def test_` definitions before and after; 17 requesting pins before and after.

## Compatibility considerations
- Behavior identical: the shared body is the same body the copy had.
- Taxonomy classification unchanged; no docs change (Plan Documentation Impact: N/A).

## Security considerations
- None beyond the shared stub's fail-closed guarantee (procedure 01).

## Rollback considerations
- Restore the fixture block and revert the rewrites; roll back with procedure 01 (release unit).

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_integration.py -q` → the module's recorded
  pre-change pass count, 0 skipped.
- `grep -n "def stub_dns" tests/rag/ingestion/test_crawler_integration.py` → nothing.
- Drift proof per the Plan; `uv run python tools/check_mock_patch_targets.py`; full
  `rules/toolchain.md` sequence.

## Completion criteria
- The module defines no `stub_dns` (new); all 17 pins pass against the shared fixture; the module's pass
  count matches its baseline.

## Out of Scope
- The shared fixture (procedure 01) and the record pins (procedure 07).
- The other modules (procedures 02, 03, 05, 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-003437 | 20261211-003437 | Files: tests/rag/ingestion/test_crawler_integration.py. Deleted the module fixture block (lines 28-50 of the pre-change file), rewrote 18 map accesses to stub_dns.dns, removed import socket (no remaining AST reference). Invariants hold: 30 def test_ before and after, 17 requesting pins before and after. No assertion, pin name, marker, or class name touched; every changed line in the diff is a map-access rewrite. Applied through tools/replace_stub_dns_pins.py. |
| 2 | Add or update tests per Validation plan | Completed | 20261211-003437 | 20261211-003437 | N/A: no test change beyond the conversion, the pins are unchanged. Targeted run: 30 passed, 0 skipped, equal to the pre-change baseline for this module. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-004245 | 20261211-004245 | Gates pass: ruff, check_test_taxonomy, check_mock_patch_targets, check_conftest_integrity, check_tool_descriptions_sync. Drift proof, shared fixture patch line disabled: 1 pin in this module fails and 29 pass. End-of-batch full suite awaiting end-of-batch full suite. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: no docs/00_index.md task-scope mapping for a tests/ file; Plan Documentation Impact is N/A. |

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
- **Requirement ID**: REQ-002, REQ-005
- **Source issue**: issues/done/20261209-180646_test004_shared-stub-fixture.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-205909_test004_shared-stub-fixture.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-214320
- **Related target files**: `tests/rag/ingestion/test_crawler_integration.py` (Plan target-table row 4;
  its `Related Tests` cell names this same file, so per `tools/check_plan_target_rows.py` the only namer
  of that test path is its own row; the row has its own document and this document carries no companion)
