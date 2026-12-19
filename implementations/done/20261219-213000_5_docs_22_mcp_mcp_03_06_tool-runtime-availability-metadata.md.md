## Goal
State in section 1 the producer-to-consumer rule for `config_dependent`, a non-string capability, and a server with no declared `required_capability`.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the second paragraph of section 1 (line 32 at plan time). Out of scope: sections 2 and 3 and the header blockquote.

## Assumptions
- Decisions (recommended defaults, resolved in the Plan): reject a non-string capability element, reject an entry without `config_dependent`, keep the D-6 `ready` fallback with a catalog guard test. An owner reversal is a Plan amendment before this procedure runs.
- Measured in the Plan's trial run: with the rejection applied, 45 tests fail, all in `tests/agent/services/test_mcp_tool_discovery.py` (including the pinned tolerance `test_absent_config_dependent_is_not_rejected_and_keeps_the_default`), `test_mcp_tool_discovery_posture_gate.py`, and `test_runtime_tool_routing_integration.py`, because their entries omit `config_dependent`; the fixture edits are part of this Plan's rows.
- Execution order of the procedures: 1, 2, 7, 8 (tests and fixtures), then 3, 4 (code), then 5, 6 (documents). A fixture edit is harmless before the code change.

## Design decisions
- State intent and consequence only: no field inventory, port, path, or threshold (`skills/DESIGN.md` Shared Vocabulary).
- The D-6 sentence gives the reason once: the readiness path fails open on an unreadable catalog, and tool discovery stays the fail-closed point.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`

### Procedure
Replace the sentence about the absent field and add the two other rules.

### Method
Exact-text replacement of the paragraph; run `uv run python tools/check_docs_structure.py`.

### Details
Replace `the fetch layer rejects a declared value that is not an actual boolean with a warning, and an absent field keeps the field default.` with `the fetch layer rejects an entry that omits the field, or declares a value that is not an actual boolean, with a warning that the discovery service escalates to FATAL for a required server. A `capabilities` list that holds a non-string element is rejected the same way. A server with no declared required capability in the tool catalog is read through the `ready` flag of its health body (the legacy fallback): the readiness path fails open when the catalog is unreadable, while tool discovery stays the fail-closed point, and the shipped catalog declares the capability for every server.` Keep the following sentence about `"true"` unchanged.

## Compatibility considerations
N/A: test and fixture changes only.

## Security considerations
N/A: no trust boundary change beyond rejecting a malformed producer entry.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "keeps the field default" docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` returns nothing.
- `uv run python tools/check_docs_structure.py` reports no issue; `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- Section 1 states the required field, the capability element rule, and the retained fallback with its reason.

## Out of Scope
- Any other line of the file.
- Code and tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the section 1 paragraph | Completed | 20261219-215312 | 20261219-215312 | Edited in the 2026-12-19 batch run; red-then-green: the two new tests failed before procedure 3 and pass after it. |
| 2 | Run the docs structure checker and the validation gates | Completed | 20261219-215312 | 20261219-215312 | full suite 20181 passed 1 skipped (pytest -n logical --cov); diff-cover 100% (mcp_tool_discovery_fetch.py); run_validation_gates.py Pass |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/done/20261219-092849_adrclean003_capability-element-validation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-212447_adrclean003_capability-element-validation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-213000
- **Related target files**: `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`
