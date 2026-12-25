#!/usr/bin/env python3
"""scripts/shared/public_address.py — The one definition of a public (global unicast) address.

Dependency direction: shared.public_address → (stdlib only, leaf module)
Import from here:  from shared.public_address import is_public_address
"""

from __future__ import annotations

import ipaddress


def strip_scope(address: str) -> str:
    """Return `address` without an IPv6 zone suffix such as `%eth0`."""
    return address.split("%", 1)[0]


def is_public_address(address: str) -> bool:
    """Return True only for a global unicast address.

    An IPv4-mapped IPv6 address is judged as the IPv4 address it wraps. An
    unparseable value is not public.
    """
    try:
        parsed = ipaddress.ip_address(strip_scope(address))
    except ValueError:
        return False
    if isinstance(parsed, ipaddress.IPv6Address) and parsed.ipv4_mapped is not None:
        parsed = parsed.ipv4_mapped
    return bool(
        parsed.is_global
        and not parsed.is_private
        and not parsed.is_loopback
        and not parsed.is_link_local
        and not parsed.is_reserved
        and not parsed.is_multicast
        and not parsed.is_unspecified
        # `is_global` accepts the deprecated site-local range fec0::/10 (RFC 3879).
        and not (isinstance(parsed, ipaddress.IPv6Address) and parsed.is_site_local)
    )
