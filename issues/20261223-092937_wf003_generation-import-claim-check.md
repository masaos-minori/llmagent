# Verify import-shape claims against the source during procedure generation

## Priority
Medium

## Summary
A procedure stated as fact that an existing direct `rag.utils` import line in
`crawler.py` could be extended, but no direct import existed there; the claim was
corrected during adversarial verification. Make the generator verify import-shape
claims (exists, extend-existing, create-new) against the target file at generation
time, or record them as conditional branches instead of facts.

## Background
Operationally observed on 20261223 during batch `20261222-200149`: the archived
procedure `implementations/done/20261222-200149_02_scripts_rag_ingestion_crawler.py.md`
line 15 records the 20261223 correction — `crawler.py` has no direct `rag.utils`
import line; its `validate_url` comes through the `crawler_utils` import block, so
the procedure had to change from "extend the existing import" to "add a new import
line". `tools/detect_stale_references.py` verifies symbol references and line
citations (including companion files), but an import-shape claim is prose in the
procedure body and is not checked by any tool at generation time.

## Problem
An unverified import claim sends the implementer to a line that does not exist.
The claim shape (extend vs create) determines which edit is executed, so a wrong
claim either fails at execution or places the import in the wrong block.

## Reason for Change
The claim was wrong at generation time and was only caught by the later adversarial
pass. This class of claim has no generation-time check, so the same failure mode
recurs in every batch the generator does not re-verify by hand.

## Implementation Intent
In the generator workflow, an import claim must be verified against the current
target file before it is written as fact; the alternatives (extend-existing vs
create-new) are recorded as a conditional branch only when verification did not
run. Recommended: verify at generation, since the generator already reads the
target file for its line citations. Tool-side enforcement in
`tools/detect_stale_references.py` is an option, not a requirement; if added, it
must extend the existing finding vocabulary, not create a second checker.

## Target Files or Areas
- `skills/plan-to-implementation-procedure/workflow.md` (claim rule at generation)
- `tools/detect_stale_references.py` (only if tool-side enforcement is chosen)

## Required Changes
- One rule in the generator workflow: an import-shape claim is either verified
  against the source at generation or written as a conditional branch.
- If the tool-side option is taken, the detector gains a finding for an
  import-shape claim contradicted by the current source.

## Constraints
- The detector stays read-only and keeps its existing finding vocabulary.
- No new evidence label system; use the `skills/DESIGN.md` labels.
- The import layer contract (`skills/DESIGN.md` Shared Vocabulary) is not changed
  by this issue.

## Acceptance Criteria
- The generator workflow states the rule explicitly.
- The batch `20261222-200149` case is cited as the regression example in the rule
  or its tests.
- If the tool-side option is taken, a unit test pins the new finding using the
  `crawler.py` shape (no direct import, symbol available via another module).

## Testing Expectations
- Rule-only outcome: manual verification against the archived case;
  `check_workitem_structure.py` unchanged behavior confirmed.
- Tool-side outcome: one unit test per claim shape (exists, extend, create-new)
  in the existing `tests/tools/` test set.

## Documentation Impact
Skill-workflow documentation only; no `docs/*.md` domain doc change is required.

## Out of Scope
- Backfilling or rewriting archived procedure documents.
- Changing the import layer contract or any boundary rule.

## Dependencies
- Complementary to `issues/20261223-092902_wf002_procedure-sentence-anchors.md`
  (anchor stability); no order required between them.
- No open issue covers this problem; the Phase 4 sibling check found no overlap.

## Unresolved Questions
- Whether the fix is a generator-workflow rule alone or tool-side enforcement —
  `Needs confirmation`, recommended generator-workflow rule with the tool option
  left to planning.

## AI Implementation Instruction
Do not implement tool enforcement unless planning selected it. Keep the detector
read-only and its vocabulary unchanged when adding the optional finding. Do not
touch archived documents. State the recommendation decision before editing.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-092937
- **Related target files**: skills/plan-to-implementation-procedure/workflow.md, tools/detect_stale_references.py
