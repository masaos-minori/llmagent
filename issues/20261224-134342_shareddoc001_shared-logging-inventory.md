# Replace the dated logging-port inventory in shared_03_01 by its method

## Priority
Low

## Summary
The Logging-port decision section of `shared_03_01` carries an Inventory bullet with a measurement date, a HEAD hash, per-file lists, and module counts. It is accurate today but is a dated snapshot that goes stale. Keep the decision and the method, and drop the counts and file lists.

## Background
- `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` line 87 (`Inventory`): `measured 2026-12-24 at HEAD cde5d1ad... by AST classification of every scripts/**/*.py file`, then `scripts/agent/`: 168 modules, 12 import `shared.logger` (twelve files named), 76 call `logging.getLogger` only, 80 use neither, 0 receive a logger by injection, followed by the `scripts/mcp_servers/` counts.
- Re-measured at the current HEAD for this issue with an AST count over `scripts/agent/**/*.py` (ad hoc script, Derived): 168 modules, 12, 76 (plus 1 that does both), 80; the numbers still match, so the finding is about durability, not accuracy.
- `docs/23_agent/agent_00_document-guide.md` and the Agent chapters state that mechanically derivable facts are pointed to, not transcribed, and that implementation-diff memos are not kept; the same rule applies to this inventory.
- The section records the logging-port decision in a shared document instead of an ADR and says so (`no governed decision target for logging exists in config/adr_authority.toml today`).

## Problem
A dated, hash-pinned inventory of file names and counts is a snapshot of the code; it needs an update on every module change and is wrong silently after that.

## Reason for Change
Low: nothing is wrong today.

## Implementation Intent
Keep the decision bullets (`No root handler`, `Verbose-mode exception`, `Exempt classes`, `Migration constraints`). Replace the Inventory bullet by the classification rule (a module is on the `Logger` side when it imports `shared.logger`, on the library side when it only calls `logging.getLogger`) and the method that reproduces the counts (AST classification of `scripts/**/*.py`), without dates, hashes, counts, or file lists. If the owner wants the counts as evidence, move them to the plan or issue that cites them.

## Target Files or Areas
- `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`

## Required Changes
- Re-read the section; keep every decision bullet unchanged.
- Rewrite the Inventory bullet as described.

## Constraints
- Do not change the decision text or move the section into an ADR in this issue.
- Document in English.

## Acceptance Criteria
- The section no longer carries a measurement date, a HEAD hash, per-file lists, or module counts, and still states the classification rule.
- `uv run python tools/check_docs_structure.py "docs/40_shared/*.md"`, `uv run python tools/check_docs_consistency.py --domain shared`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Not required: documentation only.

## Documentation Impact
One bullet of `shared_03_01`.

## Out of Scope
- Whether the logging-port decision should become an ADR: an owner decision.

## Dependencies
- N/A: none (independent of dbdoc001).

## Unresolved Questions
- Whether the owner wants the logging decision recorded as an ADR is 不明.

## AI Implementation Instruction
Edit the Inventory bullet only.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-134342
- **Related target files**: `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`
