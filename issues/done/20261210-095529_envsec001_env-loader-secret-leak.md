# Stop the .env loaders from logging a rejected line that can contain a secret

## Priority
High

## Summary
When a line in a deployment `.env` file is not in the exact `KEY=value` form, both `.env` parsers print the whole raw line to stderr. A mistyped credential line such as `EVENTBUS_AUTH_TOKEN = value` is therefore written, with its secret, to the console and to any log that captures it. Log the line number and the reason only, in both parsers, and pin it with a test that checks the secret is absent.

## Background
- `deploy/load_env.sh:46` and `deploy/start_agent.sh:82` both run `echo "[WARN] Skipping unsafe .env line (not KEY=value): ${line}" >&2` for every non-comment line that fails the `KEY=value` pattern (Explicit in code).
- Reproduced this cycle: with a temporary `.env` containing `GOOD_KEY=ok` and `EVENTBUS_AUTH_TOKEN = s3cr3t-token-value`, sourcing `deploy/load_env.sh` and calling `parse_env_file` printed `[WARN] Skipping unsafe .env line (not KEY=value): EVENTBUS_AUTH_TOKEN = s3cr3t-token-value` to stderr, exit 0 (Operationally observed). A value with spaces around `=`, a leading `export `, or a missing `=` all take this path.
- The two parsers are copies: the `parse_env_file` bodies differ only in where the permission warning sits, and `collect_required_env_vars` is identical in both (Operationally observed, function-by-function diff). `deploy/start_agent.sh` does not source `deploy/load_env.sh`; `deploy/deploy.sh:215-217` copies only `start_agent.sh` to `/opt/llm/`, and in production `REPO_ROOT` is `/opt/llm`, where `deploy/load_env.sh` does not exist (Explicit in code). The duplication is therefore needed unless `load_env.sh` is also deployed.
- `tests/deploy/test_load_env_gate.py::test_unsafe_line_is_skipped_with_a_warning` only checks that the warning text appears, using the non-secret line `export BAD=1`. No test covers the copy in `start_agent.sh`, and none asserts that the line content is absent from the output (Explicit in tests).
- `issues/20261204-102136_shared001_config-isolation-secret-safety.md` covers secret-safe validation errors in the Python shared layer, not these shell scripts (checked; no overlap).

## Problem
Operators routinely edit `.env` by hand, and the usual mistakes (spaces around `=`, `export`, quotes in the wrong place) are exactly the lines that hold tokens. The loader treats the line as unsafe, rejects it, and prints it in full, so the credential reaches the terminal, shell history capture, and service logs.

## Reason for Change
A credential in logs is a security-sensitive defect with a trivial trigger, and `deploy/start_agent.sh` is the production launcher. The fix is small and no behavior of valid lines changes. Priority follows the security impact.

## Implementation Intent
Report which line number was rejected and why, never the line. Apply the same message to both parsers so they cannot drift, and keep them identical in behavior: the safe-parse rules, the "already exported variable wins" precedence, and the rejection of command substitution stay as they are. Whether to remove the duplication by deploying the shared loader or to keep two copies in lock-step is a design choice to make once, with a parity test either way.

## Target Files or Areas
- `deploy/load_env.sh`
- `deploy/start_agent.sh`
- `tests/deploy/test_load_env_gate.py`

## Required Changes
- Replace the rejected-line message in both parsers with the file name, the line number, and the reason, without the line content.
- Add a test that writes a secret-bearing malformed line, runs the parser, and asserts the secret and the key are absent from stdout and stderr while the warning and line number are present.
- Cover the `start_agent.sh` copy: either add a test that sources it and calls its parser, or remove the copy by deploying `load_env.sh` together with it and sourcing it from there.
- Add a parity check if two copies remain (for example a test that extracts both function bodies and compares them after the intentional difference).

## Constraints
- Valid `KEY=value` lines, comment and blank lines, quote stripping, the no-override rule for already exported variables, and rejection of command substitution are unchanged (`tests/deploy/test_load_env_gate.py`).
- No secret value, key name, or line fragment appears in any log or message the parser or the required-variable gate writes.
- If `load_env.sh` is deployed to `/opt/llm/`, `deploy/deploy.sh` gets the matching `cp` line (`rules/env.md`, Architecture), and `deploy/start_agent.sh` must still start when sourced from `/opt/llm`.
- The scripts' Japanese echo text stays in Japanese; code comments stay English.

## Acceptance Criteria
- Feeding `EVENTBUS_AUTH_TOKEN = s3cr3t-token-value` to either parser produces a warning with the line number and no occurrence of `s3cr3t-token-value` or `EVENTBUS_AUTH_TOKEN` in stdout or stderr.
- Valid lines still load, exported variables still take precedence, and the existing tests of `tests/deploy/test_load_env_gate.py` pass unchanged.
- Both parsers behave identically on the same file, shown by a test.
- `bash -n deploy/load_env.sh deploy/start_agent.sh` passes.

## Testing Expectations
- Shell-driver tests in `tests/deploy/test_load_env_gate.py` following its `_write_driver` and `_run` helpers.
- Mutation check: restore the old message and confirm the new test fails.
- `uv run python tools/run_validation_gates.py --full`, and the repository's shell lint gate for `deploy/*.sh`.

## Documentation Impact
`docs/90_deployment/deployment_01_deployment.md` states, as behavior only, that a rejected `.env` line is reported by number and never printed. If `load_env.sh` becomes deployed, the guide's file list names it.

## Out of Scope
- The choice of config root in `deploy/setup_services.sh` (`issues/20261210-095557_llmgate001_llm-gate-config-root.md`).
- Python-side secret handling in `scripts/shared/` (`issues/20261204-102136_shared001_config-isolation-secret-safety.md`).
- Changing which variables are required or how `.env` precedence works.
- Rotating any credential that may already have been logged (an operator action).

## Dependencies
- N/A: none. No open issue touches `deploy/load_env.sh` or `deploy/start_agent.sh`; re-verify the line numbers before editing.

## Unresolved Questions
- Whether to deploy `load_env.sh` and source it from `start_agent.sh`, or keep two tested copies (`不明`; production sets `REPO_ROOT` to `/opt/llm`, so sourcing needs a deployment change).
- Whether existing logs on the host already contain a rejected token line (`不明`; no host logs were read, and rotation is an operator decision).
- Whether the key name may be shown (`不明`; this issue assumes not, because a key name can itself identify a credential).

## AI Implementation Instruction
Change only the rejected-line message and its tests unless the maintainer chooses to deploy the shared loader. Never print a line, key, or value from `.env`. Keep valid-line behavior identical. Run `bash -n` and the deploy tests and report commands and exit codes. If you add a `cp` line to `deploy/deploy.sh`, follow `rules/env.md`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-095529
- **Related target files**: `deploy/load_env.sh`, `deploy/start_agent.sh`, `tests/deploy/test_load_env_gate.py`
