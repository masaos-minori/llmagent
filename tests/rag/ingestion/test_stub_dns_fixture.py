"""tests/rag/ingestion/test_stub_dns_fixture.py

Characterization pins for the shared stub_dns fixture in tests/conftest.py:
the call record fills when the resolver runs, stays empty when it does not,
and is fresh per test.

The pins exercise the fixture contract through the loop resolver directly, not
through a crawler module, so a crawler bug cannot look like a fixture bug.
"""

from __future__ import annotations

import asyncio

import pytest

pytestmark = pytest.mark.characterization


async def test_resolver_call_fills_the_record(stub_dns) -> None:
    """A resolver call records the host; a map miss answers nothing (fail closed)."""

    answer = await asyncio.get_event_loop().getaddrinfo("example.test", 80)
    assert answer == []
    assert "example.test" in stub_dns.calls


async def test_map_hit_is_also_recorded(stub_dns) -> None:
    """A map hit answers from the map and still lands in the record."""

    stub_dns.dns["example.test"] = ["127.0.0.1"]
    answer = await asyncio.get_event_loop().getaddrinfo("example.test", 80)
    assert [entry[-1][0] for entry in answer] == ["127.0.0.1"]
    assert "example.test" in stub_dns.calls


def test_record_stays_empty_without_a_resolution(stub_dns) -> None:
    """A test that never resolves keeps an empty record."""

    assert stub_dns.calls == []


async def test_record_is_fresh_per_test(stub_dns) -> None:
    """The function-scoped fixture starts each test with an empty record."""

    assert stub_dns.calls == []
