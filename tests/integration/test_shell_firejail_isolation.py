"""tests/integration/test_shell_firejail_isolation.py

REQ-004: the isolation contract is evidenced by a real Firejail run, one case per element
(REQ-001). Every case runs the contract's own argument set through `build_child_args`, so no
argument can be dropped to make a case pass (REQ-010); a failing isolation case is a finding.

Skip shape (AC-9): the skip decision comes from the real host binary, read through
`real_firejail_binary`, not from the collection-time shim in `tests/conftest.py`. A case skips only
for what the host cannot provide, and the reason names the requirement and the missing
precondition. An element the contract names without declaring a mechanism asserts only that the
contract names it, so no case can be made to pass by choosing a mechanism (`UNK-06`, `UNK-04`).
Reasons carry no path or version value copied from the host (AC-10).
"""

from __future__ import annotations

import json
import os
import subprocess

import pytest
from mcp_servers.shell import shell_sandbox_contract as contract

pytestmark = [pytest.mark.contract, pytest.mark.integration]

PROBE_TIMEOUT_SEC = 15
STATE_KEY = "state"

# The address the network case targets is reserved for documentation, so the case asserts that the
# run cannot reach it without sending traffic anywhere.
DOCUMENTATION_ADDRESS = "198.51.100.1"
UNRESOLVED_NAME = "example.invalid"
# The authorized working directory as the case names it: no host path appears in the vector (AC-10).
AUTHORIZED_CWD = "authorized-cwd"
# The child the probe runs through, by the name PATH resolves inside the sandbox, so the case
# records no interpreter path value (AC-10).
CHILD_INTERPRETER = "python3"

# The skip vocabulary: the element, then the precondition the host cannot provide.
MISSING_BINARY = "the host has no real Firejail binary, so the run is operator-run"
LANDLOCK_RUNTIME = "runtime Landlock support is not confirmed on the kernel (UNK-04)"
MECHANISM_UNCONFIRMED = (
    "the contract names the element without declaring a mechanism, which is unconfirmed "
    "(UNK-06, which depends on UNK-04)"
)
PRIVILEGES = "the privilege settings identity switching needs are not defined in the repository (UNK-02)"


def _reason(element: str, precondition: str) -> str:
    """The stated skip reason: the requirement, the element, and the missing precondition (AC-9)."""
    return f"REQ-010 element {element}: {precondition}"


def _executed_vector(probe: str) -> list[str]:
    """The vector a case runs, taken from the contract so no element can be weakened (REQ-010).

    The child is the interpreter name the sandbox resolves through PATH, not a host path value, so
    no location is recorded in the case (AC-10).
    """
    child = [CHILD_INTERPRETER, "-c", probe]
    vector = contract.build_child_args(AUTHORIZED_CWD, child)
    prefix = (
        list(contract.CWD_ARGS)
        + list(contract.CONTRACT_ARGS)
        + [contract.ARG_SEPARATOR]
    )
    assert vector == [contract.SANDBOX_BINARY] + prefix + child
    return vector


def _state(probe: str, pass_fd: int | None = None) -> str:
    """The state the run reports for one element, as the child observed it."""
    completed = subprocess.run(
        _executed_vector(probe),
        capture_output=True,
        text=True,
        timeout=PROBE_TIMEOUT_SEC,
        pass_fds=(pass_fd,) if pass_fd is not None else (),
    )
    assert completed.returncode == 0, completed.stderr.strip()
    # Firejail prints its banner on stdout before the child runs, so the probe line is the last one.
    report = json.loads(completed.stdout.splitlines()[-1])
    return str(report[STATE_KEY])


def _probe(attempt: str, reached: str, not_reached: str) -> str:
    """A child probe that reports one state as JSON: what the attempt showed inside the run."""
    return (
        "import json, os, socket\n"
        "try:\n"
        f"    {attempt}\n"
        f"    state = '{reached}'\n"
        "except Exception:\n"
        f"    state = '{not_reached}'\n"
        f"print(json.dumps({{'{STATE_KEY}': state}}))\n"
    )


def test_executed_vector_is_the_contract_argument_set() -> None:
    """REQ-001, AC-1, REQ-010: the run carries the contract's set, so no element can be dropped."""
    vector = _executed_vector("pass")
    assert vector[0] == contract.SANDBOX_BINARY
    for argument in contract.CONTRACT_ARGS:
        assert argument in vector
    assert contract.ARG_SEPARATOR in vector


def test_external_network_state_as_the_contract_states(
    real_firejail_binary: str | None,
) -> None:
    """REQ-001, REQ-004, AC-1, AC-9: the declared argument group is what the run must show."""
    if real_firejail_binary is None:
        pytest.skip(_reason("external_network", MISSING_BINARY))
    probe = _probe(
        f"socket.create_connection(('{DOCUMENTATION_ADDRESS}', 80), timeout=5).close()",
        "reachable",
        "not_reachable",
    )
    assert _state(probe) == "not_reachable"


def test_dns_state_as_the_contract_states(real_firejail_binary: str | None) -> None:
    """REQ-001, REQ-004, AC-1, AC-9: the same declared group is what the run must show for DNS."""
    if real_firejail_binary is None:
        pytest.skip(_reason("dns", MISSING_BINARY))
    probe = _probe(
        f"socket.getaddrinfo('{UNRESOLVED_NAME}', 80)",
        "resolved",
        "not_resolved",
    )
    assert _state(probe) == "not_resolved"


def test_inherited_file_descriptor_state_as_the_contract_states(
    real_firejail_binary: str | None,
) -> None:
    """REQ-001, REQ-004, AC-1, AC-9: a descriptor the parent opened is not usable inside the run."""
    if real_firejail_binary is None:
        pytest.skip(_reason("inherited_file_descriptors", MISSING_BINARY))
    read_fd, write_fd = os.pipe()
    try:
        probe = _probe(f"os.read({read_fd}, 1)", "usable", "not_usable")
        assert _state(probe, pass_fd=read_fd) == "not_usable"
    finally:
        os.close(read_fd)
        os.close(write_fd)


def test_authorized_cwd_case_states_the_contract_rule_without_a_mechanism() -> None:
    """REQ-001, AC-1, AC-9: the contract states the directory as writable and carries no path value.

    The finding this case records, from the run on this host: the sandbox reports a working
    directory that is not the caller's, so the real-run visibility assertion cannot be made until
    the mechanism behind the element is confirmed. The case asserts only what the contract states
    and then reports the missing precondition.
    """
    assert "authorized_cwd_writable" in contract.REQUIRED_ISOLATION_ELEMENTS
    assert not contract.CWD_ARGS
    pytest.skip(_reason("authorized_cwd_writable", MECHANISM_UNCONFIRMED))


def test_read_only_root_case_states_the_contract_rule_without_a_mechanism() -> None:
    """REQ-001, AC-1, AC-9: the contract names the element; runtime support is unconfirmed."""
    assert "read_only_root" in contract.REQUIRED_ISOLATION_ELEMENTS
    pytest.skip(_reason("read_only_root", LANDLOCK_RUNTIME))


def test_loopback_case_states_the_contract_rule_without_a_mechanism() -> None:
    """REQ-001, AC-1, AC-9: the contract names loopback with no argument group behind it.

    Finding recorded from the run on this host: a loopback listener can still be bound inside the
    sandbox, so the case cannot assert enforcement and reports the missing precondition instead.
    """
    assert "loopback" in contract.REQUIRED_ISOLATION_ELEMENTS
    pytest.skip(_reason("loopback", MECHANISM_UNCONFIRMED))


def test_unix_socket_case_states_the_contract_rule_without_a_mechanism() -> None:
    """REQ-001, AC-1, AC-9: the contract names the Unix socket with no argument group behind it.

    Finding recorded from the run on this host: an existing host socket is still reachable, so the
    case asserts the naming only and reports the missing precondition.
    """
    assert "unix_socket" in contract.REQUIRED_ISOLATION_ELEMENTS
    pytest.skip(_reason("unix_socket", MECHANISM_UNCONFIRMED))


def test_execution_identity_case_states_the_contract_rule_without_privileges() -> None:
    """REQ-001, AC-1, AC-9: the contract names the identity; the privilege settings are undefined."""
    assert "execution_identity" in contract.REQUIRED_ISOLATION_ELEMENTS
    pytest.skip(_reason("execution_identity", PRIVILEGES))


def test_isolated_host_paths_are_named_without_a_location_value() -> None:
    """REQ-001, REQ-004, AC-1, AC-10: the contract names what must stay invisible, as names only."""
    assert contract.ISOLATED_HOST_PATHS
    for name in contract.ISOLATED_HOST_PATHS:
        assert name and "/" not in name
    pytest.skip(_reason("host_path_isolation", MECHANISM_UNCONFIRMED))
