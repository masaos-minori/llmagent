## Goal
Regenerate the generated reference page so the `archive_dlq_record` row disappears from the `AUTO-GENERATED` block (`REQ-007`: regeneration through the generator, never a hand-edit).

## Scope
**Release unit**: Legacy API removal with generated surface

Execute in the same release unit as `implementations/20261211-090036_01_scripts_eventbus_dlq.py.md` and `implementations/20261211-090036_04_registry_manifests_eventbus_api.yaml.md`; the guarded block at `docs/24_eventbus/eventbus_08_reference_api.md:109` still lists the function while the code defines it.

## Assumptions
- The whole page change is confined to the `AUTO-GENERATED` block; the surrounding prose is generator-owned or already correct, so the only legitimate edit is what `tools/generate_reference_table.py --type eventbus` writes (Plan Out-of-Scope "hand-editing eventbus_08").
- Evidence verified at the Plan's `Evidence revision`; `eventbus_08_reference_api.md` reported unchanged since then.

## Design decisions
- Regeneration keeps documentation derived from code (ADR-015 INV-01): the guarded block is refreshed in place, and `--check` proves it matches the post-deletion source.

## Alternatives considered
- N/A: hand-editing the generated block is prohibited; a stale row would fail the CI drift gate.

## Implementation
### Target file
`docs/24_eventbus/eventbus_08_reference_api.md`

### Procedure
1. After the seq 01 deletion landed, run `uv run python tools/generate_reference_table.py --type eventbus` so the guarded `AUTO-GENERATED` block regenerates and the `archive_dlq_record` row (`eventbus_08_reference_api.md:109`) is removed.
2. Run `uv run python tools/generate_reference_table.py --check` to confirm zero drift.

### Method
Generator invocation only; confirm the diff removes exactly the `archive_dlq_record` row (and nothing else outside the guarded block).

### Details
- Commit in the same commit as the seq 01 deletion and the seq 04 regeneration (release unit).

## Compatibility considerations
- N/A: generated output; the `tools/generate_reference_table.py --check` CI gate is the compatibility check.

## Security considerations
- N/A: no manual content change.

## Rollback considerations
- N/A: revert the commit, or re-run the generator against the restored source.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/generate_reference_table.py --type eventbus` then `uv run python tools/generate_reference_table.py --check` | Exit 0; the generated row is gone |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Docs gates and reference-drift gate Pass |

## Completion criteria
- `rg archive_dlq_record docs/24_eventbus/eventbus_08_reference_api.md` returns nothing and `tools/generate_reference_table.py --check` exits 0 (`AC-5`).

## Out of Scope
- Any wording outside the `AUTO-GENERATED` block; the code deletion (seq 01) and the manifest (seq 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the reference regeneration after the seq 01 deletion landed | Completed | 20261211-103839 | 20261211-103839 | Release unit with seq 01 and seq 04 generate_reference_table --type eventbus removed the generated row at :109 (same generator run as seq 04) |
| 2 | Run the validation commands in the Validation plan | Completed | 20261211-103839 | 20261211-103839 | generate_reference_table --check: No drift; run_validation_gates fast mode Pass |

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
- **Requirement ID**: `REQ-007` (regenerate the generated API surface after the legacy removal)
- **Source issue**: `issues/20261209-110028_evbc001_dlq-reconcile-ack-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-074655_evbc001_dlq-reconcile-ack-recovery.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-090036
- **Related target files**: `docs/24_eventbus/eventbus_08_reference_api.md`
