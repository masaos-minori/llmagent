# Replace the dated logging-port inventory in shared_03_01 by its method

## Priority
Low

## Summary
The Logging-port decision section of `shared_03_01` carries an Inventory bullet with a measurement date, a HEAD hash, per-package counts, and file lists. It is accurate today and says itself that the numbers are a dated measurement. Keep the part operators use (which agent modules are on the `Logger` side and reach `agent.log`) as a current-state list, and drop the date, hash, and counts.

## Background
- `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` line 87 (`Inventory`): `measured 2026-12-24 at HEAD cde5d1ad... by AST classification of every scripts/**/*.py file`, then `scripts/agent/`: 168 modules, 12 import `shared.logger` (twelve files named), 76 call `logging.getLogger` only, 80 use neither, 0 receive a logger by injection, followed by the `scripts/mcp_servers/` counts.
- Re-measured at the current HEAD for this issue with an AST count over `scripts/agent/**/*.py` (ad hoc script, Derived): 168 modules, 12, 76 (plus 1 that does both), 80; the numbers still match, so the finding is about durability, not accuracy.
- `docs/23_agent/agent_00_document-guide.md` and the Agent chapters state that mechanically derivable facts are pointed to, not transcribed, and that implementation-diff memos are not kept; the same rule applies to this inventory.
- The section records the logging-port decision in a shared document instead of an ADR and says so (`no governed decision target for logging exists in config/adr_authority.toml today`).
- Adversarial verification (2026-12-24, issue-to-plan): the first version overreached. The Inventory is referenced twice as the source of the Logger-side module list: the `No root handler` bullet of the same section (`the startup and runtime modules in the inventory below`) and `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` line 56 (`the other Logger-side modules in the recorded inventory`), which tells operators where diagnostics land. Deleting the whole bullet would leave both references dangling and remove operator-relevant information.
- The part that goes stale silently is the date, the HEAD hash, and the counts (168, 76, 80, 36, 20, 28), plus the example lists for packages other than `agent/`. The twelve `agent/` modules that import `shared.logger` are the operator-relevant part and are small enough to keep as a statement of the current contract.
- The bullet already states `The numbers are a dated measurement, not figures a tool maintains`, so the owner knowingly accepted the snapshot; this issue is a Low improvement, not a defect.

## Problem
A dated, hash-pinned inventory of file names and counts is a snapshot of the code; it needs an update on every module change and is wrong silently after that.

## Reason for Change
Low: nothing is wrong today.

## Implementation Intent
Rename the Inventory bullet to a current-state statement: the agent modules that use the `Logger` port (the twelve named in the bullet, kept as a list), the rule that classifies a module (imports `shared.logger` means the `Logger` side; only `logging.getLogger` means the library side), and the AST-based method that reproduces the classification; drop the measurement date, the HEAD hash, and every count and the non-`agent/` file examples. Update the two references (`the inventory below` in the `No root handler` bullet and `the recorded inventory` in `agent_10_01` line 56) to name the list instead. The Logger-side list is a current fact that can change; add that a change to it is a documentation change in the same commit.

## Target Files or Areas
- `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`
- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` (one reference, line 56)

## Required Changes
- Rewrite the Inventory bullet as described.
- Update the two references.
- Re-measure the twelve-module list at edit time (`shared.logger` imports under `scripts/agent/`) before keeping it.

## Constraints
- Do not change the decision text or move the section into an ADR in this issue.
- Document in English.

## Acceptance Criteria
- The bullet carries no measurement date, HEAD hash, or count, and still names the Logger-side agent modules, the classification rule, and the method.
- No reference to `the inventory below` or `the recorded inventory` is left dangling.
- `uv run python tools/check_docs_structure.py "docs/40_shared/*.md"`, `uv run python tools/check_docs_consistency.py --domain shared`, `uv run python tools/check_docs_consistency.py --domain agent`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Not required: documentation only.

## Documentation Impact
One bullet of `shared_03_01`.

## Out of Scope
- Whether the logging-port decision should become an ADR: an owner decision.
- Changing the decision bullets other than the inventory reference.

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
