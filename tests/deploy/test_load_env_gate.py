"""tests/deploy/test_load_env_gate.py

Behavior tests for deploy/load_env.sh: the .env parser and the required-variable gate.
"""

import os
import pathlib
import re
import subprocess

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
_LIBRARY = _REPO_ROOT / "deploy" / "load_env.sh"
_START_AGENT = _REPO_ROOT / "deploy" / "start_agent.sh"
_SHARED_TOKEN = "EVENTBUS_AUTH_TOKEN"


def _write_driver(
    tmp_path: pathlib.Path, *, config_text: str, with_env_file: bool
) -> pathlib.Path:
    """Fixture configuration plus a driver script that sources the real library."""
    config_path = tmp_path / "eventbus.toml"
    config_path.write_text(config_text, encoding="utf-8")
    env_path = tmp_path / ".env"
    if with_env_file:
        env_path.write_text("", encoding="utf-8")
        # Default to a tight mode so the permission warning stays out of the cases that
        # are not about permissions.
        env_path.chmod(0o600)
    driver_path = tmp_path / "driver.sh"
    driver_path.write_text(
        "\n".join(
            [
                "set -euo pipefail",
                f'REPO_ROOT="{tmp_path}"',
                f'source "{_LIBRARY}"',
                f'if [[ -f "{env_path}" ]]; then',
                f'    ENV_FILE="{env_path}"',
                '    parse_env_file "${ENV_FILE}"',
                "fi",
                f'require_env_vars "Event Bus" "bash deploy/setup_services.sh" "{config_path}"',
                'echo "GATE_OK ${EVENTBUS_AUTH_TOKEN:-unset}"',
                "",
            ]
        ),
        encoding="utf-8",
    )
    return driver_path


def _run(
    driver_path: pathlib.Path, *, extra_env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    env: dict[str, str] = {
        "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin")
    }
    env.update(extra_env or {})
    return subprocess.run(
        ["bash", str(driver_path)],
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
        check=False,
    )


_SHARED_TOKEN_REF = 'auth_token = "${ENV:EVENTBUS_AUTH_TOKEN}"\n'


def test_missing_variable_aborts_and_names_it(tmp_path: pathlib.Path) -> None:
    driver = _write_driver(tmp_path, config_text=_SHARED_TOKEN_REF, with_env_file=False)
    result = _run(driver)
    assert result.returncode == 1
    assert "[FATAL]" in result.stderr
    assert _SHARED_TOKEN in result.stderr
    assert "openssl rand -hex 32" in result.stderr
    assert "Then re-run: bash deploy/setup_services.sh" in result.stderr
    assert "GATE_OK" not in result.stdout


def test_exported_variable_satisfies_the_gate(tmp_path: pathlib.Path) -> None:
    driver = _write_driver(tmp_path, config_text=_SHARED_TOKEN_REF, with_env_file=False)
    result = _run(driver, extra_env={_SHARED_TOKEN: "exported-value"})
    assert result.returncode == 0
    assert result.stdout.strip().endswith("exported-value")


def test_exported_variable_is_not_overridden_by_the_env_file(
    tmp_path: pathlib.Path,
) -> None:
    driver = _write_driver(tmp_path, config_text=_SHARED_TOKEN_REF, with_env_file=True)
    (tmp_path / ".env").write_text("EVENTBUS_AUTH_TOKEN=from-file\n", encoding="utf-8")
    result = _run(driver, extra_env={_SHARED_TOKEN: "exported-wins"})
    assert result.returncode == 0
    assert "exported-wins" in result.stdout
    assert "from-file" not in result.stdout


def test_empty_value_in_the_env_file_counts_as_missing(tmp_path: pathlib.Path) -> None:
    driver = _write_driver(tmp_path, config_text=_SHARED_TOKEN_REF, with_env_file=True)
    (tmp_path / ".env").write_text("EVENTBUS_AUTH_TOKEN=\n", encoding="utf-8")
    result = _run(driver)
    assert result.returncode == 1
    assert _SHARED_TOKEN in result.stderr


def test_command_substitution_in_a_value_is_not_executed(
    tmp_path: pathlib.Path,
) -> None:
    driver = _write_driver(tmp_path, config_text=_SHARED_TOKEN_REF, with_env_file=True)
    (tmp_path / ".env").write_text(
        f"EVENTBUS_AUTH_TOKEN=$(touch {tmp_path}/pwned)\nSECOND_VAR=plain-value\n",
        encoding="utf-8",
    )
    result = _run(driver)
    assert result.returncode == 0
    assert not (tmp_path / "pwned").exists()
    assert "$(touch" in result.stdout


def test_unsafe_line_is_skipped_with_a_warning(tmp_path: pathlib.Path) -> None:
    driver = _write_driver(tmp_path, config_text=_SHARED_TOKEN_REF, with_env_file=True)
    (tmp_path / ".env").write_text(
        "export BAD=1\nEVENTBUS_AUTH_TOKEN=valid-token\n", encoding="utf-8"
    )
    result = _run(driver)
    assert result.returncode == 0
    assert "Skipping unsafe .env line" in result.stderr
    assert "BAD" not in result.stdout


_DUMMY_SECRET = "s3cr3t-token-value"
_REJECTED_LINES = (
    "GOOD_KEY=ok\n"
    "# a comment\n"
    f"{_SHARED_TOKEN} = {_DUMMY_SECRET}\n"
    "export BAD=1\n"
    "noequals\n"
)


def _extract_function(path: pathlib.Path, name: str) -> str:
    """Return the text of shell function `name` from `path`, failing if it is absent."""
    text = path.read_text(encoding="utf-8")
    match = re.search(rf"^{name}\(\) \{{\n.*?^\}}\n", text, re.DOTALL | re.MULTILINE)
    assert match is not None, f"function {name} not found in {path}"
    return match.group(0)


def _extract_parse_loop(path: pathlib.Path) -> str:
    """Return the `.env` read loop of `parse_env_file` in `path`."""
    function = _extract_function(path, "parse_env_file")
    match = re.search(
        r'^    while IFS= read -r line.*?^    done < "\$\{env_file\}"',
        function,
        re.DOTALL | re.MULTILINE,
    )
    assert match is not None, f"parse loop not found in {path}"
    return match.group(0)


def _run_parser_alone(
    tmp_path: pathlib.Path, source_path: pathlib.Path
) -> subprocess.CompletedProcess[str]:
    """Source `source_path` and run only `parse_env_file` on a malformed `.env` file."""
    env_path = tmp_path / ".env"
    env_path.write_text(_REJECTED_LINES, encoding="utf-8")
    env_path.chmod(0o600)
    driver_path = tmp_path / "driver.sh"
    driver_path.write_text(
        "\n".join(
            [
                "set -euo pipefail",
                f'source "{source_path}"',
                f'parse_env_file "{env_path}"',
                'echo "GOOD_KEY=${GOOD_KEY:-unset}"',
                "",
            ]
        ),
        encoding="utf-8",
    )
    return _run(driver_path)


def _assert_rejected_lines_are_not_logged(
    result: subprocess.CompletedProcess[str],
) -> None:
    assert result.returncode == 0
    output = result.stdout + result.stderr
    assert "GOOD_KEY=ok" in result.stdout
    for number in (3, 4, 5):
        assert f"Skipping unsafe .env line {number} " in result.stderr
    assert _DUMMY_SECRET not in output
    assert _SHARED_TOKEN not in output
    assert "noequals" not in output


def test_rejected_line_is_not_logged_by_load_env(tmp_path: pathlib.Path) -> None:
    """REQ-001: the shared loader reports a rejected line by number, never by content."""
    _assert_rejected_lines_are_not_logged(_run_parser_alone(tmp_path, _LIBRARY))


def test_rejected_line_is_not_logged_by_start_agent_copy(
    tmp_path: pathlib.Path,
) -> None:
    """REQ-002: the launcher's own copy of the parser behaves the same way."""
    copy_path = tmp_path / "parser_copy.sh"
    copy_path.write_text(
        _extract_function(_START_AGENT, "parse_env_file"), encoding="utf-8"
    )
    _assert_rejected_lines_are_not_logged(_run_parser_alone(tmp_path, copy_path))


def test_parse_loops_of_the_two_loaders_are_identical() -> None:
    """REQ-004: the launcher copy must not drift from the shared loader's loop."""
    assert _extract_parse_loop(_START_AGENT) == _extract_parse_loop(_LIBRARY)


def test_loose_permissions_are_warned_and_tight_ones_are_not(
    tmp_path: pathlib.Path,
) -> None:
    driver = _write_driver(tmp_path, config_text=_SHARED_TOKEN_REF, with_env_file=True)
    env_path = tmp_path / ".env"
    extra = {_SHARED_TOKEN: "exported-value"}

    env_path.chmod(0o644)
    loose = _run(driver, extra_env=extra)
    assert loose.returncode == 0
    assert "permissions are 644" in loose.stderr
    assert "chmod 600" in loose.stderr

    env_path.chmod(0o600)
    tight = _run(driver, extra_env=extra)
    assert tight.returncode == 0
    assert "permissions are" not in tight.stderr
    assert "chmod 600" not in tight.stderr


def test_gate_only_scans_the_files_it_is_given(tmp_path: pathlib.Path) -> None:
    # A configuration the driver is never given must not widen the gate's scope:
    # deploy/start_agent.sh scans only agent.toml and *_mcp_server.toml, so a
    # variable that appears only in the Event Bus configuration cannot make the
    # agent refuse to start.
    (tmp_path / "other.toml").write_text(
        'another_key = "${ENV:SOME_OTHER_VARIABLE}"\n', encoding="utf-8"
    )
    driver = _write_driver(tmp_path, config_text=_SHARED_TOKEN_REF, with_env_file=False)
    result = _run(driver, extra_env={_SHARED_TOKEN: "exported-value"})
    assert result.returncode == 0
    assert "SOME_OTHER_VARIABLE" not in result.stderr


# --- preflight_eventbus_tokens (REQ-005) ------------------------------------
# The preflight runs `uv run` from the repo project, so its subprocess needs the
# project cwd and HOME for uv's cache, unlike the presence-gate drivers above.

_PREFLIGHT_TOKEN = "preflight-shared-token-0123456789"
_PREFLIGHT_CONSUMER_TOKEN = "preflight-consumer-token-0123456789"


def _valid_config_text(tmp_path: pathlib.Path) -> str:
    """The shipped repo config with every /opt/llm path redirected into tmp_path."""
    text = (_REPO_ROOT / "config" / "eventbus.toml").read_text(encoding="utf-8")
    return (
        text.replace("/opt/llm/db", str(tmp_path / "db"))
        .replace("/opt/llm/storage", str(tmp_path / "storage"))
        .replace("/opt/llm/deadletter", str(tmp_path / "deadletter"))
    )


def _write_preflight_driver(tmp_path: pathlib.Path, config_text: str) -> pathlib.Path:
    config_path = tmp_path / "eventbus.toml"
    config_path.write_text(config_text, encoding="utf-8")
    driver_path = tmp_path / "preflight_driver.sh"
    driver_path.write_text(
        "\n".join(
            [
                "set -euo pipefail",
                f'REPO_ROOT="{_REPO_ROOT}"',
                f'DEPLOY_ROOT="{_REPO_ROOT}"',
                f'DEPLOY_SCRIPTS="{_REPO_ROOT / "scripts"}"',
                f'LLMCTL_BIN="{_REPO_ROOT / "deploy" / "dev_ctl.sh"}"',
                "UV_PROD_FLAGS=(--frozen --no-dev)",
                f'source "{_LIBRARY}"',
                f'EVENTBUS_CONFIG_PATH="{config_path}"',
                "preflight_eventbus_tokens",
                'echo "PREFLIGHT_OK"',
                "",
            ]
        ),
        encoding="utf-8",
    )
    return driver_path


def _run_preflight(
    driver_path: pathlib.Path, *, extra_env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    env: dict[str, str] = {
        "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "HOME": os.environ.get("HOME", str(pathlib.Path.home())),
    }
    env.update(extra_env or {})
    return subprocess.run(
        ["bash", str(driver_path)],
        cwd=_REPO_ROOT,
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
        check=False,
    )


def test_preflight_valid_config_builds_token_map(tmp_path: pathlib.Path) -> None:
    driver = _write_preflight_driver(tmp_path, _valid_config_text(tmp_path))
    result = _run_preflight(driver, extra_env={_SHARED_TOKEN: _PREFLIGHT_TOKEN})
    assert result.returncode == 0
    assert result.stdout.strip().endswith("PREFLIGHT_OK")


def test_preflight_consumer_token_without_authorization_aborts(
    tmp_path: pathlib.Path,
) -> None:
    config = _valid_config_text(tmp_path).replace(
        'consumer_token = ""', f'consumer_token = "{_PREFLIGHT_CONSUMER_TOKEN}"'
    )
    driver = _write_preflight_driver(tmp_path, config)
    result = _run_preflight(driver, extra_env={_SHARED_TOKEN: _PREFLIGHT_TOKEN})
    assert result.returncode == 1
    assert "[FATAL] Event Bus token-map preflight failed" in result.stderr
    assert "consumer_authorization" in result.stderr
    assert "PREFLIGHT_OK" not in result.stdout
    # Raw token values are never logged.
    assert _PREFLIGHT_TOKEN not in result.stderr
    assert _PREFLIGHT_CONSUMER_TOKEN not in result.stderr


def test_preflight_unknown_key_aborts(tmp_path: pathlib.Path) -> None:
    config = _valid_config_text(tmp_path) + 'offsets_dir = "/opt/llm/offsets"\n'
    driver = _write_preflight_driver(tmp_path, config)
    result = _run_preflight(driver, extra_env={_SHARED_TOKEN: _PREFLIGHT_TOKEN})
    assert result.returncode == 1
    assert "[FATAL] Event Bus token-map preflight failed" in result.stderr
    assert "unknown key" in result.stderr
    assert "PREFLIGHT_OK" not in result.stdout


def test_preflight_missing_token_is_caught_by_presence_gate_first(
    tmp_path: pathlib.Path,
) -> None:
    # setup_services.sh runs require_env_vars before the preflight; a driver that
    # mirrors that order must abort in the presence gate, not in the preflight.
    config_path = tmp_path / "eventbus.toml"
    config_path.write_text(_valid_config_text(tmp_path), encoding="utf-8")
    driver_path = tmp_path / "preflight_driver.sh"
    driver_path.write_text(
        "\n".join(
            [
                "set -euo pipefail",
                f'REPO_ROOT="{_REPO_ROOT}"',
                f'DEPLOY_ROOT="{_REPO_ROOT}"',
                f'DEPLOY_SCRIPTS="{_REPO_ROOT / "scripts"}"',
                f'LLMCTL_BIN="{_REPO_ROOT / "deploy" / "dev_ctl.sh"}"',
                "UV_PROD_FLAGS=(--frozen --no-dev)",
                f'source "{_LIBRARY}"',
                f'EVENTBUS_CONFIG_PATH="{config_path}"',
                'require_env_vars "Event Bus" "bash deploy/setup_services.sh" "${EVENTBUS_CONFIG_PATH}"',
                "preflight_eventbus_tokens",
                'echo "PREFLIGHT_OK"',
                "",
            ]
        ),
        encoding="utf-8",
    )
    result = _run_preflight(driver_path)  # EVENTBUS_AUTH_TOKEN deliberately unset
    assert result.returncode == 1
    assert _SHARED_TOKEN in result.stderr  # named by require_env_vars
    assert "token-map preflight" not in result.stderr
    assert "PREFLIGHT_OK" not in result.stdout


def test_preflight_accepts_per_consumer_tokens(tmp_path: pathlib.Path) -> None:
    config_text = _valid_config_text(tmp_path) + (
        'consumer_tokens = { "svc-a" = "preflight-svc-a", "svc-b" = "preflight-svc-b" }\n'
        'consumer_authorization = { "svc-a" = ["t"], "svc-b" = ["t"] }\n'
    )

    driver = _write_preflight_driver(tmp_path, config_text)
    result = _run_preflight(driver, extra_env={_SHARED_TOKEN: _PREFLIGHT_TOKEN})

    assert result.returncode == 0, result.stderr
    assert "PREFLIGHT_OK" in result.stdout
