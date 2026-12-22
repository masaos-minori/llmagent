# Skip the Firejail isolation tests when the host Firejail does not enforce a sandbox

## Priority
Medium

## Summary
Three cases of `tests/integration/test_shell_firejail_isolation.py` fail on a host where the Firejail binary exists but refuses to sandbox. Make the module skip those cases, with a stated reason, when the host cannot enforce a sandbox, so a host limit is not reported as an isolation finding.

## Background
Evidence labels follow `skills/DESIGN.md`. Checked on 2026-12-22 on the WSL2 development host (kernel `6.6.87.2-microsoft-standard-WSL2`, Firejail 0.9.74).

- `Operationally observed`: on this host, `test_external_network_state_as_the_contract_states`, `test_inherited_file_descriptor_state_as_the_contract_states`, and `test_isolated_host_paths_are_blacklisted_as_unreadable_placeholders` fail; 2 cases pass and 5 skip. The failure repeated in a run the user started from their own shell (`!` command), so it is not caused by the agent's tool sandbox.
- `Operationally observed`: `firejail --debug --net=none -- true` prints `Warning: an existing sandbox was detected. true will run without any additional sandboxing features`, and the program then runs with no isolation. The warning appears with the contract's arguments too.
- `Operationally observed`: the failures match an unsandboxed run: the documentation address is reachable, a read of an inherited descriptor blocks until the 15 second probe timeout, and the isolated host path is not a placeholder.
- `Operationally observed`: `/proc/2` on this host is `init-systemd`, not `kthreadd`, and no kernel thread is visible.
- `Needs confirmation`: why Firejail concludes that a sandbox already exists. The visible lack of kernel threads is one candidate; this was not confirmed against the Firejail source.
- `Explicit in code`: the module skips only when `real_firejail_binary` is `None` (`MISSING_BINARY`), or when the runtime directory is unusable (`PROBE_ROOT`). A host with the binary that does not enforce is not covered, so those cases run and fail.
- `Explicit in code`: the module docstring states the skip rule: a case skips only for what the host cannot provide, and a failing isolation case is a finding. Today a host limit looks like a finding.

### Verification results (2026-12-22, issue-to-plan)

- `Confirmed by repository evidence`: the module skips only for a missing binary or an unusable runtime directory, and the contract vector is `--private --net=none --noroot`.
- Correction: `test_dns_state_as_the_contract_states` passes on an unenforced host because `example.invalid` never resolves. That pass is not isolation evidence, so the skip MUST also cover the DNS case (four cases, not three). This overrides the "keep passing cases unchanged" bullet for this case only.
- `Needs confirmation`: the Firejail observations above. The verification host (Gentoo, kernel 6.18.68) has no Firejail binary, so they were not reproduced.
- Detection signal (recommended): compare the child's `/proc/self/ns/mnt` with the parent's. It needs no banner text or host identity, and it does not depend on any contract argument.

## Problem
On a host where Firejail runs but does not isolate, the cases fail instead of skipping. The failure text (`reachable`, a timeout, `not_placeholder_unreadable`) reads as a broken isolation contract, although the contract's arguments were never enforced. A full-suite run on this host is red for a reason unrelated to the change under test, and a real regression in the contract could be hidden among these failures.

## Reason for Change
This is a testability and signal-quality problem, not a production defect. It is not time-sensitive, but every full run on the WSL2 development host reports three failures that need a manual explanation. The risk of leaving it is that the failures are ignored and a real finding is missed.

## Implementation Intent
- Add a host-capability check, in the same place the existing skip decision is made, that answers one question: does the host Firejail enforce a sandbox for a trivial run with the contract's argument set.
- Base the check on an observable behavior of the host, not on a host identity such as the kernel name, so a host that enforces keeps running every case.
- Skip the three affected cases with a reason built the same way as the existing ones (the requirement, the element, the missing precondition), and carry no host path or version value (AC-10 in the module).
- Keep the cases that already pass or skip unchanged, and keep the contract's argument set untouched, so no argument can be dropped to make a case pass (REQ-010).
- A host that enforces must still fail a case that observes broken isolation; the skip must not hide a real finding.

## Target Files or Areas
- `tests/integration/test_shell_firejail_isolation.py`
- `tests/conftest.py` (the `real_firejail_binary` fixture area, if the check is shared)

## Required Changes
- Define how the test detects that Firejail did not enforce a sandbox, and record the chosen signal in the module docstring.
- Skip the network, inherited-descriptor, and host-path cases with a new precondition reason when that signal is present.
- Add a test of the detection itself that does not need a real Firejail (a synthetic output or a stub), covering the enforced case and the not-enforced case.

## Constraints
- The skip must not apply on a host where Firejail enforces the sandbox; the cases there keep their current assertions.
- No weakening of an assertion, no removal of an argument from the contract's vector, and no change to `shell_sandbox_contract`.
- No host path, version, or user value in the skip reason.
- The detection must work when the command prints Firejail's banner on stdout, which the module's `_state` already accounts for.

## Acceptance Criteria
- On the WSL2 development host, the three cases report skipped with a reason that names the requirement, the element, and the missing precondition, and the run exits without failure from this module.
- On a host that enforces a sandbox, the three cases still run and a broken isolation still fails them.
- The detection has a unit test for both outcomes that runs without a real Firejail.
- The skip reason contains no host-specific value.

## Testing Expectations
- Unit test for the detection (enforced and not enforced).
- `uv run pytest tests/integration/test_shell_firejail_isolation.py -q` on the WSL2 host: 0 failed.
- `uv run pytest tests/mcp_servers -q`, to confirm the `firejail_on_path` and shim users are unaffected.
- Ruff and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` for the touched files.
- Manual verification on a host that enforces Firejail is `Needs confirmation`: the repository has no such host in the development setup, so state in the Plan how it is checked.

## Documentation Impact
No update to `docs/` is expected. If the shell isolation documentation (`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`) states that this test proves isolation on every host, state the host condition as an operational note and add no host-specific value.

## Out of Scope
- Making Firejail enforce a sandbox on WSL2, or changing the kernel or Firejail configuration.
- Verifying that the production host (`/opt/llm`) isolates; that stays an operator check.
- Changing the shell sandbox contract, the contract's arguments, or the production shell service.
- The `firejail_on_path` stub fixture and the `shutil.which` shim.

## Dependencies
- N/A: none. A search of open issues and plans (`view_workitem.py list --grep firejail`) found only archived procedures, none overlapping this test module.

## Unresolved Questions
- `不明`: the exact reason Firejail reports an existing sandbox on this host (see Background). The signal chosen for detection should not depend on that reason.
- `不明`: whether the production host enforces the sandbox. If it does not, the isolation contract is not applied there, which is a separate and higher-priority question than this issue.
- `不明`: whether a CI host that enforces Firejail exists, to cover the not-skipped path.

## AI Implementation Instruction
- Change only the test module and, if sharing is needed, the fixture area of `tests/conftest.py`.
- Do not edit the contract module, its arguments, or any assertion of an existing case.
- Derive the detection from an observable run result, and add a unit test that uses no real Firejail.
- Keep the skip reason in the module's existing wording shape and free of host values.
- If the detection cannot be made reliable without a host-specific assumption, stop and report it as an open question.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-150122
- **Related target files**: `tests/integration/test_shell_firejail_isolation.py`, `tests/conftest.py`
