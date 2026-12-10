"""tests/mcp_servers/shell/test_shell_sandbox_contract.py

Tests for the declared Firejail isolation contract (plan row 4, REQ-001, REQ-002) and the
startup validation that reads it (plan row 5): the contract names every element the plan
requires, the argument set keeps the authorized working directory visible, and the option
support and version policy are reported as posture states.

Data-only cases, so the assertions hold without a Firejail binary on the host; the real-binary
evidence is plan row 16. No host path, version value, or credential appears here (AC-10), and no
case asserts a mechanism the host cannot run (UNK-06, which depends on UNK-04).
"""

from __future__ import annotations

import pytest
from mcp_servers.shell import shell_sandbox_contract as contract
from mcp_servers.shell import shell_service_static_helpers as startup
from shared.security.result_dto import (
    REASON_OK,
    REASON_SANDBOX_OPTION_UNSUPPORTED,
    REASON_SANDBOX_VERSION_BELOW_POLICY,
    SecurityCheckResult,
    SecurityCheckStatus,
)

# The elements the plan requires (REQ-001), stated as the plan lists them so each case asserts
# that the contract names the element instead of repeating the contract's own set back.
PLAN_REQUIRED_ELEMENTS: tuple[str, ...] = (
    "read_only_root",
    "authorized_cwd_writable",
    "external_network",
    "loopback",
    "dns",
    "unix_socket",
    "inherited_file_descriptors",
    "execution_identity",
)

BACKEND = "firejail"
# The authorized working directory as the case names it. No path value appears here (AC-10); the
# value is the directory the runner passes to the child, not a location on the host.
AUTHORIZED_CWD = "authorized-cwd"
COMMAND = ["printf", "ok"]


def _check(results: list[SecurityCheckResult], check_id: str) -> SecurityCheckResult:
    """The result the startup validation produced for one check id."""
    return next(result for result in results if result.check_id == check_id)


def _segments(segments: tuple[int, ...]) -> str:
    """A dotted value built from numeric segments, so the case states no version text (AC-10)."""
    return ".".join(str(part) for part in segments)


@pytest.mark.parametrize("element", PLAN_REQUIRED_ELEMENTS)
def test_contract_names_each_element_the_plan_requires(element: str) -> None:
    """REQ-001: one case per required element, so a coverage report shows which one has none."""
    assert element in contract.REQUIRED_ISOLATION_ELEMENTS


def test_read_only_root_group_cannot_apply_to_the_authorized_cwd() -> None:
    """REQ-001, AC-1: the two groups are disjoint, so nothing can make the CWD read-only.

    The contract states the read-only root through `CONTRACT_ARGS` and the working-directory
    rule through `CWD_ARGS`, so a case that passes only by removing the CWD argument cannot
    exist here: no argument that enforces the read-only root can also carry the CWD rule.
    """
    assert not set(contract.CONTRACT_ARGS) & set(contract.CWD_ARGS)
    assert "authorized_cwd_writable" in contract.REQUIRED_ISOLATION_ELEMENTS


def test_argument_set_is_the_contract_for_the_authorized_cwd() -> None:
    """REQ-001, AC-1: the returned vector is the contract's own groups, in the declared order."""
    args = contract.build_child_args(AUTHORIZED_CWD, COMMAND)

    cwd_group = args[1 : 1 + len(contract.CWD_ARGS)]
    rest = args[1 + len(contract.CWD_ARGS) :]
    assert args[0] == contract.SANDBOX_BINARY
    assert tuple(cwd_group) == contract.CWD_ARGS
    assert rest[: len(contract.CONTRACT_ARGS)] == list(contract.CONTRACT_ARGS)
    assert rest[len(contract.CONTRACT_ARGS)] == contract.ARG_SEPARATOR
    # No isolation argument is dropped and the command is carried unchanged after the separator.
    assert rest[len(contract.CONTRACT_ARGS) + 1 :] == COMMAND


def test_blacklist_group_carries_one_entry_per_supplied_path() -> None:
    """REQ-009, AC-10: the builder emits one prefix entry per supplied relative name, in place.

    The supplied names are case-owned relative names, never a deployed path (AC-10). The same
    case pins that a caller passing no isolation paths gets today's vector unchanged (REQ-010).
    """
    supplied = ["probe-store", "probe-dir/nested"]
    args = contract.build_child_args(AUTHORIZED_CWD, COMMAND, isolation_paths=supplied)

    cwd_group_end = 1 + len(contract.CWD_ARGS)
    contract_group_end = cwd_group_end + len(contract.CONTRACT_ARGS)
    assert args[0] == contract.SANDBOX_BINARY
    assert tuple(args[1:cwd_group_end]) == contract.CWD_ARGS
    assert args[cwd_group_end:contract_group_end] == list(contract.CONTRACT_ARGS)
    isolation_group = args[contract_group_end : -1 - len(COMMAND)]
    assert isolation_group == [
        contract.ISOLATION_ARG_PREFIX + name for name in supplied
    ]
    assert args[-1 - len(COMMAND)] == contract.ARG_SEPARATOR
    assert args[-len(COMMAND) :] == COMMAND

    # The shape rule is asserted on the argument form itself: the prefix carries no `/` and
    # starts with `--`, and no entry names an absolute path (AC-10).
    assert contract.ISOLATION_ARG_PREFIX.startswith("--")
    assert "/" not in contract.ISOLATION_ARG_PREFIX
    for entry in isolation_group:
        assert entry.startswith(contract.ISOLATION_ARG_PREFIX)
        assert not entry[len(contract.ISOLATION_ARG_PREFIX) :].startswith("/")

    # A caller passing nothing (explicit default or omitted) keeps the two-argument vector,
    # element-for-element, with the separator directly after the contract arguments (REQ-010).
    no_paths = contract.build_child_args(AUTHORIZED_CWD, COMMAND)
    assert (
        contract.build_child_args(AUTHORIZED_CWD, COMMAND, isolation_paths=())
        == no_paths
    )
    assert no_paths[contract_group_end] == contract.ARG_SEPARATOR
    assert no_paths[-1 - len(COMMAND)] == contract.ARG_SEPARATOR


def test_option_support_case_reports_the_state_for_a_missing_option() -> None:
    """REQ-002, AC-3: a backend seen to lack a required option is a posture failure at startup.

    The state comes from the startup validation, not from a runtime degradation: the emitter
    decides it before the bind, so this case asserts the posture result alone.
    """
    observed = {option for option in contract.REQUIRED_OPTIONS if option != "--private"}
    result = _check(
        startup.validate_sandbox_contract(BACKEND, observed_options=observed),
        startup.CHECK_ID_SANDBOX_OPTION_SUPPORT,
    )
    assert result.status is SecurityCheckStatus.FAILED
    assert result.reason_code == REASON_SANDBOX_OPTION_UNSUPPORTED

    complete = _check(
        startup.validate_sandbox_contract(
            BACKEND, observed_options=contract.REQUIRED_OPTIONS
        ),
        startup.CHECK_ID_SANDBOX_OPTION_SUPPORT,
    )
    assert complete.status is SecurityCheckStatus.OK
    assert complete.reason_code == REASON_OK


def test_version_policy_case_asserts_no_declared_value_and_the_state_below_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-002, AC-10: the policy declares no value, and the comparison reports the state code.

    `UNK-01` is confirmed: no version policy applies, which is why the policy carries no value,
    so an unobserved policy cannot be satisfied by any host version. The comparison is
    asserted with the numeric segments the case supplies for it, not a host version, so the
    assertion names the state and never a version value.
    """
    assert contract.MIN_SUPPORTED_VERSION is None
    assert (
        _check(
            startup.validate_sandbox_contract(
                BACKEND, observed_version=_segments((1, 1))
            ),
            startup.CHECK_ID_SANDBOX_VERSION_POLICY,
        ).status
        is SecurityCheckStatus.NOT_APPLICABLE
    )

    monkeypatch.setattr(startup, "MIN_SUPPORTED_VERSION", _segments((2, 0)))
    failing = _check(
        startup.validate_sandbox_contract(BACKEND, observed_version=_segments((1, 9))),
        startup.CHECK_ID_SANDBOX_VERSION_POLICY,
    )
    assert failing.status is SecurityCheckStatus.FAILED
    assert failing.reason_code == REASON_SANDBOX_VERSION_BELOW_POLICY


def test_isolated_host_paths_are_names_without_a_deployed_path() -> None:
    """REQ-002, AC-10: the set names what must stay invisible and carries no location value."""
    assert contract.ISOLATED_HOST_PATHS
    for name in contract.ISOLATED_HOST_PATHS:
        assert name
        assert not name.startswith("/")
        assert "/" not in name
