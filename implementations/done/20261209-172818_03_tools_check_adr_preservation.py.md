## Goal
Add the opt-in history-cleanup marker to the ADR preservation checker without raising the complexity of `compare` (`REQ-006`, `REQ-009`; `Plan`: plans/20261209-171429_adrpolicy001_adr-retention-policy-revision.md)

## Scope
**Release unit**: adr-retention-cutover

## Assumptions
- Release unit adr-retention-cutover (Plan Phases 1 to 5): the Issue requires one commit, and Phase 1 alone fails `generate_adr_authority.py --check`. Run the static checks per row and the unit validation named in the last row of the unit (seq 12).
- Phase 2. The marker syntax is the Plan's proposal (UNK-01, Plan D3): the HTML comment line `<!-- adr-history-cleanup: Alternatives Considered -->` on its own line in the NEW ADR text, placed under the `## Status` value (a section that is not compared). If the owner changes the syntax, only `_CLEANUP_MARKER_RE` (new) changes.
- `compare` is complexity D (22) at baseline (Plan Step 5). The marker handling must not add branches to it, so the current body moves unchanged to `_compare_text` (new) and `compare` becomes a thin wrapper.
- The module is 15962 B (gate 32768 B); about 1 KB is added.

## Design decisions
- The permitted cleanup is one constant, `_CLEANUP_PERMITTED = ("Alternatives Considered",)`; a marker that names any other section is ERROR, so `## Approval`, `## Known Deviations`, Decision, and every invariant stay protected in every case (D3).
- Both versions lose the permitted sections before the comparison, so every existing check (H2 sequence, `INV-NN`, citations, normative keyword counts) runs unchanged on what remains.

## Alternatives considered
Put the marker in front matter: rejected, `front matter changed` is an ERROR for every edit and the marker would need its own exemption. Compare section by section with a per-section allow flag inside `compare`: rejected, it raises the complexity of a D (22) function.

## Implementation
### Target file
`tools/check_adr_preservation.py`

### Procedure
1. Add `_CLEANUP_PERMITTED` (new) and `_CLEANUP_MARKER_RE` (new): `re.compile(r"^<!-- adr-history-cleanup: (.+?) -->[ \t]*$", re.MULTILINE)`.
2. Add `_drop_section` (new): return the body without the text from `## <title>` up to the next H2 heading or the end, using `_H2_RE` spans (a title that is absent returns the body unchanged).
3. Add `strip_cleanup_sections` (new): read the marker lines of the NEW body, split each on commas and strip; report an ERROR `Issue` for every name outside `_CLEANUP_PERMITTED` (new) (`history-cleanup marker names a section that cleanup may not touch: <name>`); drop the permitted names from both bodies and return the rebuilt old text, new text, and the issues.
4. Move the current body of `compare` to `_compare_text` (new) unchanged and make `compare(name, old, new)` call `strip_cleanup_sections` (new), then return the marker issues plus `_compare_text` (new) on the stripped texts. `main` still calls `compare`.
5. Update the module docstring: describe the marker, the single permitted section, and that `## Approval`, Known Deviations, invariants, and citations are never exempt.

### Method
- Rebuild each text as `front matter + stripped body` using `split_front_matter`, so the front matter comparison is unaffected.
- The marker is read from the new body only; an old version that already carried the marker is stripped with the same names, which keeps a later edit of the same ADR consistent.

### Details
- A marker with a permitted name but no change to the section is harmless: both sides are stripped.
- `compare_generic` (non-ADR documents) is untouched.
- Check with `uv run radon cc -n C tools/check_adr_preservation.py`: `compare` is now A, `_compare_text` (new) stays D (22), and no new function exceeds C.

### Companion test files
- `tests/tools/test_check_adr_preservation.py`
  - Procedure: Extend the base fixture with a `## Status` section (value `Accepted`), an `## Alternatives Considered` section, and an `## Approval` section, keeping the existing tests' expectations. Add `class TestHistoryCleanupMarker` (new): removing `## Alternatives Considered` without the marker is still ERROR `H2 heading sequence changed`; with `<!-- adr-history-cleanup: Alternatives Considered -->` under the Status value the removal produces no issue; shortening the section with the marker produces no issue; with the marker present a changed `INV-NN`, a changed `## Approval` text, and a changed Known Deviations text are each still ERROR and a changed Decision is still WARNING; a marker naming `Approval`, `Known Deviations`, or an unknown section is ERROR and does not exempt that section; a marker naming one permitted and one forbidden section strips only the permitted one.
  - Validation: `uv run pytest tests/tools/test_check_adr_preservation.py -v`

## Compatibility considerations
Without the marker the behavior is identical to today (every existing test passes unchanged). The public `compare` keeps its signature; `main` is unchanged.

## Security considerations
The permitted set is a constant and the marker cannot name a protected section, so a marker cannot be used to remove approval evidence, a decision, or an invariant.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_adr_preservation.py -v`
- `uv run ruff format --check tools/check_adr_preservation.py tests/tools/test_check_adr_preservation.py` and `uv run ruff check tools/check_adr_preservation.py tests/tools/test_check_adr_preservation.py`; `uv run mypy --no-namespace-packages tools/check_adr_preservation.py tests/tools/test_check_adr_preservation.py`; `uv run bandit tools/check_adr_preservation.py tests/tools/test_check_adr_preservation.py -c pyproject.toml`
- `uv run python tools/check_adr_preservation.py` exits 0 on the clean tree; `uv run radon cc -n C tools/check_adr_preservation.py` shows `compare` below its baseline.

## Completion criteria
- `compare` is a wrapper; the marker removes only `Alternatives Considered` from the comparison; every protection of `## Approval`, Known Deviations, Decision, and invariants holds with the marker present.
- A marker naming any other section is ERROR; the new and existing tests pass.

## Out of Scope
Rewriting any ADR (no ADR carries the marker after this change); the structure checker and the generator.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-174011 | 20261209-174107 | Step 2: stale check clean; freshness unchanged; baseline: only seq 01 files modified ; Files: tools/check_adr_preservation.py, tests/tools/test_check_adr_preservation.py |
| 2 | Update the companion test file as described in Companion test files | Completed | 20261209-174107 | 20261209-174107 | TestHistoryCleanupMarker added (31 passed) |
| 3 | Run the static checks and the companion tests (`rules/toolchain.md`); the unit validation runs after seq 12 | Completed | 20261209-174107 | 20261209-175102 | release unit adr-retention-cutover static checks passed (ruff, mypy, bandit, radon: compare A(1), _compare_text D(22) unchanged, new helpers A; module 18573 B; gates); Step 5: N/A no docs/00_index.md task-scope row; awaiting the end-of-unit full run ; end-of-unit run (release unit adr-retention-cutover): full suite 18672 passed, 1 unrelated pre-existing failure (tests/audit_store/test_maintenance_cli.py restore case; no audit_store file touched); five ADR checkers, generate_adr_authority.py --check, mypy (733 files), lint-imports, run_validation_gates.py pass; diff-cover N/A (changed Python files are under tools/ and tests/tools/, which --cov=scripts does not measure) |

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
- **Requirement ID**: `REQ-006`, `REQ-009`
- **Source issue**: issues/20261207-122928_adrpolicy001_adr-retention-policy-revision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-171429_adrpolicy001_adr-retention-policy-revision.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-172818
- **Related target files**: `tools/check_adr_preservation.py`, `tests/tools/test_check_adr_preservation.py`
