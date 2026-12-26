"""tools/_validation_gate_toolchain.py

Toolchain gate table and the bare-except rule of tools/run_validation_gates.py,
transcribed from rules/toolchain.md. Moved out of tools/_validation_gate_defs.py
so that module keeps room for the routing mappings. Also holds the marker constant and
the CI-parity adaptation of the `pytest` gate, so the marker string exists once. Not a
CLI; the entry module imports these names.
"""

from __future__ import annotations

from dataclasses import replace

from tools._validation_gate_defs import MODE_FAST, MODE_FULL, SOURCE_TOOLCHAIN, Gate

# The marker expression rules/toolchain.md section 7 deselects. It is a constant so the table and
# the CI-parity adaptation read the same string; the copies in tools/run_tests_isolated.py and the
# skill files are out of this module's scope.
TOOLCHAIN_MARKER = "not integration and not production_paths_allowed and not repo_scan and not benchmark"

_PYTEST_GATE = "pytest"

# rules/toolchain.md section 4 bare-except check. A bare `--pattern 'except: $$$'` is not a
# valid ast-grep pattern (it parses as several nodes), and a plain `--pattern` run exits 0 even
# on matches. Scanning with an error-severity rule exits non-zero on a hit.
_BARE_EXCEPT_RULE = (
    "id: no-bare-except\n"
    "language: python\n"
    "severity: error\n"
    "message: bare except is prohibited (rules/coding.md)\n"
    "rule:\n"
    "  pattern: |\n"
    "    try:\n"
    "        $$$A\n"
    "    except:\n"
    "        $$$B\n"
)

# --- Embedded gate inventory -----------------------------------------------------
# Transcribed from rules/toolchain.md (9-step sequence, full mode). Keep the commands
# equal to that source.

TOOLCHAIN_GATES: tuple[Gate, ...] = (
    Gate(
        name="ruff-format-lint",
        command=(
            ("uv", "run", "ruff", "format", "scripts/"),
            ("uv", "run", "ruff", "check", "scripts/"),
        ),
        source=SOURCE_TOOLCHAIN,
        mode=MODE_FULL,
        exclusive=True,
    ),
    Gate(
        name="mypy",
        command=(
            (
                "uv",
                "run",
                "mypy",
                "--no-namespace-packages",
                "scripts/",
                "tests/eventbus",
                "tools",
                "tests/deploy",
                "tests/docs",
                "tests/conftest.py",
                "tests/rag",
                "tests/audit_store",
                "tests/tools",
                "tests/db",
                "tests/integration",
                "tests/mcp_servers",
                "tests/shared",
                "tests/agent/commands",
                "tests/agent/services",
                "tests/agent/workflow",
                "tests/agent/memory",
                "tests/agent/shared",
                "tests/agent/repository_context",
                "tests/agent/_startup_check_harness.py",
                "tests/agent/_state_manager_stubs.py",
                "tests/agent/test_agent_factory.py",
                "tests/agent/test_agent_session.py",
                "tests/agent/test_audit_log_format.py",
                "tests/agent/test_capacity_monitor.py",
                "tests/agent/test_config_dataclasses.py",
                "tests/agent/test_context.py",
                "tests/agent/test_context_assembly.py",
                "tests/agent/test_context_payload.py",
                "tests/agent/test_diagnostic_store.py",
                "tests/agent/test_diagnostic_store_security.py",
                "tests/agent/test_failure_handling_policy_cross_cutting.py",
                "tests/agent/test_history_compression_consistency.py",
                "tests/agent/test_history_manager.py",
                "tests/agent/test_http_lifecycle.py",
                "tests/agent/test_http_lifecycle_command_validator.py",
                "tests/agent/test_http_lifecycle_health_check.py",
                "tests/agent/test_http_lifecycle_integration.py",
                "tests/agent/test_http_lifecycle_launch_spec.py",
                "tests/agent/test_http_lifecycle_process_terminator.py",
                "tests/agent/test_lifecycle.py",
                "tests/agent/test_llm_client.py",
                "tests/agent/test_llm_turn_runner.py",
                "tests/agent/test_memory_position.py",
                "tests/agent/test_message_schema.py",
                "tests/agent/test_orchestrator.py",
                "tests/agent/test_prompt_source.py",
                "tests/agent/test_rag_get_cfg.py",
                "tests/agent/test_regression_history_compress_reload.py",
                "tests/agent/test_removed_config_keys_rejected.py",
                "tests/agent/test_repl.py",
                "tests/agent/test_repl_input_controller.py",
                "tests/agent/test_repl_shutdown_machine.py",
                "tests/agent/test_repository_gateway.py",
                "tests/agent/test_resource_shutdown_coordinator.py",
                "tests/agent/test_security_audit_config_isolation.py",
                "tests/agent/test_session_memory_boundary.py",
                "tests/agent/test_session_message_repo.py",
                "tests/agent/test_session_persister.py",
                "tests/agent/test_session_restore.py",
                "tests/agent/test_session_store_repo.py",
                "tests/agent/test_session_title_preservation.py",
                "tests/agent/test_shutdown_budget.py",
                "tests/agent/test_signal_handler.py",
            ),
        ),
        source=SOURCE_TOOLCHAIN,
        mode=MODE_FULL,
    ),
    Gate(
        name="lint-imports",
        command=(("uv", "run", "lint-imports"),),
        source=SOURCE_TOOLCHAIN,
        mode=MODE_FULL,
        env=(("PYTHONPATH", "scripts"),),
    ),
    Gate(
        name="ast-grep",
        command=(
            (
                "ast-grep",
                "scan",
                "--inline-rules",
                _BARE_EXCEPT_RULE,
                "scripts/",
            ),
        ),
        source=SOURCE_TOOLCHAIN,
        mode=MODE_FULL,
    ),
    Gate(
        name="bandit",
        command=(
            (
                "uv",
                "run",
                "bandit",
                "-r",
                "scripts/",
                "-c",
                "pyproject.toml",
                "-ll",
            ),
        ),
        source=SOURCE_TOOLCHAIN,
        mode=MODE_FAST,
        patterns=("scripts/*.py", "scripts/**/*.py"),
    ),
    Gate(
        name="pytest",
        command=(
            (
                "uv",
                "run",
                "pytest",
                "tests/",
                "-n",
                "logical",
                "--cov=scripts",
                "--cov-report=",
                "-m",
                TOOLCHAIN_MARKER,
            ),
            (
                "uv",
                "run",
                "pytest",
                "tests/mcp_servers/mdq/test_mdq_rag_boundary.py",
            ),
        ),
        source=SOURCE_TOOLCHAIN,
        mode=MODE_FULL,
        exclusive=True,
    ),
    Gate(
        name="diff-cover",
        command=(
            ("uv", "run", "coverage", "xml"),
            (
                "uv",
                "run",
                "diff-cover",
                "coverage.xml",
                "--compare-branch",
                "master",
                "--fail-under",
                "90",
            ),
        ),
        source=SOURCE_TOOLCHAIN,
        mode=MODE_FULL,
        exclusive=True,
    ),
    Gate(
        name="pre-commit",
        command=(("uv", "run", "pre-commit", "run", "--all-files"),),
        source=SOURCE_TOOLCHAIN,
        mode=MODE_FULL,
        exclusive=True,
    ),
    Gate(
        name="reference-drift",
        command=(
            ("uv", "run", "python", "tools/generate_reference_table.py", "--check"),
        ),
        source=SOURCE_TOOLCHAIN,
        mode=MODE_FULL,
    ),
    Gate(
        name="cited-adr-tests",
        command=(("uv", "run", "python", ".github/run_cited_adr_tests.py"),),
        source=SOURCE_TOOLCHAIN,
        mode=MODE_FULL,
    ),
    Gate(
        name="diff-review",
        command=(("git", "diff"),),
        source=SOURCE_TOOLCHAIN,
        mode=MODE_FULL,
    ),
)


def adapt_ci_parity(gates: list[Gate], ci_parity: bool) -> list[Gate]:
    """Return the gates to run, rebuilt for the CI's selection when `ci_parity` is on.

    With the flag off the gates are returned as given, so the default full-mode command stays
    byte-identical. With it on the `pytest` gate keeps every token of its first command except the
    `-m` pair, so the `integration`, `production_paths_allowed`, `repo_scan` and `benchmark` tests run as CI
    runs them, and its second command is dropped because the `repo_scan` boundary tests it names already
    run inside `tests/`. Every other gate is returned unchanged.
    """
    if not ci_parity:
        return gates
    adapted: list[Gate] = []
    for gate in gates:
        if gate.name == _PYTEST_GATE:
            first = tuple(
                arg for arg in gate.command[0] if arg not in ("-m", TOOLCHAIN_MARKER)
            )
            gate = replace(gate, command=(first,))
        adapted.append(gate)
    return adapted
