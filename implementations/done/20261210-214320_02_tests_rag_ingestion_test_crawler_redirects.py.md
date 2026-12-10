## Goal
- Remove the local `stub_dns` (new) fixture from `tests/rag/ingestion/test_crawler_redirects.py` and point
  its 9 pins at the shared fixture from `tests/conftest.py`, keeping the raising-stub pin
  (`test_hop_without_host_refused_without_dns`) inline and byte-identical.

## Scope
**Release unit**: fixture-and-modules
- In scope: the module's `stub_dns` (new) definition (lines 84-114) and the map-write form of the 9 pins
  that request it.
- Out of scope: the shared fixture itself (procedure 01); the raising pin's `failing_getaddrinfo`
  (lines 190-196); the module's other 10 pins; the 9 pins' assertions.

## Assumptions
- Removing the definition before the shared fixture exists breaks fixture lookup for the 9 pins —
  the release unit `fixture-and-modules` covers this ordering (procedure 01 lands in the same unit).
- Pin usage is AST-verified at the evidence revision: 19 `def test_` definitions, 9 requesting
  `stub_dns` (new).
- The shared fixture returns `StubDns(dns, calls)` (procedure 01, UNK-02 recommendation); if the
  owner rejects the object form, the conversion here reverts to the pins' current `stub_dns["host"]`
  form with a dict-returning shared fixture — recorded as a non-blocking caveat.

## Design decisions
- Delete-only plus mechanical rewrite: the pins' parameter name `stub_dns` (new) is unchanged, so pytest
  resolves it to the root conftest fixture; only map accesses change from `stub_dns[host]` to
  `stub_dns.dns[host]`.
- The raising pin is not converted: it never requests `stub_dns` (new) and installs its own
  `failing_getaddrinfo`; deleting the module fixture cannot reach it, and changing it would change
  what it asserts (REQ-004).

## Alternatives considered
- Keeping a thin module-level alias (`stub_dns = pytest.fixture(...)`): rejected — it recreates the
  duplicate owner the Plan removes and leaves `grep -rn "def stub_dns"`-style drift possible.
- Converting the raising pin onto the shared map: rejected — a raising resolver is not expressible
  through the map body, and the pin's asserted refusal path would change (REQ-004).

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_redirects.py`

### Procedure
- Deletion of one fixture block plus a search-and-replace over one module, bounded to pins that
  request `stub_dns` (new).

### Method
1. Delete the `@pytest.fixture def stub_dns(monkeypatch): ... return dns` block (lines 84-114,
   including its docstring and the `monkeypatch.setattr` call).
2. In the 9 requesting pins, rewrite map writes: `stub_dns["host"] = [...]` ->
   `stub_dns.dns["host"] = [...]`; any read `stub_dns["host"]` -> `stub_dns.dns["host"]`.
3. Remove module imports that only the deleted fixture used (`asyncio`, `ipaddress`, `socket`) only
   if no remaining code references them; verify with grep before removing (the raising pin uses
   `asyncio` for `getaddrinfo`-related patching, so most imports stay).
4. Do not touch: `test_hop_without_host_refused_without_dns` (line 188) and its `failing_getaddrinfo`
   (lines 190-196), any assertion text, pin names, or markers.

### Details
- Pin-count invariant: 19 `def test_` definitions before and after; 9 requesting pins before and
  after (`grep -c "stub_dns"` may drop for the deleted definition only).
- After conversion the module must contain no `BaseEventLoop` patch of its own (the raising pin's
  patch point is `monkeypatch.setattr` on the same method inside the pin body — that one stays;
  re-derive its exact target before editing).

## Compatibility considerations
- Behavior must stay identical: the shared body is the same body the module's copy had; only the
  record line is new and no pin here reads the record.
- The module's taxonomy classification is untouched: `tests/rag` is not a classified area and the
  module's markers do not change.
- No docs change (Plan Documentation Impact: N/A).

## Security considerations
- None beyond the shared stub's fail-closed guarantee (procedure 01).

## Rollback considerations
- Restore the deleted fixture block and revert the map-write rewrites; the module is self-contained
  again. Roll back together with procedure 01 (release unit).

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_redirects.py -q` → 19 passed, 0 skipped (the
  recorded pre-change number for this module; confirm the exact baseline count in the implementing
  session).
- `grep -n "def stub_dns" tests/rag/ingestion/test_crawler_redirects.py` → nothing.
- Drift proof per the Plan: with the shared fixture's patch line removed, this module's
  resolver-dependent pins fail; record the counts.
- `uv run python tools/check_mock_patch_targets.py` and the full `rules/toolchain.md` sequence.

## Completion criteria
- The module defines no `stub_dns` (new); all 9 pins resolve the shared fixture and pass; the raising pin's
  body is byte-identical; the module's pass count matches its baseline.

## Out of Scope
- The shared fixture and its record semantics (procedures 01, 07).
- The other four modules (procedures 03-06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-003437 | 20261211-003437 | Files: tests/rag/ingestion/test_crawler_redirects.py. Deleted the module fixture block (lines 83-114 of the pre-change file), rewrote 9 map accesses to stub_dns.dns, removed import socket (no remaining AST reference). Invariants hold: 19 def test_ before and after, 9 requesting pins before and after. Protected pin test_hop_without_host_refused_without_dns is byte-identical: AST confirms no map access and its own monkeypatch.setattr on BaseEventLoop is retained. Transformation applied through tools/replace_stub_dns_pins.py (extracted after the same operation ran on three or more modules per AGENTS.md rule 7). |
| 2 | Add or update tests per Validation plan | Completed | 20261211-003437 | 20261211-003437 | N/A: no test change beyond the conversion, the pins are unchanged. Targeted run: 23 passed, 0 skipped, equal to the pre-change baseline for this module. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-004245 | 20261211-004245 | Gates pass: ruff, check_test_taxonomy, check_mock_patch_targets, check_conftest_integrity, check_tool_descriptions_sync. Drift proof, shared fixture patch line disabled: 2 pins in this module fail and 21 pass, so the pins are not vacuous. End-of-batch full suite awaiting end-of-batch full suite. |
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
- **Related target files**: `tests/rag/ingestion/test_crawler_redirects.py` (Plan target-table row 2; its
  `Related Tests` cell names this same file, so per `tools/check_plan_target_rows.py` the only namer of
  that test path is its own row; the row is a `tests/` row with its own document and this document
  carries no companion)
