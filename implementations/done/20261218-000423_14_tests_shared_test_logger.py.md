## Goal

Add two tests to `tests/shared/test_logger.py` — a production-literal pin of `server_log_path` and a redirect contract test for a helper-built path through `Logger` — without adding any pytest marker, so the module's taxonomy baseline row survives and the helper added in procedure 01 is pinned (Plan `REQ-001`, `REQ-006`).

## Scope
**Release unit**: helper + fifteen production edits + three tests + two docs

- Plan steps cited: 1 (shared helper + helper tests). The helper is procedure 01; the call sites these pins protect are procedures 02-13.

## Assumptions

- The file keeps 36 collected tests before the edit and 38 after (snapshot verified at `2b554fe44`); zero existing tests are removed or rewritten (plan REQ-006).
- The taxonomy baseline row for `tests/shared/test_logger.py` (`tools/test_taxonomy_baseline.txt:202`, the cliplc012 characterization-test-split grandfather row verified at HEAD) keeps the file classified without a marker; adding a module-level `pytestmark` here would move the file out of the baseline and break the empty-baseline-diff gate (plan REQ-005).
- The redirect test runs inside the pytest session where `conftest.py:204` already sets `LLMAGENT_LOG_DIR`, but follows the file's own `TestLogDirOverride` pattern of an explicit `monkeypatch.setenv` with a fresh `tmp_path` so the assertion is self-contained.

## Design decisions

- One new class `TestServerLogPath` (new) appended after `TestAgentLogPath` (the file's last class, verified `:394-397`): the literal pin mirrors `TestAgentLogPath`'s constant-pinning style (plan Historical analysis — `AGENT_LOG_PATH` is the helper's precedent) and the redirect test mirrors `TestLogDirOverride`'s handler-inspection style (`_file_handler`, `:296`).
- The pin asserts both the full literal `"/opt/llm/logs/shell-mcp.log"` and `startswith(_PRODUCTION_LOG_PREFIX)` — the same two-assert shape `TestAgentLogPath` uses for `AGENT_LOG_PATH` (`:395-397`) — so a prefix edit in `logger.py` fails this test rather than silently retargeting eleven servers (plan REQ-002 protection).
- The helper-built path is a synthetic stem (`helper-mcp`) — the new table test (procedure 15) owns the real eleven filenames; this file pins the helper's behavior (plan Issue Testing Expectations bullets 3-4 division of labor).

## Alternatives considered

- Adding the two tests inside `TestLogDirOverride` — rejected: `TestLogDirOverride` tests the `Logger` redirect itself; the new tests pin the builder constant and the builder-then-redirect composition, which `TestAgentLogPath` (a constant-pin class) and a new class express cleanly.
- Adding a module-level `pytestmark` to classify the file — rejected by the plan (REQ-005: taxonomy baseline diff must stay empty; the grandfather row already classifies it).

## Implementation
### Target file
`tests/shared/test_logger.py`

### Procedure
1. Extend the existing `shared.logger` import block with `server_log_path` (new) at the position ruff/isort selects (the block is the parenthesized multi-line import starting at `:15`).
2. Append a new class `TestServerLogPath` (new) at the end of the file, after `TestAgentLogPath`.
3. Add the two test methods per Method below; do not touch any existing class, test, or fixture.
4. Add no module-level or class-level pytest marker to this file.

### Method
```python
class TestServerLogPath:
    def test_server_log_path_builds_the_production_literal(self) -> None:
        assert server_log_path("shell-mcp") == "/opt/llm/logs/shell-mcp.log"
        assert server_log_path("shell-mcp").startswith(_PRODUCTION_LOG_PREFIX)

    def test_helper_built_path_redirects_through_logger(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import uuid

        monkeypatch.setenv("LLMAGENT_LOG_DIR", str(tmp_path / "logs"))
        logger = Logger(f"helper-{uuid.uuid4().hex}", server_log_path("helper-mcp"))
        handler = next(
            h for h in logger._logger.handlers if isinstance(h, logging.FileHandler)
        )
        try:
            assert Path(handler.baseFilename) == tmp_path / "logs" / "helper-mcp.log"
        finally:
            logger._logger.removeHandler(handler)
            handler.close()
```

### Details

- The uuid-suffixed logger name follows the existing redirect test's convention (`Logger(f"override-{uuid.uuid4().hex}", ...)`, verified `:307`) so repeated runs in one session never share handlers (the file has a dedicated handler-duplication test class, `:222`).
- The probe path stays under `tmp_path` even though `conftest.py:204` already redirects — the explicit `setenv` mirrors `test_log_dir_override_redirects_production_path` (`:301-313`) and keeps the test independent of session order.
- The literal `"/opt/llm/logs/shell-mcp.log"` inside this test is an intentional pin value: `rg -n "/opt/llm/logs" scripts/mcp_servers` (plan AC-1) scopes to `scripts/`, so a test-side pin literal is in-scope by design (tests must name production paths to pin them; `test_production_isolation.py:82` already does the same).

## Compatibility considerations

- No existing test's behavior changes; collection count 36 -> 38 (plan REQ-008's first gate runs this file before any call-site edit — but the release-unit order is one commit, so the count gate is asserted at the final batch run).

## Security considerations

N/A: pure unit tests of string composition and handler redirection; no production resource is touched (`tmp_path` only).

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- After the edit (this file): `uv run pytest tests/shared/test_logger.py -q` green at 38 collected (plan REQ-008); `uv run ruff check tests/shared/test_logger.py` clean (import block order); `uv run python tools/check_test_taxonomy.py` green with `git diff tools/test_taxonomy_baseline.txt` empty (plan REQ-005).
- Batch gates after the final release-unit member (procedure 15): the full marker-filtered suite and `uv run pytest tests/mcp_servers` (4795) green.

## Completion criteria

- The file collects 38 tests, none removed or rewritten, and `TestServerLogPath` (new) pins both the helper's exact production literal output and its redirect behavior through `Logger` (plan REQ-006, AC-4).
- No pytest marker is added to the file and the taxonomy baseline diff stays empty (plan REQ-005).

## Out of Scope

- The `server_log_path` helper itself (procedure 01).
- The ten-module table test in `tests/mcp_servers` (procedure 15).
- Any change to existing test classes, fixtures, or the `conftest.py` isolation machinery (plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import name and the two tests per Procedure/Method/Details | Completed | 20261218-072130 | 20261218-072157 | Plan step 1 Files: tests/shared/test_logger.py |
| 2 | Run this file's pytest/ruff/taxonomy gates per Validation plan | Completed | — | 20261218-072157 | test_logger.py 36 -> 38 passed; TestServerLogPath appended; mypy: 6 pre-existing errors only (lines 32/33/166-193, none from the new block; file outside canonical mypy scope) |
| 3 | Full-suite gates covered by the batch run after procedure 15 | Completed | 20261218-072157 | 20261218-075436 | Batch mode: single full-suite run at end of the release unit ruff Pass; closes at end-of-unit run end-of-unit: full suite 19915 passed / 1 skipped / 0 failed; coverage xml + diff-cover 92% >= 90 Pass; run_validation_gates.py --full all Pass (mypy 720 files, ruff, lint-imports 10 kept, bandit -ll, taxonomy, pre-commit, reference-drift, cited-adr-tests); 3 baseline diffs empty |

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
- **Requirement ID**: `REQ-001` (helper behavior pinned), `REQ-006` (two tests added, zero removed, no marker)
- **Source issue**: `issues/20261214-174015_mcpsrvrev015_centralize-server-log-paths.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-091541_mcpsrvrev015_centralize-server-log-paths.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-000423
- **Related target files**: `tests/shared/test_logger.py`
