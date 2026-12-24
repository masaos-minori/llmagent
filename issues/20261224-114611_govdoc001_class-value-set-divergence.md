# Align the document `class` value set across governance_01, governance_02, and the front-matter schema

## Priority
Medium

## Summary
`governance_01` Document Classification defines exactly six document classes
(Governance, Guide, Reference, Operations, Note, Known Issues), but the
`governance_02` `class` allowed-values list and the CI-enforced
`schemas/doc_front_matter.json` `class` enum both carry a seventh value,
`Specification`, that `governance_01` does not define. Align the three
authorities on one value set.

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
Obtain and record one decision from the repository owner, then align all three
authorities. Two viable resolutions:
(a) Recognize `Specification` as a seventh conceptual document class in
`governance_01` (change the "six classes" wording, add a `Specification`
definition, and adjust the "seventh document class" sentence at line 60).
(b) Remove `Specification` from `governance_02`'s allowed-values list and from
the schema `class` enum.
Prefer (a) if `Specification` has a real intended use; prefer (b) if it was
added by accident in `9b25e0f2f`. Do not pick unilaterally — this is a policy
decision.

## Target Files or Areas
- `docs/00_governance/governance_01_documentation-policy.md` (Document Classification, ~lines 49-60)
- `docs/00_governance/governance_02_documentation-metadata.md` (`### class` allowed values, ~line 72)
- `schemas/doc_front_matter.json` (`class` enum)
- `tests/tools/test_front_matter_schema.py` (only if option (b): it loads the enum from the schema and adapts; confirm no hardcoded seven-value assertion)

## Required Changes
- Owner decides: add `Specification` as a seventh class (a), or remove it (b).
- (a) In `governance_01`: change "six classes" to "seven classes", add a
  `Specification` bullet with a definition, and adjust the line-60 "seventh
  document class" wording so it stays accurate.
- (b) Remove `Specification` from `governance_02:72` and from the schema
  `class` enum.
- Keep `governance_02` and the schema in sync with whichever option is chosen;
  if (b), confirm `check_docs_structure.py --schema` still exits 0.

## Constraints
The schema enum is CI-blocking; any value change must keep the
`governance-docs-consistency.yml` schema-compliance step green. No document
currently uses `Specification`, so no document migration is needed under either
option. Do not change the `status` or `area` fields.

## Acceptance Criteria
- `governance_01` Document Classification, `governance_02` `class` allowed
  values, and the schema `class` enum enumerate the identical value set.
- `governance_01`'s class-count wording ("six"/"seven") matches the actual list
  length.
- `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` exits 0.

## Testing Expectations
No new unit tests are required (documentation + schema enum change). Run
`tools/check_docs_structure.py --schema` (CI parity) and
`tools/run_validation_gates.py`. If option (b) changes the schema, confirm
`tests/tools/test_front_matter_schema.py` still passes (it loads the enum from
the schema rather than pinning seven values).

## Documentation Impact
Yes — this issue is itself a documentation alignment. Record the decision
rationale in `governance_01` (class definition) or as a one-line note. If
option (b), no Known Issues entry is needed because the divergence is removed.
If the owner defers the decision, register a Needs Confirmation marker per
`governance_03`.

## Out of Scope
- Reclassifying existing documents (all use `Reference`/`Note`, valid under
  either option).
- The `status` and `area` fields.
- `check_docs_structure.py` logic.

## Dependencies
N/A: none

## Unresolved Questions
Is `Specification` an intended seventh class (with a definition to write), or an
artifact of commit `9b25e0f2f` that should be removed? Only the repository owner
can answer; the issue must not resolve this unilaterally.

## AI Implementation Instruction
Do not choose a resolution unilaterally; present both options to the owner and
record the decision. After the decision, make the minimal symmetric edit across
`governance_01`, `governance_02`, and the schema, then run the schema check and
the validation gates. Keep the three value lists byte-identical.

## Traceability
- **Workflow phase**: N/A: manually filed (governance-document review per `memo-issue.md`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-114611
- **Related target files**: `docs/00_governance/governance_01_documentation-policy.md`, `docs/00_governance/governance_02_documentation-metadata.md`, `schemas/doc_front_matter.json`