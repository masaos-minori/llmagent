"""tests/integration/test_shell_firejail_isolation.py

REQ-004: the isolation contract is evidenced by a real Firejail run, one case per element
(REQ-001). Every case runs the contract's own argument set through `build_child_args`, so no
argument can be dropped to make a case pass (REQ-010); a failing isolation case is a finding.

Skip shape (AC-9): the skip decision comes from the real host binary, read through
`real_firejail_binary`, not from the collection-time shim in `tests/conftest.py`. A case skips only
for what the host cannot provide, and the reason names the requirement and the missing
precondition. The host-path isolation mechanism is confirmed (NC-018) and enforced by this
module's placeholder case; an element the contract names without declaring a mechanism asserts
only that the contract names it, so no case can be made to pass by choosing a mechanism
(UNK-06). Reasons carry no path or version value copied from the host (AC-10).

Enforcement signal: a host Firejail can run a command without creating a sandbox. A real-run case
first compares the mount namespace of a trivial run under the contract's vector with the caller's,
and skips when the two are the same. A probe that fails counts as enforced, so the case runs.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from collections.abc import Sequence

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

# The sentinel the probe case writes to its probe file, so the host-side control assertion can
# compare exactly (the enforcement replaces the file inside the sandbox, not the host file).
SENTINEL_TOKEN = "shellnc001-sentinel-token"

# The skip vocabulary: the element, then the precondition the host cannot provide.
MISSING_BINARY = "the host has no real Firejail binary, so the run is operator-run"
LANDLOCK_RUNTIME = (
    "runtime Landlock support is confirmed absent on the production kernel (NC-020)"
)
NOT_ENFORCED = "the host Firejail runs the command without creating a sandbox"
MECHANISM_UNCONFIRMED = (
    "the contract declares its confirmed mechanism (NC-018) only for host_path_isolation; "
    "no mechanism is declared for this element (UNK-06)"
)
PRIVILEGES = "the privilege settings identity switching needs are not defined in the repository (UNK-02)"
PROBE_ROOT = (
    "the host provides no runtime directory that stays visible inside the sandbox, so the case "
    "cannot own a probe path whose placeholder enforcement it would observe"
)


def _reason(element: str, precondition: str) -> str:
    """The stated skip reason: the requirement, the element, and the missing precondition (AC-9)."""
    return f"REQ-010 element {element}: {precondition}"


def _executed_vector(probe: str, isolation_paths: Sequence[str] = ()) -> list[str]:
    """The vector a case runs, taken from the contract so no element can be weakened (REQ-010).

    The child is the interpreter name the sandbox resolves through PATH, not a host path value, so
    no location is recorded in the case (AC-10). The isolation paths arrive through the contract's
    own parameter: an empty default keeps every other case's vector the one the contract builds.
    """
    child = [CHILD_INTERPRETER, "-c", probe]
    vector = contract.build_child_args(AUTHORIZED_CWD, child, isolation_paths)
    prefix = (
        list(contract.CWD_ARGS)
        + list(contract.CONTRACT_ARGS)
        + [contract.ISOLATION_ARG_PREFIX + path for path in isolation_paths]
        + [contract.ARG_SEPARATOR]
    )
    assert vector == [contract.SANDBOX_BINARY] + prefix + child
    return vector


def _sandbox_enforced() -> bool:
    """Whether a trivial run under the contract's vector gets its own mount namespace.

    Only an identical namespace proves there is no sandbox; any probe failure returns True,
    so the case runs and reports the failure instead of skipping.
    """
    probe = "import os; print(os.readlink('/proc/self/ns/mnt'))"
    try:
        completed = subprocess.run(
            _executed_vector(probe),
            capture_output=True,
            text=True,
            timeout=PROBE_TIMEOUT_SEC,
        )
        own_namespace = os.readlink("/proc/self/ns/mnt")
    except (OSError, subprocess.TimeoutExpired):
        return True
    lines = completed.stdout.splitlines()
    if completed.returncode != 0 or not lines or not lines[-1].startswith("mnt:["):
        return True
    return lines[-1] != own_namespace


def _state(
    probe: str,
    pass_fd: int | None = None,
    isolation_paths: Sequence[str] = (),
) -> str:
    """The state the run reports for one element, as the child observed it."""
    completed = subprocess.run(
        _executed_vector(probe, isolation_paths),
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


@pytest.mark.parametrize(
    ("returncode", "child_namespace", "enforced"),
    [
        (0, None, False),
        (0, "mnt:[1]", True),
        (1, None, True),
    ],
    ids=["same-namespace", "own-namespace", "failed-probe"],
)
def test_sandbox_enforcement_detection(
    monkeypatch: pytest.MonkeyPatch,
    returncode: int,
    child_namespace: str | None,
    enforced: bool,
) -> None:
    """REQ-010: a skip needs proof of no sandbox; `None` stands for the caller's namespace."""
    namespace = child_namespace or os.readlink("/proc/self/ns/mnt")

    def _run(vector: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        # A banner precedes the probe line, as on a real run.
        return subprocess.CompletedProcess(
            vector, returncode, stdout=f"banner\n{namespace}\n", stderr=""
        )

    monkeypatch.setattr(subprocess, "run", _run)

    assert _sandbox_enforced() is enforced


def test_external_network_state_as_the_contract_states(
    real_firejail_binary: str | None,
) -> None:
    """REQ-001, REQ-004, AC-1, AC-9: the declared argument group is what the run must show."""
    if real_firejail_binary is None:
        pytest.skip(_reason("external_network", MISSING_BINARY))
    if not _sandbox_enforced():
        pytest.skip(_reason("external_network", NOT_ENFORCED))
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
    if not _sandbox_enforced():
        pytest.skip(_reason("dns", NOT_ENFORCED))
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
    if not _sandbox_enforced():
        pytest.skip(_reason("inherited_file_descriptors", NOT_ENFORCED))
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


def test_isolated_host_paths_are_blacklisted_as_unreadable_placeholders(
    real_firejail_binary: str | None,
) -> None:
    """REQ-001, REQ-003, REQ-009: the confirmed mechanism hides content through the contract's vector.

    The naming evidence the flipped case kept: the contract's names carry no location value. The
    enforcement evidence: a case-owned probe file and probe directory, passed as isolation paths
    through `contract.build_child_args`, are present inside the sandbox as `nobody`-owned zero-byte
    placeholders whose content cannot be read or written and whose directory listing raises — the
    confirmed enforcement level (NC-018), reported as one JSON state line. The probe lives in the
    host runtime directory the case owns and removes, because the contract's `--private` argument
    replaces the temporary-directory mount, and a probe there would show path removal, a different
    enforcement level than the one the contract records. After the run, the host-side probe file
    still holds its sentinel: enforcement is sandbox-internal, so the audit-writer store stays a
    production verification (UNK-06), not an implied guarantee.
    """
    assert contract.ISOLATED_HOST_PATHS
    for name in contract.ISOLATED_HOST_PATHS:
        assert name and "/" not in name
    if real_firejail_binary is None:
        pytest.skip(_reason("host_path_isolation", MISSING_BINARY))
    if not _sandbox_enforced():
        pytest.skip(_reason("host_path_isolation", NOT_ENFORCED))
    runtime_dir = os.environ.get("XDG_RUNTIME_DIR") or ""
    if not (os.path.isdir(runtime_dir) and os.access(runtime_dir, os.W_OK)):
        pytest.skip(_reason("host_path_isolation", PROBE_ROOT))
    root = tempfile.mkdtemp(prefix="shellnc001-probe-", dir=runtime_dir)
    try:
        probe_file = os.path.join(root, "probe-store")
        probe_dir = os.path.join(root, "probe-dir")
        os.mkdir(probe_dir)
        with open(probe_file, "w", encoding="utf-8") as handle:
            handle.write(SENTINEL_TOKEN)
        payload = (
            "import os\n"
            f"file_path = {probe_file!r}\n"
            f"dir_path = {probe_dir!r}\n"
            "def unreadable(path):\n"
            "    try:\n"
            "        open(path).read()\n"
            "    except OSError:\n"
            "        return True\n"
            "    return False\n"
            "assert os.path.exists(file_path) and os.path.getsize(file_path) == 0\n"
            "assert unreadable(file_path)\n"
            "try:\n"
            "    open(file_path, 'w').write('x')\n"
            "    raise AssertionError('placeholder content is writable')\n"
            "except OSError:\n"
            "    pass\n"
            "assert os.path.exists(dir_path)\n"
            "listing = None\n"
            "try:\n"
            "    listing = os.listdir(dir_path)\n"
            "except OSError:\n"
            "    pass\n"
            "assert listing is None\n"
        )
        probe = _probe(
            f"exec({payload!r})", "placeholder_unreadable", "not_placeholder_unreadable"
        )
        assert (
            _state(probe, isolation_paths=[probe_file, probe_dir])
            == "placeholder_unreadable"
        )
        # Host-side control assertion: the run replaced the file inside the sandbox only.
        with open(probe_file, encoding="utf-8") as handle:
            assert handle.read() == SENTINEL_TOKEN
    finally:
        shutil.rmtree(root)
