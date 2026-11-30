## Goal

Classify `tests/mcp_servers/mdq/test_mdq_metadata_consistency.py` as `contract`: tool metadata and the declared status value are documented contracts, add the `REQ-003` citation the module currently lacks (`REQ-003`, `AC-3`), and add the Phase 1 pin for the `enabled`/`disabled_reason` divergence recorded by the status-string fallback (`REQ-002`, `AC-5`, amendment 2026-11-30).

## Scope
**Release unit**: mdq-taxonomy-gate

- One module-level `pytestmark` line is added; the existing assertions in the module do not change.
- The `REQ-003` citation clause is added to the module docstring.
- One new test asserts the Phase 1 pin: the registry `diagnostics()` row for each MDQ tool reports `disabled_reason` as the status string (`"production"`) and `enabled` False, while the server's per-tool availability rule reports the tool enabled (amendment 2026-11-30).

## Assumptions

- `contract` is the classification the plan records for this module.
- `tests/mcp_servers/mdq` is not in `CLASSIFIED_AREAS` at current HEAD (`tools/check_test_taxonomy.py:66`, `in_classified_area()` matches by prefix), so this module is judged only after the classified-area addition. That addition is the same release unit (`mdq-taxonomy-gate`, plan Phases 4 and 5), so the markers and the gate land in one commit.
- The marker is written through `tools/apply_test_taxonomy_markers.py` from a records JSON array (plan Phase 4); the tool places the marker after the module-level import block and writes nothing else, and it refuses a record whose `pytestmark` already exists or whose kind is not registered in `pyproject.toml`.
- `import pytest` is absent today, so the records record needs `add_import: true`.
- Verified at current HEAD with `has_requirement_citation()`: the module carries none of the accepted forms (requirement number, Accepted ADR path, issue path, or a Canonical Source Registry path named in the module text).
- The citation names `REQ-003` because `docs/22_mcp/mcp_04_04_mdq.md` is not a Canonical Source Registry entry, so the doc path is not an accepted form (plan Assumptions); a requirement number is.
- The pin is a characterization-style assertion placed in a `contract`-marked module: the plan's classification rule names this module `contract`, and the pin records observed behavior rather than a contract the plan claims.
- Verified at 20261130 by building the registry from `TOOL_LIST` with `build_runtime_tool()`: every MDQ tool entry carries `status` `"production"` and no `disabled_reason`, so `diagnostics()` reports `disabled_reason` `"production"` and `enabled` False for all 7 tools, while `scripts/mcp_servers/mdq/mdq_server.py:100-108` reports the tool enabled for a configured service. The divergence is what the pin records; nothing in `scripts/` changes.

## Design decisions

- Classify as `contract` because tool metadata and the declared status value are documented contracts.
- The pin asserts the fallback as observed, not as a corrected value: `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` documents the status-string fallback, so the test names the two readings and the divergence between them rather than asserting `disabled_reason == ""`.

## Alternatives considered

- `N/A: one-line classification change; the plan names the marker and the citation.`
- Assert `enabled is True` for the registry row instead of pinning the fallback — rejected, it would restate the documented behavior as if the divergence did not exist, which is what `AC-5` asks to explain.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_metadata_consistency.py`

### Procedure
1. Add `pytestmark = pytest.mark.contract` after the module-level import block.
2. Add the `REQ-003` citation clause to the module docstring.
3. Add `test_status_string_fallback_reports_disabled_reason` (new) to `TestMdqToolMetadataConsistency`: build a `RuntimeToolRegistry` from the 7 `TOOL_LIST` entries through `build_runtime_tool()`, and assert for each tool that `diagnostics()` reports `disabled_reason == tool["status"]` and `enabled is False`, while `scripts/mcp_servers/mdq/mdq_server.py:100-108` reports `(True, "")` for the same name with `allowed_dirs` populated.

### Method

- Applied through `tools/apply_test_taxonomy_markers.py` from the batch records JSON array; the marker line, plus `import pytest`, are the only changes the tool makes to the module.
- Exception for this module: the marker was written by hand at the same position the tool places it (after the module-level import block), because the same cycle also writes the docstring citation clause and the pin test, neither of which the tool can write. The tool refuses a module that already has a `pytestmark`, so it cannot be run after the fact.
- The marker is placed after the import block, not in the docstring, so the module docstring stays the place the citation clause is written.
- The pin builds the registry directly with `build_runtime_tool()` rather than through `scripts/agent/services/mcp_tool_discovery_registry.py`, whose builder is private (`_dedupe_and_build()`), so the test does not depend on the discovery fetch layer.
- The pin uses a real `MdqService` built from `tests.mcp_servers.mdq._startup.make_startup()` with `allowed_dirs` populated, patched into `mdq_server._service`, so the availability rule under test is the production function rather than a stubbed decision.

### Details

- Records record: `{"path": "tests/mcp_servers/mdq/test_mdq_metadata_consistency.py", "pytestmark": "contract", "add_import": true}`.
- The citation clause names `REQ-003` in the module docstring, which is the form the checker reads from source text.

## Compatibility considerations

- `N/A: test-only change.`
- After classification the CI report step groups this module under `contract` (`AC-6`).

## Security considerations

- `N/A: test-only change.`

## Rollback considerations

- `N/A: revert the commit.`

## Validation plan

- `uv run python tools/check_test_taxonomy.py` — no finding for this module (`AC-3`)
- `uv run pytest tests/mcp_servers/mdq/test_mdq_metadata_consistency.py`
- Mutation check for the pin: remove the `status` value from one tool entry in the test's registry build and confirm the assertion fails, so the pin is not vacuous (`AC-4` style guard, `AC-5`).
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- The module carries exactly one taxonomy marker, `contract`, and the `REQ-003` citation (`AC-3`).
- The pin records the divergence: `diagnostics()` reports `disabled_reason` as the status string for the 7 MDQ tools while the server availability rule reports them enabled (`AC-5`).

## Out of Scope

- The classified-area addition (`tools/check_test_taxonomy.py`, row 05).
- `tools/apply_test_taxonomy_markers.py` itself, which is not a plan target.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261130-140659 | 20261130-140659 | marker and citation written directly (this module is not in the 12-module batch records); pin test added to `TestMdqToolMetadataConsistency`, targeted run 6 passed. The pin docstring names REQ-002 for the behavior; the module docstring carries the REQ-003 citation clause the checker reads |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261130-140659 | 20261130-140659 | ruff format/check clean; check_test_taxonomy no findings (the module is still outside `CLASSIFIED_AREAS`, so the gate judges it only after row 05); mutation check on the pin: with `status` replaced by `"active"` in the registry build the assertion fails (`'' == 'production'`), so the pin is not vacuous, then reverted; full suite 16851 passed, 4 skipped, one test more than the pre-change run; mypy reports 2 pre-existing `operator` findings on the unchanged health-response assertions, outside the CI mypy scope; diff-cover N/A: no source file changed |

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
- **Requirement ID**: REQ-003, REQ-002, AC-3, AC-5
- **Source issue**: `issues/20261119-142132_mdqmcp010_mdq-release-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-203046_mdqmcp010_mdq-release-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-095153
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_metadata_consistency.py`
