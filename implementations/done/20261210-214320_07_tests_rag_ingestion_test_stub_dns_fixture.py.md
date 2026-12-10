## Goal
- Create `tests/rag/ingestion/test_stub_dns_fixture.py`: a characterization module pinning the shared
  `stub_dns` (new) fixture's record semantics — a resolver call fills the record, an unused resolver leaves
  it empty, and the record is fresh in the next test.

## Scope
**Release unit**: fixture-and-modules
- In scope: one new test module (the Plan's only `Create` row).
- Out of scope: the shared fixture itself (procedure 01); the five converted modules (procedures
  02-06).

## Assumptions
- New file: its directory `tests/rag/ingestion/` exists; `testpaths = ["tests"]` collects it, and
  `asyncio_mode = "auto"` (pyproject.toml line 148) collects async pins without an extra marker.
- `tests/rag` is not a taxonomy-classified area (`tools/check_test_taxonomy.py`'s `CLASSIFIED_AREAS`,
  lines 66-70, cover `tests/agent`, `tests/shared`, `tests/mcp_servers/mdq`), yet the module carries
  the registered `characterization` marker (line 71) so it stays classified if the area is ever added
  (Plan Assumptions).
- The fixture returns `StubDns(dns, calls)` (procedure 01, UNK-02 recommendation); the pins read
  `stub_dns.calls`. If the owner rejects the object form, these pins move to the record fixture of
  the fallback shape with the same three assertions.

## Design decisions
- Pins exercise the fixture directly through the loop resolver (`asyncio.get_event_loop().getaddrinfo`)
  rather than through a crawler module: the module's subject is the fixture's contract, and a crawler
  detour would make a crawler bug look like a fixture bug.
- `characterization` marker on the module (module-level `pytestmark`): the pins record observed
  behavior with no requirement citation.

## Alternatives considered
- Placing the pins in `tests/tools/` against the conftest file: rejected — the Plan fixes placement in
  `tests/rag/ingestion/` next to the consumers, and no tool is involved.
- Testing the record via a crawler pin (e.g. one redirects pin): rejected — couples the new pins to
  the crawler's request flow and would not pin the fresh-per-test property cleanly.

## Implementation
### Target file
`tests/rag/ingestion/test_stub_dns_fixture.py` (new)

### Procedure
- New-module creation with the repository's test-module header style (the module-docstring header the
  sibling modules use).

### Method
1. Module skeleton:
   ```python
   """tests/rag/ingestion/test_stub_dns_fixture.py

   Characterization pins for the shared stub_dns fixture in tests/conftest.py:
   the call record fills when the resolver runs, stays empty when it does not,
   and is fresh per test.
   """

   from __future__ import annotations

   import asyncio

   import pytest

   pytestmark = pytest.mark.characterization
   ```
2. Pin `test_resolver_call_fills_the_record` (new) (async, requests `stub_dns` (new)):
   `await asyncio.get_event_loop().getaddrinfo("example.test", 80)` then assert
   `"example.test" in stub_dns.calls` and the returned address list is empty (fail-closed map miss).
3. Pin `test_map_hit_is_also_recorded` (new) (async): set `stub_dns.dns["example.test"] = ["127.0.0.1"]`,
   resolve, assert the record contains the host and the answer carries the mapped address.
4. Pin `test_record_stays_empty_without_a_resolution` (new) (sync): request `stub_dns` (new), resolve nothing,
   assert `stub_dns.calls == []`.
5. Pin `test_record_is_fresh_per_test` (new) (async, ordering-dependent on pin 2 running earlier in file
   order): request `stub_dns` (new) and assert `stub_dns.calls == []` at test start even though earlier
   pins recorded calls (the function-scoped fixture guarantees freshness).
6. Pins must not request a real host beyond map-miss lookups (`example.test` is never resolved for
   real: the stub answers from the map or fails closed).

### Details
- No `def stub_dns` definition in this module — requesting the shared fixture is the point; a local
  definition would shadow the subject.
- Keep pin names ASCII, module lines within the formatter width.

## Compatibility considerations
- The module adds no import edge: it imports `asyncio` and `pytest` only; the import-layer contract
  (`skills/DESIGN.md` Shared Vocabulary) is untouched.
- `grep -rn "def stub_dns" tests/rag/ingestion/` must stay empty after this file lands (AC-002).
- `tools/check_mock_patch_targets.py`: the module patches nothing; no `# mock-patch-ok` marker needed.

## Security considerations
- No real DNS is contacted; fail-closed behavior is asserted, not assumed.

## Rollback considerations
- Delete the file (single new file, no importer).

## Validation plan
- `uv run pytest tests/rag/ingestion/test_stub_dns_fixture.py -q` → all pins pass.
- Freshness mutation check: run `uv run pytest tests/rag/ingestion/test_stub_dns_fixture.py -q --count=2`-style
  rerun is not available; instead run the module twice in one session (`-k ""` twice) or rely on the
  in-file freshness pin (pin 5) — record which evidence was used.
- `uv run python tools/check_test_taxonomy.py` → exit 0 (the new marker is registered; the area is
  unclassified-scope).
- `git add -N tests/rag/ingestion/test_stub_dns_fixture.py`, then
  `uv run python tools/run_validation_gates.py` (AC-006).

## Completion criteria
- The module exists with the `characterization` marker and its pins pass: record fills on a call, map
  hits are recorded, absence leaves the record empty, and the next test starts with an empty record.

## Out of Scope
- The shared fixture implementation (procedure 01) and the module conversions (procedures 02-06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-003438 | 20261211-003438 | Files: tests/rag/ingestion/test_stub_dns_fixture.py (new). Module docstring names the full path per the repository docstring convention, module-level pytestmark = pytest.mark.characterization, four pins as the Method lists them, no local fixture definition. Pins request the shared fixture and read stub_dns.calls; the map-hit pin writes stub_dns.dns. Imports asyncio and pytest only, so the import-layer contract is untouched. The freshness pin is order-robust: pytest-randomly is active in this venv, and the assertion holds under any order because the fixture is function-scoped; it can only fail if the scope or the record ownership changes. |
| 2 | Add or update tests per Validation plan | Completed | 20261211-003438 | 20261211-003438 | Targeted run: 4 passed, 0 skipped. Freshness evidence used: the in-file freshness pin plus a mutation check, since pytest --count reruns are not available here. Mutation check, record made module-level (shared across tests): the absence pin and the freshness pin fail (2 failed, 2 passed), then reverted. grep -rn 'def stub_dns' tests/ reports only tests/conftest.py, so AC-002 holds. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-004245 | 20261211-004245 | Gates pass: ruff, check_test_taxonomy (characterization marker registered, tests/rag is not a classified area), check_mock_patch_targets (the module patches nothing), check_conftest_integrity, check_module_size_tools. No # mock-patch-ok marker needed. End-of-batch full suite awaiting end-of-batch full suite. |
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
- **Requirement ID**: REQ-003, REQ-007
- **Source issue**: issues/done/20261209-180646_test004_shared-stub-fixture.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-205909_test004_shared-stub-fixture.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-214320
- **Related target files**: `tests/rag/ingestion/test_stub_dns_fixture.py` (Plan target-table row 7, the
  `Create` row; its `Related Tests` cell names this same file, so per `tools/check_plan_target_rows.py`
  the only namer of that test path is its own row; this document carries no companion)
