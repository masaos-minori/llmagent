## Goal

State in the memory data-model documentation the field set `MemorySnippet` carries after the removal decision (Plan `REQ-006` documents the carried fields, `REQ-001` records the removal decision), landing before the field-set test is rewritten in Phase 3.

## Scope
**Release unit**: N/A: Phase 1 documentation row, outside the Plan's `field removal and its test alignment` unit (Phases 2-3)

- In scope: the one `MemorySnippet` paragraph in `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`.
- Out of this document: the dataclass itself (`scripts/agent/memory/models.py`, seq 02), the field-set test (`tests/agent/memory/test_memory_docs_examples.py`, seq 04), the generated module-reference block (`docs/23_agent/agent_11_04_memory-module-reference-generated.md:66`, verified unaffected).

## Assumptions

- `tools/check_evidence_freshness.py check` reported the source Issue as `changed` because it moved to `issues/done/`; its content was re-read and the Plan's claims hold.
- `tools/generate_reference_table.py --check` reports no drift at HEAD `7a1e0d968` and `registry/manifests/memory_api.yaml:130-133` copies only class name, signature, and summary (verified 2026-12-20), so this wording change needs no generated-block refresh.

## Design decisions

- The statement stays behavior-level and names the fields inline: the existing sentence at `:63` already says "the formatted text and its score", so it is tightened to close the field set rather than rewritten into a dataclass restatement (`REQ-006`).
- The score-mode clause ("the RRF merge rank in hybrid mode, the rescored FTS5 BM25 rank in FTS-only mode") stays unchanged: `REQ-007` leaves the score semantics untouched.

## Alternatives considered

- N/A: documentation-only wording row.

## Implementation
### Target file
`docs/23_agent/agent_11_02_memory-gate-data-model-search.md`

### Procedure
1. Replace the first sentence of the `### MemorySnippet (Injected into LLM Context)` paragraph (`:63`) with the closed field-set statement below.
2. Leave the rest of the paragraph and the `Key Constraints` score clause unchanged.

### Method
Single-sentence edit inside one paragraph; no heading, keyword-list, or cross-link change. The paragraph heading (`:61`) and the Keywords entry `MemorySnippet` (`:99`) stay as they are.

### Details
New first sentence: `A `MemorySnippet` carries the formatted text and its score, and no other field.` The `source` field is not named, so the documentation cannot be read as reserving it (`REQ-001`).

## Compatibility considerations

- Reader-facing only: the paragraph now rules out a third field, which is what the Phase-3 test asserts (`seq 04`).

## Security considerations

- N/A: documentation wording.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

1. `uv run python tools/check_docs_consistency.py` reports no memory-domain finding.
2. `uv run python tools/run_validation_gates.py` after staging (`rules/tool-gates.md`).

## Completion criteria

- The `MemorySnippet` paragraph states that the class carries the formatted text and its score and no other field, `AC-3`'s documentation half is satisfied, and the docs checkers report no memory-domain drift.

## Out of Scope

- The code removal and the test rewrites (seq 02-08); the retired `MemoryEntry`/`memories` table history tracked under `SHARED-003` in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the closed field-set sentence to the `MemorySnippet` paragraph | Completed | 20261220-173205 | 20261220-173250 | docs-only edit landed; check_docs_consistency --domain agent: No issues; run_validation_gates fast: Pass |
| 2 | Run the documentation checkers named in the Validation plan | Completed | 20261220-173250 | 20261220-173250 | N/A: documentation-only change; replaced by run_validation_gates.py |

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
- **Requirement ID**: `REQ-006` (documentation states the carried fields), `REQ-001` (recorded removal decision)
- **Source issue**: `issues/20261220-114220_memrev012_snippet-source-field-unused.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-122256_memrev012_snippet-source-field-unused.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-163556
- **Related target files**: `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`
