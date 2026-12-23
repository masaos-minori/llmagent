# Take config builder defaults from the config dataclasses

## Priority
Low

## Summary
The section builders repeat every default that the config dataclasses already declare. Let the dataclass be the only source.

## Background
`config_section_builders.py` reads keys; `config_dataclasses.py` declares fields with defaults.
Verification (2026-12-23, adversarial re-check): Corrected. Building each section from an empty or minimal mapping and comparing with the dataclass defaults shows one value difference only: diagnostics.sensitive_fields. The other omission (two ToolConfig keys) is handled by startref001. What remains is a refactor, so priority lowered from Medium.

## Problem
`Explicit in code`: the `_build_*_config` functions pass literal fallbacks equal to the dataclass defaults, including the retention-period table and the default lists. Some have already drifted or been missed: `_build_diagnostics_config` falls back to an empty `sensitive_fields` while the dataclass declares two entries (no visible effect today because `DiagnosticStore` unions hardcoded defaults), and two `ToolConfig` fields are not read at all.

## Reason for Change
Every new or changed default needs two edits, and the omission is silent.

## Implementation Intent
Pass to the model only the keys that have a configured value (absent or empty string meaning unset), so dataclass defaults apply.

## Target Files or Areas
- scripts/agent/config_section_builders.py
- scripts/agent/config_builders.py
- scripts/agent/config_dataclasses.py
- tests/agent/test_config_builders.py

## Required Changes
- Introduce one helper that collects configured keys with their typed getter.
- Remove the literal fallbacks in the builders and in `_assemble_agent_config`.

## Constraints
Resulting config values must be identical for the same input, for absent keys and empty strings. Keep budget derivation, the `allowed_root` rejection, and the rule that a non-list `sensitive_fields` builds an empty set.

## Acceptance Criteria
- A test pins the values built from a minimal mapping (captured before the change), for absent keys and empty strings, and passes after it.
- No default literal equal to a dataclass field default remains in the section builders or `_assemble_agent_config` (derived budget values excepted).

## Testing Expectations
Characterize the current built values first. `uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
N/A: internal cleanup. Regenerate the generated API reference with `tools/generate_reference_table.py` if it lists a removed symbol.

## Out of Scope
Changing any default value.

## Dependencies
Depends on startref001 (fix the missing keys first). startref011 edits the same modules; do startref011 first or together.

## Unresolved Questions
Whether the `sensitive_fields` difference should keep today's empty value is `Needs confirmation`.

## AI Implementation Instruction
Refactor only. Keep public behavior, keep the diff to the listed files and their tests, re-run the caller search before deleting a symbol, and stop and report if a production caller exists.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-002430
- **Related target files**: scripts/agent/config_section_builders.py, scripts/agent/config_builders.py, scripts/agent/config_dataclasses.py, tests/agent/test_config_builders.py
