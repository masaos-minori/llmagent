## Goal
Make `tools/detect_stale_references.py` ignore the gitignored `mutants/` tree in its repository-wide scans: `REQ-001` (stale copy under `mutants/` gives the same result as no copy), `REQ-002` (real files still resolve, behavior otherwise unchanged), `REQ-003` (no growth beyond 40884 bytes).

## Scope
**Release unit**: noise-set-fix

- In scope: the `_NOISE_DIR_NAMES` definition and its comment at `tools/detect_stale_references.py` lines 196-199.
- Out of scope: the readers of the set, citation scoping, exit codes, report format, the size baseline file.

## Assumptions
- `_NOISE_DIR_NAMES` is read by `_load_scoped_source` (lines 274-275) and the symbol search (lines 374-376) only; no other module imports it.
- The tool is exactly 40884 bytes now and the baseline row is the same value, so the net change must be zero or negative.
- No tracked path has a `mutants` directory component, so excluding the name hides no real source.

## Design decisions
- Add the single name `mutants` to the existing frozenset; do not add a second set or a gitignore-driven rule (UNK-01 of the Plan, non-blocking).
- Offset the 11 added bytes (`, "mutants"`) by shortening the three-line comment above the set, keeping its meaning.

## Alternatives considered
N/A: the Plan chose the listed-name approach; a general gitignore rule is a separate Issue.

## Implementation
### Target file
`tools/detect_stale_references.py`

### Procedure
1. Record `wc -c tools/detect_stale_references.py` (expected 40884).
2. Add `"mutants"` to `_NOISE_DIR_NAMES`.
3. Shorten the comment lines 196-198 by at least 11 bytes without losing the statement that build, vendored, and mutation-testing trees are skipped.
4. Record `wc -c` again and confirm it is at most 40884; run the tests of seq 01.

### Method
- Keep the `frozenset({...})` form on one line if ruff format allows; otherwise let `uv run ruff format` wrap it, then re-measure (a wrapped form adds bytes, so shorten the comment further).

### Details
- Edit only lines 196-199; no function body changes. The comment's current text begins "Directories to skip when resolving a bare filename citation to a unique source file".

## Compatibility considerations
- A tracked directory named `mutants/` would be skipped by the fallback; none exists (`git ls-files` shows none). Direct-path resolution is unchanged, so a citation that names the full path still resolves.

## Security considerations
N/A: no input, privilege, or I/O change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_detect_stale_references.py -q` passes, including the seq 01 fixtures.
- Mutation check: remove `"mutants"` and confirm the stale-copy fixtures fail.
- `uv run ruff format tools/detect_stale_references.py`, `uv run ruff check tools/detect_stale_references.py`, `uv run mypy tools/detect_stale_references.py`, `uv run bandit tools/detect_stale_references.py`.
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` reports no regression.
- Smoke run: `uv run python tools/detect_stale_references.py <a live implementations/*.md>` and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `mutants` is in the set, the file is at most 40884 bytes, all listed checks pass, and the verdict for a procedure is the same with and without a local `mutants/` tree (`REQ-001` to `REQ-003`).

## Out of Scope
- `tools/check_module_size_tools_baseline.txt`, `tools/TOOL_DESCRIPTIONS.md`, the local `mutants/` directory.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `mutants` to `_NOISE_DIR_NAMES` and shorten its comment (size-neutral) | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 2 | Confirm the seq 01 fixtures pass and the mutation check fails them when the name is removed | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 3 | Run ruff, mypy, bandit, the tools size gate, a smoke run, and the validation gates | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261210-094844_stale001_stale-refs-mutants-noise.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-090423_stale001_stale-refs-mutants-noise.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-092752
- **Related target files**: `tools/detect_stale_references.py`
