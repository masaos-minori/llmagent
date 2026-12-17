## Goal

- Retarget `scripts/mcp_servers/cicd/cicd_server.py` from the deleted aggregator to the owning modules: `CiCdService` from `cicd_service_business` (in-slot) and `build_service` from `cicd_service_init` (isort-ordered insertion).

## Scope
**Release unit**: N/A: not part of a release unit

- Replace the `from mcp_servers.cicd.cicd_service import CiCdService, build_service` line (HEAD `:60`) with `from mcp_servers.cicd.cicd_service_business import CiCdService` in the same slot.
- Insert `from mcp_servers.cicd.cicd_service_init import build_service` after the `cicd_service_guards` import block (`:66-70`) and before the `cicd_tools` import (`:71`).
- Import-lines-only edit: the server docstring (`:1-30+`) contains no `cicd_service`-related text (verified).

## Assumptions

- All anchors are re-derived by token from the post-previous-commit file state: the unique token `from mcp_servers.cicd.cicd_service import CiCdService, build_service` selects the in-slot line, and the `cicd_service_guards`-block / `cicd_tools` boundary selects the insertion point. Line numbers are documentation, not selection keys (earlier plans 001/004/011/015 edit disjoint regions of this file).

## Design decisions

- Alphabetical import run must stay ruff-isort-clean: `cicd_credential` -> `cicd_models` -> `cicd_service_business` -> `cicd_service_defs` -> `cicd_service_github_actions` -> `cicd_service_guards` -> `cicd_service_init` -> `cicd_tools` -> `exception_handlers`. A naive in-place pair at `:60` would sort `cicd_service_init` before `cicd_service_defs` and trip ruff `I001`.

## Alternatives considered

- N/A: insertion placement is prescribed by the frozen plan (Implementation Intent item 1); the facade alternative is decided at plan level.

## Implementation
### Target file
`scripts/mcp_servers/cicd/cicd_server.py`

### Procedure
1. Find the line `from mcp_servers.cicd.cicd_service import CiCdService, build_service` (unique token) and replace it with `from mcp_servers.cicd.cicd_service_business import CiCdService`.
2. Insert `from mcp_servers.cicd.cicd_service_init import build_service` immediately after the `from mcp_servers.cicd.cicd_service_guards import (...)` block and before the `cicd_tools` import.
3. Run `uv run ruff check scripts/mcp_servers/cicd` (clean, no suppression).

### Method
- Exact-line edits; no other line in the file changes. Usage sites `:101` (`_service: CiCdService | None`), `:220` (`_service = build_service(...)`), `:255` (`def _require_service() -> CiCdService`) keep their names unchanged.

### Details

- Shares the file with Frozen Plans 001 (`:497-514` gate wrappers), 004 (`:83-84` server import re-point), 011 (`:86` `_FastAPIApp` import, `:236-240` cast unwrap), 015 (`:36` logger import, `:94` Logger line, `:478` server_name): this row touches only the aggregator import line and the guards/cicd_tools boundary — disjoint in any landing order.
- Order within this plan: tests first (rows 06-07), then the server (Plan Phase 1).

## Compatibility considerations

- REQ-006: only import paths change; no signature, attribute, or startup-behavior change.
- `PYTHONPATH=scripts uv run python -c "import mcp_servers.cicd.cicd_server"` must succeed after the edit (REQ-002).

## Security considerations

- N/A: import retargeting only; `validate_cicd_security` continues to come from `cicd_service_guards` (untouched).

## Rollback considerations

- Single-commit import edit: revert restores the aggregator import. Must be landed before, or in the same commit as, the module deletion (row 01).

## Validation plan

- `rg -n "cicd_service_business|cicd_service_init" scripts/mcp_servers/cicd/cicd_server.py` → 2 new imports (REQ-002).
- `uv run ruff check scripts tests` clean; `uv run mypy scripts` clean (REQ-007).
- `PYTHONPATH=scripts uv run python -c "import mcp_servers.cicd.cicd_server"` succeeds.
- `PYTHONPATH=scripts uv run lint-imports` → 10 kept / 0 broken; new edges stay inside the `cicd` sub-package (no contract covers `cicd`-internal edges).
- `uv run pytest tests/mcp_servers/cicd -q` → 375 green.

## Completion criteria

- Both leaf imports present, no `cicd_service import` line remains, ruff/mypy clean, import probe green, cicd tests green (REQ-002, REQ-006, REQ-007).

## Out of Scope

- The `cast(_FastAPIApp, app)` sites and `exception_handlers.py` work (separate plans 011/009); the startup-gate wrapper bodies (plan 001); logger centralization (plan 015); any behavior change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-103912 | 20261217-105511 | token-selected anchors |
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
- **Requirement ID**: REQ-002, REQ-006, REQ-007
- **Source issue**: `issues/20261214-174017_mcpsrvrev017_drop-cicd-aggregation-shim.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-100327_mcpsrvrev017_drop-cicd-aggregation-shim.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-102517
- **Related target files**: `scripts/mcp_servers/cicd/cicd_server.py`
