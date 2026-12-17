## Goal

- Rewrite the stale/false layout docstring lines (`:11-12`) of `scripts/mcp_servers/cicd/cicd_service_business.py` and delete the false `# Import here to avoid circular dependency` comment (`:64`) while keeping the function-local import byte-identical.

## Scope
**Release unit**: N/A: not part of a release unit

- Docstring `:11-12`: state the real leaf layout with full module names (module-level edges are defs/guards; composite is reached only function-locally; the module never imports `cicd_service_github_actions`), and make `Import from here:` list `CiCdService` only, with a pointer that `GitHubActionsBackend` lives in `cicd_service_github_actions.py`.
- Delete the comment line `# Import here to avoid circular dependency` (HEAD `:64`) only.

## Assumptions

- The AST probe (`/tmp/opencode/cicd_import_graph.py`, re-runnable) reports `module-level cycles: none` and `cycles including lazy edges: none` — the comment's justification is disproved (REQ-003).
- Anchors re-derived by token: the docstring lines are the two layout lines starting with `Dependency direction:` / `Import from here:`; the comment is the unique string `# Import here to avoid circular dependency`.

## Design decisions

- Keep the function-local import block (`:65-67`) exactly as-is: hoisting would change when `GitHubActionsCompositeBackend` and the two backends are constructed at import time (Plan Out-of-Scope, frozen).

## Alternatives considered

- Rewrite `:12` only: rejected — `:11` is also stale (short-name layout line naming edges the module does not have), so both lines are rewritten (Plan Background correction 4).

## Implementation
### Target file
`scripts/mcp_servers/cicd/cicd_service_business.py`

### Procedure
1. Replace the two docstring layout lines (`:11-12`) with the verified leaf wording (real module names; `CiCdService`-only import contract; `GitHubActionsBackend` owner pointer).
2. Delete the `# Import here to avoid circular dependency` comment line (`:64`); do not touch the function-local `from ... import` statement lines following it.
3. `rg -n "circular" scripts/mcp_servers/cicd` after rows 03-05 land → no match (REQ-003).

### Method
- Docstring/comment-only edits; zero code-line changes. The module's `:32` defs import and `:35` guards imports are untouched here.

### Details

- mcpsrvrev004 edits the disjoint `:33` line (`from mcp_servers.server import ToolArgs`) in a separate plan/commit; this row touches only `:11-12` and `:64` — disjoint in any landing order (Plan Step 8b judgment).
- The rewritten wording must not translate identifiers and must name only modules that exist.

## Compatibility considerations

- REQ-006: `CiCdService` keeps its definition, signature, and defining module.
- Docstring shape: the module has no `tools/check_docstrings_baseline.txt` grandfathered dependence on these lines; `check_docstrings.py` must stay exit 0 (covered by row 08).

## Security considerations

- N/A: docstring/comment-only change.

## Rollback considerations

- Revert restores the prior docstring lines and the comment; no code semantics are involved.

## Validation plan

- `rg -n "circular" scripts/mcp_servers/cicd` → 0 matches after rows 03-05 (REQ-003).
- Function-local import placements at `cicd_service_business.py:65-67` byte-unchanged (REQ-003; verify with `git diff`).
- `uv run pytest tests/mcp_servers/cicd -q` → 375 green (REQ-006).
- `uv run ruff check scripts tests` clean (REQ-007).

## Completion criteria

- Docstring names only real modules and no longer advertises `GitHubActionsBackend` as importable from here; the comment is gone; import block untouched; greps and tests green (REQ-003, REQ-004, REQ-006, REQ-007).

## Out of Scope

- Hoisting the function-local imports (`:65-67`) or those in `cicd_service_init.py` / `cicd_service_github_actions_composite.py`; any code edit in this module.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-103912 | 20261217-105511 | docstring/comment only |
| 2 | Add or update tests per Validation plan | Completed | — | 20261217-105511 | no new tests |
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
- **Requirement ID**: REQ-003, REQ-004, REQ-006
- **Source issue**: `issues/20261214-174017_mcpsrvrev017_drop-cicd-aggregation-shim.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-100327_mcpsrvrev017_drop-cicd-aggregation-shim.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-102517
- **Related target files**: `scripts/mcp_servers/cicd/cicd_service_business.py`
