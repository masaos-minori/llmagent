## Goal
Narrow INV-04, Decision Detail 5, and the Notes sentence, and add the pending bullet (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- Decision Detail 5 (line 70), INV-04 (line 168), the `ChunkSplitter` Notes sentence (line 266), and the Approval Record.

## Assumptions
- Read the target passage and its owner document before editing.

- The Plan was frozen and its evidence re-verified at HEAD b85a53c50.

## Design decisions
- Minimal edit confined to the passages named in Procedure.

## Alternatives considered
- Changing the chunker so every heading chunk is NULL: rejected in the Plan Design (it would break the approved REQ-004 behavior pinned by tests).

## Implementation
### Target file
`docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`

### Procedure
- Decision Detail 5: replace `including Markdown heading chunks,` by `including Markdown heading chunks of non-Japanese sources,` and append the sentence `A Japanese Markdown heading chunk carries the normalized value, as every other Japanese chunk does.`
- INV-04: replace `including Markdown heading chunks —` by `including Markdown heading chunks of non-Japanese sources —` and append `; a Japanese Markdown heading chunk carries the normalized value`.
- Notes sentence: replace `English text, code blocks, and Markdown heading chunks (selected by `_is_markdown_source()`) get an empty `normalized_content`.` by `English text, code blocks, and non-Japanese Markdown heading chunks (selected by `_is_markdown_source()`) get an empty `normalized_content`; a Japanese Markdown heading chunk is normalized.`
- Approval Record: add after the AAL-053 bullet a `Current Decision Approval (pending)` bullet naming the three changes, stating that the change awaits maintainer approval, that the approver, date, and scope are not recorded, and that it is tracked by AAL-054.

### Method
- Use Edit anchored on each phrase; read `chunk_splitter.py` lines 412-425 first to confirm Japanese heading sections are normalized.

### Details
- Do not write approval text; the bullet uses the pending form of `governance_03` Part 5 Rules.

## Compatibility considerations
- No identifier, INV number, or Decision Detail number changes; the Decision text changes only by narrowing to the behavior the code already has.

## Security considerations
N/A: no approval text is written; the change is recorded in the pending form with an unrecorded approver and date.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_adr_reference.py`
- `uv run python tools/check_adr_invariant_matrix.py`
- `uv run python tools/check_adr_authority.py`
- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The three statements limit the NULL rule to non-Japanese heading chunks; the pending bullet cites AAL-054.

## Out of Scope
- Other Decision Details, invariants, and approval bullets.

- Any file not named as a target of the Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | done |
| 2 | Run the validation checks named in the Validation plan | Completed | — | — | done |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-133551_ragdoc001_adr009-heading-chunk-normalization.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-134739_ragdoc001_adr009-heading-chunk-normalization.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-140306
- **Related target files**: `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`
