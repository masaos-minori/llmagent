# Register every load-bearing autouse fixture in the conftest integrity manifest

## Priority
Medium

## Summary
Close the coverage gap in the conftest integrity guard: its required-fixture manifest names four
autouse fixtures while the root conftest defines six, so removal or de-autousing of two of them
passes the guard silently. The maintainer decided on 2026-12-09 that the guard owns manifest
completeness, so the guard gains the conftest-to-manifest comparison and the two fixtures are
registered.

## Background
- `tools/check_conftest_integrity.py` `REQUIRED_AUTOUSE_FIXTURES` (lines 66-71) names
  `_reset_tool_registry`, `_reset_web_search_health_and_metrics`, `_forbid_production_paths`,
  `_guard_production_db_files` (Evidence: `Explicit in code`, Confidence High).
- `tests/conftest.py` defines six autouse fixtures: the four above plus `_reset_db_write_gate`
  (line 399) and `_reset_config_loader_state` (line 518) (Evidence: `Explicit in code`,
  Confidence High). The tool reports `No findings` on the current repository, so the two
  unregistered fixtures are not protected.
- The tool's docstring (lines 28-34) states the manifest is deliberately hardcoded rather than
  auto-derived, because a fully automatic design "would need its own state file to compare
  against". That recorded trade-off is the decision this issue asks the maintainer to revisit
  (Evidence: `Needs confirmation`; see Unresolved Questions).
- The motivating incident in the same docstring (lines 22-27) is the class of failure this issue
  is about: a silent conftest regression produced about 130 order-dependent failures with no
  import error or collection failure.
- Both unregistered fixtures are state resets, so their loss is a cross-test pollution risk rather
  than a single-test failure. The pins that depend on them are the ones that do not reset the state
  themselves: `tests/agent/test_context.py:58` asserts `ConfigLoader._allowed_files` after
  `AgentContext()` construction, and `tests/shared/test_config_loader.py:235` pins that the reset
  happens after each test. The modules that call `restrict_to` directly do their own reset
  (`tests/shared/test_config_loader.py:33`, `tests/agent/test_config_permission_cross_server.py:15`),
  so the dependency on the fixture is the indirect path (Evidence: `Explicit in code`, Confidence High).

## Problem
The guard exists to make a silent harness regression visible, and it cannot do that for two of the
six fixtures it is currently exposed to. The current green run proves the manifest is complete only
against itself, not against the conftest.

## Reason for Change
Timing matters because the failure class is invisible at the moment it happens: nothing fails when
the fixture is removed, and the cost appears later as order-dependent failures across unrelated
modules. This is also the rule the next test-harness issue depends on: `issues/20261209-180646_test004_shared-stub-fixture.md`
adds a shared fixture whose registration depends on this issue's rule. That fixture is non-autouse per
the maintainer's 2026-12-09 decision, so it needs no registration, and the rule itself is what this
issue settles.

## Implementation Intent
Keep the guard narrow and read-only, as its docstring defines it. The maintainer settled the boundary on
2026-12-09: the guard verifies that every autouse fixture in the root conftest appears in the manifest,
so it gains the comparison between the conftest's autouse fixtures and the manifest and reports a fixture
the conftest has and the manifest does not. Register `_reset_db_write_gate` and `_reset_config_loader_state`
so the real conftest stays clean under the new rule. Do not add a state file, and do not broaden the check
to fixtures that are not autouse.

## Target Files or Areas
- `tools/check_conftest_integrity.py`
- `tests/tools/test_check_conftest_integrity.py`
- `tools/TOOL_DESCRIPTIONS.md` (the tool's row, if its documented behavior changes)

## Required Changes
- Register `_reset_db_write_gate` and `_reset_config_loader_state` in the manifest.
- Add the completeness comparison in `find_conftest_findings`, reusing the existing
  `extract_autouse_fixture_names` (lines 104-133), and report a fixture present in the conftest and absent
  from the manifest as a finding naming that fixture.
- Add pins for the new behavior in the tool's test module; keep the existing pins' asserted behavior
  unchanged, including `test_real_conftest_has_no_findings`, which is the pin that currently passes with
  two fixtures unregistered.

## Constraints
- The checker remains read-only and never imports a test module, so a module that raises at import
  time cannot make the gate fail (`rules/toolchain.md`, test-taxonomy gate note; `skills/DESIGN.md`
  is not the constraint here — the tool's own docstring is).
- The gate runs for a changed file under `tests/**` (`rules/tool-gates.md` row `A tests/**/conftest*
  file was changed`), so any new finding must be produced without changing `tests/conftest.py`.
- No state file, no cache, no self-modifying baseline.

## Acceptance Criteria
- The guard reports a finding when a fixture named in the manifest is removed from the conftest or
  is present but not autouse (the existing pins already assert this shape; keep them passing).
- A conftest containing an autouse fixture that the manifest does not name produces one finding naming
  that fixture, and the real repository conftest produces no finding after both fixtures are registered.
- `uv run python tools/check_conftest_integrity.py` reports `No findings` on the current repository
  after the change, and the tool's test module passes.

## Testing Expectations
- Unit pins in `tests/tools/test_check_conftest_integrity.py` using a temporary conftest fixture
  that is not in the manifest, asserting one finding naming it; and a pin for a fixture that is in
  the manifest, asserting no finding.
- A regression pin over the real `tests/conftest.py`: no finding, and every autouse fixture in it
  appears in the manifest.
- Gate run: `uv run python tools/check_conftest_integrity.py`; then `git add -N` for the new pins and
  `uv run python tools/run_validation_gates.py` per `AGENTS.md` Policy 9.
- `tools/check_tool_descriptions_sync.py` if the tool's documented behavior changes.

## Documentation Impact
Documentation must change only for the decision itself: the tool's docstring paragraph that records
the hardcoded-manifest trade-off must state that the guard verifies completeness, and
`tools/TOOL_DESCRIPTIONS.md` must match the tool as run, since a new finding category is added. No
`docs/*.md` content change is needed; the tool's docstring is already the record of the incident and the
trade-off. Do not add a file list or a per-fixture description table (per `skills/DESIGN.md` Docs content
policy — remove). The earlier `Needs confirmation` item about whether the manifest covers the required
fixtures is resolved by the 2026-12-09 decision, so no new inventory entry is added.

## Out of Scope
- Changing any fixture's behavior in `tests/conftest.py`.
- Extending the guard to non-autouse fixtures, module-level state, or fixtures outside the root
  conftest.
- The shared resolver/transport stub fixture, which is its own issue.
- The test-taxonomy checker's skip-marker rule, which is its own issue.

## Dependencies
- `issues/20261209-180646_test004_shared-stub-fixture.md` follows this issue's rule: a fixture that is
  autouse must be named in the manifest, one that is not autouse must not be. Its fixture is non-autouse,
  so it needs no registration and the order does not matter; run this issue first only to keep the rule
  record in one place.
- Open procedures that edit `tests/conftest.py` from other plans are siblings that must not be
  disturbed: `implementations/20261207-191709_14_tests_conftest.py.md` (adds the non-autouse
  `real_firejail_binary` fixture) and `implementations/20261209-144659_10_tests_conftest.py.md`
  (changes the stand-in Writer's capacity comparison). Neither adds an autouse fixture, so neither
  conflicts with this issue; the shared-file edits still merge individually, so this issue's changes
  must not rewrite the regions those procedures own.

## Unresolved Questions
- Does the guard own manifest completeness, or only the named list? Resolved by the maintainer on
  2026-12-09: the guard owns completeness, so it compares the root conftest's autouse fixtures
  against the manifest and reports a fixture that the conftest has and the manifest does not. The
  tool's docstring recorded the deliberate choice of a hardcoded list; that record is what this
  decision replaces.
- Which of `_reset_db_write_gate` and `_reset_config_loader_state` are load-bearing in the sense the
  manifest means. Resolved by the maintainer's 2026-12-09 completeness decision: under that rule every
  autouse fixture in the root conftest must be named, so both are registered and neither needs an
  exclusion reason.
- Whether the manifest's "load-bearing" wording needs a definition, since the current rule says a
  human must remember to update it and the current state shows that rule did not hold. `不明`.

## AI Implementation Instruction
Keep the change inside the checker and its test module. Do not rename fixtures, do not move fixtures
out of `tests/conftest.py`, and do not edit the regions `implementations/20261207-191709_14_tests_conftest.py.md`
and `implementations/20261209-144659_10_tests_conftest.py.md` own. If the completeness decision is
not recorded, implement only the manifest registration and report the design question instead of
choosing the design. Keep the checker read-only and free of a state file. Preserve the tool's output
shape (`No findings`, JSON format) so the existing gate hook and CI step keep working.

## Traceability
- **Workflow phase**: issue-creator (from test-audit Tasks)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261209-180340
- **Related target files**: tools/check_conftest_integrity.py, tests/tools/test_check_conftest_integrity.py, tools/TOOL_DESCRIPTIONS.md
