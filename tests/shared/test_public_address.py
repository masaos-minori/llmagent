"""tests/shared/test_public_address.py

The shared public-address rule refuses IPv6 site-local space.

Source: issues/done/20261226-010725_ssrfsite001_refuse-ipv6-site-local.md (REQ-001).
"""

from __future__ import annotations

import pytest
from shared.public_address import is_public_address

pytestmark = pytest.mark.contract


@pytest.mark.parametrize(
    "address",
    ["fec0::", "fec0::1", "fec0::1%eth0", "feff::1", "feff:ffff:ffff:ffff::1"],
)
def test_a_site_local_address_is_not_public(address: str) -> None:
    assert is_public_address(address) is False


@pytest.mark.parametrize("address", ["2606:4700:4700::1111", "93.184.216.34"])
def test_a_global_address_stays_public(address: str) -> None:
    assert is_public_address(address) is True
