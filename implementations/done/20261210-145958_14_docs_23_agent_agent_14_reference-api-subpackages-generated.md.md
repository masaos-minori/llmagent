# Regenerate the generated reference row for the new validator

## Goal

Make the guarded reference block carry the row for `validate_memory_embed_dim` (new) by regenerating it from its
manifest, which is what `REQ-007` requires of this document.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Re-render the generated block of `docs/23_agent/agent_14_reference-api-subpackages-generated.md` from
  `registry/manifests/agent_api.yaml` so the `validate_memory_rrf_k` row
  (`docs/23_agent/agent_14_reference-api-subpackages-generated.md:124`) is followed by the new validator row.

Out of scope: the validator function (Procedure 4) and the manifest itself (Procedure 23). See Out of Scope.

## Assumptions

- The block is generated from `registry/manifests/agent_api.yaml` and must not be hand-edited
  (`docs/23_agent/agent_14_reference-api-subpackages-generated.md:34-37`) (Explicit in document).
- `tools/generate_reference_table.py --manifests` writes `registry/manifests/*.yaml` and then re-renders the guarded
  doc blocks from them, and `--check` is the two-way drift gate (`tools/generate_reference_table.py:13-14`, ADR-015
  INV-01).
- The row's summary text comes from the function docstring written by Procedure 4, "Validate that memory_embed_dim is
  at least 1."

## Design decisions

- Regenerate rather than hand-write the row: the block-vs-manifest gate fails a hand-written row that does not match
  the manifest bytes (ADR-015 INV-01).

## Alternatives considered

N/A: the block is machine-generated; the only alternative to regenerating it is leaving it stale, which fails
`tools/generate_reference_table.py --check` in CI.

## Implementation

### Target file
`docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Procedure

1. After Procedure 4 lands, run `uv run python tools/generate_reference_table.py --manifests`.
2. Confirm the rendered row appears in the `scripts/agent/services/` table after `validate_memory_rrf_k`
   (`docs/23_agent/agent_14_reference-api-subpackages-generated.md:124`).
3. Run the documentation checkers (`rules/tool-gates.md`).

### Method

One tool invocation; the document's edited region is the generated block only.

### Details

Rendered row (generated, shown as the expected result):

```
|  | `validate_memory_embed_dim` | `def validate_memory_embed_dim(cfg) -> None` | Validate that memory_embed_dim is at least 1. |
```

## Compatibility considerations

- Requires Procedures 4 and 23: the manifest entry must exist before the block can carry the row, and Procedure 23 is
  the same regeneration run recorded as its own target row.
- `tools/TOOL_DESCRIPTIONS.md:179` already documents the `--manifests` and `--check` behavior, so no tool-description
  change is needed.

## Security considerations

N/A: the generated row carries a signature and a one-line summary.

## Rollback considerations

N/A: revert the commit; the block is regenerated deterministically from the manifest.

## Validation plan

- Commands: `uv run python tools/generate_reference_table.py --check`,
  `uv run python tools/check_docs_structure.py`,
  `uv run python tools/detect_stale_references.py implementations/20261210-145958_14_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md`.
- Generated-block gate: `uv run python tools/run_validation_gates.py`, which includes the reference-drift check
  (`rules/tool-gates.md`), then `uv run pre-commit run --all-files`.

## Completion criteria

- `tools/generate_reference_table.py --check` reports no manifest-vs-source or block-vs-manifest drift, and the
  validator row is present in the generated block (AC-007).

## Out of Scope

- `scripts/agent/services/config_validators.py`: Procedure 4 owns the function and its docstring.
- `registry/manifests/agent_api.yaml`: Procedure 23 owns the regenerated manifest.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifests and the guarded blocks | Completed | 20261210-183000 | 20261210-183000 | Runs with Procedures 4 and 23 |
| 2 | Run the generated-block and documentation gates | Completed | 20261210-183000 | 20261210-183000 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | |

## Traceability

- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-007`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
