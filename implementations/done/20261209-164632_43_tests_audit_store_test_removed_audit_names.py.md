## Goal
Create the maintained removed-name test that keeps the legacy audit names out of `scripts`, `config`, `deploy`, and `registry` (`REQ-006`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 6; after every removal row, because the test must pass on the final tree. Until then it fails on the removal sites.
- The new file must satisfy the test-taxonomy gate (`uv run python tools/check_test_taxonomy.py`; baseline `tools/test_taxonomy_baseline.txt`): add the marker the gate reports for the file, and run the gate before finishing.
- Tests and documents are outside the scan because they legitimately assert absence (Plan D6).

## Design decisions
- One scan function takes the roots, the name list, and an allow-list, so the real-tree test and the negative case use the same code (Plan D6, AC-6).
- A hit is allowed only when the file is one of the three removal sites and the matched line contains `reject_removed_keys(`; every other hit fails with the path, line, and name.

## Alternatives considered
A `tools/` checker or a pre-commit hook: rejected in the Plan (Out of Scope: no new tool; the Issue asks for a maintained test).

## Implementation
### Target file
`tests/audit_store/test_removed_audit_names.py` (new)

### Procedure
1. Create `tests/audit_store/test_removed_audit_names.py` with the module docstring naming the Plan and the rule.
2. Define `REMOVED_NAMES` (new): `audit_log_file`, `audit_log_path`, the upper-case form of `audit_log_path`, `_build_audit_logger`, `_audit_log_safe`, `audit_logger`, `audit_log_writable`, `audit.log`, `_audit.log`; compile one case-insensitive regular expression from the `re.escape`d names.
3. Define `ROOTS` (new) `= ("scripts", "config", "deploy", "registry")` resolved from `Path(__file__).resolve().parents[2]`, and `ALLOWED_SITES` (new): `scripts/mcp_servers/shell/shell_models.py`, `scripts/mcp_servers/git/git_models.py`, `scripts/mcp_servers/github/github_models_config.py`.
4. Implement `find_removed_names` (new) `(roots, names_regex, allowed_sites)` that walks each root, skips directories whose name starts with `.` and `__pycache__` and `*.egg-info`, reads only files with suffix `.py`, `.toml`, `.yaml`, `.yml`, `.sh`, `.json`, `.txt`, `.cfg`, or `.ini` as UTF-8 text, and returns `(relative path, line number, matched name)` for every hit that is not allowed.
5. Add tests: the real tree has no hit; a temporary tree with a file that contains a listed name in a different case (for example `AUDIT.LOG`) is reported (the negative case); a temporary file whose only hit is a `reject_removed_keys(` line in an allow-listed path is not reported; a hit in a non-allow-listed file with a `reject_removed_keys(` line is still reported.

### Method
- Use `pathlib` and `re` only; no subprocess and no `rg` dependency, so the test runs in any environment.
- Keep the module under the test-size norms (one scan function, four tests).

### Details
- `scripts/.mypy_cache` exists locally (gitignored) and holds binary files: the hidden-directory and suffix filters keep it out.
- The allow-list keys are repository-relative POSIX paths so the test is independent of the working directory.

## Compatibility considerations
New file; no production change. It fails on any reintroduced legacy name, which is its purpose.

## Security considerations
N/A: reads repository text only.

## Rollback considerations
N/A: delete the new file (single file) or revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_removed_audit_names.py -v`
- `uv run python tools/check_test_taxonomy.py`
- `rg -n -i 'audit_log_file|audit_log_path|_audit_log_safe|audit\.log|_audit\.log|audit_logger|audit_log_writable' scripts config deploy registry` finds only the three allow-listed lines
- `uv run ruff format --check tests/audit_store/test_removed_audit_names.py` and `uv run ruff check tests/audit_store/test_removed_audit_names.py`; `uv run mypy --no-namespace-packages tests/audit_store/test_removed_audit_names.py` for a Python file

## Completion criteria
- The real-tree test passes and the negative case fails when a name is added to a scanned file.

## Out of Scope
Scanning `tests/`, `docs/`, or `skills/`; any new checker under `tools/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the test module and its four tests | Completed | 20261210-010142 | 20261210-010142 | Closed 2026-12-10 in memo3 batch: Phase 6 landed; 9 guard tests passed; tests/mcp_servers 4510 + tests/audit_store 519 passed; taxonomy/ruff/mypy clean |
| 2 | Run the taxonomy gate and the validation sequence (`rules/toolchain.md`) | Completed | 20261210-010142 | 20261210-010142 | Closed 2026-12-10 in memo3 batch: Phase 6 landed; 9 guard tests passed; tests/mcp_servers 4510 + tests/audit_store 519 passed; taxonomy/ruff/mypy clean |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `tests/audit_store/test_removed_audit_names.py`
