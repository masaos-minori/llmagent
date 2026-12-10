# Pin the autouse-fixture manifest rule in tests/tools/test_check_conftest_integrity.py

## Goal

Give the new reverse comparison (`conftest-fixture-not-registered`) its pins, make the manifest and the
test-side conftest text impossible to drift apart, and keep all nine existing pins asserting what they
assert today.

## Scope

**Release unit**: N/A: not part of a release unit

In scope:
- A `_conftest_text(names)` helper that builds a conftest source from a manifest tuple, replacing the
  hand-written `_VALID_CONFTEST` and `_OLDER_FIXTURES` blocks.
- New pins for `REQ-002` (the reverse finding, its count, its name, its order, and the gated exit code)
  and `REQ-001`/`REQ-003` (the manifest covers every autouse fixture of the real conftest).
- Re-deriving the conftest text of the three `TestProductionDbGuardRequired` pins so their
  `len(findings) == 1` assertions stay valid once the manifest holds six names.

Out of scope: `tools/check_conftest_integrity.py` (Procedure 1), `tools/TOOL_DESCRIPTIONS.md`
(Procedure 3), `tests/conftest.py`, and the taxonomy markers of this module. See Out of Scope.

## Assumptions

- The module holds nine pins today: `TestValidConftest` 1, `TestConftestMissing` 1,
  `TestSuspiciousBackupFile` 1, `TestMissingRequiredFixture` 2, `TestProductionDbGuardRequired` 4
  (`tests/tools/test_check_conftest_integrity.py:31, 44, 58, 77, 136`). `REQ-003` requires their asserted
  behavior to stay unchanged.
- Three of those nine pins break under `REQ-001` unless their conftest text is re-derived:
  `test_removed_session_guard_is_reported` (`:140-153`),
  `test_guard_present_but_not_autouse_is_reported` (`:155-174`), and `test_manifest_lists_session_guard`
  (`:137-138`) is unaffected. The first two pass `cci.REQUIRED_AUTOUSE_FIXTURES` against the
  hand-written three-fixture `_OLDER_FIXTURES` block (`:122-133`) and assert `len(findings) == 1`; with a
  six-name manifest the forward loop reports three missing fixtures. Re-deriving the fixture text from the
  manifest restores exactly one finding. This is the mechanism the Plan's Architecture Decisions name
  ("generated from that constant, so the test fixture and the manifest cannot drift").
- `test_real_conftest_has_no_findings` (`:176-181`) is unchanged and becomes the completeness pin over the
  real conftest for both directions, because Procedure 1 adds the reverse comparison it exercises.
- Findings are dicts with keys `category`, `file`, `detail`
  (`tools/check_conftest_integrity.py:74-75`); the category names are `conftest-missing`,
  `conftest-suspicious-backup-file`, `conftest-missing-fixture`, plus
  `conftest-fixture-not-registered` from Procedure 1.
- The module carries no taxonomy marker and `tools/check_test_taxonomy.py` checks a module outside the
  classified areas (`tests/agent`, `tests/shared`) only when it carries a marker
  (`tools/check_test_taxonomy.py` Scope); `uv run python tools/check_test_taxonomy.py` currently reports no
  finding for it.

## Design decisions

- One text builder, `_conftest_text(fixture_names)`, generates
  `@pytest.fixture(autouse=True)` definitions in the given order. Every scenario's conftest text comes
  from a manifest tuple, so adding a name to `REQUIRED_AUTOUSE_FIXTURES` cannot silently change a
  finding count in this module.
- `_VALID_CONFTEST` becomes `_conftest_text(REQUIRED_FIXTURES)`, and `REQUIRED_FIXTURES` keeps its name and
  its two-element value, because five pins assert exact finding counts against that small manifest.
  Renaming it would churn five call sites for no gain.
- `_OLDER_FIXTURES` is deleted, not extended: the two pins that used it get
  `_conftest_text(name for name in cci.REQUIRED_AUTOUSE_FIXTURES if name != "_guard_production_db_files")`,
  which keeps each scenario a one-finding scenario at any manifest size.
- The completeness requirement is pinned twice: once through the tool (`test_real_conftest_has_no_findings`)
  and once directly against the data (`test_manifest_names_every_autouse_fixture_of_the_real_conftest` (new),
  which compares `extract_autouse_fixture_names(CONFTEST_PATH...)` with the manifest). The direct pin is
  what still fails if a later change removes the reverse loop from the checker, so `REQ-001` does not
  depend on the code under test cooperating.
- Sorting is pinned on the name inside the `detail` text, through a local `_named_fixture` (new) helper. It is
  deliberately coupled to the detail format: a wording change in Procedure 1 makes the helper fail loudly
  rather than pass vacuously.
- The exit-code pin calls `cci.main([])` with `ROOT_DIR`, `CONFTEST_PATH`, and
  `REQUIRED_AUTOUSE_FIXTURES` monkeypatched. `main` reads the module globals
  (`tools/check_conftest_integrity.py:214`), so monkeypatching them is the only way to reach the exit code
  without touching the repository.
- No taxonomy marker is added. This module stays outside the classified areas; the new test docstrings
  carry `REQ-001`..`REQ-003` citations, so the module already holds a requirement citation if it is ever
  marked `contract`.

## Alternatives considered

- Parametrize the new pins over fixture names with `@pytest.mark.parametrize`: rejected, because the
  interesting cases differ in manifest content, ordering, and exit code, and parametrized ids also fall
  back to the module kind in the taxonomy report mode (`tools/check_test_taxonomy.py` report mode).
- Assert `findings[0]["file"]` for the reverse finding: rejected. `file` names the conftest, not the
  fixture, so it cannot identify which fixture is unregistered; the name lives in `detail`.
- Mark the module `contract`: rejected for this change. It is outside the classified areas, the gate does
  not require it, and adding a marker changes the taxonomy report grouping.
- Assert only the new reverse behavior and leave `_OLDER_FIXTURES` hand-written: rejected, because the two
  existing pins would then fail, which `REQ-003` forbids, and the fix would be to widen their count
  assertions to a manifest-dependent number.

## Implementation

### Target file
`tests/tools/test_check_conftest_integrity.py`

### Procedure

1. Add the `_conftest_text` (new) helper and define `_VALID_CONFTEST` from `REQUIRED_FIXTURES`
   (`tests/tools/test_check_conftest_integrity.py:13-23`).
2. Delete the `_OLDER_FIXTURES` block (`:122-133`) and re-derive the conftest text of the two pins that
   used it (`:140-153`, `:155-174`).
3. Add `TestFixtureNotRegistered` (new) with the five `REQ-002` pins.
4. Add `TestManifestCompleteness` (new) with the `REQ-001` pin over the real conftest.
5. Leave `test_real_conftest_has_no_findings` (`:176-181`) and the four category pins untouched.
6. Run the validation sequence (`rules/toolchain.md`), together with Procedure 1.

### Method

One added helper, one deleted constant, two updated pins, two added classes. No change to the tool's
public API is assumed beyond Procedure 1 landing; if Procedure 1 has not landed, the `REQ-002` pins fail,
which is the intended pairing.

### Details

Step 1 -- helper and derived fixture text, replacing the `_VALID_CONFTEST` literal:

```python
REQUIRED_FIXTURES = ("_reset_tool_registry", "_reset_web_search_health_and_metrics")


def _conftest_text(fixture_names: Iterable[str]) -> str:
    """Build conftest source defining every named fixture with autouse=True."""
    blocks = [
        "@pytest.fixture(autouse=True)\ndef {0}():\n    yield".format(name)
        for name in fixture_names
    ]
    return "import pytest\n\n\n" + "\n\n\n".join(blocks) + "\n"


_VALID_CONFTEST = _conftest_text(REQUIRED_FIXTURES)
```

Add `from collections.abc import Iterable` to the import block (ruff isort order).

Step 2 -- the two `TestProductionDbGuardRequired` pins express the reduced manifest inline, with no new
module constant:

```python
    def test_removed_session_guard_is_reported(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(
            conftest_path,
            _conftest_text(
                name
                for name in cci.REQUIRED_AUTOUSE_FIXTURES
                if name != "_guard_production_db_files"
            ),
        )
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(
            conftest_path, cci.REQUIRED_AUTOUSE_FIXTURES
        )

        assert len(findings) == 1
        assert findings[0]["category"] == "conftest-missing-fixture"
        assert "_guard_production_db_files" in findings[0]["detail"]
```

`test_guard_present_but_not_autouse_is_reported` uses the same generated text and appends the
non-autouse definition:

```python
            _conftest_text(
                name
                for name in cci.REQUIRED_AUTOUSE_FIXTURES
                if name != "_guard_production_db_files"
            )
            + "\n\n@pytest.fixture(autouse=False)\n"
            + "def _guard_production_db_files():\n"
            + "    yield\n",
```

Step 3 -- the new pins:

```python
class TestFixtureNotRegistered:
    """REQ-002: an autouse fixture the manifest does not name is a hard finding."""

    def test_autouse_fixture_absent_from_manifest_is_reported(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(
            conftest_path,
            _conftest_text(REQUIRED_FIXTURES + ("_reset_db_write_gate",)),
        )
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(conftest_path, REQUIRED_FIXTURES)

        assert len(findings) == 1
        assert findings[0]["category"] == "conftest-fixture-not-registered"
        assert "_reset_db_write_gate" in findings[0]["detail"]

    def test_registered_autouse_fixture_reports_no_finding(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """AC-002's other half: the same fixture is silent once the manifest names it."""
        conftest_path = tmp_path / "tests" / "conftest.py"
        manifest = REQUIRED_FIXTURES + ("_reset_db_write_gate",)
        _write(conftest_path, _conftest_text(manifest))
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(conftest_path, manifest)

        assert findings == []

    def test_both_manifest_directions_are_reported_in_one_run(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The two directions are different defects and both must survive one pass."""
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(
            conftest_path,
            _conftest_text(("_reset_tool_registry", "_reset_db_write_gate")),
        )
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(
            conftest_path, ("_reset_tool_registry", "_gone_from_the_conftest")
        )

        categories = {f["category"] for f in findings}
        assert categories == {"conftest-missing-fixture", "conftest-fixture-not-registered"}
        assert len(findings) == 2

    def test_unregistered_findings_are_ordered_by_fixture_name(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """REQ-002 emits from a set, so the order has to be pinned."""
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(
            conftest_path,
            _conftest_text(("_z_unregistered_fixture", "_a_unregistered_fixture")),
        )
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(conftest_path, ())

        assert [_named_fixture(f) for f in findings] == [
            "_a_unregistered_fixture",
            "_z_unregistered_fixture",
        ]

    def test_main_exit_code_is_one_for_an_unregistered_fixture(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(conftest_path, _conftest_text(REQUIRED_FIXTURES + ("_new_autouse_fixture",)))
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)
        monkeypatch.setattr(cci, "CONFTEST_PATH", conftest_path)
        monkeypatch.setattr(cci, "REQUIRED_AUTOUSE_FIXTURES", REQUIRED_FIXTURES)

        assert cci.main([]) == 1

    def test_main_exit_code_is_zero_when_the_manifest_is_complete(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """REQ-006: the gated exit code keeps returning 0 for a clean repository."""
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(conftest_path, _conftest_text(REQUIRED_FIXTURES))
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)
        monkeypatch.setattr(cci, "CONFTEST_PATH", conftest_path)
        monkeypatch.setattr(cci, "REQUIRED_AUTOUSE_FIXTURES", REQUIRED_FIXTURES)

        assert cci.main([]) == 0
```

Module-local helper used by the ordering pin:

```python
def _named_fixture(finding: dict[str, str]) -> str:
    """The fixture name embedded in a finding's detail text."""
    return finding["detail"].split("'")[1]
```

Step 4 -- the completeness pin:

```python
class TestManifestCompleteness:
    """REQ-001: the manifest covers the real conftest without going through the tool's own rule."""

    def test_manifest_names_every_autouse_fixture_of_the_real_conftest(self) -> None:
        defined = cci.extract_autouse_fixture_names(
            cci.CONFTEST_PATH.read_text(encoding="utf-8")
        )

        assert defined - set(cci.REQUIRED_AUTOUSE_FIXTURES) == set()

    def test_manifest_names_the_two_fixtures_this_plan_registers(self) -> None:
        assert "_reset_db_write_gate" in cci.REQUIRED_AUTOUSE_FIXTURES
        assert "_reset_config_loader_state" in cci.REQUIRED_AUTOUSE_FIXTURES
```

## Compatibility considerations

- The nine existing pins keep their asserted behavior; only the source of their conftest text changes. The
  categories and counts they assert are unchanged (`REQ-003`).
- No public API of the tool is assumed except `find_conftest_findings(conftest_path, required_fixtures)`,
  `extract_autouse_fixture_names(text)`, `main(argv)`, and the `CONFTEST_PATH` / `ROOT_DIR` /
  `REQUIRED_AUTOUSE_FIXTURES` globals
  (`tools/check_conftest_integrity.py:59-71, 104, 136-138, 210-223`).
- This module is not in the mypy run (`uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`,
  `rules/toolchain.md` section 2), so its annotations are not gate-checked; keep them consistent with the
  existing annotations anyway.
- Coverage: the diff-cover gate measures `--cov=scripts` (`rules/toolchain.md` section 7), so lines added
  under `tests/` are not in its denominator. The pins are verified by running them, not by coverage.
- No `docs/*.md` change and no gate-mapping change: `tests/tools/test_run_validation_gates.py:185, 208-209`
  already pairs this test module with the tools-suite gates and `tests/conftest.py` with
  `check_conftest_integrity`.

## Security considerations

Tests write only under `tmp_path` and never touch `tests/conftest.py`, `scripts/`, or any production path.
`cci.main([])` only prints; the `production_paths_allowed` marker is not needed.

## Rollback considerations

`git checkout -- tests/tools/test_check_conftest_integrity.py` restores the previous nine pins. Rolling
this file back while keeping Procedure 1 makes the two `TestProductionDbGuardRequired` pins fail on
finding count, which is the intended signal that the pairing was broken; roll both back together.

## Validation plan

- Companion tests: N/A, this document is the companion test procedure; the code-side procedure is Procedure
  1 (`implementations/20261210-140758_01_tools_check_conftest_integrity.py.md`).
- Command: `uv run pytest tests/tools/test_check_conftest_integrity.py -v` (17 pins after the change: the
  nine existing plus eight added).
- Pairing proof (mutation check, reverted before committing):
  - remove one name from `cci.REQUIRED_AUTOUSE_FIXTURES` in the source:
    `test_manifest_names_every_autouse_fixture_of_the_real_conftest` (new) and
    `test_real_conftest_has_no_findings` MUST fail;
  - remove the reverse loop from `find_conftest_findings`: every `TestFixtureNotRegistered` (new) pin MUST fail;
  - both pass again after restoring.
- Taxonomy gate: `uv run python tools/check_test_taxonomy.py` reports no finding.
- Full suite: `uv run pytest -n logical -m "not repo_scan" -v`.
- Lint: `uv run ruff check tests/tools/test_check_conftest_integrity.py`,
  `uv run black --check tests/tools/test_check_conftest_integrity.py`, `uv run isort --check-only
  tests/tools/test_check_conftest_integrity.py`.
- Final gate: `uv run python tools/run_validation_gates.py` after `git add -N` for this file (AGENTS.md
  rule 9), and `uv run pre-commit run --all-files`.

## Completion criteria

- `_conftest_text` (new) is the only source of conftest fixture text in the module; no hand-written multi-fixture
  block remains.
- Six pins cover `REQ-002` (finding, silence when registered, both directions in one run, sorted order,
  exit 1, exit 0) and two cover `REQ-001`.
- All nine existing pins pass with their original assertions, including
  `test_real_conftest_has_no_findings` against the six-name manifest.
- Every command in Validation plan passes.

## Out of Scope

- `tools/check_conftest_integrity.py`: Procedure 1 owns the implementation.
- `tools/TOOL_DESCRIPTIONS.md`: Procedure 3 owns the row.
- `tests/conftest.py`: not touched. Adding an autouse fixture there is a different procedure's job, and that
  procedure MUST also register the name in `REQUIRED_AUTOUSE_FIXTURES`.
- Taxonomy markers for this module, and any `repo_scan` marker: this change needs neither.
- Pins for `render_json` / `render_csv` output shapes: the output shape is unchanged (`REQ-006`) and is
  checked by `uv run python tools/check_conftest_integrity.py --format json` in Procedure 1's Validation
  plan, not by a new test.

### Companion test files

N/A: this document is the companion test procedure for
`implementations/20261210-140758_01_tools_check_conftest_integrity.py.md`.

## Execution Status

### Execution Status

| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-173000 | 20261210-173325 | Files: tests/tools/test_check_conftest_integrity.py (added _conftest_text + _named_fixture helpers, _VALID_CONFTEST derived, _OLDER_FIXTURES deleted, 2 guard pins re-derived, TestFixtureNotRegistered 6 pins, TestManifestCompleteness 2 pins). Deviation: Details helper used .format(); ruff UP030/UP032 rejected it, converted to f-string (behavior identical). |
| 2 | Add or update tests per Validation plan | Completed | 20261210-173000 | 20261210-173325 | 17 pins pass (9 existing + 8 new). Pairing proof run and reverted: mutation A (manifest minus one name) failed exactly test_manifest_names_every_autouse_fixture_of_the_real_conftest + test_real_conftest_has_no_findings (+ test_manifest_names_the_two_fixtures_this_plan_registers); mutation B (reverse loop neutralized) failed the 4 TestFixtureNotRegistered pins that assert the finding (absence-asserting pins correctly passed); both restored, 17 passed again. Note: the Validation plan sentence 'every TestFixtureNotRegistered pin MUST fail' is stronger than mutation-testing semantics allow for absence-asserting pins. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-174156 | 20261210-174156 | Targeted: ruff format --check, ruff check pass. check_test_taxonomy: no findings. black/isort are not installed in this env; ruff format + ruff I-rules are the canonical equivalents (rules/toolchain.md). Full suite + run_validation_gates + pre-commit run at end of batch. Targeted: ruff format --check, ruff check pass. check_test_taxonomy: no findings. black/isort are not installed in this env; ruff format + ruff I-rules are the canonical equivalents (rules/toolchain.md). End-of-batch: suite 18999 passed, 4 skipped; diff-cover exit 0 (no covered diff lines); run_validation_gates fast mode all selected gates Pass; pre-commit run --all-files exit 0. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261210-173000 | 20261210-173325 | N/A: no docs/00_index.md task-scope row; tools/TOOL_DESCRIPTIONS.md row is Procedure 3 target. |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: `issues/20261209-180340_test001_conftest-manifest-coverage.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-194613_test001_conftest-manifest-coverage.md`
- **Source implementation procedure**: N/A: this document is the generated procedure
- **Generated at**: `20261210-140758`
- **Related target files**: `tests/tools/test_check_conftest_integrity.py`,
  `tools/check_conftest_integrity.py`
