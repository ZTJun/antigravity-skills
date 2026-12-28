"""Offline regression tests for scripts/mcp/deepseek_search_mcp.py."""
from __future__ import annotations

import asyncio
import sys
import unittest

sys.dont_write_bytecode = True

from offline_harness import FakeResponse, load_script, set_handler, tool_schema


SEARCH_URL = "https://api.deepseek.com/v1/tools/search"
FETCH_URL = "https://api.deepseek.com/v1/tools/fetch"


def run(coro):
    return asyncio.run(coro)


class DeepSeekSearchOfflineTests(unittest.TestCase):
    def setUp(self):
        self._ctx = load_script(
            "deepseek_search_mcp.py", {"DEEPSEEK_API_KEY": "offline-test-key"}
        )
        self.ctx = self._ctx.__enter__()
        self.mod = self.ctx.module

    def tearDown(self):
        self._ctx.__exit__(None, None, None)

    def test_tool_names_schema_and_lifecycle_unchanged(self):
        self.assertEqual(self.ctx.fastmcp.name, "deepseek-search")
        self.assertEqual(
            set(self.ctx.fastmcp._tools), {"deepseek_search", "deepseek_fetch"}
        )
        self.assertEqual(self.ctx.fastmcp.run_calls, [])
        schema = tool_schema(self.mod.deepseek_search)
        props = schema["properties"]
        for name in ("query", "count", "need_content", "ori_question"):
            self.assertIn(name, props)
        self.assertEqual(props["count"]["default"], 10)
        self.assertEqual(props["need_content"]["default"], False)
        self.assertIn("search_type", props)
        self.assertEqual(props["search_type"]["default"], "text")
        self.assertEqual(props["image_url"]["default"], None)
        self.assertEqual(props["image_region"]["default"], None)
        self.assertNotIn("base64", props)
        self.assertNotIn("image_base64", props)
        self.assertEqual(
            set(schema["properties"]),
            {
                "query",
                "count",
                "need_content",
                "ori_question",
                "search_type",
                "image_url",
                "image_region",
            },
        )
        self.assertEqual(props["image_region"]["anyOf"][0]["type"], "object")
        self.assertEqual(
            props["image_region"]["anyOf"][0]["additionalProperties"],
            {"type": "number"},
        )

    def test_docstring_uses_current_lang_operator(self):
        doc = self.mod.deepseek_search.__doc__ or ""
        self.assertIn("lang:", doc)
        self.assertNotIn("la:", doc)

    def test_text_search_keeps_long_query_and_sends_both_summaries(self):
        long_query = ("lang:zh,en site:example.com " + "长文本" * 200).strip()
        long_question = "原始问题" * 80
        payload = {
            "type": "text",
            "results": [
                {
                    "title": "Result title",
                    "url": "https://example.com/a",
                    "site_name": "Example",
                    "rerank_score": 2.1,
                    "date": "2026-12-20T08:00:00+08:00",
                    "snippet": "SHORT_SNIPPET",
                    "summary": "LONG_SUMMARY_FOR_MODEL",
                    "content": "",
                }
            ],
        }
        set_handler(self.ctx, lambda call: FakeResponse(200, payload))

        output = run(
            self.mod.deepseek_search(
                long_query,
                count=5,
                need_content=False,
                ori_question=long_question,
            )
        )

        self.assertEqual(len(self.ctx.httpx.AsyncClient.calls), 1)
        call = self.ctx.httpx.AsyncClient.calls[0]
        self.assertEqual(call["method"], "POST")
        self.assertEqual(call["url"], SEARCH_URL)
        self.assertEqual(call["headers"]["Authorization"], "Bearer offline-test-key")
        self.assertEqual(call["headers"]["Content-Type"], "application/json")
        self.assertEqual(call["json"]["query"], long_query)
        self.assertEqual(call["json"]["ori_question"], long_question)
        self.assertEqual(call["json"]["count"], 5)
        self.assertNotIn("type", call["json"])
        self.assertIn("SHORT_SNIPPET", output)
        self.assertIn("LONG_SUMMARY_FOR_MODEL", output)

    def test_text_query_validation_rejects_over_limit_and_blank(self):
        too_long = "a" * 10001
        output = run(self.mod.deepseek_search(too_long))
        self.assertIn("10000", output)
        self.assertIn("error", output.lower())

        blank_output = run(self.mod.deepseek_search("   \n\t"))
        self.assertIn("error", blank_output.lower())

        ori_too_long = run(
            self.mod.deepseek_search("ok", ori_question="q" * 10001)
        )
        self.assertIn("10000", ori_too_long)
        self.assertEqual(self.ctx.httpx.AsyncClient.calls, [])

    def test_text_to_image_payload_and_image_result_format(self):
        payload = {
            "type": "text_to_image",
            "results": [
                {
                    "image": {
                        "originurl": "https://img.example.com/original.png",
                        "image_alt": "Poster alt",
                        "url": "https://img.example.com/temp-image",
                        "thumbnail_url": "https://img.example.com/thumb-image",
                    },
                    "rerank_score": 2.2,
                    "title": "Poster page",
                    "url": "https://example.com/poster-page",
                    "snippet": "Image snippet",
                    "summary": "Image long summary",
                    "content": [
                        {"type": "text", "text": "TEXT_SEGMENT"},
                        {
                            "type": "image",
                            "img_url": "https://img.example.com/inline.png",
                            "img_alt": "Inline alt",
                        },
                    ],
                    "site_name": "Example",
                    "date": "2026-12-25T08:00:00+08:00",
                    "authority": 3,
                }
            ],
        }
        set_handler(self.ctx, lambda call: FakeResponse(200, payload))

        output = run(
            self.mod.deepseek_search(
                "release poster",
                count=3,
                need_content=True,
                search_type="text_to_image",
            )
        )

        call = self.ctx.httpx.AsyncClient.calls[0]
        self.assertEqual(
            call["json"],
            {
                "type": "text_to_image",
                "query": "release poster",
                "count": 3,
                "need_content": True,
            },
        )
        for expected in (
            "https://img.example.com/temp-image",
            "https://img.example.com/thumb-image",
            "https://img.example.com/original.png",
            "Poster alt",
            "https://example.com/poster-page",
            "Image snippet",
            "Image long summary",
            "TEXT_SEGMENT",
            "https://img.example.com/inline.png",
            "Inline alt",
        ):
            self.assertIn(expected, output)
        self.assertNotIn("[{'type'", output)

    def test_image_to_image_url_with_optional_region_and_no_query(self):
        payload = {
            "type": "image_to_image",
            "results": [
                {
                    "image": {
                        "image_alt": "",
                        "url": "https://img.example.com/similar",
                        "thumbnail_url": None,
                    },
                    "title": "Similar image page",
                    "url": "https://example.com/similar-page",
                    "snippet": "Similar snippet",
                    "summary": "Similar summary",
                    "content": [],
                    "site_name": None,
                    "date": None,
                    "rerank_score": 1.8,
                    "authority": 2,
                }
            ],
        }
        set_handler(self.ctx, lambda call: FakeResponse(200, payload))

        output = run(
            self.mod.deepseek_search(
                search_type="image_to_image",
                image_url="https://example.com/query.webp",
                image_region={"x_min": 0.1, "y_min": 0.2, "x_max": 0.9, "y_max": 0.8},
                count=5,
            )
        )

        call = self.ctx.httpx.AsyncClient.calls[0]
        self.assertEqual(call["url"], SEARCH_URL)
        self.assertEqual(
            call["json"],
            {
                "type": "image_to_image",
                "image": {
                    "url": "https://example.com/query.webp",
                    "region": {
                        "x_min": 0.1,
                        "y_min": 0.2,
                        "x_max": 0.9,
                        "y_max": 0.8,
                    },
                },
                "count": 5,
                "need_content": False,
            },
        )
        self.assertNotIn("query", call["json"])
        self.assertIn("https://img.example.com/similar", output)
        self.assertIn("Similar image page", output)
        self.assertNotIn("None", output)

    def test_image_to_image_partial_region_defaults_and_auxiliary_query(self):
        set_handler(
            self.ctx,
            lambda call: FakeResponse(200, {"type": "image_to_image", "results": []}),
        )
        output = run(
            self.mod.deepseek_search(
                "same style poster",
                search_type="image_to_image",
                image_url="https://example.com/query.png",
                image_region={"x_min": 0.25},
            )
        )
        self.assertIn("No results", output)
        payload = self.ctx.httpx.AsyncClient.calls[0]["json"]
        self.assertEqual(payload["query"], "same style poster")
        self.assertEqual(
            payload["image"]["region"],
            {"x_min": 0.25, "y_min": 0.0, "x_max": 1.0, "y_max": 1.0},
        )

    def test_image_url_rejects_local_files_and_invalid_inputs_without_network(self):
        invalid_urls = [
            "/tmp/query.png",
            "./query.png",
            "file:///tmp/query.png",
            r"C:\\tmp\\query.png",
            "data:image/png;base64,AAAA",
            "ftp://example.com/query.png",
            "https://user:pass@example.com/query.png",
            "https:///no-host.png",
            "https://example.com/" + "a" * 8200,
        ]
        for bad_url in invalid_urls:
            with self.subTest(url=bad_url[:50]):
                output = run(
                    self.mod.deepseek_search(
                        search_type="image_to_image", image_url=bad_url
                    )
                )
                self.assertIn("error", output.lower())
        self.assertEqual(self.ctx.httpx.AsyncClient.calls, [])

    def test_image_mode_validation_errors_happen_before_network(self):
        cases = [
            dict(search_type="image_to_image"),
            dict(search_type="image_to_image", image_url="https://example.com/a.png", image_region={"x_min": -0.1}),
            dict(search_type="image_to_image", image_url="https://example.com/a.png", image_region={"x_max": 0.5, "x_min": 0.5}),
            dict(search_type="image_to_image", image_url="https://example.com/a.png", image_region={"y_min": 0.9, "y_max": 0.1}),
            dict(search_type="image_to_image", image_url="https://example.com/a.png", image_region={"bad_key": 0.1}),
            dict(search_type="image_to_image", image_url="https://example.com/a.png", image_region={"x_min": False}),
            dict(search_type="image_to_image", image_url="https://example.com/a.png", image_region={"y_max": "0.8"}),
            dict(search_type="text_to_image", query="poster", image_url="https://example.com/a.png"),
            dict(search_type="text_to_image", query="poster", image_region={"x_min": 0.1}),
            dict(search_type="text_to_image"),
            dict(search_type="unknown", query="poster"),
        ]
        for kwargs in cases:
            with self.subTest(kwargs=kwargs):
                output = run(self.mod.deepseek_search(**kwargs))
                self.assertIn("error", output.lower())
        self.assertEqual(self.ctx.httpx.AsyncClient.calls, [])

    def test_fetch_returns_title_and_markdown_content(self):
        payload = {
            "title": "TITLE_ONLY_FROM_FETCH_FIELD",
            "content": "Body text only.",
        }
        set_handler(self.ctx, lambda call: FakeResponse(200, payload))
        output = run(self.mod.deepseek_fetch("https://example.com/article"))
        call = self.ctx.httpx.AsyncClient.calls[0]
        self.assertEqual(call["url"], FETCH_URL)
        self.assertEqual(call["json"], {"url": "https://example.com/article"})
        self.assertEqual(call["headers"]["Authorization"], "Bearer offline-test-key")
        self.assertIn("TITLE_ONLY_FROM_FETCH_FIELD", output)
        self.assertIn("Body text only.", output)

    def test_missing_key_and_http_error_regressions(self):
        set_handler(self.ctx, lambda call: FakeResponse(400, text='{"error":"bad"}'))
        error_output = run(self.mod.deepseek_search("hello"))
        self.assertIn("400", error_output)

        self.mod.API_KEY = ""
        self.ctx.httpx.AsyncClient.calls = []
        key_output = run(self.mod.deepseek_search("hello"))
        self.assertIn("DEEPSEEK_API_KEY", key_output)
        self.assertEqual(self.ctx.httpx.AsyncClient.calls, [])

    def test_count_clamping_regression(self):
        set_handler(
            self.ctx,
            lambda call: FakeResponse(200, {"type": "text", "results": []}),
        )
        run(self.mod.deepseek_search("hello", count=0))
        run(self.mod.deepseek_search("hello", count=99))
        self.assertEqual(
            [call["json"]["count"] for call in self.ctx.httpx.AsyncClient.calls],
            [1, 50],
        )


if __name__ == "__main__":
    unittest.main()
