## Goal
- Delete `tools/fix_procedure_citations.sh`, the batch wrapper whose hardcoded document glob matches nothing at HEAD, so the surviving fixer is invoked directly at its documented command line (`REQ-001`, `REQ-003`).

## Scope
**Release unit**: retire-and-inventory

## Assumptions
- Re-verified at HEAD `624fda63f`: `ls implementations/20261207-161213_*.md` reports no such file and 29 files with that prefix sit in `implementations/done/`, so the wrapper's loop body never runs (checked in this pass).
- Re-verified consumer scan: the name appears in no live file outside its own two comment lines (`tools/fix_procedure_citations.sh:2-3`) and its inventory row at `tools/TOOL_DESCRIPTIONS.md:215`.
- `tools/check_tool_descriptions_sync.py` compares documented `.py` rows against live `tools/*.py` files, so a `.sh` row has no checker coupling; the Plan still removes its row in the same commit for one coherent inventory change.
- Plan row 2 (`tests/tools/test_fix_procedure_line_citations.py`) lands first (Phase 1 before Phase 2): the tested CLI loop replaces this wrapper's batch wiring.

## Design decisions
- Delete rather than parameterize the glob: making the loop take a document glob would reintroduce a second entry point around `tools/fix_procedure_line_citations.py`, which `REQ-003` and `REQ-005` rule out; the per-document CLI loop the skills already document is the surviving form.
- No replacement script: the wrapper's only logic was a dirty-count loop and a recheck invocation, both reachable in one shell line the skills record.

## Alternatives considered
- Update the glob to the current pass prefix: rejected — the documents it targets are archived, and a wrapper tuned to one pass timestamp is the pattern the Plan retires (`REQ-001`).
- Keep it as an unlisted helper: rejected — an undocumented live file would then diverge from the inventory in the other direction.

## Implementation
### Target file
`tools/fix_procedure_citations.sh`

20 lines at HEAD `624fda63f`; the Plan deletes this file.

### Procedure
- [ ] Confirm the glob still matches nothing and no live file calls the wrapper: `ls implementations/20261207-161213_*.md`; `rg -n "fix_procedure_citations" docs/ rules/ skills/ scripts/ tests/ tools/ .github` (`REQ-001`; AC-1)
- [ ] `git rm tools/fix_procedure_citations.sh` in the same commit as Plan rows 3-4
- [ ] Delete its inventory row through Plan row 6 in the same commit (AC-4)

### Method
- Plain file deletion: the fixer it invoked, `tools/fix_procedure_line_citations.py`, is unchanged (AC-3).

### Details
- The wrapper wrote its per-document output to one shared scratch file under the approved temporary directory; nothing else reads that file, so no cleanup or path migration is needed.
- The surviving invocation is `uv run python tools/fix_procedure_line_citations.py <procedure_path> [--apply]`, which the new test module pins.

## Compatibility considerations
- Skills and rules that describe the line-citation workflow reference `tools/check_procedure_line_citations.py` and `tools/fix_procedure_line_citations.py`, not this wrapper, so no instruction file changes (`REQ-002`).
- The fixer's exit codes (`0` no changes, `1` changes applied or items reported, `2` usage or environment error) are unchanged; only the batch driver disappears.

## Security considerations
- N/A: the wrapper used `uv run` on repository-local files with `set -uo pipefail` and a fixed temp path; removing it adds no security property the surviving CLI lacks.

## Rollback considerations
- `git revert` of the deletion commit restores the wrapper and its inventory row together. A rollback of this row alone leaves a documented row with no file, which `tools/check_tool_descriptions_sync.py` reports.

## Validation plan
- `rg -F "fix_procedure_citations" .` after the commit — matches only `plans/`, `implementations/done/`, `issues/done/`, and commit history (AC-1). Note `fix_procedure_line_citations.py` is a different name and is expected to remain.
- `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` and `uv run python tools/check_tool_descriptions_sync.py` — exit 0 (AC-4).
- `uv run pytest tests/tools/test_fix_procedure_line_citations.py` — the direct CLI invocation the wrapper replaced still passes (AC-2).

## Completion criteria
- `tools/fix_procedure_citations.sh` does not exist and `tools/TOOL_DESCRIPTIONS.md` has no `fix_procedure_citations.sh` row (AC-1, AC-4).
- `tools/fix_procedure_line_citations.py` is byte-identical to its state before the commit (AC-3).

## Out of Scope
- Writing a new batch driver or adding a glob option to the fixer (`REQ-005`).
- Archiving or editing the 29 `implementations/done/20261207-161213_*.md` documents the wrapper once targeted.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete `tools/fix_procedure_citations.sh` in the same commit as Plan rows 3-4, 6 | Completed | — | — | release unit retire-and-inventory adversarial verification at 4895d1cd2, glob still matches zero files, 29 in done, citation check clean |
| 2 | Run the deletion check for this row | Completed | — | — | git rm applied, glob matches zero files, no .sh coupling in the sync checker, residual stale finding is the deleted target itself |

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
- **Requirement ID**: REQ-001, REQ-003
- **Source issue**: issues/20261212-130112_citetool001_consolidate-citation-tools.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-101650_citetool001_consolidate-citation-tools.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-175457
- **Related target files**: `tools/fix_procedure_citations.sh`
