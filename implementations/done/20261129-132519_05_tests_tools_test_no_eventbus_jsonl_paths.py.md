## Goal
- Create the repository scan test `tests/tools/test_no_eventbus_jsonl_paths.py` that fails if any file under `scripts/`, `deploy/`, `tools/`, or `config/` contains an EventBus `events.jsonl` write or read path — the repository-scan evidence ADR-008 INV-22 expects for the EventBus half (REQ-003).

## Scope
**Release unit**: jsonl-removal
- New test landing in the same commit as procedure 01 (Plan Release unit `jsonl-removal`, Phases 1-2).

## Assumptions
- The scan lives in `tests/tools/` (static-check style) instead of adding a new `tools/` checker (Plan Assumptions); a checker can be promoted later if governance requires one.
- The scan roots exclude `tests/` by design; the only current in-scope match is the line procedure 01 deletes (`scripts/eventbus/publish_route.py:88`), verified by grep 2026-11-29.

## Design decisions
- Literal-substring scan for `events.jsonl` over text files only; skip `__pycache__/` and binary files so compiled artifacts never affect the result.
- Scan roots: `scripts/`, `deploy/`, `tools/`, `config/` (Plan REQ-003 wording), relative to the repository root resolved from the test file's location.

## Alternatives considered
- AST-based detection of `Path` joins with `events.jsonl`: rejected — the Plan's expected evidence is a repository scan; a substring check is stricter (it also catches config strings and shell lines) and simpler to maintain.

## Compatibility considerations
- Runs under the existing `tests/tools/` static-check convention (no fixtures, no EventBus client).

## Security considerations
- N/A: read-only repository scan inside the test process.

## Rollback considerations
- N/A: revert the commit (new file).

## Implementation
### Target file
`tests/tools/test_no_eventbus_jsonl_paths.py` (new)
### Procedure
1. Module docstring naming ADR-006 INV-18 / ADR-008 INV-22 and `EVENTBUS-001` as the reason the scan exists.
2. A helper that walks the four scan roots, yields files whose suffix is in the text-suffix set (`.py`, `.toml`, `.yaml`, `.yml`, `.sh`, `.sql`, `.json`, `.txt`), and skips any path containing `__pycache__`.
3. Test `test_no_eventbus_jsonl_write_or_read_path` (new): collect every text file whose content contains `events.jsonl` and assert the collected list is empty; on failure, print each matching `path:line` so the reintroduction is locatable.
### Method
- `Path(__file__).resolve().parents[2]` as the repository root; read files with `encoding="utf-8"` and `errors="replace"`.
### Details
- Apply the `@pytest.mark.repo_scan` marker to the test (adversarial verification 2026-11-29: required by the repo-scan test convention established in `tests/tools/test_no_compatibility_policy_gate.py` — module docstring naming the source plan/REQ and reason for the scan, `REPO_ROOT = Path(__file__).resolve().parents[2]`, marker registered at `pyproject.toml:145-151`). The marker matters because procedure 08 cites this node in the invariant matrix and CI runs cited nodes; local suite runs deselect `repo_scan`.
- Mark the file `# nosec`-free: no shell, no dynamic execution; keep the helper pure so `bandit` reports nothing.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Scan test | `uv run pytest tests/tools/test_no_eventbus_jsonl_paths.py -q` | Pass after procedure 01 lands; fails if a JSONL path is reintroduced |
| Static security | `uv run bandit -c pyproject.toml tests/tools/test_no_eventbus_jsonl_paths.py` | No findings |

## Completion criteria
- The test passes on the post-removal tree and fails deterministically when an `events.jsonl` path is reintroduced in any scanned root (AC-3).

## Out of Scope
- The Agent-memory JSONL half of ADR-008 INV-22 (owned by `SHARED-003` / issue adrr010; Plan Scope) — this scan covers only the EventBus pattern.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the scan test file per Implementation > Procedure/Details | Completed | 2026-11-29 | 2026-11-29 | Lands with the jsonl-removal commit; passes only after procedure 01 lands |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-11-29 | 2026-11-29 |  |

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
- **Requirement ID**: `REQ-003` (repository scan evidence)
- **Source issue**: issues/20261125-103311_adrr005_eventbus-jsonl-removal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-183615_adrr005_eventbus-jsonl-removal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-132519
- **Related target files**: `tests/tools/test_no_eventbus_jsonl_paths.py`