# Document File MCP security posture, configuration ownership, and verification examples

## Priority
Medium

## Summary
Update the File MCP operational documentation so that security posture, startup gates, configuration ownership, and authenticated verification examples match the implementation.

## Background
Filed from the local note `memo-issue.md` (Issue 4). Verified against current master on 2026-11-30:
- Confirmed (`Explicit in code`): the File read, write, and delete servers build a startup security posture; the write server runs a server-specific security validation.
- Confirmed (`Explicit in docs`): `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` already describes the `security` block and states that HTTP 503 covers a dependency failure or a posture that did not validate.
- Confirmed (`Explicit in docs`): `docs/22_mcp/mcp_06_04_verification-methods.md` attributes HTTP 503 only to dependency failures, and its `/v1/tools` verification example sends no Bearer header although every route is authenticated (its health example does send one).
- Confirmed (`Explicit in docs`): the File server documents (`mcp_04_01`, `mcp_04_02`) do not describe the File servers' posture checks (only shell-mcp's posture is described), and `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` does not mention the File server configuration keys.
- Refuted in part: the note's duplicate-heading claim for the verification guide is not clearly present; only a case-differing "Health Probes"/"Health probes" pair was found.
- `Needs confirmation`: the note's claim of malformed command blocks in the verification guide.

## Problem
Operators cannot learn from the File MCP documents which posture checks the File servers apply, who owns and validates each File configuration key, or how to run the authenticated verification commands, and the verification guide describes 503 more narrowly than the implementation behaves.

## Reason for Change
Documentation/operational mismatch that affects operator usability and verification; there is no runtime defect. Priority Medium: non-critical documentation/code mismatch.

## Implementation Intent
Describe the startup posture as a snapshot taken at startup, not continuous runtime monitoring; separate security posture from dependency health and details; keep the configuration models and TOML files as the value authorities and do not duplicate defaults; provide executable, authenticated verification commands. Link to `mcp_02_02` and ADR-004 rather than restating posture handling.

## Target Files or Areas
- docs/22_mcp/mcp_04_01_web-search-file-read-github.md
- docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md
- docs/22_mcp/mcp_06_01_configuration-file-inventory.md
- docs/22_mcp/mcp_06_04_verification-methods.md
- docs/22_mcp/mcp_02_02_startup-modes-and-health.md
- Evidence to read: the three File server config TOML files under `config/` (delete server's canonical configuration source: Unknown), `scripts/mcp_servers/file/*_security_validation.py` and `*_server.py`

## Required Changes
- Document the common and the server-specific File posture checks.
- Document `ready=false`, HTTP 503, and pre-bind refusal for an unvalidated posture.
- Document the startup-only limitation for later permission or directory changes.
- Add File server key ownership, validation, and restart behavior to the configuration inventory.
- Correct the verification guide's 503 description and fix any heading and command-block defects found.
- Add the Bearer header to every authenticated route example.

## Constraints
- Do not copy concrete configuration values (paths, ports, limits) into the documents; point to the owning configuration file.
- Follow `skills/DESIGN.md` Docs content policy.
- Documentation only; no runtime change.

## Acceptance Criteria
- [ ] Each File server document lists its real posture checks.
- [ ] The verification guide describes the `security` block and posture-based 503 behavior.
- [ ] File configuration keys have clear owners and validation rules without duplicated defaults.
- [ ] Every authenticated route example includes the required header.
- [ ] Markdown lint and internal-link checks pass.

## Testing Expectations
Not required for behavior (documentation-only). Run the cited posture and health tests, Markdown lint, internal-link checks, any command-example checker, and `uv run python tools/check_docs_consistency.py --domain mcp`.

## Documentation Impact
Documentation must be updated: File server documents, configuration inventory, verification guide, and startup and health. Record intent, boundaries, constraints, failure behavior, and operational notes.

## Out of Scope
- Regenerating or modifying the combined `22_mcp_all` document.
- Runtime posture behavior changes.
- The write dedicated-audit policy (owned by issues/20261130-093457_filemcp005_audit-docs-write-policy.md).

## Dependencies
- No runtime dependency. May run after or in parallel with issues/20261130-093453_filemcp001_file-tool-request-contract.md.
- Edits documents also edited by issues/20261130-093453_filemcp001_file-tool-request-contract.md, issues/20261130-093454_filemcp002_file-protection-docs-correction.md, and issues/20261130-093457_filemcp005_audit-docs-write-policy.md; serialize or rebase.
- No open issue or in-flight plan touches these documents (checked on 2026-11-30).

## Unresolved Questions
- `不明`: the canonical configuration source for the File delete server (a delete configuration file may not exist as a separate TOML).
- `不明`: whether the verification guide has malformed command blocks beyond the missing Bearer header.

## AI Implementation Instruction
Verify each statement against the current code and configuration models before writing it. Keep the change to documentation and avoid copying values. If a claim from the note cannot be reproduced, record that instead of inventing a fix. Report changed files, commands, results, and any criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-093456
- **Related target files**: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`, `docs/22_mcp/mcp_06_04_verification-methods.md`, `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`
