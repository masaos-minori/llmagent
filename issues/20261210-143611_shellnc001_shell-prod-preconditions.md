# Confirm the shell-mcp production sandbox preconditions and record them in the contract and the checklist

## Priority
Medium

## Summary
Five open Needs-Confirmation entries, NC-016 to NC-020, all ask the maintainer to confirm a fact about the production host that the shell-mcp sandbox contract depends on: the Firejail version policy, the capability settings, the host-path isolation mechanism, the managing service unit, and Landlock kernel support. Collect the decisions in one pass and record each in its owning document and the contract module, without writing any value that the maintainer has not confirmed.

## Background
All five entries are in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, status open, assigned to the maintainer, last reviewed 2026-12-10 (Explicit in docs):
- NC-016: `scripts/mcp_servers/shell/shell_sandbox_contract.py` declares the version policy with no value, and no version is recorded in the repository. A probe-host version is a host fact, not a policy, and `AC-10` forbids copying a deployed version into the design documents.
- NC-017: no `setcap` call, `CAP_*` setting, or unit-file capability directive exists in the repository; the contract states the no-root and identity-switching behavior as required.
- NC-018: the contract names the isolated host paths as requirements with no mechanism argument. Candidates are a profile-based blacklist, `--bind`, and Landlock; the profile-style exclusion argument is rejected on the probe host. The choice depends on NC-020.
- NC-019: no unit file exists in the repository, and no artifact records the unit that manages the shell service.
- NC-020: no value for Landlock support is declared and no host is recorded; `shell_sandbox_contract.py` lists `landlock` only as a compile-time-support item.
- Ordering stated by the ledger: NC-020 evidence comes before the NC-018 decision (`Related NC: NC-018`).

## Problem
The sandbox contract states requirements that nothing in the repository can prove or enforce: the version requirement stays reported as unobserved, host-path isolation has no executable mechanism so no test can assert a path is hidden, the privilege requirement is an unverifiable operator precondition, and the crash-recovery item cannot name the unit it restarts.

## Reason for Change
The entries are decisions the maintainer must make, and `shellmcp005` (Firejail isolation and readiness) is already archived, so the contract and checklist now wait only on these facts. They are grouped because they share the contract module, two documents and one decision owner, and NC-018 cannot be decided before NC-020. No runtime defect is claimed.

## Implementation Intent
Gather the five confirmations from the maintainer, in the order NC-020, NC-018, then NC-016, NC-017 and NC-019 in any order. For each confirmed item, update the owning source named in its Resolution Target in one approved change: the contract module and `mcp_05_02_auth-profiles-and-sandboxing.md` change together for NC-016 and NC-018, and the checklist or deployment document for NC-017, NC-019 and NC-020. An answer of "no version policy applies" or "operator-provided precondition, no repository source" is a valid resolution and is recorded as such. An entry whose fact is not confirmed stays open.

## Target Files or Areas
- `scripts/mcp_servers/shell/shell_sandbox_contract.py` (NC-016, NC-018)
- `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` (NC-016, NC-017, NC-018)
- `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` (NC-019, NC-020)
- `docs/90_deployment/deployment_01_deployment.md` (NC-017 or NC-019 when the maintainer chooses it as the owner)
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (remove each entry on resolution)
- Tests under `tests/mcp_servers/shell/` only if a confirmed mechanism or version value adds an assertable argument group

## Required Changes
- Obtain the NC-020 kernel support confirmation, then the NC-018 mechanism decision.
- Obtain the NC-016 version value or a "no version policy" record, the NC-017 capability-setting location or "operator-provided" record, and the NC-019 unit or "operator-owned mechanism" record.
- Record each confirmed item in its Resolution Target location, in the same change as the matching contract and document edits.
- Remove each ledger entry only when its Resolution Target is met.

## Constraints
- Do not invent a version, capability setting, unit file or mechanism, and do not copy an observed host value into policy (`AC-10`).
- Do not choose the NC-018 mechanism by which one makes a test pass.
- The contract module and its document change together; no partial update.
- Fail-closed shell behavior and the existing option and support sets stay as they are.

## Acceptance Criteria
- [ ] Each of NC-016 to NC-020 is either resolved by a recorded maintainer confirmation in its Resolution Target location, or reported as blocked with the open question.
- [ ] No unit file, capability setting, version value or isolation argument appears that the maintainer did not confirm.
- [ ] The contract module and `mcp_05_02_auth-profiles-and-sandboxing.md` agree on the version policy and the isolation mechanism.
- [ ] A resolved entry is removed from the ledger and a blocked one stays.
- [ ] Documentation gates and the shell-mcp tests pass.

## Testing Expectations
Run `uv run python tools/run_validation_gates.py` (after `git add -N` for any new file) and `uv run pytest tests/mcp_servers/shell`. If a mechanism or version value is added to the contract, add or adjust a test for the argument group; if only documentation changes, no new test is needed. Record the actual commands and exit codes.

## Documentation Impact
Yes. The sandbox document, the pre-production checklist and possibly the deployment document record the confirmed policy, boundaries and operator preconditions. Ledger entries are removed on resolution.

## Out of Scope
- Writing a service unit, setting capabilities, or changing the host.
- Changing the Firejail option or support sets that are already decided.
- NC-011 and NC-012 (`issues/20261210-143551_audout001_audit-outage-evidence.md`) and the other ledger entries.

## Dependencies
- Internal order: NC-020 before NC-018.
- External: maintainer confirmations, some of which need access to the production host.
- Related, no overlap: `issues/20261210-143551_audout001_audit-outage-evidence.md`.

## Unresolved Questions
- 不明: the production Firejail version policy (NC-016).
- 不明: where the capability settings are defined, or whether they are an operator precondition (NC-017).
- 不明: whether the production kernel provides Landlock support (NC-020), and so which host-path isolation mechanism applies (NC-018).
- 不明: which service unit manages the shell service, or whether the mechanism is operator-owned (NC-019).

## AI Implementation Instruction
Do not supply any of the five facts. Ask the maintainer, record only what is confirmed, and keep each change to the files named in the entry's Resolution Target. Keep unconfirmed entries open and report them as blocked. Do not change shell isolation behavior beyond a confirmed value. Do not commit or push unless instructed.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-143611
- **Related target files**: `scripts/mcp_servers/shell/shell_sandbox_contract.py`, `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`, `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`, `docs/90_deployment/deployment_01_deployment.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
