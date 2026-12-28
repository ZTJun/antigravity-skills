"""Offline import harness for scripts/mcp servers.

Replaces the third-party ``mcp`` and ``httpx`` modules with local fakes and
blocks any ``.env`` lookup during import. No network, credentials, or package
installation is involved.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import types
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch


class FakeResponse:
    def __init__(self, status_code=200, body=None, *, text=None, json_error=False):
        self.status_code = status_code
        self._body = body
        self._json_error = json_error
        self.text = text if text is not None else json.dumps(body if body is not None else {})

    def json(self):
        if self._json_error:
            raise ValueError("offline non-JSON response")
        return self._body


def _make_mcp_modules():
    mcp_module = types.ModuleType("mcp")
    mcp_module.__path__ = []
    server_module = types.ModuleType("mcp.server")
    server_module.__path__ = []
    sdk_module = types.ModuleType("mcp.server.mcpserver")

    class MCPServer:
        def __init__(self, name):
            self.name = name
            self._tools = {}
            self.run_calls = []

        def tool(self):
            def decorator(func):
                self._tools[func.__name__] = func
                return func

            return decorator

        def run(self, *args, **kwargs):
            self.run_calls.append((args, kwargs))

    sdk_module.MCPServer = MCPServer
    mcp_module.server = server_module
    server_module.mcpserver = sdk_module
    return {
        "mcp": mcp_module,
        "mcp.server": server_module,
        "mcp.server.mcpserver": sdk_module,
    }


def _make_httpx_module():
    httpx_module = types.ModuleType("httpx")

    class HTTPError(Exception):
        pass

    class RequestError(HTTPError):
        pass

    class ConnectError(RequestError):
        pass

    class TimeoutException(HTTPError):
        pass

    class AsyncClient:
        handler = None
        calls = []

        def __init__(self, timeout=None, **kwargs):
            self.timeout = timeout
            self.kwargs = kwargs

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def _request(self, method, url, *, json_body=None, params=None, headers=None):
            call = {
                "method": method,
                "url": url,
                "json": json_body,
                "params": params,
                "headers": dict(headers or {}),
                "timeout": self.timeout,
            }
            type(self).calls.append(call)
            handler = type(self).handler
            if handler is None:
                raise AssertionError("No offline httpx handler configured")
            result = handler(call)
            if isinstance(result, BaseException):
                raise result
            return result

        async def post(self, url, *, headers=None, json=None):
            return await self._request("POST", url, json_body=json, headers=headers)

        async def request(self, method, url, *, json=None, params=None, headers=None):
            return await self._request(
                method, url, json_body=json, params=params, headers=headers
            )

    httpx_module.HTTPError = HTTPError
    httpx_module.RequestError = RequestError
    httpx_module.ConnectError = ConnectError
    httpx_module.TimeoutException = TimeoutException
    httpx_module.AsyncClient = AsyncClient
    return httpx_module


@contextmanager
def load_script(relative_path: str, env: dict[str, str]):
    script_path = Path(__file__).resolve().parents[1] / relative_path
    fake_modules = _make_mcp_modules()
    # Type inspection only; runtime coercion is covered by real SDK checks.
    fake_modules["pydantic"] = types.SimpleNamespace(StrictFloat=float)
    fake_httpx = _make_httpx_module()
    fake_modules["httpx"] = fake_httpx
    module_name = "_offline_" + script_path.stem

    saved_modules = {name: sys.modules.get(name) for name in fake_modules}
    saved_bytecode = sys.dont_write_bytecode
    original_isfile = os.path.isfile

    def isfile_without_dotenv(path):
        if os.path.basename(os.fspath(path)) == ".env":
            return False
        return original_isfile(path)

    try:
        sys.dont_write_bytecode = True
        for name, module in fake_modules.items():
            sys.modules[name] = module
        sys.modules.pop(module_name, None)

        with patch.dict(os.environ, env, clear=True), patch(
            "os.path.isfile", side_effect=isfile_without_dotenv
        ):
            spec = importlib.util.spec_from_file_location(module_name, script_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

        holder = types.SimpleNamespace(module=module, httpx=fake_httpx, fastmcp=module.mcp)
        yield holder
    finally:
        sys.dont_write_bytecode = saved_bytecode
        sys.modules.pop(module_name, None)
        for name, old in saved_modules.items():
            if old is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old


def set_handler(ctx, handler):
    ctx.httpx.AsyncClient.handler = staticmethod(handler)
    ctx.httpx.AsyncClient.calls = []


def tool_schema(func):
    """Derive a compact JSON-Schema view from the real decorated function."""
    import inspect
    import typing

    def type_schema(annotation):
        if annotation is inspect.Signature.empty:
            return {}
        origin = typing.get_origin(annotation)
        args = typing.get_args(annotation)
        if origin in (typing.Union, types.UnionType):
            non_none = [item for item in args if item is not type(None)]
            if len(non_none) == 1 and len(non_none) != len(args):
                return {"anyOf": [type_schema(non_none[0]), {"type": "null"}]}
            return {"anyOf": [type_schema(item) for item in args]}
        if annotation is str:
            return {"type": "string"}
        if annotation is bool:
            return {"type": "boolean"}
        if annotation is int:
            return {"type": "integer"}
        if annotation is float:
            return {"type": "number"}
        if annotation is dict or origin is dict:
            value = type_schema(args[1]) if len(args) == 2 else {}
            return {"type": "object", "additionalProperties": value}
        if annotation is list or origin is list:
            item = type_schema(args[0]) if args else {}
            return {"type": "array", "items": item}
        return {"type": str(annotation)}

    hints = typing.get_type_hints(func)
    properties = {}
    required = []
    for name, parameter in inspect.signature(func).parameters.items():
        prop = type_schema(hints.get(name, parameter.annotation))
        if parameter.default is not inspect.Signature.empty:
            prop["default"] = parameter.default
        else:
            required.append(name)
        properties[name] = prop
    return {"properties": properties, "required": required}
