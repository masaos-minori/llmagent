## Goal
- Remove the local `stub_dns` (new) fixture from `tests/rag/ingestion/test_crawler_network_policy.py` and
  point its 22 pins at the shared fixture, keeping the DNS-rebinding pin
  (`test_connection_targets_the_judged_address_not_a_rebinding`) and its overriding local stub
  byte-identical.

## Scope
**Release unit**: fixture-and-modules
- In scope: the module's `stub_dns` (new) definition (line 43 block) and the map-write form of the 22 pins
  that request it.
- Out of scope: the shared fixture (procedure 01); the rebinding pin's local `rebinding_getaddrinfo`
  and `calls` counter (lines 286-296); the module's other 2 pins; all assertions.

## Assumptions
- Pin usage AST-verified at the evidence revision: 24 `def test_` definitions, 22 requesting
  `stub_dns` (new); the rebinding pin (line 277) requests `stub_dns` (new) and then overwrites the same patch
  point, so the later patch wins exactly as it does with the module-local copy today.
- The rebinding pin keeps its `stub_dns` (new) parameter after the conversion; it never reads the shared
  map or record there, which keeps its assertions byte-identical (REQ-004).
- Map-write conversion follows the shared fixture's object shape (procedure 01, UNK-02); the fallback
  form is recorded there.

## Design decisions
- Same deletion-plus-rewrite as procedure 02, with one protected pin: everything inside
  `test_connection_targets_the_judged_address_not_a_rebinding` stays byte-identical, including its
  `monkeypatch.setattr` override and its own `calls` counter.

## Alternatives considered
- Dropping the `stub_dns` (new) parameter from the rebinding pin: rejected — it changes the pin's signature
  and severs the documented link to the shared boundary; the Plan states the pin keeps requesting the
  fixture and then overrides it.
- Expressing the rebinding answer through the shared map (host map mutated per call): rejected —
  the shared body has no per-call changing answer, and rewriting the pin's driving code would change
  what it asserts (REQ-004).

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_network_policy.py`

### Procedure
- Deletion of one fixture block, then a bounded rewrite over the requesting pins.

### Method
1. Delete the `@pytest.fixture def stub_dns(monkeypatch): ... return dns` block (from line 43 to its
   `return dns`; re-derive the exact span before editing).
2. In the requesting pins except the rebinding pin, rewrite `stub_dns["host"]` ->
   `stub_dns.dns["host"]` (writes and reads).
3. Leave the rebinding pin untouched in its body; its parameter `stub_dns` (new) now resolves to the shared
   fixture, whose patch is immediately overwritten by the pin's own `monkeypatch.setattr` — the same
   ordering the module-local fixture had.
4. Remove now-unused module imports only after a grep confirms no remaining reference (the module
   keeps `asyncio`/`ipaddress`/`socket` usages in its own pins; verify).

### Details
- Invariant: 24 `def test_` definitions before and after; 22 pins still name `stub_dns` (new) as a
  parameter (the deleted definition was its 23rd textual occurrence).
- The module docstring's ragrem008-era citations stay unchanged.

## Compatibility considerations
- The rebinding pin is this module's strongest security assertion (the judged address, not a
  re-resolved one); any change to its mechanism is out of scope by REQ-004 and by the Plan's Design.
- Taxonomy classification and markers unchanged; `tests/rag` stays outside the classified areas.

## Security considerations
- None beyond the shared stub's fail-closed guarantee; the rebinding pin keeps its own resolver
  answer and never consults the shared map.

## Rollback considerations
- Restore the fixture block and revert the rewrites; roll back with procedure 01 (release unit).

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py -q` → 24 passed, 0 skipped
  (record the pre-change number for this module and compare).
- `grep -n "def stub_dns" tests/rag/ingestion/test_crawler_network_policy.py` → nothing.
- `git diff` shows zero hunks inside the rebinding pin's body (byte-identity evidence).
- Drift proof per the Plan; `uv run python tools/check_mock_patch_targets.py`; full
  `rules/toolchain.md` sequence.

## Completion criteria
- The module defines no `stub_dns` (new); its 22 requesting pins pass against the shared fixture; the
  rebinding pin's body is byte-identical; the module's pass count matches its baseline.

## Out of Scope
- The shared fixture (procedure 01) and the record pins (procedure 07).
- The other modules (procedures 02, 04-06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-003437 | 20261211-003437 | Files: tests/rag/ingestion/test_crawler_network_policy.py. Deleted the module fixture block (lines 42-70 of the pre-change file), rewrote 24 map accesses to stub_dns.dns. Imports kept, each still referenced by the module's own pins. Invariants hold: 24 def test_ before and after, 22 requesting pins before and after (the deleted definition was the 23rd textual occurrence). Protected pin test_connection_targets_the_judged_address_not_a_rebinding is byte-identical: AST confirms no map access in its body, the stub_dns parameter is kept, and its own monkeypatch.setattr override on BaseEventLoop plus its calls counter are retained. Applied through tools/replace_stub_dns_pins.py. |
| 2 | Add or update tests per Validation plan | Completed | 20261211-003437 | 20261211-003437 | N/A: no test change beyond the conversion, the pins are unchanged. Targeted run: 24 passed, 0 skipped, equal to the pre-change baseline for this module. git diff shows no hunk inside the rebinding pin's body (byte-identity evidence). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-004245 | 20261211-004245 | Gates pass: ruff, check_test_taxonomy, check_mock_patch_targets, check_conftest_integrity, check_tool_descriptions_sync. Drift proof, shared fixture patch line disabled: 7 pins in this module fail and 17 pass. End-of-batch full suite awaiting end-of-batch full suite. |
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
- **Requirement ID**: REQ-002, REQ-004, REQ-005
- **Source issue**: issues/done/20261209-180646_test004_shared-stub-fixture.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-205909_test004_shared-stub-fixture.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-214320
- **Related target files**: `tests/rag/ingestion/test_crawler_network_policy.py` (Plan target-table row 3;
  its `Related Tests` cell names this same file, so per `tools/check_plan_target_rows.py` the only namer
  of that test path is its own row; the row has its own document and this document carries no companion)
