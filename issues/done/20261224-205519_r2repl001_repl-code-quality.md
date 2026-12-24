# Refactor agent REPL handling: long functions, idiom, and error handling

## Priority
Medium

## Summary
Refactor agent REPL handling without changing behavior.

## Background
`python-code-review` pass requested on 2026-12-24 with three criteria added to the earlier policy: split long functions and complex conditionals, use type hints and Python idiom, and make error handling explicit. Sites were measured at HEAD `fb87250b3` with `ruff check --preview --select C901,PLR0912,PLR0915,B904,S110,PTH,PERF,SIM,PLR2004,ANN401` and an AST line count (docstring excluded).

## Problem
Functions over 80 lines or over the complexity limits (split by responsibility):
- `scripts/agent/llm_turn_runner.py`: 80 (run, 90 lines)
- `scripts/agent/orchestrator.py`: 70 (__init__, 90 lines)
- `scripts/agent/repl_input_loop.py`: 431 C901, 431 PLR0912
- `scripts/agent/workflow_engine_adapter.py`: 104 C901, 104 (execute_turn, 104 lines)

Python idiom: pathlib, comprehensions, context managers, simpler conditions:
- `scripts/agent/mode_classification.py`: 76 SIM102
- `scripts/agent/output_port.py`: 219 PTH123
- `scripts/agent/repl_input_loop.py`: 258 SIM105, 306 SIM103
- `scripts/agent/repository_context/loader.py`: 181 PERF401
- `scripts/agent/stdin_reader.py`: 131 SIM105
- `scripts/agent/turn_result.py`: 74 PERF401

Magic numbers to name:
- `scripts/agent/repl_input_loop.py`: 165 PLR2004

`Any` annotations to narrow where a concrete type exists:
- `scripts/agent/audit_event_emitter.py`: 100 ANN401
- `scripts/agent/llm_turn_runner.py`: 296 ANN401, 335 ANN401

## Reason for Change
The owner asked for this pass; the sites above are harder to read, test, and diagnose than they need to be.

## Implementation Intent
Extract cohesive private helpers, chain causes, apply the idiom, and name constants. A site stays unchanged when the change would alter behavior, a public contract, or a test seam; the Plan records that reason.

## Target Files or Areas
- `scripts/agent/audit_event_emitter.py`
- `scripts/agent/llm_turn_runner.py`
- `scripts/agent/mode_classification.py`
- `scripts/agent/orchestrator.py`
- `scripts/agent/output_port.py`
- `scripts/agent/repl_input_loop.py`
- `scripts/agent/repository_context/loader.py`
- `scripts/agent/stdin_reader.py`
- `scripts/agent/turn_result.py`
- `scripts/agent/workflow_engine_adapter.py`

## Required Changes
- Resolve each listed site, or record why it stays.
- Keep documentation that names a moved or removed symbol in step.

## Constraints
- No behavior change: exception types, messages, log text, return values, and ordering stay as they are.
- `TRY003`, `TRY004`, and `PLR0913` are not in scope: they would change exception types or signatures.

## Acceptance Criteria
- The listed checks report only the sites recorded as intentionally unchanged.
- Existing tests, ruff, mypy, and lint-imports pass.

## Testing Expectations
Existing tests of the listed modules, then the full suite and diff-cover.

## Documentation Impact
Update documents only where they name a moved or removed symbol.

## Out of Scope
- New features and behavior changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Read each site before changing it. Make the smallest change that resolves it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-205519
- **Related target files**: `scripts/agent/audit_event_emitter.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/mode_classification.py`, `scripts/agent/orchestrator.py`, `scripts/agent/output_port.py`, `scripts/agent/repl_input_loop.py`, `scripts/agent/repository_context/loader.py`, `scripts/agent/stdin_reader.py`, `scripts/agent/turn_result.py`, `scripts/agent/workflow_engine_adapter.py`
