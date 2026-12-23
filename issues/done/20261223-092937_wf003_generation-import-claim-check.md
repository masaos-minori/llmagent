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

Verification (2026-12-23, adversarial pass):
- Confirmed: the archived procedure
  `implementations/done/20261222-200149_02_scripts_rag_ingestion_crawler.py.md` records the
  correction, and `rg -n "^from rag|^import rag|crawler_utils" scripts/rag/ingestion/crawler.py`
  shows `validate_url` arrives through the `crawler_utils` import block while `rag.utils` is
  imported on its own line only after the change.
- `_check_import_refs` in `tools/detect_stale_references.py` checks line-leading `from X import Y`
  statements only; a prose claim ("extend the existing import") is unchecked.
- `rg -n "import" skills/plan-to-implementation-procedure/workflow.md` has no rule for import claims.
  The place Step 3c already sends the writer to is the "Names a procedure creates or cites"
  checklist of `templates/implementation-procedure.md`.

## Problem
An unverified import claim sends the implementer to a line that does not exist.
The claim shape (extend vs create) determines which edit is executed, so a wrong
claim either fails at execution or places the import in the wrong block.

## Reason for Change
The claim was wrong at generation time and was only caught by the later adversarial
pass. This class of claim has no generation-time check, so the same failure mode
recurs in every batch the generator does not re-verify by hand.

## Implementation Intent
Decided 2026-12-23: generator-workflow rule only (the issue's recommendation, not contradicted by the
verification). Add one bullet to the "Names a procedure creates or cites" checklist of
`templates/implementation-procedure.md`, which Step 3c of `plan-to-implementation-procedure` makes
mandatory before writing: an import-shape claim (exists, extend an existing line, create a new line)
is verified against the target file with `rg` before it is written as fact; when it was not
verified it is written as a conditional branch. The detector is not changed.

## Target Files or Areas
- `templates/implementation-procedure.md` (the "Names a procedure creates or cites" checklist)

## Required Changes
- One checklist bullet: verify an import-shape claim against the target file before writing it, or
  write both branches; cite the `crawler.py` / `rag.utils` case of batch `20261222-200149` as the
  example.

## Constraints
- The detector stays read-only and keeps its existing finding vocabulary.
- No new evidence label system; use the `skills/DESIGN.md` labels.
- The import layer contract (`skills/DESIGN.md` Shared Vocabulary) is not changed
  by this issue.

## Acceptance Criteria
- The checklist states the rule and the `crawler.py` regression example.
- `check_workitem_structure.py` and the gates behave as before.

## Testing Expectations
Gate run only (`uv run python tools/run_validation_gates.py`); the rule is verified by reading it against the archived case.

## Documentation Impact
Skill-workflow documentation only; no `docs/*.md` domain doc change is required.

## Out of Scope
- Any change to `tools/detect_stale_references.py`.
- Backfilling or rewriting archived procedure documents; changing the import layer contract.

## Dependencies
- Complementary to `issues/20261223-092902_wf002_procedure-sentence-anchors.md`
  (anchor stability); no order required between them.
- No open issue covers this problem; the Phase 4 sibling check found no overlap.

## Unresolved Questions
N/A: the rule-only option was selected on 2026-12-23; tool-side enforcement is out of scope.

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
