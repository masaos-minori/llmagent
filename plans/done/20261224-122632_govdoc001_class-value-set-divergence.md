## Goal
- Align the document `class` value set across the three authorities by removing the undefined value `Specification` from `governance_02`'s allowed-values list and from the `schemas/doc_front_matter.json` `class` enum, so all three enumerate the six classes `governance_01` Document Classification defines.

## Priority
Medium

## Scope
- **In-Scope**: Remove `Specification` from `docs/00_governance/governance_02_documentation-metadata.md` class allowed values; remove `Specification` from the `schemas/doc_front_matter.json` `class` enum; verify with the schema-compliance check and the existing tool tests.
- **Out-of-Scope**: Reclassifying existing documents (all use `Reference`/`Note`, valid under the six-value set); the `status` and `area` fields; `check_docs_structure.py` logic; the pre-existing `adr_02_05_008` size-ceiling finding (tracked separately, see Risks); defining `Specification` as a class (option (a), rejected — see Design).
- **Dependencies**: N/A: none

## Background
- `docs/00_governance/governance_01_documentation-policy.md:51-58` —
  "Documents in the design documentation set are classified into six classes:"
  then lists Governance, Guide, Reference, Operations, Note, Known Issues.
  Line 60: "An omitted field does not create a seventh document class."
  `Specification` appears in `governance_01` only under the
  "Current-Specification-Only Policy" (an ADR content policy), never as a
  document class (`grep -c "Specification"` on the file = 5, all policy
  references; `grep -n "Specification"` shows lines 22, 47, 374, 376, 386).
- `docs/00_governance/governance_02_documentation-metadata.md:72` —
  "Allowed values: `Governance`, `Guide`, `Specification`, `Reference`,
  `Operations`, `Note`, `Known Issues`" (seven values). Lines 66-67 state the
  class is "see `governance_01_documentation-policy.md`'s Document
  Classification", i.e. it defers to `governance_01` for the semantics of
  exactly these values.
- `schemas/doc_front_matter.json` `class` enum =
  `["Governance", "Guide", "Specification", "Reference", "Operations", "Note", "Known Issues"]`
  (seven values; `python3 -c "import json; ...['class']['enum']"`). It is
  enforced by `tools/check_docs_structure.py --schema schemas/doc_front_matter.json`,
  a blocking step in `.github/workflows/governance-docs-consistency.yml:97-100`.
  The enum was introduced in commit `9b25e0f2f` ("docs-slimming-policy
  follow-up work ... class field, ADR-015") (`git log -S "Specification" -- schemas/doc_front_matter.json`).
- Current usage is only `class: Reference` (10 docs) and `class: Note` (1 doc);
  no doc uses `class: Specification` (`grep -rn "^class: Specification" docs/`
  → no matches) and no tool/script writes it
  (`grep -rn "class: Specification" tools/ scripts/` → no matches).
- Precedent: for the `area` field, `governance_02:28` transparently documents
  the schema superset ("`schemas/doc_front_matter.json` additionally permits
  `adr` and `security` as area values; the active documentation set does not use
  them"). No equivalent note exists for `class`.
- History verified in Step 3: `governance_02:72` gained `Specification` in
  `8009b6345` ("docs: correct the documents to match the implementation",
  2026-12-24) — an audit that aligned the metadata doc to the schema, not a
  policy decision; the same commit left `governance_01`'s six-class list
  untouched (its only `governance_01` change was the `database-schema`
  Resolution Matrix row). The schema enum itself (`9b25e0f2f`) traces to no
  ADR: ADR-015 (`docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md`)
  never mentions `Specification`.

## Problem
The policy authority (`governance_01`) and the enforced schema / metadata
document (`governance_02`, `schemas/doc_front_matter.json`) disagree on the
allowed `class` values: six vs seven, with `Specification` present in the latter
two and absent from the former. A document following `governance_02`'s list
would carry a `class` that maps to no `governance_01` conceptual class, and a
`class: Specification` value passes CI despite having no policy definition. The
divergence is latent (no document uses `Specification` today) but it is a
contract mismatch on a CI-enforced governance field, and `governance_02`
explicitly defers to `governance_01` while listing a value `governance_01` does
not define.

## Reason for Change
`governance_01` was last aligned to the implementation on 2026-12-24
(`8009b6345` "docs: correct the documents to match the implementation") yet
still states "six classes", so the divergence survived the most recent
alignment pass. The repository treats documentation-to-implementation agreement
as a first-class requirement; leaving a policy/schema class-value mismatch
unresolved keeps ambiguity about whether `Specification` is a legitimate class
and invites future documents to adopt an undefined value.

## Implementation Intent
Apply the recommended resolution (option (b), see Design): delete the
`Specification` value from the two downstream authorities (`governance_02:72`
and the schema `class` enum) so they match the six-class set `governance_01`
defines. `governance_01` itself needs no change. No document migration is
needed because no document uses the value.

## Requirements
- `REQ-001`: Remove `Specification` from the `class` allowed-values line in `docs/00_governance/governance_02_documentation-metadata.md` so the list enumerates exactly the six classes `governance_01` Document Classification defines (Governance, Guide, Reference, Operations, Note, Known Issues).
- `REQ-002`: Remove `Specification` from the `class` enum in `schemas/doc_front_matter.json` so the CI-enforced enum enumerates the same six-value set.
- `REQ-003`: Verify the change adds no new findings: the schema-compliance check reports no finding beyond the pre-existing `adr_02_05_008` size-ceiling finding, and the existing front-matter-schema and metadata-policy tests pass unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/00_governance/governance_02_documentation-metadata.md` | Modify the `class` allowed-values line to remove `Specification` | The line lists a seventh value that the deferring policy authority `governance_01` does not define | `REQ-001`; `AC-1` | `docs/00_governance/governance_02_documentation-metadata.md:72` "Allowed values: ... `Specification` ..." (seven values); :66-67 defers to `governance_01`'s Document Classification; value added in `8009b6345` (checked in Step 2/3) | N/A: no test reads this prose line; verification is via the Validation plan checkers | Verified |
| `schemas/doc_front_matter.json` | Modify the `class` enum to remove `Specification` | The CI-enforced enum accepts a value no policy authority defines, contradicting `governance_01`'s six-class set | `REQ-002`; `AC-1`, `AC-2` | `schemas/doc_front_matter.json:50` `"Specification"` in the `class` enum; enum introduced in `9b25e0f2f` with no supporting ADR — ADR-015 never mentions `Specification`; enforced by `.github/workflows/governance-docs-consistency.yml:97-100` (checked in Step 2/3) | `tests/tools/test_front_matter_schema.py` (fixture-based loader tests; expected to pass unchanged), `tests/tools/test_check_metadata_field_policy.py` (reads the real schema's property keys; unaffected by an enum value) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_01_documentation-policy.md` | The policy authority whose Document Classification (:51-58) defines the six-value target set; :76 and :127 state "No per-area `*_specification.md` document is maintained", removing any conceptual home for a Specification class | `docs/00_governance/governance_02_documentation-metadata.md`, `REQ-001` |
| `tools/_front_matter_schema.py` | The shared schema loader (`class_enum`, :46-107) that consumes the enum generically; confirms no hardcoded class values exist in tooling | `schemas/doc_front_matter.json`, `REQ-002` |
| `tools/manage_frontmatter.py` | The `classify` subcommand consumes `schema.class_enum` (:744); its `_CLASS_FILENAME_SIGNALS` (:703-707) infer only Reference/Guide/Governance, so removing `Specification` cannot break inference | `schemas/doc_front_matter.json`, `REQ-002` |
| `.github/workflows/governance-docs-consistency.yml` | The blocking CI step (:97-100) that runs the schema-compliance check; defines the acceptance gate for `REQ-003` | `schemas/doc_front_matter.json`, `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): `governance_01` Document Classification, `governance_02` `class` allowed values, and the schema `class` enum enumerate the identical six-value set: Governance, Guide, Reference, Operations, Note, Known Issues.
- `AC-2` (`REQ-003`): `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` reports no finding beyond the pre-existing `adr_02_05_008_db-sqlite-store-separation.md` size-ceiling finding recorded in the Validation plan baseline; no class- or enum-related finding appears.
- `AC-3` (`REQ-003`): `uv run pytest tests/tools/test_front_matter_schema.py tests/tools/test_check_metadata_field_policy.py tests/tools/test_check_docs_structure.py -q` passes (baseline: 114 passed).

## Tests
No new tests are required: the change removes an unused enum value from a schema and a prose list. The loader tests (`tests/tools/test_front_matter_schema.py`) are fixture-based (they write their own temporary schema) and do not pin the real schema's enum values; `tests/tools/test_check_metadata_field_policy.py:54-59` reads the real schema but asserts only on its `properties` keys, which this change does not touch. Verification runs the existing tests listed in `AC-3` (`REQ-003`).

## Documentation Impact
The documentation update IS the Plan's target: `docs/00_governance/governance_02_documentation-metadata.md` (row 1, `REQ-001`). No other `docs/*.md` file requires updating: `governance_01` already defines the correct six-class set, no document uses `class: Specification`, and no Known Issues or NC entry is needed because the divergence is removed, not deferred.

## Assumptions
- The owner adopts the recommended resolution (option (b): remove `Specification`) at Plan review. The Source Issue states the choice is a policy decision; the task instruction for this work directs proceeding with a recommended option after detailed examination, and the Plan review is the owner's decision gate. If the owner instead chooses option (a) (define `Specification` as a seventh class), amend this Plan: add a `governance_01` row (class definition, "six"→"seven" wording at :51 and the :60 "seventh document class" sentence), and leave `governance_02` and the schema unchanged. The evidence-based recommendation is (b); see Design.
- Removing an enum value from a schema that no document instance uses is backward-compatible: `tools/check_docs_structure.py --schema` re-validates every document, and zero documents carry `class: Specification` (verified in Step 2/3).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/00_governance/governance_02_documentation-metadata.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `schemas/doc_front_matter.json` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
**Resolution options examined (Source Issue leaves the choice open; this Plan records the recommendation and its basis):**

- **Option (a) — add `Specification` as a seventh class in `governance_01`**: rejected. It would require inventing a definition for a class with zero usage and no conceptual home: `governance_01:76` and :127 state "No per-area `*_specification.md` document is maintained"; the ADR content-classification vocabulary (`governance_01:376-386`: Retain/Rewrite/Remove/Move/Needs confirmation) does not include Specification; ADR-015, the ADR that motivated the `class` field work, never mentions it.
- **Option (b) — remove `Specification` from `governance_02` and the schema enum (recommended, adopted)**: aligns all three authorities on the six classes `governance_01` defines, which is also the set every existing document instance uses. The `governance_02:72` value was added by the `8009b6345` audit that treated the schema as ground truth ("correct the documents to match the implementation"); the schema enum itself (`9b25e0f2f`) traces to no ADR decision, so removing it reverses an undocumented artifact rather than an approved policy. Zero migration cost (no usage), and the `area`-field superset precedent at `governance_02:28` shows the repository prefers documenting divergences — removing the divergence is strictly cleaner than adding another superset note.

**Consumer scan (`scan_change_consumers.py --seed Specification`, `--seed doc_front_matter.json`; all candidates classified in Step 3):**

- `governance_01:22,47,374,376,386` — Current-Specification-Only Policy text: not affected (different concept; untouched).
- `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md:85` — "Specification change" as a general noun in an Accepted ADR: not affected (not an enum consumer; ADR text is governed by the Current-Specification-Only Policy, out of scope).
- `tests/tools/test_front_matter_schema.py:88,103` — `"Specification"` inside a self-written temporary fixture schema: not affected (tests loader behavior with whatever enum the fixture writes; not a pin of the real schema; passes unchanged).
- `tests/tools/test_check_metadata_field_policy.py:57` — reads the real schema but asserts only `properties` keys: not affected (enum values are not keys).
- `tools/check_canonical_source_conflicts.py`, `tools/check_known_deviation_sync.py`, `tools/check_issue_inventory_conformance.py`, `tools/TOOL_DESCRIPTIONS.md:307` — Current-Specification-Only Policy / canonical-Source vocabulary: not affected.
- `tools/_front_matter_schema.py`, `tools/check_docs_structure.py`, `tools/check_metadata_field_policy.py`, `tools/manage_frontmatter.py` — consume the enum generically or via property keys: not affected (Reference Files rows).
- `issues/done/*` scan hits — archive directory: not affected (out of scope per Target Validation).

**Predictable fallout check (Step 3):** module size — no `scripts/`/`tools/` code gains text: not affected. Skill size — no covered instruction file (`skills/`, `rules/`, `prompts/`, `templates/`, `routing.md`, `AGENTS.md`, `CLAUDE.md`) gains text; `governance_02` is under `docs/`: not affected. Pinned counts — no test pins the real schema's class enum (verified: the only enum-bearing test is fixture-based): not affected. Tool inventory — no tool added or removed: not affected. Generated blocks — not a generated-reference domain: not affected.

**deploy.sh Impact**: `docs/` is rsynced wholesale (`deploy/deploy.sh:211-212`) and `schemas/` is copied directory-wise (`deploy/deploy.sh:180-182`, `cp -r` of the whole directory), so both rows are `not applicable (rsynced)` — no `cp` line changes. No deploy step is required because neither `scripts/` nor `config/` changes.

**Pre-existing finding (out of scope)**: at Plan time `check_docs_structure.py` exits 1 on `adr_02_05_008_db-sqlite-store-separation.md` (69396 B > the 68254 B owner-accepted ceiling in `tools/_docs_size_exceptions.py:34`; re-verified at procedure time as 69772 B after upstream ADR-review edits — the same single finding). The file was 68249 B at the Source Issue's creation (`b690c5d16`); the overrun arrived with upstream `700304617`. This Plan's verification compares the finding set, not only the exit code, so the pre-existing finding cannot mask a regression (see Risks).

## Implementation steps
1. **Phase 1: Documentation alignment**
   - [ ] Edit the `class` allowed-values line in `docs/00_governance/governance_02_documentation-metadata.md` to remove `Specification`, leaving the six values in `governance_01` order (`REQ-001`)
2. **Phase 2: Schema alignment**
   - [ ] Edit the `class` enum in `schemas/doc_front_matter.json` to remove the `"Specification"` entry (`REQ-002`)
3. **Phase 3: Validation**
   - [ ] Run `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` and confirm the only finding is the pre-existing `adr_02_05_008` size-ceiling finding (`REQ-003`)
   - [ ] Run `uv run pytest tests/tools/test_front_matter_schema.py tests/tools/test_check_metadata_field_policy.py tests/tools/test_check_docs_structure.py -q` and confirm all tests pass (`REQ-003`)
   - [ ] Run `uv run python tools/run_validation_gates.py` and confirm all gates pass (`REQ-003`)

### Release units
N/A: no release unit — each phase validates alone: no checker couples the `governance_02` prose list to the schema enum, and neither single edit breaks any check (zero documents use the value).

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/00_governance/governance_02_documentation-metadata.md`, `schemas/doc_front_matter.json` | Structural check (CI parity) | `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` | Exit 1 with exactly one finding: the pre-existing `adr_02_05_008` size-ceiling finding; no class/enum finding | 1 finding (`adr_02_05_008` size exceeds the 68254 ceiling; 69396 B at Plan time, re-verified 69772 B after upstream ADR-review edits — same single finding), rc=1, recorded 20261224 |
| `tests/tools/test_front_matter_schema.py`, `tests/tools/test_check_metadata_field_policy.py`, `tests/tools/test_check_docs_structure.py` | Unit (existing tests, no new tests) | `uv run pytest tests/tools/test_front_matter_schema.py tests/tools/test_check_metadata_field_policy.py tests/tools/test_check_docs_structure.py -q` | All tests pass | 114 passed, recorded 20261224 |
| Whole repository | Validation gates | `uv run python tools/run_validation_gates.py` | All gates Pass | Not run at plan time (no source change yet); run in Phase 3 |

## Risks
- **Risk**: Removing the enum value breaks a document or tool that relies on `class: Specification` → **Mitigation**: verified zero usage in `docs/` (`grep -rn "^class: Specification" docs/` = 0 matches) and zero emitters in `tools/`/`scripts/`; `_CLASS_FILENAME_SIGNALS` (`tools/manage_frontmatter.py:703-707`) infers only Reference/Guide/Governance; the schema-compliance check re-validates every document in Phase 3.
- **Risk**: The pre-existing `adr_02_05_008` size finding makes the checker's exit code useless as a regression signal → **Mitigation**: the Validation plan baseline records the exact finding set (1 finding, the size ceiling); Phase 3 compares findings, not exit codes; the size overrun is reported separately and is out of this Plan's scope.
- **Risk**: The owner rejects the recommended option (b) at Plan review → **Mitigation**: Assumptions records the option (a) amendment path (add a `governance_01` row with the class definition and wording fixes; leave the other two files unchanged), so a rejection is a bounded Plan amendment, not a re-analysis.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit `docs/00_governance/governance_02_documentation-metadata.md` allowed-values line (remove `Specification`) | Completed | — | 20261224-134204 |  |
| 2 | Edit `schemas/doc_front_matter.json` `class` enum (remove `Specification`) | Completed | — | 20261224-134204 |  |
| 3 | Run schema-compliance check, existing tests, and validation gates | Completed | 20261224-131556 | 20261224-131556 | schema-compliance finding set = baseline; targeted trio 114 passed; validation gates all Pass; end-of-batch full suite run per plan-batch exception (attribution in procedure rows; owner approved) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-124834_01_docs_00_governance_governance_02_documentation-metadata.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-124834_02_schemas_doc_front_matter.json.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-114611_govdoc001_class-value-set-divergence.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-122632
- **Evidence revision**: 7f87d3954747bd3bb35bfbcc89c2856dbaa697e2
- **Related target files**: `docs/00_governance/governance_02_documentation-metadata.md`, `schemas/doc_front_matter.json`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (remove `Specification` from `governance_02`); verified at `governance_02:72` | `docs/00_governance/governance_02_documentation-metadata.md` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (remove `Specification` from the schema enum); verified at `schemas/doc_front_matter.json:50` | `schemas/doc_front_matter.json` | 2 | AC-1, AC-2 | `tests/tools/test_front_matter_schema.py`, `tests/tools/test_check_metadata_field_policy.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria and Testing Expectations (schema check, existing tests) | N/A: verification only, no file row | 3 | AC-2, AC-3 | `tools/check_docs_structure.py`, `tools/run_validation_gates.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-124834 -->
