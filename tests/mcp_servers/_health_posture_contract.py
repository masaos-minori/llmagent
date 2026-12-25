"""tests/mcp_servers/_health_posture_contract.py

Shared posture contract assertions for the `tests/mcp_servers/**/test_*_health_posture.py`
drivers. Each driver passes its own server handle, fixtures, and pinned values to these
helpers, so every driver keeps asserting its own server's contract. Drivers keep their
server-specific setup, constants, and test names; only the shared assertion tails live
here.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from shared.security.posture_contract import SECURITY_CONTRACT_VERSION, SecurityPosture

_FINGERPRINT_RE = re.compile(r"\A[0-9a-f]{64}\Z")


def security_block(client: TestClient) -> dict[str, Any]:
    """Return the `security` block of a real /health response body."""
    body: dict[str, Any] = client.get("/health").json()
    block = body["security"]
    assert isinstance(block, dict)
    return block


def failed_check_reasons(posture: SecurityPosture) -> dict[str, str]:
    """Return the failed check ids mapped to their reason codes."""
    return {
        check.check_id: check.reason_code
        for check in posture.checks
        if check.status.value == "failed"
    }


def assert_posture_validated_and_ready(posture: SecurityPosture) -> None:
    """The shipped-config posture is validated and ready (shipped-config family)."""
    assert posture.validated is True
    assert posture.ready is True


def assert_health_block_carries_contract(
    client: TestClient, *, server_key: str
) -> None:
    """The /health security block names this server and the pinned contract version."""
    block = security_block(client)
    assert block["server_key"] == server_key
    assert block["contract_version"] == SECURITY_CONTRACT_VERSION
    assert block["validated"] is True


def assert_block_carries_no_config_values(
    client: TestClient, forbidden: Sequence[str]
) -> None:
    """The published security block leaks none of the driver's config values."""
    text = json.dumps(security_block(client), ensure_ascii=False)
    assert all(value not in text for value in forbidden if value)


def assert_posture_unvalidated_with_failed_check(
    posture: SecurityPosture,
    *,
    check_id: str,
    reason_code: str | None = None,
) -> None:
    """An unvalidated posture whose failed checks carry this check (and reason, when given)."""
    assert posture.validated is False
    failed = failed_check_reasons(posture)
    assert check_id in failed
    if reason_code is not None:
        assert failed[check_id] == reason_code


def assert_failed_check_reason(
    posture: SecurityPosture, *, check_id: str, reason_code: str
) -> None:
    """The posture carries this failed check with exactly this reason code."""
    failed = failed_check_reasons(posture)
    assert check_id in failed
    assert failed[check_id] == reason_code


def assert_warning_check_keeps_validated(
    posture: SecurityPosture, *, check_id: str
) -> None:
    """The check is a WARNING and the posture stays validated (empty-credential family)."""
    assert posture.validated is True
    statuses = {check.check_id: check.status.value for check in posture.checks}
    assert statuses[check_id] == "warning"


def assert_bind_gate_allows(enforce: Callable[[], object]) -> None:
    """The bind gate accepts the current posture (validated-bind family)."""
    assert enforce() is None


def assert_gate_refuses_bind(
    enforce: Callable[[], object],
    records: Sequence[logging.LogRecord],
    *,
    expected: Sequence[str],
    forbidden: Sequence[str] = (),
    refusal_scope: bool = False,
    pin_refusal: bool = True,
) -> None:
    """The bind gate exits 1 and logs the expected reason codes (refusing-to-bind family).

    ``refusal_scope`` checks the needles inside the first gate-refusal line only, as the
    file, mdq, and web_search drivers pin; otherwise the whole captured log is the
    haystack. ``pin_refusal`` keeps an explicit "refusing to bind" assertion when the
    driver pinned one beyond the scope filter.
    """
    with pytest.raises(SystemExit) as excinfo:
        enforce()
    assert excinfo.value.code == 1
    messages = [record.getMessage() for record in records]
    if refusal_scope:
        gate_lines = [message for message in messages if "refusing to bind" in message]
        assert gate_lines, "the gate did not log a refusal"
        for needle in expected:
            assert needle in gate_lines[0]
        for value in forbidden:
            assert all(value not in line for line in gate_lines)
    else:
        message = "\n".join(messages)
        for needle in expected:
            assert needle in message
        for value in forbidden:
            assert value not in message
        if pin_refusal:
            assert "refusing to bind" in message


def assert_health_503_unvalidated(
    response: httpx.Response,
    *,
    expect_dependencies: bool = False,
    expect_status: str | None = None,
) -> None:
    """An unvalidated posture answers /health with 503 (health-503 family)."""
    assert response.status_code == 503
    body: dict[str, Any] = response.json()
    if expect_dependencies:
        assert body["dependencies"] == {}
    if expect_status is not None:
        assert body["status"] == expect_status
    assert body["ready"] is False
    assert body["security"]["validated"] is False


def assert_fingerprint_is_64_lowercase_hex(posture: SecurityPosture) -> None:
    """The posture fingerprint is 64 lowercase hex characters."""
    assert _FINGERPRINT_RE.match(posture.fingerprint)


def assert_fingerprint_changes(posture: SecurityPosture, original: str) -> None:
    """A posture rebuilt after a security-setting change carries a new fingerprint."""
    assert posture.fingerprint != original


def assert_view_carries_counts(
    view: Mapping[str, Any], *, count_key: str, expected_count: int
) -> None:
    """The security view carries the pinned count and no list values."""
    assert view[count_key] == expected_count
    assert not any(isinstance(value, list) for value in view.values())
