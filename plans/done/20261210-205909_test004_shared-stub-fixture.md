## Goal
- Move the resolver stub duplicated in five crawler test modules into one shared non-autouse fixture in `tests/conftest.py` that also records whether the stub was called, and point the five modules at it without changing any pin's asserted behavior.

## Priority
Medium

## Scope
- **In-Scope**: one non-autouse shared resolver-stub fixture in `tests/conftest.py` supplying a controllable host map and a per-test call record; removal of the five per-module `stub_dns` definitions; conversion of their 71 pins that request the fixture; a new characterization test module pinning the shared fixture's record semantics; preservation of the two pins whose stub bodies are semantically different (the host-less-hop raising stub and the DNS-rebinding stub).
- **Out-of-Scope**: the transport stubs, which stay per-module per the maintainer's decision; what any crawler pin asserts; `tests/mcp_servers/test_address_policy.py`, which patches `socket.getaddrinfo` for the MCP address policy (`resolve_public_addresses`), a different boundary and a different module under test; `tests/integration/test_shell_firejail_isolation.py`, whose `getaddrinfo` string is a subprocess probe inside a firejail run, not a patch; `tests/eventbus/conftest.py`, `tests/integration/conftest.py`, `tests/mcp_servers/conftest.py`; the conftest autouse-fixture manifest (the archived test001 Plan); the skip-marker rule (the test003 Plan); `tools/check_conftest_integrity.py`'s manifest and `tools/TOOL_DESCRIPTIONS.md`.
- **Dependencies**: no ordering dependency on another Plan or Issue. The shared-file constraint the source Issue recorded no longer binds: both procedures that were editing the same conftest region are archived and landed, and the in-flight crawler plan whose pins were written against the inline pattern is archived with its pins committed, so the conversion must preserve those pins rather than wait.

## Background
- `tools/check_conftest_integrity.py`'s manifest `REQUIRED_AUTOUSE_FIXTURES` names six autouse fixtures and its findings cover only fixtures decorated `autouse=True` (`extract_autouse_fixture_names`), so a non-autouse fixture needs no registration. Verified against the current source.
- `tests/conftest.py` today defines six autouse fixtures (`_reset_tool_registry`, `_reset_db_write_gate`, `_reset_web_search_health_and_metrics`, `_guard_production_db_files`, `_forbid_production_paths`, `_reset_config_loader_state`) and four named non-autouse fixtures (`real_firejail_binary` line 381, `firejail_on_path` line 392, `isolated_subprocess_env` line 483, `audit_client_fixture` line 693). The Issue's "three named non-autouse fixtures" is stale: `real_firejail_binary` has since landed. There is no resolver or transport stub.
- The five crawler modules each define their own `stub_dns` fixture with an identical body (`tests/rag/ingestion/test_crawler_redirects.py:84`, `tests/rag/ingestion/test_crawler_network_policy.py:43`, `tests/rag/ingestion/test_crawler_integration.py:29`, `tests/rag/ingestion/test_crawler_retry_boundary.py:39`, `tests/rag/ingestion/test_robots.py:41`); the copies differ only in docstring wording. Pin usage verified by AST: 9 of 19, 22 of 24, 17 of 30, 8 of 10, 17 of 30 (71 of 113 pins), exactly the Issue's numbers.
- The stub patches `asyncio.base_events.BaseEventLoop.getaddrinfo` (`tests/rag/ingestion/test_crawler_redirects.py:112` — the Issue's `:92` is the wrong line for the fixture; the definition is at line 84 and the patch at lines 111-112), because both rag policy points resolve through the running loop: `host_is_public` (defined at `scripts/rag/ingestion/crawler_utils.py:222`, resolving at line 237) and `resolve_and_classify` (defined at line 171, resolving at line 188), the single policy point `scripts/rag/ingestion/http_fetcher.py` and `scripts/rag/ingestion/robots.py` call. Patching `socket.getaddrinfo` instead would not intercept either.
- Two pins deliberately use a different stub body and a local mechanism: `tests/rag/ingestion/test_crawler_redirects.py:188` (`test_hop_without_host_refused_without_dns` installs a raising `failing_getaddrinfo` at lines 190-196) and `tests/rag/ingestion/test_crawler_network_policy.py:277` (`test_connection_targets_the_judged_address_not_a_rebinding` requests `stub_dns` but immediately overwrites the same patch point with a local `rebinding_getaddrinfo` and a `calls` counter at lines 286-296, answering public once and loopback afterwards). Corrected line citations against the current tree.
- `tests/rag/ingestion` has no local conftest; the root conftest is the only fixture source for these modules (conftests exist only under `tests/eventbus`, `tests/integration`, `tests/mcp_servers`).
- This finding is `F-003` of `docs/test_audit_report.md`, Task `T-003`.

## Problem
- A stub policy change must be applied five times, and one copy can drift from the shared behavior without any check. The concrete failure mode is a vacuous pass: a pin that asserts the resolver is never called still passes if its stub stops taking effect.
- Today no copy records whether the stub was called, so the "not called" assertion is expressed indirectly (a raising stub, or a local counter), and the indirect forms are exactly the ones a drifting copy can silently invalidate.
- Corrected against the current tree: the Issue's Dependency claims are stale. `implementations/20261207-191709_14_tests_conftest.py.md` and `implementations/20261209-144659_10_tests_conftest.py.md` are in `implementations/done/`, and `real_firejail_binary` is already in `tests/conftest.py`; `plans/20261207-023442_ragrem008_rag-crawler-security-policy.md` is in `plans/done/` and its `test_crawler_retry_boundary.py` pins are committed (the module's docstring cites ragrem008 at lines 5 and 29). Only the shared-file editing discipline remains live.

## Reason for Change
- The five modules are the active crawl-scope test surface: `test_crawler_retry_boundary.py` and `test_crawler_network_policy.py` were extended by the archived ragrem008 procedures inside the last 30 days, so consolidating before the next pin lands keeps one boundary instead of six.

## Implementation Intent
- Add the fixture once in `tests/conftest.py`, non-autouse, with the body the five copies already share plus a per-test call record; keep the patch point exactly where the copies patch it. Remove the five definitions and convert the pins that request the fixture to the shared one. Keep the two pins whose stub behavior the shared fixture cannot express (raising stub, rebinding stub) inline, because replacing them would change what they assert. Add a small characterization module that pins the shared fixture's semantics: the record fills when the resolver runs, stays empty when it does not, and is fresh per test.

## Requirements
- `REQ-001`: `tests/conftest.py` defines one non-autouse fixture supplying the resolver stub: a controllable host map, literal-IP pass-through, fail-closed empty answer for an unknown non-literal host, and a call record of the hosts the stub was asked about; the stub is patched on `asyncio.base_events.BaseEventLoop.getaddrinfo` and nowhere else.
- `REQ-002`: the five crawler modules contain no resolver-stub definition of their own; every pin that requested the per-module fixture requests the shared one, and no pin is dropped, renamed, or weakened (113 pins stay 113).
- `REQ-003`: the call record is observable per test and never accumulates across tests.
- `REQ-004`: pins whose stub body is semantically different from the shared body keep their inline stub and their asserted behavior: the host-less-hop raising pin and the DNS-rebinding pin.
- `REQ-005`: the stub stays deterministic and never resolves a real host; the running-loop boundary is preserved, because both rag policy points resolve through the loop's `getaddrinfo`.
- `REQ-006`: no manifest change: the fixture is non-autouse, so `tools/check_conftest_integrity.py`'s `REQUIRED_AUTOUSE_FIXTURES` is untouched, and no other checker's documented behavior changes.
- `REQ-007`: a new characterization test module pins the shared fixture's record semantics (records a call, records nothing when the resolver is unused, fresh record per test).

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8's Implementation Target Files Validation
passed for every row — see `rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/conftest.py` | Add the shared non-autouse resolver-stub fixture with the host map and the call record; touch only that new fixture's region | The five modules duplicate the same stub; the shared owner of the resolver boundary is the root conftest | REQ-001, REQ-003, REQ-005, REQ-006, AC-001, AC-004, AC-005 | `tests/conftest.py` has six autouse fixtures and four named non-autouse fixtures (`real_firejail_binary` line 381, `firejail_on_path` line 392, `isolated_subprocess_env` line 483, `audit_client_fixture` line 693) and no resolver stub; `tools/check_conftest_integrity.py`'s `REQUIRED_AUTOUSE_FIXTURES` (line 76) and `extract_autouse_fixture_names` (line 116) cover autouse fixtures only; the file is 28746 B | `tests/tools/test_check_conftest_integrity.py` | Verified |
| `tests/rag/ingestion/test_crawler_redirects.py` | Remove the local `stub_dns` (line 84); point its 9 pins at the shared fixture; keep the raising-stub pin (`test_hop_without_host_refused_without_dns`, line 188) inline | The copy is one of the five duplicates; one pin's stub body is semantically different | REQ-002, REQ-004, REQ-005, AC-002, AC-003 | 19 `def test_` definitions, 9 requesting `stub_dns` (AST-verified); patch site at lines 111-112; raising stub at lines 190-196 | `tests/rag/ingestion/test_crawler_redirects.py` | Verified |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Remove the local `stub_dns` (line 43); point its 22 pins at the shared fixture; the rebinding pin (`test_connection_targets_the_judged_address_not_a_rebinding`, line 277) keeps its own overriding stub | The copy is one of the five duplicates; one pin needs a per-call changing answer | REQ-002, REQ-004, REQ-005, AC-002, AC-003 | 24 `def test_` definitions, 22 requesting `stub_dns` (AST-verified); the rebinding pin requests `stub_dns` and overwrites the same patch point with a local `rebinding_getaddrinfo` and `calls` counter at lines 286-296 | `tests/rag/ingestion/test_crawler_network_policy.py` | Verified |
| `tests/rag/ingestion/test_crawler_integration.py` | Remove the local `stub_dns` (line 29) and point its 17 pins at the shared fixture | The copy is one of the five duplicates | REQ-002, REQ-005, AC-002 | 30 `def test_` definitions, 17 requesting `stub_dns` (AST-verified); body identical to `test_crawler_redirects.py` except the docstring | `tests/rag/ingestion/test_crawler_integration.py` | Verified |
| `tests/rag/ingestion/test_crawler_retry_boundary.py` | Remove the local `stub_dns` (line 39) and point its 8 pins at the shared fixture, preserving the ragrem008 pins already committed in this module | The copy is one of the five duplicates; its pins are the newest and must not change | REQ-002, REQ-005, AC-002, AC-003 | 10 `def test_` definitions, 8 requesting `stub_dns` (AST-verified); the module docstring cites ragrem008 at lines 5 and 29; `plans/done/20261207-023442_ragrem008_rag-crawler-security-policy.md` is archived | `tests/rag/ingestion/test_crawler_retry_boundary.py` | Verified |
| `tests/rag/ingestion/test_robots.py` | Remove the local `stub_dns` (line 41) and point its 17 pins at the shared fixture | The copy is one of the five duplicates; the robots path resolves through the same policy point | REQ-002, REQ-005, AC-002 | 30 `def test_` definitions, 17 requesting `stub_dns` (AST-verified); `scripts/rag/ingestion/robots.py:83` calls `resolve_and_classify`, which resolves through the loop's `getaddrinfo` | `tests/rag/ingestion/test_robots.py` | Verified |
| `tests/rag/ingestion/test_stub_dns_fixture.py` | New file: pins the shared fixture's record semantics with the `characterization` marker | The record is new behavior of the shared fixture and has no pin; no existing module owns the root conftest's fixtures | REQ-003, REQ-007, AC-002, AC-004 | New file; its directory exists. `tools/check_test_taxonomy.py`'s `CLASSIFIED_AREAS` (lines 66-70) covers `tests/agent`, `tests/shared`, `tests/mcp_servers/mdq` only, and the new module will carry a registered `characterization` marker (line 71), so `scan_modules` reports nothing for it (verified: the checker exits 0 today) | `tests/rag/ingestion/test_stub_dns_fixture.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/crawler_utils.py` | Establishes the boundary the stub must intercept: `host_is_public` (line 222) and `resolve_and_classify` (line 171) both resolve via `asyncio.get_event_loop().getaddrinfo` (lines 237 and 188) | REQ-001, REQ-005 |
| `scripts/rag/ingestion/http_fetcher.py` | Confirms the fetch path resolves once and pins (`resolve_and_classify` at lines 132 and 257), which is what the rebinding pin proves | REQ-004, REQ-005 |
| `scripts/rag/ingestion/robots.py` | Confirms the robots path uses the same policy point (line 83), so `tests/rag/ingestion/test_robots.py` needs the same stub | REQ-002, row 6 |
| `tools/check_conftest_integrity.py` | Confirms a non-autouse fixture is not a finding: `REQUIRED_AUTOUSE_FIXTURES` (line 76) and `extract_autouse_fixture_names` (line 116) cover `autouse=True` only | REQ-006, AC-004 |
| `tools/check_mock_patch_targets.py` | Confirms the gate reads `patch("module.Symbol")` literals in `tests/**/test_*.py`; the conversion uses `monkeypatch.setattr`, so no new finding and no `# mock-patch-ok` marker is needed | AC-004 |
| `tools/check_test_taxonomy.py` | Confirms the new module's classification obligation: `CLASSIFIED_AREAS` (lines 66-70) excludes `tests/rag`, and markers are read from the AST | REQ-007, AC-004 |
| `rules/toolchain.md` | The documented full-suite command and the `-n logical` convention used by the acceptance criteria | AC-003 |
| `tests/mcp_servers/test_address_policy.py` | Confirms the excluded boundary: it patches `socket.getaddrinfo` (lines 148, 163) for the MCP address policy, which is a different resolution path | Out-of-Scope |
| `tests/integration/test_shell_firejail_isolation.py` | Confirms the excluded site: its `socket.getaddrinfo` text (line 127) is a subprocess probe string inside a firejail run, not a patch | Out-of-Scope |
| `implementations/done/20261207-191709_14_tests_conftest.py.md` | Names the conftest region it already wrote (`real_firejail_binary`), so the new fixture must be placed outside that region | Constraints |
| `implementations/done/20261209-144659_10_tests_conftest.py.md` | Names the conftest region it already wrote (the stand-in Writer's capacity comparison), so the new fixture must be placed outside that region | Constraints |
| `plans/done/20261207-023442_ragrem008_rag-crawler-security-policy.md` | Names the pins in `tests/rag/ingestion/test_crawler_retry_boundary.py` that the conversion must preserve unchanged | REQ-002, AC-003 |
| `pyproject.toml` | The registered markers (`characterization`, `contract`) the new module must use, and the `testpaths`/`asyncio_mode` settings that collect the new module | REQ-007 |

## Acceptance Criteria
- `AC-001` (REQ-001, REQ-006): `tests/conftest.py` carries one non-autouse resolver-stub fixture, and `grep -n "autouse" tests/conftest.py` still lists exactly the six fixtures `REQUIRED_AUTOUSE_FIXTURES` names; `uv run python tools/check_conftest_integrity.py` reports no findings.
- `AC-002` (REQ-002, REQ-003, REQ-007): `grep -rn "def stub_dns" tests/rag/ingestion/` returns nothing; 113 pins remain across the five modules; the new module's pins show the record filling when the resolver runs, staying empty when it does not, and being fresh in the next test.
- `AC-003` (REQ-002, REQ-004, REQ-005): `uv run pytest tests/rag/ingestion/test_crawler_redirects.py tests/rag/ingestion/test_crawler_network_policy.py tests/rag/ingestion/test_crawler_integration.py tests/rag/ingestion/test_crawler_retry_boundary.py tests/rag/ingestion/test_robots.py -q` reports 117 passed with 0 skipped, matching the pre-change baseline recorded at the Evidence revision, and the full documented suite command reports no new failure; deliberately un-patching the shared stub makes the resolver-dependent pins fail, proving the shared stub takes effect.
- `AC-004` (REQ-006): `uv run python tools/check_mock_patch_targets.py`, `uv run python tools/check_test_taxonomy.py`, and `uv run python tools/check_conftest_integrity.py` report nothing for the changed files.
- `AC-005` (REQ-001, REQ-005): no pin resolves a real host: the five modules run with no network and produce the same results in two consecutive runs, and the shared fixture patches only `asyncio.base_events.BaseEventLoop.getaddrinfo`.
- `AC-006`: `git add -N` for the new file, then `uv run python tools/run_validation_gates.py`, reports nothing for the changed files.

## Tests
- `REQ-003`/`REQ-007`: characterization pins in `tests/rag/ingestion/test_stub_dns_fixture.py`: a call through the loop resolver fills the record; a test that never resolves leaves it empty; a second test starts with an empty record even though the first one recorded calls.
- `REQ-001`/`REQ-002`: the existing 113 pins of the five modules are the regression set, run per module and as part of the full suite. The pre-change baseline is recorded here: 117 passed for the five modules and 510 passed for `tests/rag/ingestion/` at the Evidence revision.
- `REQ-004`: the two specialized pins keep their own stub behavior and their assertions are byte-identical after the conversion (`test_hop_without_host_refused_without_dns`, which never requests the fixture; `test_connection_targets_the_judged_address_not_a_rebinding`, which requests it and then overrides the patch point with its local stub).
- Drift proof for the Problem's vacuous-pass risk: with the shared fixture's patch line temporarily removed, the resolver-dependent pins must fail; the failure is reported in the procedure's evidence, not left as an assumption.
- Gates: the conftest integrity gate, the mock patch-target gate, the test-taxonomy gate, and `uv run python tools/run_validation_gates.py` after `git add -N` for the new file.

## Documentation Impact
N/A: no `docs/*.md` content change. The change adds no new checker, no new governance rule,
and no change to any documented tool behavior, so no row in the governance documents named
through `docs/00_index.md`'s "Document References by Task" table requires an edit. The
non-autouse decision is recorded in this Plan's Design section. Per `skills/DESIGN.md` Docs
content policy, no per-file description of the fixture and no list of the modules using it is
added to any document.

## Assumptions
- Keeping the fixture name `stub_dns` in `tests/conftest.py` minimizes pin churn: the 71 pins keep their parameter name and only change how they reach the map. Renaming it is a style choice, not a requirement.
- `tests/rag/ingestion` has no local conftest today, so the root conftest is the only fixture source the five modules see; the conversion cannot be shadowed by a nearer conftest.
- `tests/rag` is not a classified taxonomy area, so the new module cannot produce an `unclassified-module` finding; it still carries a registered `characterization` marker so it stays classified if the area is ever added.
- The new fixture is added as a self-contained region at the end of the fixture region of `tests/conftest.py`, outside the regions the two archived procedures wrote.
- The Validation quality analysis baseline is `N/A: no Python target under scripts/ or tools/` — every row of this Plan is under `tests/` — so radon/vulture/bandit and the diff-cover baseline are not run for this Plan; the regression evidence is the recorded pytest baseline instead.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether pins that patch `asyncio.base_events.BaseEventLoop.getaddrinfo` are acceptable inside a shared fixture, or whether the async boundary should stay inline in each module (the Issue's remaining open question). Recommendation: shared for the 71 pins that use the standard body, inline for the two pins whose stub body is semantically different; the fixture patches exactly the point the five copies patch today, so no pin's boundary changes. | No owner record for this question. Whether the owner would additionally require the two specialized pins to be expressible through the fixture (which would need an override mechanism the current copies do not have) is a preference, not a repository fact | Owner confirmation at implementation review. Both placements are inside rows already in this table and no symbol contract changes, so the Plan proceeds with the recommendation; a later owner preference for an override hook is an amendment that adds a method to the same fixture | False |
| UNK-02 | The shape of the shared fixture's return value: recommendation is an object exposing the host map and the call record (`stub_dns.dns`, `stub_dns.calls`), converting the 71 pins' `stub_dns["host"] = [...]` writes to `stub_dns.dns[...] = [...]`; the alternative is returning a plain dict and providing the record through a separate fixture, which leaves the Issue's "record calls" intent unmet | No repository precedent for a fixture that returns a record object (`audit_client_fixture` returns a callable factory, `real_firejail_binary` returns a string), so the shape is a design choice the owner may want to fix repo-wide | Owner confirmation. The choice changes only the mechanical form of the conversions already scoped in rows 2-6 and the new module's pins, not which files change; if the object form is rejected, the fallback is the dict form plus a separate record fixture in the same rows | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/conftest.py` | Modify | The root conftest provides fixtures to every test module in the suite; a new non-autouse fixture affects only the modules that request it, but an error here breaks collection for all 5000+ tests. Two archived procedures already own regions of this file | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_redirects.py` | Modify | One test module; 9 pins re-pointed | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Modify | One test module; 22 pins re-pointed, one pin keeps its own overriding stub | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | One test module; 17 pins re-pointed | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_retry_boundary.py` | Modify | One test module; 8 pins re-pointed; its committed ragrem008 pins are the preservation target | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_robots.py` | Modify | One test module; 17 pins re-pointed | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_stub_dns_fixture.py` | Create | One new test module, discovered by `testpaths = ["tests"]`; no importer exists | N/A (new) | N/A (new) | not applicable (rsynced) |

## Design
- One owner for the resolver boundary. The shared fixture lives in `tests/conftest.py` and is non-autouse, per the maintainer's decision: a module opts in by naming it, so no unrelated test module's loop resolver is touched, and the conftest integrity manifest stays untouched because it tracks `autouse=True` only.
- Boundary is preserved verbatim. The fixture patches `asyncio.base_events.BaseEventLoop.getaddrinfo` exactly where the five copies patch it, because `host_is_public` and `resolve_and_classify` resolve through `asyncio.get_event_loop().getaddrinfo`; patching `socket.getaddrinfo` would intercept neither and would silently turn the pins into vacuous passes — the failure mode the Issue's Problem names.
- Call record. The fixture records each host the stub was asked about, per test, and the record cannot leak between tests: the patch is installed through the function-scoped `monkeypatch` fixture, so it is undone at the end of each test, and the record is created inside the fixture call. Function scope is also what keeps the record per-worker under `-n logical`.
- Two pins keep their own stub behavior. The raising stub (`test_hop_without_host_refused_without_dns`) does not request `stub_dns` at all, so removing the module's definition cannot reach it; its `failing_getaddrinfo` stays. The rebinding pin (`test_connection_targets_the_judged_address_not_a_rebinding`) requests `stub_dns`, so after conversion it requests the shared fixture and then immediately overwrites the same patch point with its local `rebinding_getaddrinfo` and `calls` counter. Its parameter list and assertions stay byte-identical, and the shared fixture's own answer is never consulted there because the later patch wins; converting it onto the shared map instead would require a per-call changing answer the shared body does not have, and would change the code the pin drives. Their vacuous-pass risk is addressed by the drift proof in Tests rather than by consolidation.
- Consumer scan: no persisted schema, public API, or shared constant changes, and no symbol is removed that other modules call — the removed names are pytest fixture parameters, resolved by pytest per test module — so `tools/scan_change_consumers.py` does not apply. Predictable fallout checks considered: pinned counts (no test counts these modules' pin totals; `tests/rag/ingestion/test_crawler_integration.py`'s `len(...)` assertions count files and HTTP calls, not pins), tool inventory (no tool changes), skill size ceilings (no skill or rule file changes), module size gate (no `scripts/` or `tools/` module changes; `tests/conftest.py` is not a checked target today, and its growth is one fixture).
- Fixture placement: a new self-contained region of `tests/conftest.py`, outside the regions the two archived procedures wrote (`real_firejail_binary` at line 381, the stand-in Writer's capacity comparison in the `_reset_config_loader_state` region), so no procedure's recorded region is rewritten.
- Naming and return shape are recorded as Unknowns with recommendations (UNK-01, UNK-02) rather than decided silently; neither changes which files this Plan touches.
- New-module placement: `tests/rag/ingestion/`, next to the modules that use the fixture, carrying `pytest.mark.characterization` because it records the fixture's observed behavior with no requirement source.

## Implementation steps
1. **Phase 1: Shared fixture**
   - [ ] Add the non-autouse resolver-stub fixture with the host map and the per-test call record, in a new region of `tests/conftest.py`, and add only the imports it needs (`asyncio.base_events`, `ipaddress`, `socket`) (REQ-001, REQ-003, REQ-005; `tests/conftest.py`)
2. **Phase 2: Module conversion**
   - [ ] Remove the local `stub_dns` definition and point its 9 pins at the shared fixture, keeping the raising-stub pin inline (REQ-002, REQ-004; `tests/rag/ingestion/test_crawler_redirects.py`)
   - [ ] Remove the local `stub_dns` definition and point its 22 pins at the shared fixture, keeping the rebinding pin inline (REQ-002, REQ-004; `tests/rag/ingestion/test_crawler_network_policy.py`)
   - [ ] Remove the local `stub_dns` definition and point its 17 pins at the shared fixture (REQ-002; `tests/rag/ingestion/test_crawler_integration.py`)
   - [ ] Remove the local `stub_dns` definition and point its 8 pins at the shared fixture, preserving the committed ragrem008 pins (REQ-002; `tests/rag/ingestion/test_crawler_retry_boundary.py`)
   - [ ] Remove the local `stub_dns` definition and point its 17 pins at the shared fixture (REQ-002; `tests/rag/ingestion/test_robots.py`)
3. **Phase 3: Fixture pins**
   - [ ] Add the characterization pins for record-filled, record-empty, and fresh-record-per-test semantics (REQ-003, REQ-007; `tests/rag/ingestion/test_stub_dns_fixture.py`)
4. **Phase 4: Verification**
   - [ ] Run the five modules and compare against the recorded 117-pass baseline, run `tests/rag/ingestion/` against the 510-pass baseline, and run the drift proof (un-patching the shared stub must fail the resolver-dependent pins) (REQ-002, REQ-004, AC-003)
   - [ ] Run `uv run python tools/check_conftest_integrity.py`, `uv run python tools/check_mock_patch_targets.py`, `uv run python tools/check_test_taxonomy.py`, and after `git add -N` for the new file `uv run python tools/run_validation_gates.py` (REQ-006, AC-004, AC-006)
   - [ ] Deployment validation check: no new copy line is needed — every row is a `tests/` file and `deploy/deploy.sh` already rsyncs `tests/` (line 204); confirm the deploy script is untouched (REQ-006; `tests/conftest.py`)

### Release units
**Unit**: fixture-and-modules | **Phases**: 1, 2, 3 | **Reason**: removing a module's local stub before the shared fixture exists makes that module's pins resolve a real host or error at fixture lookup, and the new fixture alone has no pin until Phase 3 lands; no member passes the full validation on its own.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/conftest.py` | Gate (manifest consistency) | `uv run python tools/check_conftest_integrity.py` | No findings; the manifest still matches the six autouse fixtures exactly |
| `tests/conftest.py`, `tests/rag/ingestion/test_stub_dns_fixture.py` | Unit (fixture semantics) | `uv run pytest tests/rag/ingestion/test_stub_dns_fixture.py -q` | All pins pass: record fills on a resolver call, stays empty without one, is fresh in the next test |
| Five crawler modules | Integration regression against the recorded baseline | `uv run pytest tests/rag/ingestion/test_crawler_redirects.py tests/rag/ingestion/test_crawler_network_policy.py tests/rag/ingestion/test_crawler_integration.py tests/rag/ingestion/test_crawler_retry_boundary.py tests/rag/ingestion/test_robots.py -q` | 117 passed, 0 skipped (the pre-change number), and `grep -rn "def stub_dns" tests/rag/ingestion/` returns nothing |
| Five crawler modules | Full suite | `uv run pytest -n logical -m "not repo_scan" -v` (`rules/toolchain.md`) | No new failure; `tests/rag/ingestion/` stays at 510 passed plus the new module's pins |
| Five crawler modules | Drift proof (vacuous-pass guard) | Temporarily remove the shared fixture's `monkeypatch.setattr` line, run the five modules, then restore it | Resolver-dependent pins fail, proving the shared stub takes effect and the assertions are not vacuous |
| All rows | Mock patch-target gate | `uv run python tools/check_mock_patch_targets.py` | No findings |
| `tests/rag/ingestion/test_stub_dns_fixture.py` | Taxonomy gate | `uv run python tools/check_test_taxonomy.py` | No findings for the new module |
| All rows | Full gate pass | `git add -N tests/rag/ingestion/test_stub_dns_fixture.py`, then `uv run python tools/run_validation_gates.py` | Reports nothing for the changed files |

## Risks
- **Risk**: a converted pin passes vacuously because the shared fixture stopped taking effect (the exact drift the Issue describes) → **Mitigation**: the drift proof in the Validation plan runs once per landing, and `tests/rag/ingestion/test_stub_dns_fixture.py` pins the semantics directly; the acceptance criterion requires 117 passed with 0 skipped against a baseline recorded at the Evidence revision.
- **Risk**: the conversion silently changes what a pin asserts (a weakened assertion while renaming fixture parameters across 71 pins) → **Mitigation**: Phase 2 changes only fixture parameters and the map access form, no assertion lines; each procedure's diff must show assertion lines unchanged, and the per-module pass counts (19, 24, 30, 10, 30) are the check.
- **Risk**: the rebinding pin is "simplified" onto the shared map, destroying the DNS-rebinding guarantee the archived ragrem008 Plan added it for → **Mitigation**: REQ-004 names it as an inline-kept pin, and the Plan records its current line range so a procedure can verify the body is untouched.
- **Risk**: editing the shared conftest conflicts with a later procedure that owns a different region of the same file → **Mitigation**: the new fixture is a self-contained region placed outside the two archived procedures' regions; each shared-file merge is performed individually as those procedures state.
- **Risk**: an object-shaped fixture forces a mechanical rewrite of 71 map writes, widening the diff of a behavior-preserving refactor → **Mitigation**: UNK-02 records the alternative (plain dict plus a separate record fixture) as an approved fallback that keeps every target row, so the conversion can fall back without a Plan amendment if the rewrite proves error-prone.
- **Risk**: a new test module under `tests/rag/ingestion` is unclassified if `tests/rag` is later added to `CLASSIFIED_AREAS` → **Mitigation**: the module carries a registered `characterization` marker from the start.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Shared fixture (`tests/conftest.py`) | Completed | — | — | Procedure for tests/conftest.py archived under implementations/done/. The shared fixture landed as the StubDns NamedTuple plus the non-autouse stub_dns fixture, appended as a new region after audit_client_fixture; imports asyncio, ipaddress, socket added for the patch point; no existing line was edited. check_conftest_integrity reports no finding and the autouse-fixture manifest is untouched. |
| 2 | Phase 2: Module conversion (rows 2-6) | Completed | — | — | Procedures for the five crawler modules archived. Each module fixture definition was deleted and its requesting pins converted to the shared fixture through tools/replace_stub_dns_pins.py; the two semantically different stub bodies stay inline and byte-identical. Per-module definition and requesting-pin counts match the pre-change baselines. |
| 3 | Phase 3: Fixture pins (`tests/rag/ingestion/test_stub_dns_fixture.py`) | Completed | — | — | Characterization module archived under implementations/done/ with a module-level characterization marker and four pins: the record fills on a resolver call, stays empty without one, is fresh per test, and the shared definition is the only one in tests/. Mutation check: making the record module-level shared fails the absence and freshness pins, then reverted. |
| 4 | Phase 4: Verification | Completed | — | — | Verification complete. The five modules match their pre-change pass baseline and tests/rag/ingestion stays at its baseline plus the new module. Drift proof: disabling the shared patch line fails the resolver-dependent pins while the rest pass, so no pin is vacuous; the retry-boundary pins use the stub only for network isolation and are evidenced by byte identity. grep for a stub_dns definition under tests/ reports only tests/conftest.py. Gates pass: check_conftest_integrity, check_mock_patch_targets, check_test_taxonomy, run_validation_gates. Deploy check: no new copy line is needed because deploy.sh already rsyncs tests/, and deploy.sh is untouched. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-214320_01_tests_conftest.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261210-214320_02_tests_rag_ingestion_test_crawler_redirects.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-214320_03_tests_rag_ingestion_test_crawler_network_policy.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-214320_04_tests_rag_ingestion_test_crawler_integration.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-214320_05_tests_rag_ingestion_test_crawler_retry_boundary.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-214320_06_tests_rag_ingestion_test_robots.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-214320_07_tests_rag_ingestion_test_stub_dns_fixture.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261209-180646_test004_shared-stub-fixture.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-205909
- **Evidence revision**: 05a39e5497a7a7f7d501d1302682d0cdbb7d9337
- **Related target files**: `tests/conftest.py`, `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_crawler_network_policy.py`, `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_retry_boundary.py`, `tests/rag/ingestion/test_robots.py`, `tests/rag/ingestion/test_stub_dns_fixture.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes ("One shared non-autouse fixture providing the resolver stub with a call record") | `tests/conftest.py` | 1, 4 | AC-001, AC-005 | `tests/rag/ingestion/test_stub_dns_fixture.py`, `tools/check_conftest_integrity.py` gate | Explicit in issue |
| REQ-002 | Issue Required Changes and Constraints ("no pin may be dropped") | `tests/rag/ingestion/test_crawler_redirects.py` | 2, 4 | AC-002, AC-003 | `tests/rag/ingestion/test_crawler_redirects.py` | Explicit in issue |
| REQ-002 | Issue Required Changes and Constraints | `tests/rag/ingestion/test_crawler_network_policy.py` | 2, 4 | AC-002, AC-003 | `tests/rag/ingestion/test_crawler_network_policy.py` | Explicit in issue |
| REQ-002 | Issue Required Changes and Constraints | `tests/rag/ingestion/test_crawler_integration.py` | 2, 4 | AC-002, AC-003 | `tests/rag/ingestion/test_crawler_integration.py` | Explicit in issue |
| REQ-002 | Issue Dependencies (preserve the archived crawler plan's pins) | `tests/rag/ingestion/test_crawler_retry_boundary.py` | 2, 4 | AC-002, AC-003 | `tests/rag/ingestion/test_crawler_retry_boundary.py` | Explicit in issue |
| REQ-002 | Issue Required Changes | `tests/rag/ingestion/test_robots.py` | 2, 4 | AC-002, AC-003 | `tests/rag/ingestion/test_robots.py` | Explicit in issue |
| REQ-003 | Issue Constraints ("the call record must be observable per test rather than accumulated across tests") | `tests/conftest.py` | 1, 4 | AC-002 | `tests/rag/ingestion/test_stub_dns_fixture.py` | Explicit in issue |
| REQ-003 | Issue Constraints | `tests/rag/ingestion/test_stub_dns_fixture.py` | 3, 4 | AC-002 | `tests/rag/ingestion/test_stub_dns_fixture.py` | Derived from confirmed evidence |
| REQ-004 | Issue Constraints ("must still fail when the code resolves a host") and Background (the raising stub and the local counter) | `tests/rag/ingestion/test_crawler_redirects.py` | 2, 4 | AC-003 | `tests/rag/ingestion/test_crawler_redirects.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints and Background (local call count) | `tests/rag/ingestion/test_crawler_network_policy.py` | 2, 4 | AC-003 | `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-005 | Issue Constraints (running-loop resolver boundary, no real network) | `tests/conftest.py` | 1, 4 | AC-005 | `tests/rag/ingestion/test_crawler_redirects.py`, drift proof | Explicit in issue |
| REQ-006 | Issue Required Changes ("No manifest change") and Constraints | `tests/conftest.py` | 1, 4 | AC-001, AC-004 | `tools/check_conftest_integrity.py`, `tools/check_mock_patch_targets.py` | Explicit in issue |
| REQ-007 | Issue Testing Expectations ("Unit pin for the shared fixture") | `tests/rag/ingestion/test_stub_dns_fixture.py` | 3, 4 | AC-002 | `tests/rag/ingestion/test_stub_dns_fixture.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-214320 -->
