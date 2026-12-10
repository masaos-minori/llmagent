# Close the autouse-fixture manifest gap in tools/check_conftest_integrity.py

## Goal

Make `REQUIRED_AUTOUSE_FIXTURES` cover every autouse fixture the root conftest defines, and make the
checker report the reverse direction (an autouse fixture the manifest does not name), so adding an
autouse fixture without registering it fails the pre-commit gate instead of surfacing as
order-dependent test pollution weeks later.

## Scope

**Release unit**: N/A: not part of a release unit

In scope:
- Register `_reset_db_write_gate` and `_reset_config_loader_state` in `REQUIRED_AUTOUSE_FIXTURES`.
- Add the reverse comparison to `find_conftest_findings` with a new category
  `conftest-fixture-not-registered` (the name fixed by the Plan, `REQ-002`).
- Rewrite the manifest comment and the docstring counts so the documented rule is manifest
  completeness rather than "load-bearing" fixtures.

Out of scope: `tests/conftest.py`, `tests/tools/test_check_conftest_integrity.py` (Procedure 2),
`tools/TOOL_DESCRIPTIONS.md` (Procedure 3), `tools/run_validation_gates.py` and its gate mapping,
`.pre-commit-config.yaml`. See Out of Scope.

## Assumptions

- `tests/conftest.py` currently defines six autouse fixtures: `_reset_tool_registry`,
  `_reset_db_write_gate`, `_reset_web_search_health_and_metrics`, `_guard_production_db_files`,
  `_forbid_production_paths`, `_reset_config_loader_state` (`tests/conftest.py:405, 423, 440, 469,
  504, 542`); the manifest names four of them (`tools/check_conftest_integrity.py:66-71`). Verified
  by running `extract_autouse_fixture_names` at `20261210-140758`.
- `tests/conftest.py` MUST NOT be modified by this procedure; it is the input the manifest must
  cover (Plan Architecture Decisions). Procedure 2 adds a fixture only to
  `tests/tools/test_check_conftest_integrity.py`.
- The reverse check is safe to make a hard failure: the current conftest produces zero reverse
  findings once the two names are registered, which the existing real-repository pin
  `test_real_conftest_has_no_findings` (`tests/tools/test_check_conftest_integrity.py:176-181`)
  asserts today and Procedure 2 keeps asserting with the six-name manifest.
- The checker stays read-only and AST-based, and never imports a test module
  (`tools/check_conftest_integrity.py:104-133`).

## Design decisions

- The reverse comparison reuses `found_fixtures`, the set `find_conftest_findings` already computes
  (`tools/check_conftest_integrity.py:154-155`); no second parse of `tests/conftest.py`.
- The comparison uses the `required_fixtures` parameter, not the module constant, so the tests can
  exercise both directions with a manifest tuple of their own (the existing tests already pass one
  explicitly, `tests/tools/test_check_conftest_integrity.py:39, 147-149`).
- Iteration is `sorted(found_fixtures - set(required_fixtures))`. `extract_autouse_fixture_names`
  returns a `set` (`tools/check_conftest_integrity.py:104-133`), so an unsorted loop would emit
  findings in arbitrary order and make the pins that assert `findings[0]` unstable (Plan Architecture
  Decisions).
- The forward loop is left unchanged: it already iterates the manifest tuple in a fixed order.
- Manifest grouping: register the two new names next to the existing state-reset entries, so the
  tuple reads as "resets then guards", matching the docstring wording the rewrite introduces.
- Category name: `conftest-fixture-not-registered`, the value the Plan freezes for `REQ-002`. It keeps
  the existing `conftest-` prefix convention (`conftest-missing`, `conftest-suspicious-backup-file`,
  `conftest-missing-fixture`). The finding reports the conftest path in the `file` field, consistent
  with the forward finding, and the `detail` text names `REQUIRED_AUTOUSE_FIXTURES`, so the reader
  knows the edit belongs in the checker rather than in the conftest.
- The finding stays a definite defect, so it joins the existing gated exit code
  (`tools/check_conftest_integrity.py:223`). No new exit code and no opt-out flag: a deliberately
  unregistered autouse fixture is not a supported state in this repository.

## Alternatives considered

- Derive the manifest from `tests/conftest.py` at check time and drop the constant: rejected, because
  a self-derived manifest cannot detect a *deleted* autouse fixture, which is the failure mode the
  forward comparison exists for (motivating incident: `tools/check_conftest_integrity.py:5-14`).
- Register the two names but skip the reverse comparison: rejected. It leaves the drift one commit
  away and `REQ-002` unmet.
- Warn (exit-code-exempt) instead of failing for the reverse direction: rejected for the same reason
  the trade-off paragraph the rewrite removes gives for the manifest itself -- a warning is read only
  when someone already knows to look.
- Reuse `conftest-missing-fixture` with a different `detail` text: rejected, because the two
  directions name different defects, the companion tests assert on `category` values, and Procedure 3
  documents them as separate categories.

## Implementation

### Target file
`tools/check_conftest_integrity.py`

### Procedure

1. Register the two fixtures in `REQUIRED_AUTOUSE_FIXTURES` and state the completeness rule in the
   comment above it (`tools/check_conftest_integrity.py:63-71`).
2. Append the reverse comparison to `find_conftest_findings` after the forward loop, before
   `return findings` (`tools/check_conftest_integrity.py:156-166`).
3. Add a docstring to `find_conftest_findings` (`:136-138`, it has none today) naming both comparison
   directions and the category order.
4. Rewrite the module docstring: the category list and the two counts this change makes stale -- "only
   two concrete signals" (`:16-18`, the list beneath it already has three entries), the trade-off
   paragraph (`:28-34`), and "all three categories are hard failures" (`:43`).
5. Update the `build_arg_parser` description (`:195-199`), which today promises only the forward
   direction.
6. Run the validation sequence (`rules/toolchain.md`), then hand this file to Procedure 2 and
   Procedure 3.

### Method

Direct edit of the constant, one added loop, and docstring rewording. No new function, no new module,
no new dependency, and no change to `make_finding` or the finding dict shape
(`{"category", "file", "detail"}`, `tools/check_conftest_integrity.py:74-75`), so `render_text`,
`render_json`, and `render_csv` (`:169-190`) need no change.

### Details

Step 1 -- the manifest becomes:

```python
# The manifest MUST name every autouse fixture defined in tests/conftest.py. The checker compares it
# with the fixtures actually defined there and reports one finding for each autouse fixture this
# tuple does not name -- see this module's docstring for why it is not auto-derived.
REQUIRED_AUTOUSE_FIXTURES: tuple[str, ...] = (
    "_reset_tool_registry",
    "_reset_db_write_gate",
    "_reset_config_loader_state",
    "_reset_web_search_health_and_metrics",
    "_forbid_production_paths",
    "_guard_production_db_files",
)
```

Step 2 -- append after the forward loop, before `return findings`:

```python
    for fixture_name in sorted(found_fixtures - set(required_fixtures)):
        findings.append(
            make_finding(
                "conftest-fixture-not-registered",
                rel_path,
                f"autouse fixture '{fixture_name}' is not listed in "
                f"REQUIRED_AUTOUSE_FIXTURES (add it to the manifest, or drop "
                f"its autouse=True)",
            )
        )
```

Step 3 -- the new function docstring:

```python
    """Report every conftest finding for `conftest_path`.

    Categories, in the order the checks run: conftest-suspicious-backup-file, conftest-missing, then
    the manifest comparison in both directions -- conftest-missing-fixture for a manifest entry no
    longer defined as an autouse fixture, conftest-fixture-not-registered for an autouse
    fixture the manifest does not name.
    """
```

Step 4 -- docstring wording the rewrite MUST produce:
- `:16-18`: replace "only two concrete signals that would have caught the actual incident
  immediately" with a sentence stating that the checker compares the manifest with the autouse
  fixtures actually defined, in both directions, and a list of four categories.
- `:28-34` (trade-off paragraph): drop "load-bearing" and "deliberately load-bearing" and state the
  rule Step 1's comment states. Keep the reason the manifest stays hand-written (a derived manifest
  cannot detect a removed fixture) and keep the justification for making the reverse finding a hard
  failure: it is a definite mismatch between two lists the same file holds, not a heuristic.
- `:43`: "all three categories are hard failures" becomes four, and the parenthetical names the
  unregistered-fixture case alongside the existing three.
- Keep the "deliberately narrow and cheap" framing (`:16`): narrow means four concrete categories,
  not a general autouse audit.

Step 5 -- the parser description states both directions:

```python
        description=(
            "Verify tests/conftest.py exists, has no suspicious renamed-aside "
            "sibling (conftest.py.*), still defines every fixture listed in "
            "REQUIRED_AUTOUSE_FIXTURES as an autouse fixture, and names every "
            "autouse fixture it defines in that manifest."
        )
```

## Compatibility considerations

- The finding dict shape and the `required_fixtures` parameter of `find_conftest_findings`
  (`tools/check_conftest_integrity.py:74-75, 136-138`) are unchanged; only a new `category` value is
  added, so `render_text`, `render_json`, `render_csv`, `main` (`:169-190, 210-223`), and
  `.pre-commit-config.yaml:110` need no change (Plan Architecture Decisions).
- `check_evidence_freshness.py` already treats the checker file as an Evidence-revision gate; no
  change needed.
- Gate mapping stays as is. The `check_conftest_integrity` gate is defined in
  `tools/_validation_gate_defs.py:638-642` with `patterns=("tests/*conftest*", "tests/**/*conftest*")`, so
  `tools/run_validation_gates.py` selects it for a changed conftest path, not for a changed tool file; the
  expectations pinned in `tests/tools/test_run_validation_gates.py` are the `_PARITY_GATES` entry at `:185` and
  the `tests/conftest.py` / `tests/agent/conftest.py` cases at `:208-209`. This procedure's changed files
  instead trigger `check_module_size` with the tools baseline (`_validation_gate_defs.py:154`) and
  `check_tool_descriptions_sync` (`:198`) for `tools/check_conftest_integrity.py`, and
  `check_mock_patch_targets` (`:407`) plus `check_test_taxonomy` (`:649`) for
  `tests/tools/test_check_conftest_integrity.py`. No new gate registration is in scope.
- Static-analysis limits: `radon cc tools/check_conftest_integrity.py -s -n C` currently reports
  `extract_autouse_fixture_names - C (14)`, a pre-existing grade the change does not touch;
  `find_conftest_findings` moves from A(4) to B. Confirm no *new* C grade
  (`rules/toolchain-extras.md`).
- Module size: 8191 B against `tools/check_module_size_tools_baseline.txt` (32768 B limit), so the
  added loop and comment stay inside the limit.
- Consumer scan for the changed constant: the only reader outside the tool is
  `tests/tools/test_check_conftest_integrity.py` (Procedure 2).
- `tools/TOOL_DESCRIPTIONS.md:322` is stale until Procedure 3 lands; commit both documents in the same
  change. `tools/check_tool_descriptions_sync.py` verifies that every `tools/*.py` file has a row and
  that CI and hook references resolve (`tools/check_tool_descriptions_sync.py:1-20`), not the wording of
  a row, so the row's accuracy is checked by hand against `--help` output and the Procedure 2 pins.

## Security considerations

Read-only checker: reads two files and parses them with `ast`, writes nothing, imports nothing from
`scripts/`, and never imports a test module. No new attack surface, no secrets, no subprocess.

## Rollback considerations

A single-file revert (`git checkout -- tools/check_conftest_integrity.py`) restores the previous
state, but the gate pairing then breaks: Procedure 2's pins read the constants from this file, so a
rollback of this file without rolling back Procedure 2 makes the companion tests fail, which is the
intended signal rather than a silent state. No data, config, or migration is involved.

## Validation plan

- Companion tests: see Companion test files (Procedure 2). They carry all behavioral pins, including
  the reverse check and the two new manifest names, and read the constants from the target file
  instead of duplicating them.
- Command: `uv run pytest tests/tools/test_check_conftest_integrity.py -v`
- Full suite: `uv run pytest -n logical -m "not repo_scan" -v`. The companion module carries no
  `repo_scan` marker (`tests/tools/test_check_conftest_integrity.py:1-11`), and
  `check_conftest_integrity.py` is not one of the checkers whose scans the `repo_scan` tests cover
  (`rules/toolchain.md` section 6), so the deselected scans are not required by this change.
- Direct behavior check: `uv run python tools/check_conftest_integrity.py` MUST print
  `No findings.` with exit 0 against the real repository after Step 1 and Step 2.
- Negative check while developing: temporarily remove `_reset_db_write_gate` from the manifest and
  confirm the tool exits 1 with one `conftest-fixture-not-registered` finding naming it; restore
  the line before committing.
- Docstring gate (AC-004): `uv run python tools/check_docstrings.py` reports nothing for
  `tools/check_conftest_integrity.py`, and the module docstring names four categories.
- Lint/type: `uv run ruff check tools/check_conftest_integrity.py`, `uv run black --check
  tools/check_conftest_integrity.py`, `uv run isort --check-only tools/check_conftest_integrity.py`,
  `uv run mypy --no-namespace-packages tools/check_conftest_integrity.py`,
  `uv run pyright tools/check_conftest_integrity.py`.
- Static extras: `uv run radon cc tools/check_conftest_integrity.py -s -n C` reports no new C grade;
  `uv run python tools/check_module_size.py --scripts-dir tools
  --baseline tools/check_module_size_tools_baseline.txt` passes.
- Final gate: `uv run pre-commit run --all-files`, plus
  `uv run python tools/run_validation_gates.py` after the `tools/` edit (AGENTS.md rule 9).

## Completion criteria

- All 6 autouse fixtures defined in `tests/conftest.py` are named by `REQUIRED_AUTOUSE_FIXTURES`.
- `find_conftest_findings` reports `conftest-fixture-not-registered` for every autouse fixture
  the manifest does not name, in sorted order.
- The module docstring names four categories, states both comparison directions, and contains no
  "load-bearing" wording; no stale count ("two", "three") remains.
- `uv run python tools/check_conftest_integrity.py` exits 0 on the repository.
- Every command in Validation plan passes.

## Out of Scope

- `tests/conftest.py`: not modified. It is the input the manifest must cover (Plan Architecture
  Decisions). If a later procedure adds an autouse fixture there, that procedure MUST also update
  `REQUIRED_AUTOUSE_FIXTURES`.
- `tests/tools/test_check_conftest_integrity.py`: Procedure 2 owns the pins.
- `tools/TOOL_DESCRIPTIONS.md`: Procedure 3 owns the row.
- `tools/run_validation_gates.py` and `.pre-commit-config.yaml`: the existing gate mapping and hook
  already run this checker (`tests/tools/test_run_validation_gates.py:185, 208-209`;
  `.pre-commit-config.yaml:110`).
- Renaming `REQUIRED_AUTOUSE_FIXTURES`, or splitting the two directions into two functions.

### Companion test files

N/A: the Plan's test row (`tests/tools/test_check_conftest_integrity.py`, row 2) is covered by its own
procedure document, `implementations/20261210-140758_02_tests_tools_test_check_conftest_integrity.py.md`, so
listing it here would cover the same path twice (`tools/check_workitem_traceability.py` `path-covered-twice`).

## Execution Status

### Execution Status

| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-172000 | 20261210-172615 | Files: tools/check_conftest_integrity.py (manifest + comment, reverse loop, new function docstring, module docstring, parser description). Step 3b correction: the gate-mapping citation pointed at run_validation_gates.py:203; the gate is defined in _validation_gate_defs.py:638-642 (patterns tests/*conftest*, tests/**/*conftest*), corrected. |
| 2 | Add or update tests per Validation plan | Completed | 20261210-172000 | 20261210-172615 | N/A: no test change in this cycle; Procedure 2 owns the pins. Targeted run after this member: 2 failed, 7 passed; both failures are the _OLDER_FIXTURES pins Procedure 2 re-derives (the intended pairing). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-174156 | 20261210-174156 | Step 3e passed: ruff format --check, ruff check, mypy --no-namespace-packages (1 file), pyright 0 errors, bandit -ll clean, radon no new C grade, check_module_size (tools baseline) OK. Direct run prints No findings with exit 0; negative check via an in-memory five-name manifest patch (no file edit) exits 1 with one conftest-fixture-not-registered finding naming _reset_db_write_gate; json and csv shapes unchanged. Awaiting the end-of-batch full suite. Step 3e passed: ruff format --check, ruff check, mypy --no-namespace-packages (1 file), pyright 0 errors, bandit -ll clean, radon no new C grade, check_module_size (tools baseline) OK. Direct run prints No findings with exit 0; negative check via an in-memory five-name manifest patch (no file edit) exits 1 with one conftest-fixture-not-registered finding naming _reset_db_write_gate; json and csv shapes unchanged. End-of-batch: suite 18999 passed, 4 skipped; diff-cover exit 0 (no covered diff lines); run_validation_gates fast mode all selected gates Pass; pre-commit run --all-files exit 0. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261210-172000 | 20261210-172615 | N/A: no docs/00_index.md task-scope row for a docs/*.md edit; tools/TOOL_DESCRIPTIONS.md is Procedure 3 target. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004`, `REQ-006`
- **Source issue**: `issues/20261209-180340_test001_conftest-manifest-coverage.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-194613_test001_conftest-manifest-coverage.md`
- **Source implementation procedure**: N/A: this document is the generated procedure
- **Generated at**: `20261210-140758`
- **Related target files**: `tools/check_conftest_integrity.py`
