## Goal
- Remove the local `stub_dns` (new) fixture from `tests/rag/ingestion/test_robots.py` and point its 17 pins
  at the shared fixture from `tests/conftest.py`.

## Scope
**Release unit**: fixture-and-modules
- In scope: the module's `stub_dns` (new) definition (line 41 block) and the map-write form of the 17 pins
  that request it.
- Out of scope: the shared fixture (procedure 01); the module's 13 pins that do not request
  `stub_dns` (new); all assertions.

## Assumptions
- Pin usage AST-verified at the evidence revision: 30 `def test_` definitions, 17 requesting
  `stub_dns` (new).
- The robots path resolves through the same policy point as the crawler path
  (`scripts/rag/ingestion/robots.py:83` calls `resolve_and_classify`, which resolves through the
  loop's `getaddrinfo`), so the same loop-level patch point covers it.
- Map-write conversion follows the shared fixture's object shape (procedure 01, UNK-02); the fallback
  form is recorded there.

## Design decisions
- Same deletion-plus-rewrite as procedures 02/04: pins keep the `stub_dns` (new) parameter name; only
  `stub_dns[host]` accesses become `stub_dns.dns[host]`.

## Alternatives considered
- Patching `socket.getaddrinfo` for the robots path instead: rejected — `resolve_and_classify`
  resolves through the running loop, so a `socket`-level patch would not intercept it and the pins
  would become vacuous (the Plan Design states this boundary explicitly).

## Implementation
### Target file
`tests/rag/ingestion/test_robots.py`

### Procedure
- Deletion of one fixture block, then a bounded rewrite over the requesting pins.

### Method
1. Delete the `@pytest.fixture def stub_dns(monkeypatch): ... return dns` block (from line 41 to its
   `return dns`; re-derive the exact span before editing).
2. In the 17 requesting pins, rewrite `stub_dns["host"]` -> `stub_dns.dns["host"]` (writes and reads).
3. Remove imports that only the deleted fixture used only after a grep confirms no remaining
   reference.
4. Touch no assertion, pin name, marker, or class name.

### Details
- Invariant: 30 `def test_` definitions before and after; 17 requesting pins before and after.

## Compatibility considerations
- Behavior identical: the shared body is the same body the copy had; the robots pins keep their
  fail-closed expectations.
- Taxonomy classification unchanged.

## Security considerations
- None beyond the shared stub's fail-closed guarantee (procedure 01).

## Rollback considerations
- Restore the fixture block and revert the rewrites; roll back with procedure 01 (release unit).

## Validation plan
- `uv run pytest tests/rag/ingestion/test_robots.py -q` → the module's recorded pre-change pass count,
  0 skipped.
- `grep -n "def stub_dns" tests/rag/ingestion/test_robots.py` → nothing.
- Drift proof per the Plan (robots pins must fail when the shared patch line is removed); full
  `rules/toolchain.md` sequence.

## Completion criteria
- The module defines no `stub_dns` (new); all 17 pins pass against the shared fixture; the module's pass
  count matches its baseline.

## Out of Scope
- The shared fixture (procedure 01) and the record pins (procedure 07).
- The other modules (procedures 02-05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | |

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
- **Related target files**: `tests/rag/ingestion/test_robots.py` (Plan target-table row 6; its
  `Related Tests` cell names this same file, so per `tools/check_plan_target_rows.py` the only namer of
  that test path is its own row; the row has its own document and this document carries no companion)
