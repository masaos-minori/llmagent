## Goal

- Delete the `mcp_servers/cicd/cicd_service.py` tab-row from `tools/check_docstrings_baseline.txt` in the same commit as the module deletion (row 01).

## Scope
**Release unit**: N/A: not part of a release unit

- Delete exactly one line: the tab-row `mcp_servers/cicd/cicd_service.py<TAB>empty description` (HEAD `:113`; re-derive by token if earlier batch commits shifted the file).
- Add no new rows.

## Assumptions

- `check_docstrings.py` semantics: stale = baseline - current (exit 1); module-without-row = new violation. Only the paired deletion in one commit keeps the checker exit 0 (REQ-005).
- After this plan's commit the checker reports 251 grandfathered rows (252 at HEAD minus this row), assuming no other row change in the same commit.

## Design decisions

- Baseline policy (owner answer, Plan Assumptions): the `empty description` row is deleted with the module, not absorbed into a docstring-shape task; the other ten cicd sibling rows (HEAD `:111-112,:114-121`) stay untouched.

## Alternatives considered

- Keep the row and fix the module's docstring instead: rejected — the module is deleted (frozen deletion route).

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`

### Procedure
1. Locate the row by the unique token `mcp_servers/cicd/cicd_service.py` (the token does not match any `cicd_service_*` sibling row because the sibling rows carry the full module names with those suffixes; verify exactly one matched line before deleting).
2. Delete that single line.
3. Run `uv run python tools/check_docstrings.py` → exit 0.

### Method
- Single-line deletion; no re-sorting, no reformatting of other rows.

### Details

- The baseline file is shared on a target-file basis with Frozen Plans `crawlrev011`, `flowrev020`, `mcpsrvrev005` (row `:156`), `006` (`:147`), `007` (`:157-160`), `008` (`:232`), `016` (`:123,:132`); each removes its own token-located rows in its own commit — mutually distinct rows (Plan Step 8b judgment).
- Ordering within this plan: this row lands in the same commit as row 01 (Plan Phase 2).

## Compatibility considerations

- The file is a checker data file, not rsynced by deploy.sh; no service impact.

## Security considerations

- N/A: data-file row deletion.

## Rollback considerations

- Revert restores the row; must be reverted together with row 01 to keep the checker consistent.

## Validation plan

- `uv run python tools/check_docstrings.py` → exit 0, no new violations, no stale entries (REQ-005).
- `rg -n "mcp_servers/cicd/cicd_service.py" tools/check_docstrings_baseline.txt` → no match (REQ-005).

## Completion criteria

- Row absent, checker exit 0 in the post-commit state (REQ-005).

## Out of Scope

- Touching any other baseline row (including the other cicd sibling `missing separator` rows); changing `check_docstrings.py` itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-103912 | 20261217-105511 | same commit as row 01 |
| 2 | Add or update tests per Validation plan | Completed | — | 20261217-105511 | gate check only |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261217-111152 | batch gates: pair 133, cicd 375, check_docstrings 251 grandfathered, lint-imports 10 kept, ruff/mypy/size clean, full suite 19840 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation Impact: N/A |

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
- **Requirement ID**: REQ-005
- **Source issue**: `issues/20261214-174017_mcpsrvrev017_drop-cicd-aggregation-shim.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-100327_mcpsrvrev017_drop-cicd-aggregation-shim.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-102517
- **Related target files**: `tools/check_docstrings_baseline.txt`
