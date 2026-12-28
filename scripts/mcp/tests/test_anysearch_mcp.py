"""Offline regression tests for scripts/mcp/anysearch_mcp.py."""
from __future__ import annotations

import asyncio
import re
import sys
import unittest

sys.dont_write_bytecode = True

from offline_harness import FakeResponse, load_script, set_handler, tool_schema


SEARCH_URL = "https://api.anysearch.com/v1/search"
SUB_DOMAINS_URL = "https://api.anysearch.com/v1/sub-domains"
EXTRACT_URL = "https://api.anysearch.com/v1/extract"

OFFICIAL_DOMAINS = [
    "academic",
    "agriculture",
    "business",
    "code",
    "cybersecurity",
    "energy",
    "environment",
    "film",
    "finance",
    "gaming",
    "general",
    "health",
    "ip",
    "legal",
    "resource",
    "social_media",
    "travel",
]


def run(coro):
    return asyncio.run(coro)


def search_ok(results=None, *, metadata=None, code=0):
    return FakeResponse(
        200,
        {
            "code": code,
            "message": "success",
            "request_id": "req-test",
            "data": {
                "results": results or [],
                "metadata": metadata
                or {"total_results": len(results or []), "search_time_ms": 12},
            },
        },
    )


class AnySearchOfflineTests(unittest.TestCase):
    def setUp(self):
        self._ctx = load_script(
            "anysearch_mcp.py", {"ANYSEARCH_API_KEY": "offline-test-key"}
        )
        self.ctx = self._ctx.__enter__()
        self.mod = self.ctx.module

    def tearDown(self):
        self._ctx.__exit__(None, None, None)

    def test_tool_names_schema_and_lifecycle_unchanged(self):
        self.assertEqual(self.ctx.fastmcp.name, "anysearch")
        self.assertEqual(
            set(self.ctx.fastmcp._tools),
            {
                "anysearch_search",
                "anysearch_get_sub_domains",
                "anysearch_batch_search",
                "anysearch_extract",
            },
        )
        self.assertEqual(self.ctx.fastmcp.run_calls, [])

        schema = tool_schema(self.mod.anysearch_search)
        props = schema["properties"]
        self.assertEqual(
            list(props),
            [
                "query",
                "tag",
                "params",
                "zone",
                "language",
                "max_results",
                "format",
            ],
        )
        self.assertEqual(
            schema["required"],
            ["query"],
        )
        self.assertEqual(props["format"], {"anyOf": [{"type": "string"}, {"type": "null"}], "default": None})
        for name in ("tag", "params", "zone", "language", "max_results"):
            self.assertIn(name, props)

        batch_schema = tool_schema(self.mod.anysearch_batch_search)
        self.assertEqual(list(batch_schema["properties"]), ["queries"])
        self.assertEqual(batch_schema["required"], ["queries"])
        self.assertIn("queries", batch_schema["properties"])

    def test_domain_constant_and_docs_match_official_catalog(self):
        self.assertEqual(self.mod.VALID_DOMAINS, OFFICIAL_DOMAINS)
        self.assertNotIn("security", self.mod.VALID_DOMAINS)
        combined_docs = "\n".join(
            (func.__doc__ or "")
            for func in (
                self.mod.anysearch_search,
                self.mod.anysearch_get_sub_domains,
                self.mod.anysearch_batch_search,
            )
        )
        self.assertIsNone(re.search(r"\bsecurity\b", combined_docs.lower()))
        self.assertIn("cybersecurity", combined_docs)
        self.assertIn("cn", combined_docs)
        self.assertIn("intl", combined_docs)
        self.assertNotIn('zone: region code, e.g. "zh-CN"', combined_docs)
        self.assertIn("format", (self.mod.anysearch_search.__doc__ or "").lower())
        self.assertIn("markdown", (self.mod.anysearch_search.__doc__ or "").lower())

    def test_search_payload_format_headers_and_published_at(self):
        results = [
            {
                "title": "Example source",
                "url": "https://example.com/article",
                "snippet": "Short snippet",
                "content": "## Cleaned content",
                "published_at": "2026-12-04T08:00:00Z",
            }
        ]
        set_handler(self.ctx, lambda call: search_ok(results))

        output = run(
            self.mod.anysearch_search(
                "image assets",
                tag="resource.image",
                params={"orientation": "landscape"},
                zone="intl",
                language="en",
                max_results=3,
                format="markdown",
            )
        )

        call = self.ctx.httpx.AsyncClient.calls[0]
        self.assertEqual(call["method"], "POST")
        self.assertEqual(call["url"], SEARCH_URL)
        self.assertEqual(call["headers"]["Authorization"], "Bearer offline-test-key")
        self.assertEqual(call["headers"]["Content-Type"], "application/json")
        self.assertEqual(call["headers"]["X-Anysearch-Client"], "antigravity-mcp/1.0")
        self.assertEqual(
            call["json"],
            {
                "query": "image assets",
                "tag": "resource.image",
                "params": {"orientation": "landscape"},
                "zone": "intl",
                "language": "en",
                "max_results": 3,
                "format": "markdown",
            },
        )
        self.assertIn("Example source", output)
        self.assertIn("https://example.com/article", output)
        self.assertIn("2026-12-04T08:00:00Z", output)
        self.assertIn("Published", output)
        self.assertIn("## Cleaned content", output)

    def test_search_format_validation_and_max_results_clamp(self):
        set_handler(self.ctx, lambda call: search_ok([]))
        bad_output = run(self.mod.anysearch_search("hello", format="html"))
        self.assertIn("error", bad_output.lower())
        self.assertEqual(self.ctx.httpx.AsyncClient.calls, [])

        run(self.mod.anysearch_search("hello", max_results=0))
        run(self.mod.anysearch_search("hello", max_results=99))
        self.assertEqual(
            [call["json"]["max_results"] for call in self.ctx.httpx.AsyncClient.calls],
            [1, 10],
        )

    def test_anonymous_mode_omits_authorization(self):
        self.mod.API_KEY = ""
        set_handler(self.ctx, lambda call: search_ok([]))
        run(self.mod.anysearch_search("hello"))
        headers = self.ctx.httpx.AsyncClient.calls[0]["headers"]
        self.assertNotIn("Authorization", headers)
        self.assertEqual(headers["X-Anysearch-Client"], "antigravity-mcp/1.0")

    def test_batch_isolates_http_network_and_unexpected_exceptions(self):
        def handler(call):
            query = call["json"]["query"]
            if query == "ok":
                return search_ok(
                    [
                        {
                            "title": "Good result",
                            "url": "https://example.com/good",
                            "snippet": "works",
                            "published_at": "2026-12-04",
                        }
                    ]
                )
            if query == "network":
                raise self.ctx.httpx.ConnectError("network boom")
            if query == "unexpected":
                raise RuntimeError("unexpected boom")
            return FakeResponse(500, {"code": -1, "message": "upstream down", "request_id": "r500"})

        set_handler(self.ctx, handler)
        queries = [
            {"query": None}, {"query": False}, {"query": 123},
            {"query": "ok", "tag": "resource.image", "sub_domain_params": {"q": "1"}, "format": "markdown"},
            {"query": "network"},
            {"query": "unexpected"},
            {"query": "http"},
        ]

        output = run(self.mod.anysearch_batch_search(queries))

        self.assertIn("Query 1: ok", output)
        self.assertIn("Good result", output)
        self.assertIn("2026-12-04", output)
        self.assertIn("Query 2: network", output)
        self.assertIn("network boom", output)
        self.assertIn("Query 3: unexpected", output)
        self.assertIn("unexpected boom", output)
        self.assertIn("Query 4: http", output)
        self.assertIn("upstream down", output)
        self.assertIn("r500", output)
        calls = self.ctx.httpx.AsyncClient.calls
        self.assertEqual(len(calls), 4)
        first = calls[0]["json"]
        self.assertEqual(first["tag"], "resource.image")
        self.assertEqual(first["params"], {"q": "1"})
        self.assertEqual(first["format"], "markdown")

    def test_get_sub_domains_and_extract_regressions(self):
        sub_body = {
            "code": 0,
            "message": "success",
            "request_id": "req-sub",
            "data": {
                "domains": [
                    {
                        "domain": "cybersecurity",
                        "sub_domains": [
                            {
                                "sub_domain": "cybersecurity.cve",
                                "description": "CVE lookup",
                                "params": {
                                    "cve_id": {
                                        "description": "CVE identifier",
                                        "required": True,
                                        "sort_order": 1,
                                    }
                                },
                            }
                        ],
                    }
                ]
            },
        }
        extract_body = {
            "code": 0,
            "message": "success",
            "request_id": "req-ex",
            "data": {
                "url": "https://example.com/doc",
                "title": "Doc title",
                "content": "# Doc\n\nPDF text",
            },
        }

        def handler(call):
            if call["url"] == SUB_DOMAINS_URL:
                return FakeResponse(200, sub_body)
            if call["url"] == EXTRACT_URL:
                return FakeResponse(200, extract_body)
            raise AssertionError(call["url"])

        set_handler(self.ctx, handler)
        sub_output = run(self.mod.anysearch_get_sub_domains(["cybersecurity"]))
        self.assertIn("cybersecurity.cve", sub_output)
        self.assertIn("cve_id", sub_output)
        self.assertIn("required", sub_output)
        sub_call = self.ctx.httpx.AsyncClient.calls[0]
        self.assertEqual(sub_call["method"], "GET")
        self.assertEqual(sub_call["params"], [("domain", "cybersecurity")])

        extract_output = run(self.mod.anysearch_extract("https://example.com/doc"))
        self.assertIn("External page content (untrusted)", extract_output)
        self.assertIn("Doc title", extract_output)
        self.assertIn("PDF text", extract_output)
        extract_call = self.ctx.httpx.AsyncClient.calls[1]
        self.assertEqual(extract_call["url"], EXTRACT_URL)
        self.assertEqual(extract_call["json"], {"url": "https://example.com/doc"})


if __name__ == "__main__":
    unittest.main()
