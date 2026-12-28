# Search MCP stdio wrappers

Both scripts in this directory are self-hosted MCP **stdio** servers. Tool names, the `mcp.run()` entrypoint, and existing tool parameters remain compatible with the previous versions.

Both scripts use Python 3.11+ and MCP SDK 2.4.1. Run each with `uv run <script>`; uv manages the inline dependencies. For separate client configurations, link just the two scripts into a dedicated directory per client. The scripts resolve symlinks before loading `scripts/mcp/.env`, then the repository root `.env`. File values override process environment values. Start from `.env.example`; never commit real keys.

OpenCode can share one local connection per search service across directories with `pool: true`, a fixed `cwd` such as `"~"`, and `protocol: "2026-07-28"`. Use identical commands and environments across directories. When upgrading an existing legacy connection, changing the configured command path or protocol gives it a new pool key. Other stdio clients can still use the legacy `initialize` handshake.

## DeepSeek Search / Fetch

Script: `deepseek_search_mcp.py`\
Upstream: `POST https://api.deepseek.com/v1/tools/search` and `POST https://api.deepseek.com/v1/tools/fetch`\
Auth: required `DEEPSEEK_API_KEY` (sent as Bearer).

### `deepseek_search`

Existing parameters are preserved: `query`, `count` (clamped 1–50, default 10), `need_content` (default false), `ori_question`.

Added optional parameters:

- `search_type`: `text` (default), `text_to_image` (text-to-image), or `image_to_image` (similar-image search).
- `image_url`: required for `image_to_image`; must be an HTTP/HTTPS URL with a host, ≤8192 characters, without username/password or whitespace. Local files and non-HTTP schemes are rejected before any request. Base64 image input is not exposed.
- `image_region`: optional for `image_to_image`, relative `[0,1]` crop with optional keys `x_min`, `y_min`, `x_max`, `y_max`; omitted bounds default to `0, 0, 1, 1`. `x_max > x_min` and `y_max > y_min` are required.

`query` is optional only for `image_to_image` (auxiliary text). For `text` and `text_to_image` it is required. Text fields are limited to 10,000 Unicode characters; inputs are rejected rather than silently truncated.

Examples of tool arguments:

```json
{"query": "latest release", "count": 5}
```

```json
{"search_type": "text_to_image", "query": "release poster", "count": 3, "need_content": true}
```

```json
{
  "search_type": "image_to_image",
  "query": "same style poster",
  "image_url": "https://example.com/query.webp",
  "image_region": {"x_min": 0.1, "y_min": 0.2, "x_max": 0.9, "y_max": 0.8},
  "count": 5
}
```

Text results show both `snippet` and `summary` when present. Image results show the matching image URL, thumbnail URL, original URL (if provided), alt text, page URL, summaries, and interleaved text/image content segments when `need_content=true`.

### `deepseek_fetch`

Fetches a single URL and returns both the response `title` and Markdown `content`. Existing input `{"url": "https://example.com/"}` is unchanged.

## AnySearch

Script: `anysearch_mcp.py`\
Upstream: `POST /v1/search`, `GET /v1/sub-domains`, `POST /v1/extract` at `https://api.anysearch.com`.

Auth: `ANYSEARCH_API_KEY` is optional. Without it, requests use anonymous mode with lower per-IP quotas; with it, requests send `Authorization: Bearer <key>` and errors do not silently fall back to anonymous. The wrapper keeps `X-Anysearch-Client: antigravity-mcp/1.0`.

### `anysearch_search`

Existing parameters `query`, `tag`, `params`, `zone`, `language`, `max_results` (clamped 1–10) are unchanged; `format` is appended as an optional last parameter.

- `zone`: `cn` or `intl`.
- `language`: preferred language such as `zh-CN` or `en`.
- `format`: `json` or `markdown`; changes result `content` only, while the outer response stays JSON.
- Results render `published_at` as a `Published` line when returned.

For vertical searches, call `anysearch_get_sub_domains` first and use its returned tags/parameter definitions. `resource.image` and `resource.video` are media-asset searches (stock photos, SVG/illustrations, video) driven by text queries; reverse-image search is not documented or exposed by this wrapper.

### `anysearch_get_sub_domains`

Takes `domains` (1–5). Current official domains: `academic`, `agriculture`, `business`, `code`, `cybersecurity`, `energy`, `environment`, `film`, `finance`, `gaming`, `general`, `health`, `ip`, `legal`, `resource`, `social_media`, `travel`.

### `anysearch_batch_search`

Runs 1–5 query objects using the same fields as `anysearch_search`, including per-item `format`; aliases `sub_domain` and `sub_domain_params` remain supported. HTTP errors, transport errors, and unexpected per-query exceptions are isolated to their own result block and do not abort the rest of the batch.

### `anysearch_extract`

Posts only `{"url": "..."}` to `/v1/extract` and returns cleaned content with an untrusted-external-content notice. The REST backend controls supported formats and truncation limits.

## Offline tests

Tests use only the standard library and local fakes for `MCPServer`, `StrictFloat` and `httpx`. Importing the scripts under test blocks `.env` lookups, no network calls are made, and no credentials are required.

```bash
uv run --no-project python -B -m unittest discover -s scripts/mcp/tests -p 'test_*.py' -v
```

The schema assertions inspect the actual decorated functions exported by the scripts (names, parameter order/types/defaults) using an MCP registration stub, because the offline environment does not install the third-party MCP SDK. They do not start a real MCP transport or call paid endpoints.
