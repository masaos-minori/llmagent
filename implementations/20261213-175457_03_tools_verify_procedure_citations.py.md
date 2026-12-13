## Goal
- Delete `tools/verify_procedure_citations.py`, the one-off citation reporter whose argparse defaults pin it to archived documents, so the citation workflow has one documented entry point instead of two overlapping ones (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: retire-and-inventory

## Assumptions
- `tools/check_tool_descriptions_sync.py` reports a stale documented row for each deleted `.py` tool whose row remains in `tools/TOOL_DESCRIPTIONS.md`, so this deletion and the row removals of Plan row 6 land in the same commit (Plan release unit 1).
- `tools/locate_citation_candidates.py:35` imports `citations` and `source_lines` from this module; that import dies only when Plan row 4's deletion lands, so rows 3 and 4 must not be split across commits.
- Re-verified at HEAD `624fda63f`: the only references to this name outside `plans/`, `implementations/`, and `issues/` are its own module docstring (`tools/verify_procedure_citations.py:9`), the import in `tools/locate_citation_candidates.py:35`, its inventory row at `tools/TOOL_DESCRIPTIONS.md:240`, and the follow-up wording in the `locate_citation_candidates.py` row at `tools/TOOL_DESCRIPTIONS.md:241`.

## Design decisions
- Delete outright rather than keep a hidden entry point: the reporter's role (review a citation against the source line it resolves to) is already served by `tools/check_procedure_line_citations.py`'s `drift` findings, which report the real line, and by `tools/fix_citation_drift.py`, which renumbers through diff hunks (`REQ-002`).
- No code moves out of the deleted file: `citations` and `source_lines` have no importer left once Plan row 4 lands, so nothing needs to be relocated into a shared helper.

## Alternatives considered
- Fold the report into a `tools/check_procedure_line_citations.py` flag: rejected — `REQ-005` forbids changing the surviving tools, including adding flags.
- Keep the tool with corrected defaults: rejected — `tools/verify_procedure_citations.py:60-70` defaults to `implementations/20261128-*_*.md` and a `plans/done/` document, and no skill, rule, CI file, or test invokes it, so a corrected default would still document a tool with no consumer (`REQ-001`).

## Implementation
### Target file
`tools/verify_procedure_citations.py`

104 lines at HEAD `624fda63f`; the Plan deletes this file.

### Procedure
- [ ] Re-run the consumer scan in the working tree before deleting: `rg -n "verify_procedure_citations" docs/ rules/ skills/ scripts/ tests/ tools/ .github` — the only remaining hits must be this file, `tools/locate_citation_candidates.py:35`, and the two `tools/TOOL_DESCRIPTIONS.md` rows (240 and the follow-up wording in 241) (`REQ-001`; AC-1)
- [ ] `git rm tools/verify_procedure_citations.py`
- [ ] Delete its inventory row in the same commit through Plan row 6 (`tools/TOOL_DESCRIPTIONS.md`), together with the `tools/locate_citation_candidates.py` row whose text names this tool (AC-4)

### Method
- Plain file deletion: no symbol or constant relocation, no edit to any surviving tool (`REQ-003`, AC-3).

### Details
- The file is not referenced from `.github/workflows/*.yml`, `.pre-commit-config.yaml`, or `tox.ini`, which is the coupling `tools/check_tool_descriptions_sync.py` also verifies; no change to those files is needed.
- `tests/tools/test_check_tool_descriptions_sync.py` is unchanged: it tests the checker, not this tool, and its fixtures do not name a file that must exist.

## Compatibility considerations
- Any historical document that names this tool (`plans/`, `implementations/done/`, `issues/done/`) keeps its text as a record of a past pass; `tools/detect_stale_references.py` resolves citations in open procedure documents only, and no open document cites this file (`REQ-002`).
- Surviving tools keep their byte-identical content, so `tools/check_procedure_line_citations.py` and `tools/fix_procedure_line_citations.py` behavior and exit codes are unchanged (AC-3).

## Security considerations
- N/A: this tool performed no subprocess, network, or credential use (read-only file access under its `ROOT`), so removing it narrows no attack surface.

## Rollback considerations
- `git revert` of the single deletion commit restores the tool and its inventory row together, which is the mitigation the Plan records for losing the citation-review lens (Plan Risks, `UNK-01`).
- This row must not be reverted alone: reverting only the file leaves an inventory entry the checker no longer has a row to pair with.

## Validation plan
- `rg -F "verify_procedure_citations" .` after the commit — matches only `plans/`, `implementations/done/`, `issues/done/`, and commit history (AC-1).
- `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` and `uv run python tools/check_tool_descriptions_sync.py` — exit 0 with three fewer documented rows (AC-4).
- `uv run python tools/run_validation_gates.py` and the Plan's parity run (`tools/check_procedure_line_citations.py` per open procedure document, `tools/check_plan_citations.py` per plan) — identical findings before and after (AC-5).

## Completion criteria
- `tools/verify_procedure_citations.py` does not exist and `git show` of the commit records a `deleted file mode` entry for it.
- `tools/TOOL_DESCRIPTIONS.md` contains no `verify_procedure_citations.py` row and no sentence presenting it as a live tool (AC-4).
- `uv run python tools/check_tool_descriptions_sync.py` exits 0 on the committed tree.

## Out of Scope
- Removing the citation-review capability from the surviving checker, or adding a report flag to it (`REQ-005`).
- Editing `plans/`, `implementations/done/`, or `issues/done/` records that name the retired tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete `tools/verify_procedure_citations.py` with the Plan row 4-6 changes in one commit | Pending | — | — | release unit retire-and-inventory |
| 2 | Run the deletion check and inventory checker for this row | Pending | — | — | |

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
- **Related target files**: `tools/verify_procedure_citations.py`
