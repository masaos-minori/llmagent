## Goal

Add the ad hoc CLI `tools/run_tests_isolated.py` (new): run the documented local test selection with
the seven writable-state roots under `/opt/llm` empty inside an unprivileged mount namespace, write a
JUnit XML, delegate the baseline comparison to `tools/compare_test_baseline.py`, and map the result to
the 0/1/2 tool convention (Plan REQ-001..REQ-005, REQ-007).

## Scope
**Release unit**: red tests first

- In scope: the new module and its companion test module `tests/tools/test_run_tests_isolated.py` (new).
- Out of scope: the conftest env-var gate (procedure `20261213-075927_04`), the weak-verb entry and the
  catalog row (`20261213-075927_05`, `20261213-075927_06`), the baseline comparison itself
  (`tools/compare_test_baseline.py`), fixing the tests the tool reports, CI steps, and
  `rules/tool-gates.md` rows.

## Assumptions

- Capability probe measured at `98094f3b6` and re-verified at HEAD `686b4a198`: `unshare -rm true` exits 0 on
  this host; `unshare -m` alone is EPERM and `unshare -Um` cannot mount because the uid is unmapped, so the
  unprivileged path is `unshare -rm`. Re-verified at HEAD that a `mount --bind` succeeds inside the `-rm`
  namespace and is refused outside it, which is what the mount step depends on.
- Permission-denial tests cannot pass inside the namespace on any unprivileged host, because only uid 0 is
  mapped, a mode-`000` file is readable as uid 0 (re-measured at `98094f3b6`, re-verified at HEAD
  `686b4a198`), and the uid cannot be dropped to an unmapped id (`os.setuid(65534)` fails with
  `OSError(22, Invalid argument)`, re-verified at HEAD), so the tool prints a fixed note instead of trying to
  classify that class (UNK-02 recommended option).
- Re-measured with the selection at `rules/toolchain.md:138`, the isolated run on this host is 6 failed /
  19443 passed / 10 skipped / 4 errors in 314.80 s, exit 1, with 6 findings, 2 baseline entries not run, and
  4 known. That measurement is at `98094f3b6`, where the plan cited the selection at `136`; the live smoke run
  is expected to reproduce that shape, which depends on the gate of procedure `20261213-075927_04` landing.
- The env var is read by conftest at call time, the same way `_PRODUCTION_DB_DIR` is read at
  `tests/conftest.py:54`.
- The env var is not added to `_ISOLATION_ENV_VARS` at `tests/conftest.py:204`, because the fingerprint guard
  runs in the parent session process. The plan recorded that construct at `202`.
- `tests/tools/` is outside the classified test areas, so the companion module needs no taxonomy marker
  and carries the Plan and REQ citation in its docstring, following `tests/tools/test_check_ci_results.py:4-5`.

## Design decisions

- Reuse `tools/_tool_common.py` (`REPO_ROOT` at `tools/_tool_common.py:21`, the exit constants at
  `tools/_tool_common.py:24-26`, the nosec convention at `tools/_tool_common.py:16`); the tool owns
  namespace entry, mounts, and the exit mapping, while the comparison stays owned by
  `tools/compare_test_baseline.py` (`rules/tool-gates.md:72`).
- `main(argv: list[str] | None = None) -> int` is the entry-point form of `tools/TOOL_DESCRIPTIONS.md:17`.
  The options are `--roots`, `--junitxml`, `--baseline`, `--python`, `--tests`, and `--inside-namespace`
  (internal flag), plus an injected runner parameter for tests.
- The tool's own root constant names the seven writable-state roots, matching `tests/conftest.py:49-51`.
- `run` stays outside the naming-convention verb list, so this change must not add it there.
- Two plan-internal contradictions resolved during implementation, recorded for owner confirmation:
  - The Plan's Error handling names a `--strict` option that its own Public contract does not list, and it
    contradicts REQ-003/AC-3, which make an absent `/opt/llm` the already-isolated path rather than an error.
    Not implemented; an absent `/opt/llm` runs without mounts and exits on the comparison result.
  - The option list has no way to scope the pytest target, so the `integration` test of AC-7 could only run
    the whole suite. Added `--tests PATH` (default `tests/`), which is what lets the integration test run one
    small module.
- Mounting a root that does not exist under `/opt/llm` is skipped rather than created, because `mkdir` under
  the real production root would be a write to it. A skipped root is already empty, so the isolation effect is
  the same; this is recorded here because the plan's Step 6 says "mount each root".

## Alternatives considered

- Building the re-exec command through a shell: rejected, bandit adds `B607` for the `sh -c` form while the
  no-shell absolute-path form reports only `B404` and `B603` (plan Background).
- A tool-side note instead of the conftest gate: rejected per UNK-04, because a note cannot attribute the
  guard findings; the gate is procedure `20261213-075927_04`.

## Implementation
### Target file
`tools/run_tests_isolated.py` (new)

### Procedure

1. Module header and imports: stdlib only (`argparse`, `os`, `subprocess`, `sys`, `pathlib`) plus the
   guarded bootstrap and `from tools._tool_common import EXIT_ERROR, EXIT_FINDINGS, EXIT_OK, REPO_ROOT`,
   the form used at `tools/check_plan_citations.py:26-29`.
2. `WRITABLE_STATE_ROOTS` (new): the seven writable-state root names.
   They must match `tests/conftest.py:49-51`.
3. `probe_namespace` (new): run `/usr/bin/unshare -rm true`; when the capability is unavailable, print a
   message naming the open-guard fallback, whose definition is at `tests/conftest.py:526`, where the plan
   recorded `508` at its evidence revision, and return `2`.
4. Outer phase: re-exec itself inside a new namespace with fixed argv `/usr/bin/unshare -rm <python>
   tools/run_tests_isolated.py --inside-namespace`.
5. Inside phase: read `/proc/self/uid_map` and refuse to mount unless it maps only uid 0; then mount each
   root with fixed argv `/usr/bin/mount -t tmpfs tmpfs /opt/llm/<root>`. When `/opt/llm` does not exist,
   report the host as already isolated and run without mounts (REQ-003).
6. Run the documented local selection at `rules/toolchain.md:138`.
   `-p no:randomly` is needed because `pytest-randomly` is a declared dependency at `pyproject.toml:64`.
   `--junitxml` writes the report, and `LLMAGENT_ISOLATED_RUN` (new) is set to `1` in the child environment so
   the conftest gate of procedure `20261213-075927_04` skips its comparison.
   The plan recorded the toolchain selection citation as `136` at its evidence revision.
7. Outer phase: delegate the comparison by running `uv run python tools/compare_test_baseline.py <junit
   xml>`, print its report and the fixed artifact note, and return 1 when there are findings and 0 when
   there are none; a usage or environment error returns `2`.

### Method

Create the new module; no existing file is edited here. Keep the `# nosec B404` comment on the subprocess
import and the `# nosec B603` comment on each subprocess call, the pattern used by
`tools/_tool_common.py:16`: fixed argv, no shell.

### Details

- The seven roots are the writable-state set of `tests/conftest.py:49-51`: `db`, `storage`, `offsets`,
  `deadletter`, `rag-src`, `logs`, `memory`; read-only resources keep their real paths because tests load
  the real `sqlite-vec` extension.
- The recorded pytest argv must contain the documented selection markers (`-n logical`, `--cov=scripts`,
  `--cov-report=`, the `-m` expression) plus `-p no:randomly`.
- The fixed artifact note names the permission-denial class and lists its tests as follow-up items; at
  `98094f3b6` those are `tests/shared/test_config_loader.py::TestCustomExceptionTypes::test_unreadable_file_raises_config_read_error`
  and `tests/shared/test_execution_snapshot.py::TestMissingDeployedRev::test_build_succeeds_with_unknown_identity[unreadable]`.
- The 4 guard teardown artifacts measured at `98094f3b6` (3 tests in
  `tests/tools/test_write_changed_coverage_xml.py`, 1 in `tests/shared/test_transport_dto.py`) are
  attributed to the session fingerprint guard, not to the tests, and are expected to disappear once
  procedure `20261213-075927_04` lands, so the post-gate run must be re-measured.
- The integration test runs the tool for real on one small module (`tests/audit_store/test_maintenance_cli.py`,
  36 passed in 0.41 s at `98094f3b6`; re-measured at HEAD `686b4a198` it is 39 passed in 0.44 s, so the test
  asserts exit 0 in both modes rather than a recorded count) and skips when the probe fails or `/opt/llm` is
  absent.

### Companion test files
- `tests/tools/test_run_tests_isolated.py` (new)
  - Procedure: characterization tests with an injected fake runner (no real namespace, no network): the
    capability probe, the already-isolated path when `/opt/llm` is absent, `WRITABLE_STATE_ROOTS` (new)
    compared with the roots parsed from `tests/conftest.py:49-51`, the mount refusal outside a namespace,
    the recorded argv for the documented selection and `-p no:randomly`, delegation to
    `tools/compare_test_baseline.py`, the artifact note, and the 0/1/2 exit mapping; plus one
    `@pytest.mark.integration` test that runs the tool for real on one small module and skips when
    `unshare -rm` is unavailable or `/opt/llm` is absent.
  - Validation: `uv run pytest tests/tools/test_run_tests_isolated.py` is red before this module exists and
    green after it; `uv run pytest tests/tools/test_run_tests_isolated.py -m integration` skips on a host
    without the capability or without the production root, which is already the isolated case.
    It runs in CI because the `integration` marker is declared at `pyproject.toml:150`, and CI runs the full
    suite at `.github/workflows/ci.yml:95`.

## Compatibility considerations

- The tool is ad hoc and runs at no defined trigger point, so no `rules/tool-gates.md` row and no CI step
  is added (`routing.md:68-70`); no gate depends on it.
- Finding attribution depends on the conftest gate of procedure `20261213-075927_04`; before that gate
  lands the isolated run reports guard artifacts instead of test failures.
- The catalog row and the weak-verb entry (procedures `20261213-075927_05` and
  `20261213-075927_06`) must land in the same commit as this file, otherwise
  `tools/check_tool_descriptions_sync.py` reports an undocumented tool and an entry for a tool that does
  not exist.
- The root constant is compared with the conftest roots by the companion test, which extracts the alternatives
  from `_WRITABLE_STATE_RE` in `tests/conftest.py` rather than hard-coding them. Narrowed claim:
  `tests/tools/test_check_conftest_integrity.py` builds conftest source text rather than parsing roots, so it
  is the style precedent for reading conftest text from a `tests/tools/` test, not for roots parsing.

## Security considerations

- The mount step uses the setuid `/usr/bin/mount`, so mounts run only inside a namespace the tool created,
  only after `/proc/self/uid_map` is verified to map a single uid 0, and only for paths inside the seven
  constant roots; the real `/opt/llm` must be unchanged after the run (compare the directory listing
  before and after).
- Bandit must stay clean on the no-shell fixed-argv form, where only the `B404` and `B603` justifications
  already carried by `tools/_tool_common.py:16` remain.

## Rollback considerations

- Revert the commit; the tool has no callers. Removing the file without the catalog row and the weak-verb
  entry makes `tools/check_tool_descriptions_sync.py` report an entry for a tool that does not exist, so
  procedures `20261213-075927_05` and `20261213-075927_06` must be reverted with it.

## Validation plan

- Tool sequence (`routing.md` "Adding a new tool"): `uv run ruff format tools/run_tests_isolated.py`,
  `uv run ruff check tools/run_tests_isolated.py --fix`, `uv run mypy tools/run_tests_isolated.py`,
  `uv run bandit tools/run_tests_isolated.py` — clean, with only the `B404` and `B603` justifications.
- Smoke run on live data: `uv run python tools/run_tests_isolated.py` — namespace created, the seven
  writable roots empty inside it, read-only resources keep their real paths, the comparison report and the
  fixed artifact note printed, findings listed as follow-up items, exit 1 on this host because findings
  exist (measured at `98094f3b6`: 6 failed / 19443 passed / 10 skipped / 4 errors, 6 findings).
- Safety check: run the mount path outside a namespace — refused, exit 2, the real `/opt/llm` unchanged.
- Mutation checks: remove the env-var gate and confirm the companion test of procedure
  `20261213-075927_04` fails; remove `-p no:randomly` from the recorded argv and confirm its test fails;
  revert each mutation.
- Coverage: `uv run pytest tests/tools/ --cov=tools --cov-report=term`, `uv run coverage xml`,
  `uv run diff-cover coverage.xml --compare-branch=HEAD --fail-under=90`; the probe, refusal, and
  exit-mapping branches move from uncovered to covered.

## Completion criteria

- AC-1..AC-5 are pinned by the companion tests: the root constant matches `tests/conftest.py:49-51`; no
  write to the real `/opt/llm` is possible because mounts happen only inside a namespace the tool created
  and the real directory is unchanged after the run; probe failure exits `2` with the fallback named and an
  absent `/opt/llm` runs without mounts; the recorded argv contains the documented selection markers and
  `-p no:randomly` and the JUnit XML is written; the comparison is delegated rather than re-implemented;
  exit is 1 with findings, 0 without, and 2 for a usage or environment error.
- The companion module is green, its integration case is collectable under `-m integration`, and the live
  run reports no genuine host-dependent finding on this host.

## Out of Scope

- Fixing the tests the tool reports.
- CI steps, `rules/tool-gates.md` rows, and a `rules/toolchain.md` sentence.
- Renaming `run_tests_isolated.py`; extending `tools/compare_test_baseline.py`.
- The conftest gate, the weak-verb entry, and the catalog row (procedures `20261213-075927_04`,
  `20261213-075927_05`, `20261213-075927_06`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write `tests/tools/test_run_tests_isolated.py` red-first per the Validation plan | Completed | 20261213-145909 | 20261213-145909 | red-first module written; red at import (ModuleNotFoundError: tools.run_tests_isolated); green after the implementation, 19 passed in 7.46 s |
| 2 | Implement `tools/run_tests_isolated.py` per Procedure/Method/Details | Completed | 20261213-145909 | 20261213-145909 | implemented per Procedure/Details; no-shell fixed argv with the B404/B603 justifications; mounts only inside its own namespace and refuses outside it; --tests PATH added during implementation for AC-7, --strict not implemented (plan contradiction recorded) |
| 3 | Run the mutation checks and the targeted runs | Completed | 20261213-145909 | 20261213-145909 | mutations caught and reverted: A remove the conftest env-var gate fails test_fingerprint_guard_skips_isolated_run; B remove -p no:randomly fails the recorded-argv test; C remove the env var from the child env fails test_isolated_run_env_var_is_set_for_the_child. Safety check outside a namespace: exit 2, /opt/llm unchanged. Live smoke run on tests/audit_store/test_maintenance_cli.py: 39 passed, exit 0, comparison report and fixed note printed |
| 4 | Run the new-tool sequence, coverage, and the validation gates | Completed | 20261213-145909 | 20261213-145909 | ruff format and check pass, mypy passes, bandit clean after one justified suppression on the pinned /tmp/opencode default (approved scratch directory, false positive). Tool coverage 94%, diff-cover 94% exit 0 at fail-under 90. run_validation_gates.py exit 0 (8 gates Pass). Integration case green under -m integration, 1 passed in 13.99 s |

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
- **Requirement ID**: `REQ-001` (the seven writable-state roots empty), `REQ-002` (no root and no write to
  the real `/opt/llm`), `REQ-003` (capability probe and already-isolated path), `REQ-004` (documented
  selection, JUnit XML, delegated comparison), `REQ-005` (findings printed and exit mapping), `REQ-007`
  (injected fake runner plus one guarded integration run)
- **Source issue**: `issues/done/20261211-104228_testhost001_host-independent-tests.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261212-211633_testhost001_host-independent-tests.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-075927
- **Related target files**: `tools/run_tests_isolated.py`, `tests/tools/test_run_tests_isolated.py`
