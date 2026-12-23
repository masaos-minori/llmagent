## Goal
- Modify: define the helper and the class in this module, add the `ContextStateView` type-checking import, and drop the module import.

## Scope
**Release unit**: token-display-merge
- One file: `scripts/agent/commands/cmd_context.py`.

## Assumptions
- The two earlier Plans leave the `TokenDisplay` import and base list in place.
- Shared manifest and generated table edits with other Plans are compatible: regeneration is repeated.

## Design decisions
- The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Options: (A) approve the merge, keeping the class; (B) approve and inline the method into `_ContextMixin`; (C) reject.
- Choice: A.
- Reason: `TokenDisplay` renders one block of `/context` output, has no other consumer and no other mixin uses it, so it belongs with the context command. The merged file is about 11 KB, far below the 32768 B gate. Keeping the class preserves the earlier typing decision and the pinned mixin count, which counts only names ending in `Mixin`.
- Rejected: B changes structure beyond a move; C is reasonable only if another command needed the display, and none does.
- Consumer scan (`rg`, checked in Step 3): the importer and one test (target rows), manifest and generated rows (target rows), the dated ADR-019 text: not affected. Fallout check: no baseline row exists for the removed module; no inventory changes.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/commands/cmd_context.py`
### Procedure
- Re-run `tools/scan_import_graph.py` and `lint-imports` before the change, as ADR-019 requires (REQ-003; `scripts/agent/commands/cmd_context.py`).
- Move the helper and class into `scripts/agent/commands/cmd_context.py` (REQ-001).
- Run the Validation plan for `scripts/agent/commands/cmd_context.py` (REQ-003).
- Hand off deployment to `skills/deploy/SKILL.md` for `scripts/agent/commands/cmd_context.py` after commit and push; deploying is the user's decision.
### Method
- It is the only production importer.
### Details
- It is the only production importer.
- `REQ-001`: `TokenDisplay` and `_token_source_label` are defined in `cmd_context.py` with unchanged bodies, `_ContextMixin` keeps `TokenDisplay` as its first base, and `token_display.py` no longer exists.
- `REQ-003`: `/context` output is unchanged, and the import layer contracts and module size limit still pass.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/commands`
- `uv run python tools/generate_reference_table.py --check`
- `uv run python tools/check_module_size.py`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (REQ-001): `rg -n token_display scripts tests tools` prints nothing and `_ContextMixin` lists `TokenDisplay` before `MixinBase`.
- `AC-3` (REQ-003): The command tests, `lint-imports` (10 kept) and `tools/check_module_size.py` pass.

## Out of Scope
- Inlining the method into `_ContextMixin`, any change to the printed lines, other ADR-019 candidates, and editing the dated ADR-019 inventory.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-153540 | 20261223-153540 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-153540 | 20261223-153540 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-153540 | 20261223-153540 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/20261223-003829_cmdref009_merge-token-display-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-025415_cmdref009_merge-token-display-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-151741
- **Related target files**: `scripts/agent/commands/cmd_context.py`
