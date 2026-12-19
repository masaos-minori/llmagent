## Goal

Remove the SHARED-006 entry and the NC-006 to NC-010 entries from the governance register outright (`REQ-014`, resolved entries are removed, not closed out).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the SHARED-006 entry (lines 214-231) and the NC-006 to NC-010 entries (290-370 range as verified at plan time) in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`.
- Out of scope: every other register entry; the citation cleanups in other docs files (rows 28, 30, 31).

## Assumptions

- Sweep classification recorded by this cycle's repo-wide check of the six IDs: live dangling citations needing text change are exactly the named target rows (`docs/21_rag/rag_05_01-configuration-reference.md`, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/10_adr/adr_01_index.md`, and the config file markers rows 1 to 5); the remaining citations are provenance or synthetic text and stay: `tools/_docs_size_exceptions.py` (a size-exception provenance comment), `tests/shared/test_capacity_metrics.py` (a test-comment provenance tag), `tests/tools/test_check_known_deviation_sync.py` (a synthetic fixture string), and the historical approval record line (line 430) in the ADR-008 file.
- Re-locate each entry by its ID heading at execution time (the ranges are plan-time positions, not pinned constants).

## Design decisions

- Delete whole entries (heading through entry end) rather than marking them resolved: the governance policy removes resolved entries outright (`REQ-014`); Part 2 heading removals keep the numbering of remaining NC entries untouched (no renumbering).

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
1. Delete the SHARED-006 entry (Part 1) outright.
2. Delete the NC-006, NC-007, NC-008, NC-009, and NC-010 entries (Part 2 Needs Confirmation Inventory) outright.
3. Run the sweep: `rg "SHARED-006|NC-006|NC-007|NC-008|NC-009|NC-010" docs/` — every remaining live docs citation must belong to rows 28, 30, or 31's own rewrite; the checker half is `check_known_deviation_sync.py` (failure mode 4 ERROR, mode 6 ERROR for `NC-` IDs in ADRs).

### Method
Entry-deletion only; do not renumber surviving entries and do not add replacement "resolved" entries (the Current-Specification-Only Policy forbids resolved items in active documents).

### Details
- The sweep's historical exemptions follow the same provenance rule the repo applies to historical records (approval-record lines and code comments are not live claims); only live docs claims of unconfirmed values must change.

## Compatibility considerations
N/A: additive or text-only change; the re-runs in the Validation plan cover existing behavior.

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run python tools/check_workitem_structure.py --file docs/00_governance/governance_03_issue-and-uncertainty-management.md` (governance kind) — no finding.
- `uv run python tools/check_known_deviation_sync.py` — zero ERRORs (the dangling-citation half is closed by rows 28, 30, 31 landing in the same phase).

## Completion criteria

- None of the six IDs has an entry in the register (`AC-4`), and the checker run reports no dangling-citation ERROR once rows 28, 30, 31 landed.

## Out of Scope

- Register entries for other issues; the config-file marker text (rows 1 to 5 already delete it).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the six register entries (`REQ-014`) | Completed | 2026-12-19 | 2026-12-19 | SHARED-006 (Part 1), NC-006, NC-007, NC-008, NC-009, NC-010 (Part 2) deleted whole-entry with heading positions re-located at execution time (214-232, 290-307, 270-287, 288-305, 306-323, 324-341); no renumbering, no replacement entries; the gap after NC-005 (NC-011/NC-012 absent) pre-dates this cycle |
| 2 | Run the docs gates (`rules/tool-gates.md`) | Completed | 2026-12-19 | 2026-12-19 | `check_workitem_structure.py --file <governance doc>` is out of scope for that tool (it checks only `issues/`, `plans/`, `implementations/` templates; recorded finding: "path is not under..."), so the governance half is covered by the docs gates in `run_validation_gates.py`; `check_known_deviation_sync` reported zero ERRORs in the post-row-31 run (rows 28, 30, 31 landed in the same cycle) |
| 3 | Run the six-ID rg sweep and confirm every live citation is closed | Completed | 2026-12-19 | 2026-12-19 | `rg` over `docs/`: remaining hits are the two live ADR-008 claims (line 365 matrix line, line 379 Known Issue line) and the ADR-01 index matrix line 232, all rewritten by rows 30 and 31 in this cycle, plus the historical approval-record line 430 (provenance, stays); `rg` over `config/ scripts/ tools/ tests/` outside the named provenance files (`tools/_docs_size_exceptions.py`, `tests/shared/test_capacity_metrics.py`, `tests/tools/test_check_known_deviation_sync.py`): no hits |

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
- **Requirement ID**: `REQ-014` (remove SHARED-006 and NC-006 to NC-010 from the register)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
