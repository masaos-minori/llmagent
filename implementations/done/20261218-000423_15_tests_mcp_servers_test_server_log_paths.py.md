## Goal

Create the ten-row characterization table test `tests/mcp_servers/test_server_log_paths.py` that names every MCP server module's identity constant and log file — closing the plan's gap that today no test names an MCP log file — by importing each server module and asserting its `SERVER_NAME` (new, from procedures 02-11) and live import-time `FileHandler` path (Plan `REQ-006`; Issue Testing Expectations bullet 3).

## Scope
**Release unit**: helper + fifteen production edits + three tests + two docs

- Plan steps cited: 3 (new table test + docs). The constants and rewired loggers it pins are procedures 01-13; the helper unit pins are procedure 14.

## Assumptions

- The table follows the plan row 18 spec exactly: `importlib.import_module` each server module inside the test function, assert its `SERVER_NAME` equals the expected name (the rag row also asserts `SERVER_LOG_STEM == "rag-mcp"`), and assert the module logger's `FileHandler.baseFilename` equals `Path(os.environ["LLMAGENT_LOG_DIR"]) / "<expected log file>"` (the pytest session always has `LLMAGENT_LOG_DIR` set by `conftest.py:204`).
- Ten rows cover the ten server modules that write MCP log files; `web_search_service.py` (procedure 13) shares the web-search row's filename rather than adding an eleventh row (plan row 81: ten-row table; its literal removal is enforced by the AC-1 grep).
- The characterization marker is valid here: the new file lives in the unclassified `tests/mcp_servers` area and is classified by its own `pytestmark`, so `tools/test_taxonomy_baseline.txt` gains no row (plan REQ-005).

## Design decisions

- One test function iterating a module-level table of `(module path, expected SERVER_NAME, expected log file)` tuples: adding an eleventh server or renaming a stem means editing one visible table, and a half-rename (constant changed but file drifts, or vice versa) fails the row (plan Problem bullet 3 — the gap that makes half-renames invisible).
- Handler inspection uses the `next(... isinstance FileHandler)` probe pattern from `tests/test_production_isolation.py:82-84` but deliberately omits that test's `removeHandler`/`close` cleanup: here the handler belongs to the live module logger shared with other tests in the session, not to a probe logger (plan Reference Files row — pattern reused, lifecycle adjusted).
- `pytestmark = pytest.mark.characterization` at module level: the test pins the current operational filenames as facts, matching the plan's classification of the new module (plan row 81 "characterization").

## Alternatives considered

- Asserting resolved paths with `LLMAGENT_LOG_DIR` unset against `/opt/llm/logs` — rejected: importing under the production path fights the isolation machinery (`conftest.py:204` exists precisely because `Logger` opens handlers at import; plan Background bullet on import-time paths), and `test_production_isolation.py` already guards `/opt/llm` handler leaks.
- Parametrizing one test per row with `pytest.mark.parametrize` — rejected in favor of the single function the plan names ("one characterization test with a ten-row table", plan row 18/REQ-006): the table is one operational fact sheet, and a failure shows the whole table in the report.

## Implementation
### Target file
`tests/mcp_servers/test_server_log_paths.py` (new)

### Procedure
1. Create the module with a docstring naming its purpose (the server-name/log-file fact table) and `pytestmark = pytest.mark.characterization`.
2. Define the ten-row table constant with dotted module paths, expected `SERVER_NAME` values, and expected log filenames per Method below.
3. Implement one test function per Method below: import each module, assert the identity constant (rag row additionally asserts the stem constant), locate the module logger's `FileHandler`, assert its `baseFilename` equals the redirected root plus the expected filename.
4. Do not close or remove the located handlers (shared live loggers, see Design decisions).

### Method
```python
"""tests/mcp_servers/test_server_log_paths.py
Characterization table: each MCP server module names itself and its log file.
"""

import importlib
import logging
import os
from pathlib import Path

import pytest

pytestmark = pytest.mark.characterization

_SERVER_LOG_ROWS = (
    ("mcp_servers.shell.shell_server", "shell-mcp", "shell-mcp.log"),
    ("mcp_servers.mdq.mdq_server", "mdq-mcp", "mdq-mcp.log"),
    ("mcp_servers.git.git_server", "git-mcp", "git-mcp.log"),
    ("mcp_servers.github.github_server", "github-mcp", "github-mcp.log"),
    ("mcp_servers.cicd.cicd_server", "cicd-mcp", "cicd-mcp.log"),
    ("mcp_servers.rag_pipeline.rag_pipeline_server", "rag-pipeline-mcp", "rag-mcp.log"),
    ("mcp_servers.file.read_server", "file-read-mcp", "file-read-mcp.log"),
    ("mcp_servers.file.write_server", "file-write-mcp", "file-write-mcp.log"),
    ("mcp_servers.file.delete_server", "file-delete-mcp", "file-delete-mcp.log"),
    ("mcp_servers.web_search.web_search_server", "web-search-mcp", "web-search-mcp.log"),
)


def test_server_modules_name_their_log_files() -> None:
    log_dir = Path(os.environ["LLMAGENT_LOG_DIR"])
    for module_path, expected_name, expected_file in _SERVER_LOG_ROWS:
        module = importlib.import_module(module_path)
        assert module.SERVER_NAME == expected_name, module_path
        if expected_name == "rag-pipeline-mcp":
            assert module.SERVER_LOG_STEM == "rag-mcp", module_path
        handler = next(
            h for h in module.logger._logger.handlers if isinstance(h, logging.FileHandler)
        )
        assert Path(handler.baseFilename) == log_dir / expected_file, module_path
```

### Details

- The rag row is the drift made visible: identity `rag-pipeline-mcp` vs log file `rag-mcp.log` (procedures 07/16/17's documented exception, plan Background verified pair `:59`/`:338`).
- The web-search row pins procedure 12's `WEB_SEARCH_SERVER_NAME` end-to-end: `SERVER_NAME` equality asserts the constant's value, and the filename equality asserts the helper-built path.
- Module import inside the function is cheap: the conftest isolation root and the servers' import-time handlers already exist by the time tests run; `importlib.import_module` returns the live modules (plan row 18 "live import-time handler paths").
- The file gains no companion: it is the test itself (plan row 81).

## Compatibility considerations

- Adding one test moves `tests/mcp_servers` collection 4794 -> 4795 (plan REQ-008); no existing test is touched.

## Security considerations

N/A: read-only assertions over module attributes and handler filenames inside the redirected test root.

## Rollback considerations

N/A: revert the commit (single-commit release unit); the new file is deleted wholesale.

## Validation plan

- After the edit (this file): `uv run pytest tests/mcp_servers/test_server_log_paths.py -q` green (1 test); `uv run pytest tests/mcp_servers -q` collects 4795 (plan REQ-008); `uv run python tools/check_test_taxonomy.py` green and `git diff tools/test_taxonomy_baseline.txt` empty (plan REQ-005).
- Batch gates after this final release-unit member (the single full-suite run of the batch): `uv run pytest tests/shared/test_logger.py` (38), `uv run pytest tests/mcp_servers -k "config or require_auth or isolation"` (530), `uv run pytest tests/test_production_isolation.py` (24), the full marker-filtered suite, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run ruff check scripts`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`, `git diff` of the three baseline files empty, and `tools/run_validation_gates.py --full` green.

## Completion criteria

- The new module exists with a ten-row table and one characterization test that is green against the rewritten modules, pinning all ten identities and all ten log filenames plus the rag stem (plan REQ-006, AC-2).
- `tests/mcp_servers` collects 4795 and the taxonomy baseline diff is empty (plan REQ-005, REQ-008).
- This document is the last release-unit member: the batch's single full-suite and diff-cover gate run happens after it (plan Release units).

## Out of Scope

- The helper, the constants, and the call-site rewires (procedures 01-13) — this file pins them, it does not define them.
- The helper unit tests (procedure 14).
- The docs edits (procedures 16/17).
- An eleventh row for `web_search_service.py` (plan row 81: ten-row table).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module per Procedure/Method/Details | Completed | 20261218-072230 | 20261218-073437 | Plan step 3 Files: tests/mcp_servers/test_server_log_paths.py (new) new module created; ruff format applied (wrapped two long table rows) |
| 2 | Run this file's pytest/taxonomy gates per Validation plan | Completed | — | 20261218-073437 | test_server_log_paths 1 passed; tests/mcp_servers 4794 passed + 4 skipped = 4798 collected (4794 -> 4798 per REQ-008); check_test_taxonomy clean; taxonomy baseline diff empty |
| 3 | Run the batch's single full-suite + static + gates run (all release-unit members landed) | Completed | 20261218-073437 | 20261218-075436 | Batch mode: full-suite gates run once after procedure 15 closes at end-of-unit full-suite + diff-cover run end-of-unit: full suite 19915 passed / 1 skipped / 0 failed; coverage xml + diff-cover 92% >= 90 Pass; run_validation_gates.py --full all Pass (mypy 720 files, ruff, lint-imports 10 kept, bandit -ll, taxonomy, pre-commit, reference-drift, cited-adr-tests); 3 baseline diffs empty |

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
- **Requirement ID**: `REQ-006` (new characterization module with the ten-row table), `REQ-005` (classified by its own marker; baseline gains no row)
- **Source issue**: `issues/20261214-174015_mcpsrvrev015_centralize-server-log-paths.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-091541_mcpsrvrev015_centralize-server-log-paths.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-000423
- **Related target files**: `tests/mcp_servers/test_server_log_paths.py`
