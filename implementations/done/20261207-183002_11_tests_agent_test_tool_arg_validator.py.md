## Goal
Add the case that the bounds and the required list the generated schema declares are enforced at the Agent boundary for `shell_run` (REQ-008, REQ-014).

## Scope
**Release unit**: generated schema source

Modification of one existing test module: one added case group for the shell entry. `scripts/agent/tool_arg_validator.py` is a verified consumer and is not modified.

## Assumptions
- The enforcement point is `_check_type_validation()` (`scripts/agent/tool_arg_validator.py:199-210`), which calls `jsonschema.validate()` against the published schema, so `minimum` and `maximum` are read only from the schema; they are present only after the schema becomes generated (plan Background). Corrected citation, 2026-12-09.
- The extra-field check reads `inputSchema.properties` (`scripts/agent/tool_arg_validator.py:166-193`) and `RuntimeTool.allow_extra_fields`, so this row asserts bounds and required, not strictness, which the frozen shellmcp001 Plan owns (plan Risk). Corrected citation, 2026-12-09.
- `tests/agent/test_tool_arg_validator.py` is an unclassified module tracked at `tools/test_taxonomy_baseline.txt:151`, whose entry cites `issues/done/20261119-145310_cliplc012_characterization-test-split.md`, and it carries no `pytestmark` today, so the new case must not add a module marker or a test-level taxonomy marker; adding one would trigger `tools/check_test_taxonomy.py` finding 4 (baseline-entry-classified). The case names the requirement ID in its docstring, which is the file's existing style.
- Baseline: `tests/agent/test_tool_arg_validator.py` and `tests/agent/test_tool_approval_preflight.py` together = 115 passed (plan Tests). New cases add to that count.

## Design decisions
- The case asserts rejection through `validate_tool_arguments()` with the shell entry as it stands after plan row 4, so the assertion reads the live definition rather than a copy of the bounds (AC-10).
- Bounds are asserted at both ends of each range, so a schema that lost `minimum` or `maximum` fails, which is the drift the Plan removes.
- **Step 3a correction (2026-12-09)**: the required-field case asserts `argv`, not `command`. `command` was removed by the frozen shellmcp001 Plan, so the model has no `command` field (`scripts/mcp_servers/shell/shell_models.py:322`) and the required list is `["argv"]` (`scripts/mcp_servers/shell/shell_tools.py:54`). A case asserting a missing `command` cannot pass; the plan's Background statement that the dictionary declares `command` as required is stale.

## Alternatives considered
- Assert bounds through the model directly in `tests/mcp_servers/shell/test_shell_tool_schema.py`: rejected, because AC-5 names the Agent boundary as the enforcement point, and the model check would not prove the validator reads the schema.

## Implementation
### Target file
`tests/agent/test_tool_arg_validator.py`
### Procedure
1. Add the case that `timeout_sec` outside 1..3600 and `max_output_kb` outside 1..65536 are rejected by `validate_tool_arguments()` for `shell_run`, using the tool entry's generated schema (REQ-008, AC-5).
2. Add the case that a missing `argv` is rejected by the `required` list the generated schema declares (REQ-008, AC-5). Corrected per the 2026-12-09 re-verification.
3. Add the positive control inside the same group: a value inside each range passes, so the rejection is attributable to the bound rather than to the type check (AC-5).
4. Name the requirement ID in each case so the requirement-to-test mapping is readable from the file.

### Method
One added case group in an existing module; no fixture change, no taxonomy marker, no change to the validator.

### Details
- The group reads `scripts/mcp_servers/shell/shell_tools.py`'s entry through the runtime registry, so the assertion fails if the schema source changes without the bounds (plan Contract-drift risk). The registry is built with `tests.agent._producer_registry.make_producer_registry()`, the established pattern in `tests/agent` (`tests/agent/test_tool_approval_preflight.py:46`), so this row does not import `scripts/mcp_servers/shell/shell_models.py` from an Agent-side module, which the import-layer contract `agent-mcp-config-models` forbids.
- Each rejected value is computed from the schema's own bound (`maximum + 1`, `minimum - 1`), so the case cannot pass by comparing against a bound hardcoded in this file; the control case asserts the declared bounds are inclusive, which keeps the rejection attributable to the bound rather than to the type check.
- Post-implementation positions, 2026-12-09: the group is `tests/agent/test_tool_arg_validator.py:402`, with cases at `:416`, `:428`, `:440`, `:452`, `:464` (control), and `:475` (required list). 39 passed in this file, 33 baseline plus 6 new.
- mypy: the two findings this file reports are the pre-existing baseline findings at `:36` and `:41`, the same two the HEAD version reports at `:32` and `:37`; this row adds none.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row's path is named only in its own Related Tests cell, so it carries its own document and no companion.

## Compatibility considerations
- The existing extra-field and type-check cases in this file must keep passing unchanged (AC-10).
- The file depends on plan row 4 landing in plan order, because the bounds reach the schema only after the entry publishes the generated schema.
- `tools/test_taxonomy_baseline.txt` needs no change: the module stays unclassified, which is the condition the checker reports no findings for.

## Security considerations
- Bounds enforced at the Agent boundary are what keep a client-visible contract and an enforced contract from differing (AC-5).

## Rollback considerations
N/A: remove the added case group; the module reverts to its baseline state in one commit.

## Validation plan
- `uv run ruff check tests/agent/test_tool_arg_validator.py`.
- `uv run pytest tests/agent/test_tool_arg_validator.py -q` against the 115-passed combined baseline with the two approval files (plan Validation plan).
- `uv run python tools/check_test_taxonomy.py --root . --baseline tools/test_taxonomy_baseline.txt` for the baseline entry check.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- An out-of-bound `timeout_sec` or `max_output_kb`, and a missing `argv`, are rejected at the Agent boundary by the same contract the published schema states, and the in-range control passes (AC-5).

## Out of Scope
- The in-process schema equality, which plan row 8 asserts.
- The approval denial path, which plan row 12 asserts.
- Extra-field strictness, which the frozen shellmcp001 Plan owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-191500 | 20261209-191500 | Depends on plan row 4; no taxonomy marker added, module stays baseline-tracked. Applied 2026-12-09. One added group at tests/agent/test_tool_arg_validator.py:402, six cases. No taxonomy marker, no fixture change, no change to the validator; the module stays baseline-tracked unclassified. The registry read goes through tests.agent._producer_registry so no Agent-side module imports shell_models. |
| 2 | Add or update tests per Validation plan | Completed | 20261209-191500 | 20261209-191500 | This row is the test row. 39 passed in this file, 33 baseline plus 6 new. With the approval file the pair reads 121 passed, against the 115-passed baseline, AC-10. Existing extra-field and type-check cases unchanged. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-191500 | 20261209-195000 | Baseline 115 passed with the approval file. ruff check and format, mypy with only the file's two pre-existing findings, check_test_taxonomy with the baseline file, check_docstrings, check_mock_patch_targets, check_module_size, detect_stale_references, run_validation_gates pass. Coverage and the full-suite run are pending at end of batch, AC-11. Full-suite run at end of batch (2026-12-09): 18663 passed, 4 skipped, 0 failed with the plan marker filter; diff-cover 95 percent against the 90 threshold. The first run reported one failure in tests, and no target file of this batch is affected: the failing case tests/agent/test_agent_session.py TestSessionIdConcurrency test_concurrent_starts_all_persisted passes in isolation and on rerun, so it is a flaky parallel-execution failure unrelated to this batch. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is plan row 14. Documentation is plan rows 13 and 14. |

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
- **Requirement ID**: REQ-008, REQ-014
- **Source issue**: `issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-183002
- **Related target files**: `tests/agent/test_tool_arg_validator.py`
