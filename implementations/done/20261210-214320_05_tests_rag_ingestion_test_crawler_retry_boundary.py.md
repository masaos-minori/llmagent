## Goal
- Remove the local `stub_dns` (new) fixture from `tests/rag/ingestion/test_crawler_retry_boundary.py` and
  point its 8 pins at the shared fixture, preserving the ragrem008 pins already committed in this
  module.

## Scope
**Release unit**: fixture-and-modules
- In scope: the module's `stub_dns` (new) definition (line 39 block) and the map-write form of the 8 pins
  that request it.
- Out of scope: the shared fixture (procedure 01); the committed ragrem008 pins' assertions and the
  module docstring's ragrem008 citations (lines 5 and 29); the module's 2 pins that do not request
  `stub_dns` (new).

## Assumptions
- Pin usage AST-verified at the evidence revision: 10 `def test_` definitions, 8 requesting
  `stub_dns` (new); this module's pins are the newest (extended by the archived
  `plans/done/20261207-023442_ragrem008_rag-crawler-security-policy.md` procedures) and are the
  Plan's preservation target.
- Map-write conversion follows the shared fixture's object shape (procedure 01, UNK-02); the fallback
  form is recorded there.

## Design decisions
- Preservation rule: the conversion may change only the fixture definition and the map-access form.
  If any ragrem008 pin's body needs a change beyond `stub_dns[host]` -> `stub_dns.dns[host]`, stop and
  report rather than edit a committed pin.

## Alternatives considered
- Exempting this module from the conversion because its pins are newest: rejected — the Plan keeps
  the boundary single precisely so the next pin lands against one owner; the preservation risk is
  handled by the byte-identity check, not by exemption.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_retry_boundary.py`

### Procedure
- Deletion of one fixture block, then a bounded rewrite over the requesting pins.

### Method
1. Delete the `@pytest.fixture def stub_dns(monkeypatch): ... return dns` block (from line 39 to its
   `return dns`; re-derive the exact span before editing).
2. In the 8 requesting pins, rewrite `stub_dns["host"]` -> `stub_dns.dns["host"]` (writes and reads).
3. Remove imports that only the deleted fixture used only after a grep confirms no remaining
   reference.
4. Do not touch: the module docstring (including the ragrem008 citations at lines 5 and 29), any
   assertion, pin name, or marker.

### Details
- Invariant: 10 `def test_` definitions before and after; 8 requesting pins before and after.

## Compatibility considerations
- The committed ragrem008 pins stay behavior-identical; their docstring citations remain valid since
  no symbol they name is removed.
- Taxonomy classification unchanged.

## Security considerations
- None beyond the shared stub's fail-closed guarantee (procedure 01).

## Rollback considerations
- Restore the fixture block and revert the rewrites; roll back with procedure 01 (release unit).

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_retry_boundary.py -q` → the module's recorded
  pre-change pass count, 0 skipped.
- `grep -n "def stub_dns" tests/rag/ingestion/test_crawler_retry_boundary.py` → nothing.
- `git diff` review confirms the ragrem008 pin bodies changed only in map-access form (byte-identity
  evidence for everything else).
- Drift proof per the Plan; full `rules/toolchain.md` sequence.

## Completion criteria
- The module defines no `stub_dns` (new); all 8 pins pass against the shared fixture; the committed pins'
  assertions are unchanged.

## Out of Scope
- The shared fixture (procedure 01) and the record pins (procedure 07).
- The other modules (procedures 02-04, 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-003438 | 20261211-003438 | Files: tests/rag/ingestion/test_crawler_retry_boundary.py. Deleted the module fixture block (lines 38-66 of the pre-change file), rewrote 8 map accesses to stub_dns.dns, removed import socket (no remaining AST reference). Invariants hold: 10 def test_ before and after, 8 requesting pins before and after. The committed ragrem008 pin bodies changed only in map-access form, which is the whole diff for this module; the module docstring and its ragrem008 citations are untouched. Applied through tools/replace_stub_dns_pins.py. |
| 2 | Add or update tests per Validation plan | Completed | 20261211-003438 | 20261211-003438 | N/A: no test change beyond the conversion, the pins are unchanged. Targeted run: 10 passed, 0 skipped, equal to the pre-change baseline for this module. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-004245 | 20261211-004245 | Gates pass: ruff, check_test_taxonomy, check_mock_patch_targets, check_conftest_integrity, check_tool_descriptions_sync. Drift proof, shared fixture patch line disabled: 0 pins in this module fail and 10 pass. Recorded as a limitation: these pins use the stub only to keep resolution off the real network and assert HTTP retry behavior, so no assertion depends on the stub answer; the module-level byte-identity check is the evidence for them. End-of-batch full suite awaiting end-of-batch full suite. |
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
- **Related target files**: `tests/rag/ingestion/test_crawler_retry_boundary.py` (Plan target-table row 5;
  its `Related Tests` cell names this same file, so per `tools/check_plan_target_rows.py` the only namer
  of that test path is its own row; the row has its own document and this document carries no companion)
