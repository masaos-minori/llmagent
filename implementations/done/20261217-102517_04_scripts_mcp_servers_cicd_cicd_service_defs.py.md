## Goal

- Replace the false circular-dependency docstring sentence in `scripts/mcp_servers/cicd/cicd_service_defs.py` (`:6`) with the verified shared-vocabulary-leaf ownership statement.

## Scope
**Release unit**: N/A: not part of a release unit

- Replace "Extracted to break circular dependency between service_init and service_business" (`:6`) with wording stating: this module is the shared-vocabulary leaf (constants, the `CiBackend` protocol, `build_auth_headers`); five modules import it directly; a new backend implements `CiBackend` by importing this module directly.

## Assumptions

- The AST probe shows the real import graph: `defs -> models` only; no cycle touches defs (Background probe output).
- Anchor: the unique sentence token `break circular dependency` inside the module docstring.

## Design decisions

- The extension path for new backends is importing `cicd_service_defs` directly (already done by `cicd_service_github_actions.py:46-49`, `cicd_service_github_actions_job.py:47`, `cicd_service_guards.py:39`, `cicd_service_business.py:32`, `cicd_service_init.py:23`), not the deleted aggregator; the rewritten sentence records this (owner answer to the Issue's third open question).

## Alternatives considered

- N/A: sentence-level rewrite prescribed by the frozen plan; the facade alternative is decided at plan level.

## Implementation
### Target file
`scripts/mcp_servers/cicd/cicd_service_defs.py`

### Procedure
1. Rewrite the docstring sentence at `:6` with the ownership wording; keep the docstring's remaining lines (including the NEVER-logger security note at `:75`) untouched.
2. Verify `rg -n "circular" scripts/mcp_servers/cicd` reports no match (after rows 03 and 05 land).

### Method
- Docstring-only edit; zero code-line changes. Constants (`:19-25`), `CiBackend` (`:33-36`), and `build_auth_headers` (`:72`) keep their definitions and privacy.

### Details

- No other Frozen Plan targets this file (Plan Step 8b sweep: verified).
- The sentence must name real module names (no pre-`556df5e7f` short names).

## Compatibility considerations

- REQ-006: constants and `CiBackend` keep their signatures and defining module; nothing becomes public (REQ-006).

## Security considerations

- The `build_auth_headers` Bearer-token note at `:75` must stay exactly as-is (REQ-006).

## Rollback considerations

- Revert restores the prior sentence; no functional semantics are involved.

## Validation plan

- `rg -n "circular" scripts/mcp_servers/cicd` → 0 matches (REQ-003).
- `uv run pytest tests/mcp_servers/cicd -q` → 375 green (REQ-006).
- `uv run ruff check scripts tests` clean (REQ-007).

## Completion criteria

- Docstring states verified ownership with no cycle justification; grep clean; tests green (REQ-003, REQ-004, REQ-006).

## Out of Scope

- Any change to constants, the `CiBackend` protocol body, `build_auth_headers`, or the GitLab/Jenkins extension invitation at `:33-36`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-103912 | 20261217-105511 | docstring only |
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
- **Related target files**: `scripts/mcp_servers/cicd/cicd_service_defs.py`
