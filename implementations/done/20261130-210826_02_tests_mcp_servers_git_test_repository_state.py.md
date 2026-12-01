## Goal

Make the pinning test's class docstring state the mandate (REQ-004, the docstring that claims no Invariant mandates the check): cite ADR-012 INV-03, drop the claim that the check is unmandated, and drop the MCP-005 citation that becomes a dangling reference when procedure 04 removes the ledger entry.

## Scope
**Release unit**: N/A: not part of a release unit; Phase 1 is outside the Plan's unit (Phases 2 and 3)

Plan row 2, Phase 1. Docstring text only; no assertion, no fixture, no parametrization change.

## Assumptions
- AC-4 is a Plan obligation, not an enforceable gate: no checker reads a known-issue ID in a test docstring (`check_known_deviation_sync.py` scans `docs/` only), so correctness here is reviewed against the Plan.
- The class name and the parametrization stay unchanged so the citation `tests/mcp_servers/git/test_repository_state.py::TestHeadDestinationProtection` that procedures 03 and 05 add keeps resolving.
- The MCP-005 citation at `tests/mcp_servers/git/test_repository_state.py:1227` must go with the entry procedure 04 removes; `tools/_docs_size_exceptions.py:152-154` (recorded as `:147` at HEAD `6836c63a2`, moved by commit `01543a92a`) still names MCP-005 in a dated historical comment and is not a finding (no checker resolves an ID outside `docs/`).

### Verification record (2026-12-01, HEAD `3f637170d`)

- Re-verified at HEAD: `_HEAD_DESTINATION_TOOLS` at `:1202`, the parametrization at `:1223`,
  `TestHeadDestinationProtection` at `:1224`, and the docstring span `:1225-1229` whose MCP-005 sentence is at `:1227-1228`.
  No correction.
- The taxonomy claim holds: `check_test_taxonomy.py` classifies only `tests/agent` and `tests/shared` and checks a
  module outside those areas only when it already carries a marker (docstring `:16-17`); the tool reports no findings at
  HEAD and `tools/test_taxonomy_baseline.txt` (246 lines) names neither git test file.
- `check_known_deviation_sync.py` scans `docs/` only, so removing the MCP-005 citation from a test docstring is not a
  gate action; it is required because the ledger entry procedure 04 removes would leave the citation dangling for a
  reader. The class name stays, so the node-id citation at `registry/manifests/invariant_coverage.yaml:465` keeps
  resolving.
- Executed 2026-12-01: the docstring at `:1225-1229` now reads
  `ADR-012 INV-03 mandates this rejection for the two tools whose destination is the current HEAD; these tests pin the
  mandated behavior.` — the MCP-005 citation and the "no Invariant mandates it" claim are gone, the first line is unchanged,
  and `pytest tests/mcp_servers/git/test_repository_state.py` reports 121 passed. `check_adr_reference.py` requires a
  `# ADR-NNN` comment only for `scripts/` source files, so a test docstring citation is not a gate item.

## Design decisions
- Keep the docstring one clause long enough to record the mandate and the covered tools; do not restate the implementation (the destination rule lives in the ADR and the MCP domain doc).

## Alternatives considered
N/A: one docstring, no design choice beyond what the Plan's AC-4 states.

## Implementation
### Target file
`tests/mcp_servers/git/test_repository_state.py`

### Procedure
- Rewrite the `TestHeadDestinationProtection` docstring (`:1224-1229`): replace the MCP-005 citation and the "no Invariant mandates it" sentence with a citation of ADR-012 INV-03, which now names `git_add` and `git_commit`.

### Method
N/A: text replacement; the first line of the docstring (the HEAD-is-the-destination statement) stays as written.

### Details
- Wording must not claim the test defines the behavior; it pins behavior the Invariant now mandates.

## Compatibility considerations
N/A: no assertion or fixture change, so no test outcome changes.

## Security considerations
N/A: docstring text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/git/test_repository_state.py` — all cases pass unchanged.
- `rules/tool-gates.md` gates for the whole change run in procedures 03, 04, 05, 06, 07; no gate reads this docstring.

## Completion criteria
The docstring cites ADR-012 INV-03, states no absence of mandate, and contains no MCP-005 reference; the existing cases still pass.

## Out of Scope
No assertion change, no new case, no change to the `_HEAD_DESTINATION_TOOLS` parametrization list, no change to the ADR or the ledger (procedures 03 and 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the class docstring | Completed | — | — | docstring cites ADR-012 INV-03; MCP-005 citation and the no-mandate claim removed |
| 2 | Run the focused pytest for this file | Completed | — | — | 121 passed; ruff format --check and ruff check clean |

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
- **Requirement ID**: `REQ-004` (docstring consistency with the recorded mandate)
- **Source issue**: `issues/20261130-092947_adrr018_mcp005-head-protection-scope.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261130-184047_adrr018_mcp005-head-protection-scope.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-210826
- **Related target files**: `tests/mcp_servers/git/test_repository_state.py`
