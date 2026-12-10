# Put the resolver stub behind one shared fixture

## Priority
Medium

## Summary
The five crawler test modules each define their own `stub_dns` fixture because the root conftest has no
resolver stub. Move the resolver stub to one shared non-autouse fixture in `tests/conftest.py` and point
the five modules at it, keeping each pin's asserted behavior unchanged. The transport stub stays per-module.

## Background
- `tests/conftest.py` has no resolver or transport stub: it defines six autouse fixtures (F-001) and three
  named non-autouse fixtures (`firejail_on_path`, `isolated_subprocess_env`, `audit_client_fixture`)
  (Evidence: `Explicit in code`, Confidence High).
- The pattern is re-implemented inline in five modules, as one fixture named `stub_dns` per file:
  `tests/rag/ingestion/test_crawler_redirects.py` (9 pins take it, of 19), `tests/rag/ingestion/test_crawler_network_policy.py`
  (22 of 24), `tests/rag/ingestion/test_crawler_integration.py` (17 of 30), `tests/rag/ingestion/test_crawler_retry_boundary.py`
  (8 of 10), `tests/rag/ingestion/test_robots.py` (17 of 30) (Evidence: `Explicit in code`, Confidence High).
- The copies use the same boundary and the same body: each builds an async fake `getaddrinfo` and patches it
  on `asyncio.base_events.BaseEventLoop` (`test_crawler_redirects.py:92`, patch at line 110), because
  `host_is_public` resolves through the running loop; the copies differ only in docstring wording (Evidence:
  `Explicit in code`, Confidence High).
- No copy records whether the stub was called, so the pins that assert the resolver is not called do it
  another way: `test_crawler_redirects.py:188` patches a stub that raises for a host-less hop, and
  `test_crawler_network_policy.py:286` keeps a local call count. A shared fixture that records calls is the
  shape that would express the assertion directly (Evidence: `Derived from confirmed evidence`, Confidence Medium).
- This finding is `F-003` of `docs/test_audit_report.md`, Task `T-003`.
- `tests/` is a gate target for `tools/check_mock_patch_targets.py`, so a shared fixture that changes a
  patch target is checked by that gate (`rules/tool-gates.md`) (Evidence: `Explicit in code`,
  Confidence High).

## Problem
A policy change to the stub must be applied five times, and one module's copy can drift from the shared
behavior without any check. The drift risk is specific: a pin that asserts the resolver is never called
passes vacuously if its stub stops taking effect, which is the same silent-signal class the conftest
integrity guard exists for.

## Reason for Change
The five modules are the active crawl-scope test surface, so the duplication is being extended now
rather than sitting in older code. Consolidating before more pins are added keeps the asserted boundary
single, and the autouse scope has to be decided once, at the point the fixture is added.

## Implementation Intent
Add one non-autouse shared fixture in `tests/conftest.py` that supplies the resolver stub and a call
record, and convert the five modules to use it. Keep every pin's asserted behavior unchanged: this is a
refactor of test scaffolding, not a change to what the pins verify. Non-autouse is the maintainer's decision
(2026-12-09), so the fixture name is not registered in `tools/check_conftest_integrity.py`'s manifest.

## Target Files or Areas
- `tests/conftest.py`
- `tests/rag/ingestion/test_crawler_redirects.py`
- `tests/rag/ingestion/test_crawler_network_policy.py`
- `tests/rag/ingestion/test_crawler_integration.py`
- `tests/rag/ingestion/test_crawler_retry_boundary.py`
- `tests/rag/ingestion/test_robots.py`

## Required Changes
- One shared non-autouse fixture providing the resolver stub with a call record.
- Each module uses the shared fixture instead of its own `stub_dns`; the per-module definitions are removed.
- Pins that assert the resolver is not called use the call record instead of a raising stub or a local
  counter, without changing what they assert.
- No manifest change, because the fixture is non-autouse.

## Constraints
- Pin behavior is frozen: no assertion may change, and no pin may be dropped to make the conversion
  easier.
- The pins that assert the resolver is not called must still fail when the code resolves a host, so the
  call record must be observable per test rather than accumulated across tests.
- `tests/conftest.py` is a shared file that open procedures from other plans also edit; the change must
  touch only the new fixture and not the regions those procedures own.
- The stub must stay on the running loop's resolver boundary (`asyncio.base_events.BaseEventLoop.getaddrinfo`),
  because `host_is_public` resolves through the event loop, not through `socket.getaddrinfo`; a fixture that
  patches only `socket` would change what the pins verify.
- Keep the stub deterministic and free of real network access; no test may resolve a real host.

## Acceptance Criteria
- The five modules contain no resolver stub of their own; `grep` for the per-file `stub_dns` definitions
  finds none.
- All pins in the five modules pass under the documented full-suite command
  (`uv run pytest -n logical -m "not repo_scan" -v`, `rules/toolchain.md`), and the pins that assert the
  resolver is not called still fail when the code resolves, proving the shared stub takes effect.
- `uv run python tools/check_mock_patch_targets.py` and `uv run python tools/check_conftest_integrity.py`
  report nothing for the changed files.
- The fixture as written is non-autouse, matching the decision recorded in Unresolved Questions.

## Testing Expectations
- Unit pin for the shared fixture: the stub records whether it was called, and the record is reset
  between tests.
- The existing pins of the five modules are the regression set; run them individually and as part of the
  full suite.
- The conftest integrity gate, the mock patch-target gate, and `uv run python tools/run_validation_gates.py`
  after `git add -N` for any new file.
- No new behavior means no new documentation content beyond the decision record.

## Documentation Impact
No `docs/*.md` content change is expected. `rules/tool-gates.md`'s conftest-integrity row already describes
the gate, and `tools/TOOL_DESCRIPTIONS.md` needs no change because the tool's documented behavior does not
change. Do not add a per-file description of the fixture or a list of the modules using it, per
`skills/DESIGN.md` Docs content policy — remove. Record the autouse decision in this issue's Unresolved
Questions until the repository owner answers it.

## Out of Scope
- Changing what any crawler pin asserts, including the content-type, size-bound, and pinned-connection
  pins.
- The transport stub, which stays per-module per the maintainer's decision.
- The conftest autouse-fixture manifest coverage decision, which is
  `issues/20261209-180340_test001_conftest-manifest-coverage.md`.
- The skip-marker scope decision, which is `issues/20261209-180645_test003_skip-marker-rule-scope.md`.
- The `firejail_on_path` fixture and the `real_firejail_binary` fixture another plan's procedure adds.

## Dependencies
- Depends on `issues/20261209-180340_test001_conftest-manifest-coverage.md` only for the rule that decides
  whether a fixture name must be in the manifest; since this fixture is non-autouse, no registration is
  required and the order does not matter.
- Runs after the in-flight plan `plans/20261207-023442_ragrem008_rag-crawler-security-policy.md`, whose test
  pins in `tests/rag/ingestion/test_crawler_retry_boundary.py` are already written against the inline
  pattern; the conversion must preserve them.
- Shares `tests/conftest.py` with two open procedures from other plans:
  `implementations/20261207-191709_14_tests_conftest.py.md` (adds the non-autouse `real_firejail_binary`
  fixture) and `implementations/20261209-144659_10_tests_conftest.py.md` (changes the stand-in Writer's
  capacity comparison). Neither adds an autouse fixture, so neither conflicts; merge each shared file
  individually as those procedures state.

## Unresolved Questions
- Should the shared fixture be autouse or non-autouse. Resolved by the maintainer on 2026-12-09:
  non-autouse, so it is not registered in `tools/check_conftest_integrity.py`'s manifest.
- Whether the resolver stub and the transport stub should be one fixture or two. Resolved by the maintainer
  on 2026-12-09: one fixture supplying the resolver stub and its call record; the transport stub stays
  per-module.
- Whether pins that patch `asyncio.base_events.BaseEventLoop.getaddrinfo` are acceptable in a shared
  fixture, or whether the module's async boundary should stay inline. `不明`.

## AI Implementation Instruction
Treat this as a behavior-preserving refactor of test scaffolding: no assertion changes, no pin is
removed, and no pin is weakened. Add the fixture once in `tests/conftest.py`; do not create a second
fixture per module. Use the non-autouse form the maintainer recorded, and do not register the fixture name
in the conftest integrity manifest. Touch only the new fixture's region of the shared conftest, not the
regions the two open procedures own. Preserve the running-loop resolver boundary in the pins that assert
the resolver is not called.

## Traceability
- **Workflow phase**: issue-creator (from test-audit Tasks)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261209-180646
- **Related target files**: tests/conftest.py, tests/rag/ingestion/test_crawler_redirects.py, tests/rag/ingestion/test_crawler_network_policy.py, tests/rag/ingestion/test_crawler_integration.py, tests/rag/ingestion/test_crawler_retry_boundary.py, tests/rag/ingestion/test_robots.py
