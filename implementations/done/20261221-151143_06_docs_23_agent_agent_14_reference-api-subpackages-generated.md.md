## Goal

Regenerate the guarded generated block containing the `undo_last_turn` signature row from live code after the async conversion (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 6 of `plans/20261221-104349_sessrev003_undo-ambiguous-path-parity.md`. One file is modified, tool-regenerated only; no manual text edits.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): the signature row is `docs/23_agent/agent_14_reference-api-subpackages-generated.md:244` (`def undo_last_turn(ctx) -> UndoResult`); the generator `tools/generate_reference_table.py` with `--check` reports drift; confirmed.
- The state-model doc behavior sentences (`docs/23_agent/agent_04_01_state-and-persistence-state-model.md:107,141`) are signature-independent and remain true after the change (REQ-006); no manual prose edit there (reference file, not a target row).

## Design decisions

- Generator-only update, per the Plan: run `uv run python tools/generate_reference_table.py --type agent_subpackages` after the code change lands (plan Step 1), never hand-edit the guarded block.

## Alternatives considered

- N/A: generated file, manual edits are forbidden by REQ-006.

## Implementation
### Target file
`docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Procedure

Run `uv run python tools/generate_reference_table.py --type agent_subpackages`; the row at `:244` re-renders to the async signature (REQ-006).

Execution correction (20261221-171315): `--type agent_subpackages` alone renders the block from `registry/manifests/agent_api.yaml`, which was stale and has no contract manifests for that type (tool exits 2 for `--manifests --type agent_subpackages`). The `--check` fix instruction is `--manifests`; scoped with `--type agent` it writes only `agent_api.yaml` and re-renders the guarded block from it. The change stayed limited to the `undo_last_turn` entry (kind `async function`, signature `async def …`).

### Method

Tool invocation; the file content change is the generator's output only.

### Details

- Run order: after plan Steps 1-2 land, before the `--check` drift gate in Step 5.

## Compatibility considerations

- The `--check` gate in `rules/tool-gates.md` covers this file; no inventory/tool list change.

## Security considerations

- N/A: documentation only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Generated-doc drift gate | `uv run python tools/generate_reference_table.py --check` | No drift after regeneration (AC-5) |
| Gates | `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria

- The regenerated row matches the live async signature and `--check` reports no drift (REQ-006, AC-5).

## Out of Scope

- The state-model doc sentences (read-only check); manual prose anywhere in the docs tree.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 5 | Regenerate the guarded block with the generator tool after Steps 1-2, then run the validation gates including the `--check` drift gate (REQ-006, AC-5, AC-6) | Completed | 20261221-171315 | 20261221-171315 | Files changed (tool-generated only): `registry/manifests/agent_api.yaml` (`undo_last_turn` entry: `kind: async function`, `signature: async def undo_last_turn(ctx) -> UndoResult`) and the guarded block row at `docs/23_agent/agent_14_reference-api-subpackages-generated.md:244`; the manifest update was required before the block could re-render (see Procedure correction). `--check` reports no drift (AC-5). Gates fast mode Pass on all changed files, including the reference-check gate after regeneration. State-model doc lines 107/141 read-only checked: behavior sentences signature-independent, remain true — no prose edit. Plan-batch end full suite: 20278 passed / 1 skipped, one failure `test_turn_persistence.py::TestOffloadedWrites::test_locked_write_does_not_stall_event_loop` classified flaky (timing-bound assertions, passed 3/3 isolated, unrelated to this change set); diff-cover 100% on the changed lines. |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: `issues/20261221-012933_sessrev003_undo-ambiguous-path-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-104349_sessrev003_undo-ambiguous-path-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-151143
- **Related target files**: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
