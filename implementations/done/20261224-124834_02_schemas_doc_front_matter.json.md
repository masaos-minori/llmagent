## Goal
- Implement `REQ-002` (remove the undefined `Specification` value from the CI-enforced front-matter schema's `class` enum) for the target file.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Compatible overlap (Plan Step 8b): none for this file — `schemas/doc_front_matter.json` is not targeted by any other Frozen Plan.
- Zero documents carry `class: Specification` (verified in the Plan's Step 2/3), so removing the enum value cannot fail any existing document's compliance check.

## Design decisions
- Delete the `"Specification"` array entry from the `class` enum; the enum then matches the six-class set `governance_01` defines. No replacement note is added (option (b) removes the divergence).

## Alternatives considered
- N/A: rejected in the Plan's Design (option (a): keep the enum and define the class in `governance_01`); see Plan.

## Implementation
### Target file
`schemas/doc_front_matter.json`

### Procedure
1. In the `class` property's `enum` array (currently `"Specification"` at :50), delete that array entry, leaving the six remaining values in their current order.
2. Update the `class` property's `description` (:56) from "one of the 7 classes" to "one of the six classes", matching `governance_01_documentation-policy.md:51` ("classified into six classes") — corrected in Step 3b: the stale count would contradict the six-class authority after the enum removal.

### Method
- Single JSON array-entry deletion; the file stays valid JSON with unchanged formatting of the other entries.

### Details
- Current enum (:47-55 region): `["Governance", "Guide", "Specification", "Reference", "Operations", "Note", "Known Issues"]` — remove the `"Specification"` element and its trailing comma handling so the JSON stays valid.
- Current description (:56): "Document class — one of the 7 classes defined in 00_governance_01_documentation-policy.md's Document Classification" — change "7" to "six" (Step 3b correction; `governance_01:51` defines six classes, and `governance_01:60` states an omitted field does not create a seventh class). No test or checker pins this description string (`grep -rn "7 classes" tests/ tools/` = no matches).
- Consumers verified generic: `tools/_front_matter_schema.py` loads the enum as-is (`class_enum`, :46-107); `tools/manage_frontmatter.py` `classify` validates inferred classes against it (:744) and its `_CLASS_FILENAME_SIGNALS` (:703-707) infer only Reference/Guide/Governance, so no inference path can produce `Specification`.
- `tests/tools/test_front_matter_schema.py` is fixture-based (writes its own temporary schemas) and `tests/tools/test_check_metadata_field_policy.py` asserts only `properties` keys — neither pins this file's enum values; both pass unchanged (baseline: 114 passed).

## Compatibility considerations
- The enum is enforced by the blocking CI step `.github/workflows/governance-docs-consistency.yml:97-100`; after removal, any document carrying `class: Specification` would fail — verified none exists. Deploy copies `schemas/` wholesale (`deploy/deploy.sh:180-182`), so no deploy-script change is needed.

## Security considerations
- N/A: schema value-set change with no security surface.

## Rollback considerations
- N/A: revert the commit (re-adding the enum value is a one-line restore).

## Validation plan
- `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` — expected: the only finding remains the pre-existing `adr_02_05_008` size-ceiling finding (compare the finding set, not the exit code; baseline in the Plan).
- `uv run pytest tests/tools/test_front_matter_schema.py tests/tools/test_check_metadata_field_policy.py tests/tools/test_check_docs_structure.py -q` — expected: 114 passed (baseline recorded in the Plan).
- `uv run python tools/run_validation_gates.py` — expected: all gates pass.

## Completion criteria
- The `class` enum enumerates exactly the six-value set (no `Specification`); the `class` description reads "one of the six classes"; the file remains valid JSON; all documents still pass the schema-compliance check; the three test modules pass unchanged.

## Out of Scope
- The `status`/`area` enums; `check_docs_structure.py` logic; reclassifying documents; the pre-existing `adr_02_05_008` size finding; the `governance_02` prose line (covered by seq 01's document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the `"Specification"` entry from the `class` enum | Completed | 20261224-130453 | 20261224-130453 | Step 3b correction: description '7 classes'->'six classes' added (governance_01:51 six-class authority); recheck clean. Files: schemas/doc_front_matter.json 3e: gates all Pass; JSON valid; schema-check finding set = baseline. Step 4 targeted: 3 test modules 114 passed (baseline-equal); select_cycle_tests scope=full (stale DB trace) deferred to the end-of-batch run per plan-batch exception. Step 5: N/A: no docs/00_index.md task-scope mapping for schemas/doc_front_matter.json; Step 6 skipped per Step 5 |
| 2 | Run the validation sequence (schema-compliance check, tool tests, validation gates) | Completed | 20261224-134157 | 20261224-134157 | No new tests; existing modules cover the change 3e+targeted done; validation row completes at the end-of-batch full-suite run; full suite run1: 20565 passed/4 failed; run2: 20566 passed/3 failed. Attribution: test_check_adr_structure TestLedgerIds + test_run_cited_adr_tests citation-count fail identically on clean HEAD 094e37c27 (pre-existing, upstream AAL/ADR edits, out of scope); eventbus ack_nack x2 (run1) and rag crawl_persister x1 (run2) pass in isolation and in other runs (flaky under -n logical). Targeted trio 114 passed; diff-cover N/A (no scripts/ change); owner approved proceeding |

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
- **Requirement ID**: `REQ-002` — remove `Specification` from the schema's `class` enum
- **Source issue**: issues/20261224-114611_govdoc001_class-value-set-divergence.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-122632_govdoc001_class-value-set-divergence.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-124834
- **Related target files**: `schemas/doc_front_matter.json`
