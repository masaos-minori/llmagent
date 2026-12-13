## Goal
- Delete `tools/locate_citation_candidates.py`, the companion candidate printer of the retired reporter, so the citation workflow keeps one report path (`tools/check_procedure_line_citations.py`) and one rewrite path (`tools/fix_citation_drift.py`) (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: retire-and-inventory

## Assumptions
- `tools/locate_citation_candidates.py:35` imports `citations` and `source_lines` from `verify_procedure_citations`: the import dies with that module, so the two deletions land together (Plan release unit 1).
- Re-verified at 4895d1cd2: no file imports this module (its own name appears only in its docstring and usage line, and in its inventory row), so removing it breaks no caller. The cited positions are `tools/locate_citation_candidates.py:1`, `tools/locate_citation_candidates.py:21`, `tools/TOOL_DESCRIPTIONS.md:241`.
- The candidate-printing behavior this tool provided is replaced for the Plan's purpose by `tools/fix_citation_drift.py`, which resolves positions through diff hunks instead of symbol occurrence lines.

## Design decisions
- Delete with the reporter rather than re-point it at the surviving checker: the tool's input is the reporter's own flagged-citation output, and re-plumbing it onto `tools/check_procedure_line_citations.py`'s `drift` output would create a second candidate-discovery path the Plan retires (`REQ-002`).
- No shared-helper extraction for `candidate_lines` or `MAX_CANDIDATES`: nothing else needs them.

## Alternatives considered
- Keep it as a manual aid for unfixable citations: rejected — `tools/fix_procedure_line_citations.py` already reports a citation it cannot verify by switching to the symbol-only form, and `tools/fix_citation_drift.py` reports `removed` and `ambiguous(n)` positions, which carries the same "read it against the claim" signal (`REQ-001`).
- Keep both tools with corrected defaults: rejected — neither has a live consumer, and the pairing means one retirement would leave an orphan import.

## Implementation
### Target file
`tools/locate_citation_candidates.py`

91 lines at HEAD `624fda63f`; the Plan deletes this file.

### Procedure
- [ ] Confirm no live consumer remains; REQ-001, AC-1: `rg -n "locate_citation_candidates" docs/ rules/ skills/ scripts/ tests/ tools/ .github` — the only hits must be this file and `tools/TOOL_DESCRIPTIONS.md:241`
- [ ] `git rm tools/locate_citation_candidates.py` in the same commit as Plan row 3
- [ ] Delete its inventory row in the same commit through Plan row 6, together with the row for the module this file imported (AC-4)

### Method
- Plain file deletion: no relocation of `candidate_lines` or `MAX_CANDIDATES`, no edit to any surviving tool (`REQ-003`, AC-3).

### Details
- The module carries a `sys.path.insert` bootstrap at `tools/locate_citation_candidates.py:32-33` that exists only to make the dotted-module import work when the file is run as a script; it disappears with the file and no other module in this family relies on it.
- The file is not referenced from `.github/workflows/*.yml`, `.pre-commit-config.yaml`, or `tox.ini`.

## Compatibility considerations
- The surviving checker keeps its `drift` report wording unchanged, so any downstream reader of its output sees the same format as before (AC-3, AC-5).
- Historical records that name this tool stay as written; no open procedure document cites it (`REQ-002`).

## Security considerations
- N/A: read-only file access under the module's own `ROOT_DIR`, no subprocess, network, or credential use.

## Rollback considerations
- `git revert` of the deletion commit restores this file and `tools/verify_procedure_citations.py` together with their inventory rows; reverting this row alone restores a module whose import target no longer exists.

## Validation plan
- `rg -F "locate_citation_candidates" .` after the commit — matches only `plans/`, `implementations/done/`, `issues/done/`, and commit history (AC-1).
- `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` and `uv run python tools/check_tool_descriptions_sync.py` — exit 0 with three fewer documented rows (AC-4).
- `uv run python tools/run_validation_gates.py` after the release unit lands.

## Completion criteria
- `tools/locate_citation_candidates.py` does not exist, and `tools/verify_procedure_citations.py` is gone in the same commit.
- `tools/TOOL_DESCRIPTIONS.md` has no row or sentence presenting this tool as live (AC-4).
- `uv run python tools/check_tool_descriptions_sync.py` exits 0 on the committed tree.

## Out of Scope
- Replacing the candidate-printing behavior with a new aid or a checker flag (`REQ-005`).
- Editing archived records that name the retired tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete `tools/locate_citation_candidates.py` in the same commit as Plan row 3 | Completed | — | — | release unit retire-and-inventory adversarial verification at 4895d1cd2, import check re-run, citation lines fixed |
| 2 | Run the deletion check and inventory checker for this row | Completed | — | — | git rm applied together with row 3 in one commit per the import coupling, no caller remains, residual stale finding is the deleted target itself |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261212-130112_citetool001_consolidate-citation-tools.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-101650_citetool001_consolidate-citation-tools.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-175457
- **Related target files**: `tools/locate_citation_candidates.py`
