"""Network policy unit tests for the crawler (ragrem008).

The policy point is :func:`resolve_and_classify`: it resolves a host once and
returns the judged address, and the fetcher pins the connection to that address.
These tests stub name resolution and the transport so no case touches the real
network, and every test address is generated from the classification range the
helper uses, not pasted as an arbitrary literal.
"""

import asyncio
import asyncio.base_events
import ipaddress
import logging
import socket

import httpx
import pytest
import respx
from httpx import Response
from rag.ingestion.crawler_utils import host_is_allowlisted, resolve_and_classify
from rag.ingestion.http_fetcher import Fetched, FetchFailed, HttpFetcher


# Refused test addresses are generated from the classification ranges the helper
# uses (index access, not list(): a range as wide as fc00::/7 cannot be
# expanded). The public pins use addresses that are public under Python's own
# classification, because no refused-range prefix can generate a public address.
def _from_range(network: str, offset: int) -> str:
    return str(ipaddress.ip_network(network)[offset])


PUBLIC_V4 = str(ipaddress.ip_address("93.184.216.34"))
# A second public address, for pins that need two distinct public hosts.
SECOND_PUBLIC_V4 = str(ipaddress.ip_address("8.8.8.8"))
PUBLIC_V6 = str(ipaddress.ip_address("2606:4700:4700::1001"))
ULA = _from_range("fc00::/7", 1)
LOOPBACK = _from_range("127.0.0.0/8", 1)
RFC1918 = _from_range("10.0.0.0/8", 1)
LINK_LOCAL = _from_range("169.254.0.0/16", 1)
METADATA = _from_range("169.254.169.0/24", 4)


@pytest.fixture
def fetch_config():
    """Return the construction keyword arguments for HttpFetcher."""
    return {
        "fetch_retry": 1,
        "fetch_timeout": 5,
        "rag_db_path": "",
        "allowed_private_hosts": (),
        "max_body_bytes": 2097152,
        "skip_external": True,
    }


def _page(text: str) -> str:
    """Return a minimal HTML page."""
    return f"<html><body><h1>{text}</h1></body></html>"


class TestClassificationPolicy:
    """Unit tests for the policy point (REQ-002, AC-1)."""

    @pytest.mark.asyncio
    async def test_public_ipv4_returns_the_judged_address(self, stub_dns):
        """A name resolving only to a public IPv4 address returns that address."""
        stub_dns.dns["pub.test"] = [PUBLIC_V4]
        assert await resolve_and_classify("pub.test", ()) == PUBLIC_V4

    @pytest.mark.asyncio
    async def test_public_ipv6_returns_the_judged_address(self, stub_dns):
        """A name resolving to a public IPv6 address returns that address."""
        stub_dns.dns["pub6.test"] = [PUBLIC_V6]
        assert await resolve_and_classify("pub6.test", ()) == PUBLIC_V6

    @pytest.mark.asyncio
    async def test_ipv6_ula_refused(self, stub_dns):
        """IPv6 ULA (generated from fc00::/7) is refused."""
        stub_dns.dns["ula.test"] = [ULA]
        assert await resolve_and_classify("ula.test", ()) is None

    @pytest.mark.asyncio
    async def test_loopback_refused(self, stub_dns):
        """Loopback is refused (generated from 127.0.0.0/8)."""
        stub_dns.dns["loop.test"] = [LOOPBACK]
        assert await resolve_and_classify("loop.test", ()) is None

    @pytest.mark.asyncio
    async def test_rfc1918_refused(self, stub_dns):
        """RFC1918 is refused (generated from 10.0.0.0/8)."""
        stub_dns.dns["rfc1918.test"] = [RFC1918]
        assert await resolve_and_classify("rfc1918.test", ()) is None

    @pytest.mark.asyncio
    async def test_link_local_and_metadata_refused(self, stub_dns):
        """Link-local and the metadata address inside it are refused."""
        stub_dns.dns["ll.test"] = [LINK_LOCAL]
        assert await resolve_and_classify("ll.test", ()) is None
        stub_dns.dns["meta.test"] = [METADATA]
        assert await resolve_and_classify("meta.test", ()) is None

    @pytest.mark.asyncio
    async def test_allowlisted_private_host_accepted(self, stub_dns):
        """An exactly configured allowlisted host passes through the policy point."""
        stub_dns.dns["internal.test"] = [RFC1918]
        assert await resolve_and_classify("internal.test", {"internal.test"}) == RFC1918

    @pytest.mark.asyncio
    async def test_allowlist_is_exact_membership(self):
        """The allowlist compares entries exactly as configured, no normalization."""
        assert host_is_allowlisted("internal.test", {"internal.test"}) is True
        assert host_is_allowlisted("Internal.Test", {"internal.test"}) is False
        assert host_is_allowlisted("internal.test", set()) is False

    @pytest.mark.asyncio
    async def test_allowlisted_host_with_pin_mismatch_refused(self, stub_dns):
        """A pin mismatch on an allowlisted host is refused (rebinding guard)."""
        stub_dns.dns["internal.test"] = [LOOPBACK]
        assert (
            await resolve_and_classify("internal.test", {"internal.test"}, pin=RFC1918)
            is None
        )

    @pytest.mark.asyncio
    async def test_failed_lookup_refused(self, monkeypatch):
        """A failed lookup returns None (fail closed)."""

        async def failing_getaddrinfo(self, *args, **kwargs):
            raise socket.gaierror("lookup failure")

        monkeypatch.setattr(
            asyncio.base_events.BaseEventLoop, "getaddrinfo", failing_getaddrinfo
        )
        assert await resolve_and_classify("nope.test", ()) is None

    @pytest.mark.asyncio
    async def test_empty_answer_set_refused(self, stub_dns):
        """An empty answer set returns None (fail closed)."""
        stub_dns.dns["empty.test"] = []
        assert await resolve_and_classify("empty.test", ()) is None


class TestFetchPathPolicy:
    """The fetch path applies the policy point before every request (REQ-001, AC-1)."""

    @staticmethod
    def _html(content: str, headers: dict[str, str] | None = None) -> Response:
        return Response(
            200,
            headers={"content-type": "text/html", **(headers or {})},
            content=content.encode(),
        )

    @pytest.mark.asyncio
    async def test_initial_url_with_private_resolution_refused(
        self, fetch_config, stub_dns
    ):
        """The initial URL is refused when its host resolves privately, before any request."""
        stub_dns.dns["example.com"] = [LOOPBACK]
        fetcher = HttpFetcher(**fetch_config)

        with respx.mock:
            route = respx.route(method="GET", path="/start").mock(
                return_value=self._html(_page("Start"))
            )
            async with httpx.AsyncClient() as client:
                result = await fetcher.fetch_html("http://example.com/start", client)

                assert result == FetchFailed()
                assert not route.called

    @pytest.mark.asyncio
    async def test_body_read_error_is_a_logged_fetch_failure(
        self, fetch_config, stub_dns, caplog
    ):
        """A transport error during the body read is contained and names the URL."""
        stub_dns.dns["example.com"] = [PUBLIC_V4]
        fetcher = HttpFetcher(**fetch_config)

        closed: list[bool] = []

        class _Broken(httpx.AsyncByteStream):
            async def __aiter__(self):
                yield b"<html>"
                raise httpx.ReadTimeout("slow")

            async def aclose(self) -> None:
                closed.append(True)

        response = Response(
            200, headers={"content-type": "text/html"}, stream=_Broken()
        )
        with respx.mock:
            respx.route(method="GET", path="/start").mock(return_value=response)
            async with httpx.AsyncClient() as client:
                result = await fetcher.fetch_html("http://example.com/start", client)

        assert result == FetchFailed()
        assert "http://example.com/start" in caplog.text
        assert closed

    @pytest.mark.asyncio
    async def test_same_host_hop_runs_the_address_check(self, fetch_config, stub_dns):
        """AC-1: the same-host bypass is closed; the address check runs for same-host hops too."""
        stub_dns.dns["example.com"] = [RFC1918]
        fetcher = HttpFetcher(**fetch_config)

        async with httpx.AsyncClient() as client:
            # The client is passed for the hop-host parser load the decision point needs
            # (crawlrev001, REQ-004); no request is made here.
            allowed, reason = await fetcher._hop_policy(
                "http://example.com", "http://example.com/landing", client=client
            )
            assert (allowed, reason) == (False, "non-public destination")

            stub_dns.dns["example.com"] = [PUBLIC_V4]
            allowed, reason = await fetcher._hop_policy(
                "http://example.com", "http://example.com/landing", client=client
            )
            assert allowed is True

    @pytest.mark.asyncio
    async def test_same_host_hop_pinned_to_the_judged_address(
        self, fetch_config, stub_dns
    ):
        """A same-host hop is requested on the judged address with Host and TLS server name preserved."""
        stub_dns.dns["example.com"] = [PUBLIC_V4]
        fetcher = HttpFetcher(**fetch_config)

        def redirect(request: httpx.Request) -> Response:
            return Response(
                307,
                headers={"Location": "http://example.com/landing"},
            )

        with respx.mock:
            respx.route(method="GET", path="/start").mock(side_effect=redirect)
            respx.route(method="GET", path="/landing").mock(
                return_value=self._html(_page("Landing"))
            )
            async with httpx.AsyncClient() as client:
                result = await fetcher.fetch_html(
                    "http://example.com/start", client, origin="http://example.com"
                )

                # Pins observe the pinned connection, not the host name (ragrem008).
                assert isinstance(result, Fetched)
                urls = [str(call.request.url) for call in respx.calls]
                assert urls == [
                    f"http://{PUBLIC_V4}/start",
                    f"http://{PUBLIC_V4}/landing",
                ]
                for call in respx.calls:
                    assert call.request.headers["Host"] == "example.com"
                    assert call.request.extensions.get("sni_hostname") == "example.com"

    @pytest.mark.asyncio
    async def test_cross_host_hop_refused_when_private(self, fetch_config, stub_dns):
        """A hop to a host that resolves privately is refused before the hop is requested."""
        stub_dns.dns["example.com"] = [PUBLIC_V4]
        stub_dns.dns["evil.test"] = [LOOPBACK]
        fetcher = HttpFetcher(**fetch_config)

        def redirect(request: httpx.Request) -> Response:
            return Response(307, headers={"Location": "http://evil.test/secret"})

        with respx.mock:
            respx.route(method="GET", path="/start").mock(side_effect=redirect)
            hop = respx.route(method="GET", path="/secret").mock(
                return_value=self._html(_page("Secret"))
            )
            async with httpx.AsyncClient() as client:
                result = await fetcher.fetch_html(
                    "http://example.com/start", client, origin="http://example.com"
                )

        assert result == FetchFailed()
        assert not hop.called

    @pytest.mark.asyncio
    async def test_connection_targets_the_judged_address_not_a_rebinding(
        self, fetch_config, stub_dns, monkeypatch
    ):
        """The connection is made to the address the policy judged, not to a later resolver answer.

        The stub answers public for the policy check and private on any later
        lookup; because the fetch path resolves once and pins, the request must
        reach the judged address. If the connection re-resolved, this pin fails.
        """
        calls: dict[str, int] = {}

        async def rebinding_getaddrinfo(self, host: str, *args, **kwargs):
            calls[host] = calls.get(host, 0) + 1
            answer = PUBLIC_V4 if calls[host] == 1 else LOOPBACK
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (answer, 0))]

        monkeypatch.setattr(
            asyncio.base_events.BaseEventLoop, "getaddrinfo", rebinding_getaddrinfo
        )
        fetcher = HttpFetcher(**fetch_config)

        with respx.mock:
            respx.route(method="GET", path="/start").mock(
                return_value=self._html(_page("Start"))
            )
            async with httpx.AsyncClient() as client:
                result = await fetcher.fetch_html("http://example.com/start", client)

            # respx.mock clears the recorded calls on exit, so the pins that read
            # respx.calls run inside the mock context.
            assert isinstance(result, Fetched)
            assert [str(call.request.url) for call in respx.calls] == [
                f"http://{PUBLIC_V4}/start"
            ]

    @pytest.mark.asyncio
    async def test_non_html_content_type_refused_before_parse(
        self, fetch_config, stub_dns
    ):
        """AC-3: a non-HTML response is refused before any parse call."""
        stub_dns.dns["example.com"] = [PUBLIC_V4]
        fetcher = HttpFetcher(**fetch_config)

        with respx.mock:
            respx.route(method="GET", path="/start").mock(
                return_value=Response(
                    200, headers={"content-type": "application/pdf"}, content=b"%PDF"
                )
            )
            async with httpx.AsyncClient() as client:
                result = await fetcher.fetch_html("http://example.com/start", client)

        assert result == FetchFailed()

    @pytest.mark.asyncio
    async def test_oversized_body_refused_via_content_length(
        self, fetch_config, stub_dns
    ):
        """AC-3: a Content-Length above max_body_bytes is refused before parse."""
        stub_dns.dns["example.com"] = [PUBLIC_V4]
        config = dict(fetch_config)
        config["max_body_bytes"] = 100
        fetcher = HttpFetcher(**config)

        with respx.mock:
            respx.route(method="GET", path="/start").mock(
                return_value=Response(
                    200,
                    headers={"content-type": "text/html", "Content-Length": "101"},
                    content=b"x" * 101,
                )
            )
            async with httpx.AsyncClient() as client:
                result = await fetcher.fetch_html("http://example.com/start", client)

        assert result == FetchFailed()

    @pytest.mark.asyncio
    async def test_lying_content_length_refused_by_read_length(
        self, fetch_config, stub_dns
    ):
        """A body read past max_body_bytes is refused even when Content-Length lies below it."""
        stub_dns.dns["example.com"] = [PUBLIC_V4]
        config = dict(fetch_config)
        config["max_body_bytes"] = 100
        fetcher = HttpFetcher(**config)

        with respx.mock:
            respx.route(method="GET", path="/start").mock(
                return_value=Response(
                    200,
                    headers={"content-type": "text/html", "Content-Length": "10"},
                    content=b"x" * 101,
                )
            )
            async with httpx.AsyncClient() as client:
                result = await fetcher.fetch_html("http://example.com/start", client)

        assert result == FetchFailed()

    @pytest.mark.asyncio
    async def test_documented_defaults_stay_fail_closed(self, fetch_config, stub_dns):
        """AC-4: the documented default values keep a private host refused through the fetch path."""
        stub_dns.dns["internal.test"] = [RFC1918]
        # The two policy values come from the fixture, which carries the documented
        # defaults; no component-side default is exercised here anymore.
        fetcher = HttpFetcher(**fetch_config)

        with respx.mock:
            route = respx.route(method="GET", path="/start").mock(
                return_value=self._html(_page("Start"))
            )
            async with httpx.AsyncClient() as client:
                result = await fetcher.fetch_html("http://internal.test/start", client)

        assert result == FetchFailed()
        assert not route.called

    @pytest.mark.asyncio
    async def test_documented_default_body_bound_accepts_small_html(
        self, fetch_config, stub_dns
    ):
        """The documented default body bound (2097152) accepts a small HTML page through the fetch path."""
        stub_dns.dns["example.com"] = [PUBLIC_V4]
        fetcher = HttpFetcher(**fetch_config)

        with respx.mock:
            respx.route(method="GET", path="/start").mock(
                return_value=self._html(_page("Start"))
            )
            async with httpx.AsyncClient() as client:
                result = await fetcher.fetch_html("http://example.com/start", client)

        assert isinstance(result, Fetched)

    @pytest.mark.asyncio
    async def test_url_without_host_is_refused_before_resolution(
        self, fetch_config, stub_dns
    ):
        """AC-1: a URL with no host cannot be judged, so it is refused before any lookup."""
        fetcher = HttpFetcher(**fetch_config)

        with respx.mock:
            route = respx.route(method="GET", path="/start").mock(
                return_value=self._html(_page("Start"))
            )
            async with httpx.AsyncClient() as client:
                result = await fetcher.fetch_html("http:///start", client)

        assert result == FetchFailed()
        assert not route.called

    @pytest.mark.asyncio
    async def test_hop_records_the_judged_address_for_the_request(
        self, fetch_config, stub_dns
    ):
        """The hop records the address it judged, so the request uses it without re-resolving.

        A second lookup for the same host would answer a different public address;
        the recorded entry must still be the one the pin observes on the request,
        which is what the single-resolution-per-hop guard means (ragrem008).
        """
        stub_dns.dns["other.test"] = [SECOND_PUBLIC_V4]
        # State the flag explicitly (crawlrev001, REQ-001): this test pins the
        # address-policy path, which the chosen rule leaves open only when the flag
        # is off. The shared `fetch_config` fixture stays on the default for the
        # other tests, so the flag is set in this test only.
        fetch_config["skip_external"] = False
        fetcher = HttpFetcher(**fetch_config)
        judged: dict[str, str] = {}

        async with httpx.AsyncClient() as client:
            # The client is passed for the hop-host parser load the decision point
            # needs (crawlrev001, REQ-004); no request is made here.
            allowed, reason = await fetcher._hop_policy(
                "http://example.com",
                "http://other.test/landing",
                judged=judged,
                client=client,
            )
            assert (allowed, reason) == (True, "")
            assert judged == {"other.test": SECOND_PUBLIC_V4}

            stub_dns.dns["other.test"] = [str(ipaddress.ip_address("1.1.1.1"))]
            allowed, _ = await fetcher._hop_policy(
                "http://example.com",
                "http://other.test/landing",
                judged=judged,
                client=client,
            )
            assert allowed is True
            assert judged["other.test"] == SECOND_PUBLIC_V4

    @pytest.mark.asyncio
    async def test_unparseable_content_length_falls_back_to_read_length(
        self, fetch_config, stub_dns
    ):
        """A Content-Length that is not a number cannot be trusted; the read length decides."""
        stub_dns.dns["example.com"] = [PUBLIC_V4]
        config = dict(fetch_config)
        config["max_body_bytes"] = 100
        fetcher = HttpFetcher(**config)

        with respx.mock:
            respx.route(method="GET", path="/start").mock(
                return_value=Response(
                    200,
                    headers={"content-type": "text/html", "Content-Length": "abc"},
                    content=b"x" * 101,
                )
            )
            async with httpx.AsyncClient() as client:
                result = await fetcher.fetch_html("http://example.com/start", client)

        assert result == FetchFailed()

        with respx.mock:
            respx.route(method="GET", path="/start").mock(
                return_value=Response(
                    200,
                    headers={"content-type": "text/html", "Content-Length": "abc"},
                    content=b"x" * 50,
                )
            )
            async with httpx.AsyncClient() as client:
                result = await fetcher.fetch_html("http://example.com/start", client)

        assert isinstance(result, Fetched)

    @pytest.mark.asyncio
    async def test_lying_content_length_far_above_cap_aborts_at_running_total(
        self, fetch_config, stub_dns, caplog: pytest.LogCaptureFixture
    ):
        """A streamed body far above the bound is refused at the running total.

        The lying header stays below the bound, so only the streamed count can
        refuse; the abort closes the stream before any assembly, and one
        request was issued.
        """
        stub_dns.dns["example.com"] = [PUBLIC_V4]
        config = dict(fetch_config)
        config["max_body_bytes"] = 100
        fetcher = HttpFetcher(**config)

        with respx.mock:
            route = respx.route(method="GET", path="/start").mock(
                return_value=Response(
                    200,
                    headers={"content-type": "text/html", "Content-Length": "10"},
                    content=b"x" * 5000,
                )
            )
            async with httpx.AsyncClient() as client:
                with caplog.at_level(
                    logging.ERROR, logger="rag.ingestion.http_fetcher"
                ):
                    result = await fetcher.fetch_html(
                        "http://example.com/start", client
                    )

            assert route.called
            assert len(respx.calls) == 1
            # The abort path is observable through the closed stream: the
            # running total passed the bound before the body was assembled.
            assert respx.calls[-1].response.is_closed

        assert result == FetchFailed()
        assert any("refused body size" in r.getMessage() for r in caplog.records)

    @pytest.mark.asyncio
    async def test_absent_content_length_far_above_cap_aborts_at_running_total(
        self, fetch_config, stub_dns, caplog: pytest.LogCaptureFixture
    ):
        """With no Content-Length, the streamed running total refuses the body.

        A lying header cannot be trusted, and an absent one cannot be read, so
        the bound is enforced during the download, after exactly one request.
        """
        stub_dns.dns["example.com"] = [PUBLIC_V4]
        config = dict(fetch_config)
        config["max_body_bytes"] = 100
        fetcher = HttpFetcher(**config)

        # httpx adds Content-Length for a Response built with content, so the
        # header is popped to stand in for an absent one.
        response = Response(
            200, headers={"content-type": "text/html"}, content=b"x" * 5000
        )
        response.headers.pop("content-length")

        with respx.mock:
            route = respx.route(method="GET", path="/start").mock(return_value=response)
            async with httpx.AsyncClient() as client:
                with caplog.at_level(
                    logging.ERROR, logger="rag.ingestion.http_fetcher"
                ):
                    result = await fetcher.fetch_html(
                        "http://example.com/start", client
                    )

            assert route.called
            assert len(respx.calls) == 1
            # The abort path is observable through the closed stream: the
            # running total passed the bound before the body was assembled.
            assert respx.calls[-1].response.is_closed

        assert result == FetchFailed()
        assert any("refused body size" in r.getMessage() for r in caplog.records)


class TestNonGlobalAddressesRefused:
    """Carrier-grade NAT space (100.64.0.0/10) is not globally reachable."""

    ADDRESSES = [
        _from_range("100.64.0.0/10", 1),
        "100.100.100.200",
        "::ffff:100.64.0.1",
    ]

    @pytest.mark.asyncio
    @pytest.mark.parametrize("address", ADDRESSES)
    async def test_resolver_answer_refused(self, stub_dns, address):
        stub_dns.dns["cgnat.test"] = [address]
        assert await resolve_and_classify("cgnat.test", ()) is None

    @pytest.mark.asyncio
    @pytest.mark.parametrize("address", ADDRESSES)
    async def test_allowlisted_host_still_accepted(self, stub_dns, address):
        stub_dns.dns["internal.test"] = [address]
        assert await resolve_and_classify("internal.test", {"internal.test"}) == address
