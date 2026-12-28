# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==2.4.1", "httpx[socks]>=0.27", "pydantic>=2,<3"]
# ///
"""DeepSeek Search/Fetch API -> MCP stdio server.

Wraps the official raw JSON endpoints:
  POST https://api.deepseek.com/v1/tools/search
  POST https://api.deepseek.com/v1/tools/fetch

Key lookup mirrors the anysearch skill convention:
  .env next to this script (or repo root .env) > DEEPSEEK_API_KEY env var.

Run:  uv run scripts/mcp/deepseek_search_mcp.py
Config (Devin user scope, ~/.config/devin/mcp_config.json):
  "deepseek-search": {"command": "uv", "args": ["run", "<abs path to this file>"]}
"""
import os
import sys
from urllib.parse import urlsplit

import httpx
from mcp.server.mcpserver import MCPServer
from pydantic import StrictFloat

API_BASE = os.environ.get("DEEPSEEK_API_BASE_URL", "https://api.deepseek.com").rstrip("/")
SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
MAX_TEXT_CHARS = 10000
SEARCH_TYPES = ("text", "text_to_image", "image_to_image")
REGION_KEYS = ("x_min", "y_min", "x_max", "y_max")


def _load_env() -> None:
    """Load .env next to this script, then repo root .env (same convention as
    anysearch-skill CLIs). .env values intentionally override environment."""
    for env_path in (os.path.join(SCRIPT_DIR, ".env"), os.path.join(REPO_ROOT, ".env")):
        if not os.path.isfile(env_path):
            continue
        with open(env_path, "r", encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key, value = key.strip(), value.strip().strip("\"'").strip()
                if key and value:
                    os.environ[key] = value


_load_env()
API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")

mcp = MCPServer("deepseek-search")
_NO_KEY = (
    "DEEPSEEK_API_KEY is not set. Add it to scripts/mcp/.env "
    "(see .env.example) or export it in the environment, then restart the session."
)


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }


def _text_error(value, field: str) -> str | None:
    if not isinstance(value, str):
        return f"{field} must be a string"
    if len(value) > MAX_TEXT_CHARS:
        return f"{field} must be at most {MAX_TEXT_CHARS} Unicode characters"
    if not value.strip():
        return f"{field} must contain non-whitespace characters"
    return None


def _image_url_error(url: str) -> str | None:
    if not isinstance(url, str) or not url:
        return "image_url must be a non-empty HTTP or HTTPS URL"
    if len(url) > 8192:
        return "image_url must be at most 8192 characters"
    if any(ch.isspace() for ch in url):
        return "image_url must not contain whitespace"
    parts = urlsplit(url)
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        return "image_url must be an HTTP or HTTPS URL with a host (local files are not accepted)"
    if parts.username is not None or parts.password is not None:
        return "image_url must not contain a username or password"
    return None


def _normalize_region(region) -> tuple[dict | None, str | None]:
    if region is None:
        return None, None
    if not isinstance(region, dict):
        return None, "image_region must be an object with optional x_min, y_min, x_max, y_max"
    unknown = sorted(set(region) - set(REGION_KEYS))
    if unknown:
        return None, f"image_region has unsupported keys: {', '.join(map(str, unknown))}"
    normalized = {"x_min": 0.0, "y_min": 0.0, "x_max": 1.0, "y_max": 1.0}
    for key, value in region.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None, f"image_region.{key} must be a number"
        if not (0 <= float(value) <= 1):
            return None, f"image_region.{key} must be between 0 and 1"
        normalized[key] = float(value)
    if normalized["x_max"] <= normalized["x_min"]:
        return None, "image_region.x_max must be greater than x_min"
    if normalized["y_max"] <= normalized["y_min"]:
        return None, "image_region.y_max must be greater than y_min"
    return normalized, None


def _format_content(lines: list[str], content) -> None:
    if isinstance(content, list):
        if not content:
            return
        lines.append("   --- content ---")
        for segment in content:
            if not isinstance(segment, dict):
                continue
            segment_type = segment.get("type")
            if segment_type == "text" and segment.get("text"):
                lines.append(f"   [text] {segment['text']}")
            elif segment_type == "image":
                image_url = segment.get("img_url") or ""
                alt = segment.get("img_alt") or ""
                suffix = f" (alt: {alt})" if alt else ""
                lines.append(f"   [image] {image_url}{suffix}")
    elif isinstance(content, str) and content:
        lines.append("   --- content ---")
        lines.append(content)


def _format_results(data: dict, fallback_type: str) -> str:
    results = data.get("results") or []
    if not results:
        return "No results."
    response_type = data.get("type") or fallback_type
    parts = []
    for i, item in enumerate(results, 1):
        if not isinstance(item, dict):
            continue
        lines = [f"{i}. {item.get('title') or ''}", f"   {item.get('url') or ''}"]
        image = item.get("image")
        if isinstance(image, dict):
            for label, key in (
                ("image_url", "url"),
                ("thumbnail_url", "thumbnail_url"),
                ("originurl", "originurl"),
                ("image_alt", "image_alt"),
            ):
                if image.get(key):
                    lines.append(f"   {label}: {image[key]}")
        meta = []
        if item.get("site_name"):
            meta.append(str(item["site_name"]))
        score = item.get("rerank_score")
        meta.append(f"score={score if score is not None else '?'}")
        if item.get("date"):
            meta.append(str(item["date"]))
        lines.append("   " + "  ".join(meta))
        snippet = item.get("snippet") or ""
        summary = item.get("summary") or ""
        if snippet:
            lines.append(f"   {snippet}")
        if summary and summary != snippet:
            lines.append(f"   summary: {summary}")
        _format_content(lines, item.get("content"))
        parts.append("\n".join(lines))
    return "\n\n".join(parts) if parts else "No results."


@mcp.tool()
async def deepseek_search(
    query: str | None = None,
    count: int = 10,
    need_content: bool = False,
    ori_question: str | None = None,
    search_type: str = "text",
    image_url: str | None = None,
    image_region: dict[str, StrictFloat] | None = None,
) -> str:
    """Search the live web or images with DeepSeek's in-house search engine.

    query supports operators: site:example.com, -site:example.com,
    "exact phrase", lang:zh,en (language), after:YYYY-MM-DD, before:YYYY-MM-DD.
    count: 1-50 results (default 10). need_content=True embeds each result's
    full page text (heavy — use only when snippets are insufficient).
    ori_question: the user's original question, improves query understanding.
    search_type: "text" (default web search), "text_to_image" (find images with
    text), or "image_to_image" (find similar images from an HTTP/HTTPS image URL).
    image_url: query image URL for image_to_image only; local file paths are
    rejected and never read. image_region: optional crop for image_to_image as
    {"x_min":0, "y_min":0, "x_max":1, "y_max":1} in relative [0,1] coordinates.
    """
    if not API_KEY:
        return _NO_KEY
    if search_type not in SEARCH_TYPES:
        return f"DeepSeek Search input error: search_type must be one of {', '.join(SEARCH_TYPES)}"

    if search_type == "image_to_image":
        if query is not None:
            error = _text_error(query, "query")
            if error:
                return f"DeepSeek Search input error: {error}"
        if not image_url:
            return "DeepSeek Search input error: image_url is required for image_to_image"
        error = _image_url_error(image_url)
        if error:
            return f"DeepSeek Search input error: {error}"
        region, error = _normalize_region(image_region)
        if error:
            return f"DeepSeek Search input error: {error}"
    else:
        if query is None:
            return f"DeepSeek Search input error: query is required for {search_type}"
        error = _text_error(query, "query")
        if error:
            return f"DeepSeek Search input error: {error}"
        if image_url is not None or image_region is not None:
            return "DeepSeek Search input error: image_url and image_region are only accepted for image_to_image"
        region = None

    if ori_question:
        error = _text_error(ori_question, "ori_question")
        if error:
            return f"DeepSeek Search input error: {error}"

    try:
        bounded_count = max(1, min(int(count), 50))
    except (TypeError, ValueError):
        return "DeepSeek Search input error: count must be an integer"

    payload: dict = {
        "count": bounded_count,
        "need_content": bool(need_content),
    }
    if search_type != "text":
        payload["type"] = search_type
    if query is not None:
        payload["query"] = query
    if ori_question:
        payload["ori_question"] = ori_question
    if search_type == "image_to_image":
        image: dict = {"url": image_url}
        if region is not None:
            image["region"] = region
        payload["image"] = image

    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(f"{API_BASE}/v1/tools/search", headers=_headers(), json=payload)
    if r.status_code != 200:
        return f"DeepSeek Search API error {r.status_code}: {r.text[:500]}"

    return _format_results(r.json(), search_type)


@mcp.tool()
async def deepseek_fetch(url: str) -> str:
    """Fetch a single web page and return its title and Markdown content."""
    if not API_KEY:
        return _NO_KEY
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(f"{API_BASE}/v1/tools/fetch", headers=_headers(), json={"url": url})
    if r.status_code != 200:
        return f"DeepSeek Fetch API error {r.status_code}: {r.text[:500]}"
    data = r.json()
    title = data.get("title") or ""
    content = data.get("content") or "(empty content)"
    if title:
        return f"Title: {title}\n\n{content}"
    return content


if __name__ == "__main__":
    if not API_KEY:
        print("warning: DEEPSEEK_API_KEY not set (tools will return a setup error)", file=sys.stderr)
    mcp.run()
