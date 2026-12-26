# Mask common secret forms before memory is stored or embedded

## Priority
High

## Summary
Common password forms pass the masker and are persisted with no way to delete them.

## Background
`docs/23_agent/agent_11_03_memory-module-reference.md` calls masking partial and asks for credential rotation.

## Problem
- Confirmed by running `mask_secrets` in `scripts/agent/secrets_masker.py`: a Japanese password sentence, `the password is hunter2`, `curl -u admin:hunter2`, and `DB_PASS=hunter2` are returned unchanged, while `password=hunter2` is masked.
- Inferred from code: `scripts/agent/memory/injection.py` sends the query to the embedding server, which the shipped configuration reaches over plain HTTP on the LAN.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Extend the patterns for Japanese wording, full-width punctuation, and command-line credential arguments.

## Target Files or Areas
- `scripts/agent/secrets_masker.py`
- `scripts/agent/memory/injection.py`

## Required Changes
- Add the missing patterns.
- Cover each with a positive and a negative test.

## Constraints
Avoid masking ordinary prose. Test values must be fake.

## Acceptance Criteria
- Each example in Problem is masked.
- Existing masker tests pass.

## Testing Expectations
Unit tests.

## Documentation Impact
State the remaining limits of masking in agent_11_03.

## Out of Scope
A general secret scanner.

## Dependencies
issues/20261226-152535_mempoison001_memory-poisoning-removal.md provides the purge operation; independent for the patterns.

## Unresolved Questions
- Removing already stored secrets depends on the purge operation.

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152534
- **Related target files**: `scripts/agent/secrets_masker.py`, `scripts/agent/memory/injection.py`
