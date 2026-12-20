# Correct the stale module count in the open memory uncertainty record

## Priority
Low

## Summary
The open record `SHARED-003` states that `scripts/agent/memory/` holds 19 `.py` modules; the directory
holds 17 at the current HEAD. The rest of the record is current. Correct the count so the record's
evidence statement matches the package it describes, and confirm that the record's open question stays
the `vec0` enablement condition rather than anything in the memory package.

## Background
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` `SHARED-003` "Observed
  Implementation" states: "`scripts/agent/memory/` holds 19 `.py` modules". (Explicit in code)
- At HEAD `65db5dd16` the directory holds 17 `.py` modules. (Confirmed by repository evidence)
- Every other claim in the same statement is current: none of `jsonl_store.py`, `import_ops.py`,
  `pin_ops.py`, `config_path.py`, `rebuild_ops.py`, `count_ops.py` is present in the package,
  `config/agent.toml` defines none of the historical keys, and `/memory` is not in `_COMMANDS` in
  `scripts/agent/commands/command_defs_list.py`. (Confirmed by repository evidence)
- The record's open question is the `session` `vec0` enablement condition (`scripts/db/helper.py:137`)
  and the memory-model scope of `INV-21`; nothing in the memory package is unresolved by this issue.
  (Explicit in code)
- The memory package's small-file status is governed by `ADR-019`; the package is not a merge candidate
  and none of its sub-modules is merged by this issue.

## Problem
The number in the record's evidence statement no longer matches the package. Because the record is read
as current evidence, a reader can take 19 as the package size, and a future review that compares the
record against the directory produces a false discrepancy. The record itself states that no checker or
runtime behavior depends on the difference, so the cost is limited to the accuracy of an open item.

## Reason for Change
The record is an active document and must state current behavior. The count is the only stale part, so
the change is small, and it keeps the memory package's review findings from having to restate a number
that no longer holds.

## Implementation Intent
Update the count in the `SHARED-003` evidence statement to the value at the commit the change lands in,
and leave the record's scope, target, and open question unchanged. Do not restate the file list, which
is already accurate. Keep the statement as evidence, not as a history of the package.

## Target Files or Areas
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (`SHARED-003`, "Observed
  Implementation")
- `scripts/agent/memory/` (read only, the count source)

## Required Changes
- Replace the 19-module claim with the current count.
- Verify the rest of the statement against the directory and the config before editing, so no other
  claim is changed by assumption.
- Do not alter `SHARED-003`'s status, severity, target, or resolution target.

## Constraints
- Active documents state current behavior only; do not add a note about what the count used to be.
- The record's open question is the `vec0` enablement condition; this issue does not resolve it and must
  not close or re-scope the record.
- No checker verifies this count; the change is a manual accuracy correction, so the evidence must be
  re-read at the commit the change lands in (`tools/check_evidence_freshness.py`).
- `ADR-019` merges are out of scope.

## Acceptance Criteria
- The record's module count matches `scripts/agent/memory/` at the commit the change lands in.
- No other claim in the record changes.
- `SHARED-003` stays open with the same resolution target.
- The documentation gates pass, including the evidence-freshness check.

## Testing Expectations
- Documentation gates for the changed file: `uv run python tools/run_validation_gates.py` after
  `git add -N` on the path, and `uv run python tools/check_docs_quality.py` for the governance document.
- No behavior test: documentation-only change.

## Documentation Impact
One factual correction inside an open uncertainty record. The kind of information affected is the
record's evidence statement; the design intent, boundaries, and open question are unchanged.

## Out of Scope
- The `vec0` enablement condition for `session.sqlite`, which is what `SHARED-003` keeps open.
- The memory package's compatibility findings and its `ADR-019` candidate status.
- Any change to `scripts/db/helper.py`.

## Dependencies
- `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) for the package's merge
  policy; this issue requests no merge.

## Unresolved Questions
- Whether the record should carry a module count at all, since counts go stale without a checker.
  (Needs confirmation; the maintainer decides whether to keep the number or replace it with a
  responsibility statement)

## AI Implementation Instruction
Edit only the count inside `SHARED-003`'s evidence statement. Re-verify the surrounding claims before
editing and change nothing else in the record. Do not close the item. Run the documentation gates on the
changed file.

## Traceability
- **Workflow phase**: `python-code-review` (memory package review, filed through `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-114225
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`,
  `scripts/agent/memory/`
