## Goal
Add the `repo_scan` rule block: unmarked live-reading def detection (`REQ-001`), orphan-decorator detection (`REQ-002`), and the informational count line (`REQ-003`), reusing the gate structure (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the rule block (both directions), the count line, and the module docstring update.

## Assumptions
- The live tree is already normalized by `taudit001`; the rule is expected to report zero hard findings on it (UNK-01), and the decorator/collected counts are re-derived at implementation HEAD.
- The detection predicate is the section 6 boundary in `rules/toolchain.md` (citation-only); the `tmp_path`/`monkeypatch` exclusion clause is honored.

## Design decisions
- Reuse the existing finding list, `ModuleScan`/`RunResult` machinery, and exit codes `0`/`1`/`2`; no new gate wiring (the taxonomy gate is already registered in `tools/_validation_gate_defs.py`).
- Direction 2 uses the AST name-proxy (collected `FunctionDef test*` / `ClassDef Test*`), not a pytest collection run; `pytestmark` entries carry no decorator node.

## Alternatives considered
N/A: decided in the Plan Design.

## Implementation
### Target file
`tools/check_test_taxonomy.py`

### Procedure
1. Record per-module `repo_scan` state in `scan_module`: decorator nodes carrying `pytest.mark.repo_scan` (with the decorated `FunctionDef`/`ClassDef` name) and a `pytestmark`-level `repo_scan` presence, so the count line can report decorator lines and marked modules.
2. Direction 1: a glob-anchored live-read predicate — a `glob`/`rglob`/`iterdir` call whose receiver is a live-root expression (`Path(__file__)`-anchored, `Path.cwd()`, bare relative path, or module-level `ROOT_DIR`/`REPO_ROOT`-style constant), directly or through a same-module helper, or a call into a `tools/` checker entry point with no fixture-supplied root. Report `repo_scan-unmarked-live-def` for each collected `test` def that matches and carries no `repo_scan` marker (module `pytestmark`, class decorator, or own decorator).
3. Direction 2: report `repo_scan-orphan-decorator` for each `repo_scan` decorator on a `FunctionDef` whose name does not start with `test` or a `ClassDef` whose name does not start with `Test`.
4. Add the informational count line to the report (repo_scan decorator lines / collected-test count), modeled on the existing unconditional-skip list: never changes the exit code. Update the module docstring rule paragraph.

### Method
- AST only (no imports, no pytest run); reuse `ModuleScan`, `make_finding`, `find_findings`, and `render_findings`. Findings sort with the existing list; exit codes stay `0`/`1`/`2`.

### Details
- Fixture exclusion: a def whose only tree access is rooted at a fixture parameter (`tmp_path`, `monkeypatch`-built path) is not a finding (boundary exclusion clause).
- Live-root constants: module-level assignments named `ROOT_DIR`/`REPO_ROOT`-style count as live roots; helper indirection is same-module only.
- `pytestmark`-marked modules satisfy the marker for their defs; only the decorator direction inspects decorator names.

### Companion test files
- `tests/tools/test_check_test_taxonomy.py`
  - Procedure: register `repo_scan` in `REGISTERED_PYPROJECT`; add fixture-tree cases: unmarked live-read def finding + fixture-rooted pass (Direction 1), orphan decorator on a non-`test` helper finding + `test`-def and `Test`-class passes (Direction 2); count line appears in the report without changing the exit code; name the four Problem C checkers in the test docstrings.
  - Validation: `uv run pytest tests/tools/test_check_test_taxonomy.py` plus `uv run python tools/check_test_taxonomy.py` on the live tree (exit `0`).

## Compatibility considerations
- Existing categories, baseline semantics, and report sections are unchanged; the count line is additive output.

## Security considerations
- Read-only gate: it never modifies a marker or a def; AST parsing only, no imports.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_test_taxonomy.py` (companion cases, `REQ-004`).
- `uv run python tools/check_test_taxonomy.py` on the live tree: exit `0`, zero hard findings, count line matching the re-derived inventory (`REQ-003`).
- Then the standard gate sequence (`rules/toolchain.md`).

## Completion criteria
- Both directions detect their fixture findings and pass their fixture-clean cases; the live tree reports zero hard findings and the gate exits `0` with the count line present.

## Out of Scope
- `tools/test_taxonomy_baseline.txt`: orthogonal (unclassified-module tracking), no new rows.
- `rules/toolchain.md` and `pyproject.toml`: citation-only, no edits.
- The collection-based "collects zero" edge for a `test`-named def (UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the repo_scan rule block (both directions) and count line | Pending | — | — | |
| 2 | Add companion test cases per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`
- **Source issue**: issues/20261225-123350_taxyrule001_repo-scan-taxonomy-rule.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-094645_taxyrule001_repo-scan-taxonomy-rule.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-213344
- **Related target files**: `tools/check_test_taxonomy.py`, `tests/tools/test_check_test_taxonomy.py`
