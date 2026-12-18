"""Request-identity pins for the crawler (crawlrev013).

Five pins around the single definition of the crawler request identity: the identity both
request types send, the header set the page client carries, the identity as the docs state
it, and the object the composition root holds. They were written and run green against the
code before the single definition existed, so deleting the copies cannot move the wire.

The robots pin is the gap pin: before the wire change the robots request sent the client
default rather than the agent the cache answers for, so its assertion recorded the gap and
is now the equality assertion that the commit adding the header flipped it to.
"""

import ipaddress
import re
from pathlib import Path
from urllib.parse import urlparse

import httpx
import pytest
import respx
from httpx import Response
from rag.ingestion.crawler import WebCrawler
from rag.ingestion.crawler_utils import CRAWLER_REQUEST_HEADERS, CRAWLER_USER_AGENT
from rag.ingestion.robots import RobotsCache

START = "http://example.com/start"

# Public test address for the stub resolver; the fetch path pins the connection to the
# judged address, so the pins observe this address rather than the host name.
PUBLIC_IP = str(ipaddress.ip_address("93.184.216.34"))

DOCS_FILE = Path(__file__).resolve().parents[3] / (
    "docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md"
)

# The four entries the shared mapping must carry, recorded independently of the mapping.
# Comparing against the mapping itself could not fail when an entry is removed from it, so
# the set assertion compares these values instead.
RECORDED_SET = {
    "User-Agent": "Mozilla/5.0 (compatible; RAG-bot/1.0; +local)",
    "Accept-Language": "ja,en;q=0.9",
    "Accept-Encoding": "gzip, deflate",
    "Connection": "keep-alive",
}


def _page() -> str:
    """Return a minimal HTML page whose body text is long enough to persist."""
    return (
        "<html><body><h1>Identity</h1>"
        "<p>Identity body content long enough to be persisted by the crawler.</p>"
        "</body></html>"
    )


def _documented_identity() -> str:
    """Return the identity the crawler documentation states, inside backticks."""
    text = DOCS_FILE.read_text(encoding="utf-8")
    match = re.search(r"`([^`]*RAG-bot[^`]*)`", text)
    if match is None:
        raise AssertionError(f"no quoted identity containing RAG-bot in {DOCS_FILE}")
    return match.group(1)


@pytest.fixture
def crawl_config():
    """Return a minimal config dict for WebCrawler initialization."""
    return {
        "rag_src_dir": "/tmp/crawl-test-output",
        "crawl_delay": 0,
        "max_depth": 0,
        "min_chunk": 0,
        "fetch_retry": 1,
        "fetch_timeout": 15,
        "crawl_concurrency": 1,
        "max_pages": 500,
        "target_urls": [],
        "skip_nofollow": False,
        "skip_external": True,
        "rag_db_path": "",
        "sqlite_timeout": 30,
        "sqlite_busy_timeout_ms": 30000,
        "allowed_private_hosts": [],
        "max_body_bytes": 2097152,
    }


class TestPageRequestIdentity:
    """The identity and header set the page request sends (REQ-006)."""

    async def test_page_request_sends_the_shared_identity(
        self, crawl_config, tmp_path, stub_dns
    ):
        """The sent user-agent is the shared definition, observed on the wire."""
        sent = await self._sent_headers(crawl_config, tmp_path, stub_dns)
        assert sent["user-agent"] == CRAWLER_USER_AGENT
        assert sent["accept-language"] == CRAWLER_REQUEST_HEADERS["Accept-Language"]

    async def test_page_request_carries_every_entry_of_the_shared_set(
        self, crawl_config, tmp_path, stub_dns
    ):
        """Every recorded entry is in the shared mapping and in the sent headers.

        The mapping is compared with the recorded values rather than with itself, so
        removing an entry from the mapping fails this pin.
        """
        sent = await self._sent_headers(crawl_config, tmp_path, stub_dns)
        assert dict(CRAWLER_REQUEST_HEADERS) == RECORDED_SET
        for name, value in RECORDED_SET.items():
            assert sent[name] == value

    @staticmethod
    async def _sent_headers(crawl_config, tmp_path, stub_dns):
        """Crawl one URL and return the headers the page request actually sent."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        config = dict(crawl_config)
        config["rag_src_dir"] = str(tmp_path)

        with respx.mock:
            route = respx.get(path=urlparse(START).path).mock(
                return_value=Response(
                    200, headers={"content-type": "text/html"}, text=_page()
                )
            )
            await WebCrawler(config=config).crawl_site(START, "en")

        return route.calls[0].request.headers


class TestRobotsRequestIdentity:
    """The identity the robots request sends (REQ-003, REQ-006)."""

    async def test_robots_request_sends_the_agent_the_cache_answers_for(self, stub_dns):
        """The robots request states the agent the cache answers for.

        Before the wire change a header-less client sent its own default identity,
        recorded as python-httpx/0.28.1, so this pin documented the gap as inequality;
        it is flipped to equality in the commit that adds the header to the request.
        """
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        cache = RobotsCache("test-agent")

        async with httpx.AsyncClient() as client:
            with respx.mock:
                route = respx.get(path="/robots.txt").mock(
                    return_value=Response(200, text="Allow: /")
                )
                await cache.ensure_host("http://example.com", client)

        sent = route.calls[0].request.headers
        assert sent["user-agent"] == cache._user_agent


class TestIdentityOwnership:
    """The documented identity and the object the composition root holds (REQ-006)."""

    def test_documented_identity_matches_the_definition(self):
        """The value the crawler documentation quotes is the shared definition."""
        assert _documented_identity() == CRAWLER_USER_AGENT

    def test_composition_root_passes_the_definition_object(
        self, crawl_config, tmp_path
    ):
        """The robots cache the composition root builds holds the definition itself.

        Before the single definition existed this pin recorded that the three class-level
        copies were three distinct objects, which is the duplication the plan removes; it
        now asserts that the value reaching the cache is the definition object, not a copy
        of it.
        """
        config = dict(crawl_config)
        config["rag_src_dir"] = str(tmp_path)
        config["respect_robots"] = True

        cache = WebCrawler(config=config).link_discovery._robots_cache

        assert cache is not None
        assert cache._user_agent is CRAWLER_USER_AGENT
