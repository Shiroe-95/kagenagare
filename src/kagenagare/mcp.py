"""Model Context Protocol server over stdio, so AI assistants can ask for a diagnosis.

One read-only tool. Offline: it never calls a cloud API or an LLM, and everything it returns
goes through the redactor. Speaks MCP 2026-07-28 (per-request ``_meta``) and the older
``initialize`` handshake, one JSON-RPC message per line.
"""

from __future__ import annotations

import json
import os
import sys
from typing import BinaryIO

from . import __version__
from .classify import diagnose
from .cli import _decode
from .connectors import normalize
from .i18n import localize
from .models import Cloud
from .redact import redact
from .report import to_json

MODERN = "2026-07-28"
LEGACY = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")  # newest first
MAX_BYTES = 10 * 1024 * 1024

_VERSION_KEY = "io.modelcontextprotocol/protocolVersion"
_CAPS_KEY = "io.modelcontextprotocol/clientCapabilities"
_SERVER = {"name": "kagenagare", "version": __version__}
_CACHE = {"ttlMs": 3_600_000, "cacheScope": "public"}

_INSTRUCTIONS = (
    "Use diagnose_pipeline_failure to find out why an AWS Glue, Azure Data Factory or GCP "
    "Dataflow run failed. Export the run with the cloud's own CLI (for example "
    "`aws glue get-job-runs --job-name NAME > runs.json`) and pass the file as `path`, so the "
    "raw log is not copied into the conversation."
)

_TOOL = {
    "name": "diagnose_pipeline_failure",
    "title": "Diagnose a failed data pipeline run",
    "description": (
        "Diagnose failed AWS Glue, Azure Data Factory or GCP Dataflow runs from the JSON that "
        "the cloud CLI/API returns. Offline and read-only. Returns, per failed run, a category, "
        "confidence, likely causes, things to check and official documentation links, with "
        "secrets masked. An empty list means no failed runs. Give exactly one of `path` "
        "(preferred: the raw log stays out of the conversation) or `content`."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Local JSON file exported from the cloud."},
            "content": {"type": "string", "description": "The JSON text itself."},
            "cloud": {
                "type": "string",
                "enum": [c.value for c in Cloud],
                "description": "Force the input format (default: detect).",
            },
            "lang": {"type": "string", "enum": ["en", "es"], "description": "Default: en."},
        },
        "additionalProperties": False,
    },
    "annotations": {"readOnlyHint": True, "openWorldHint": False},
}


class _RPCError(Exception):
    def __init__(self, code: int, message: str, data: object = None) -> None:
        super().__init__(message)
        self.error = {"code": code, "message": message}
        if data is not None:
            self.error["data"] = data


def _read_file(path: str) -> str:
    # regular files only: a device or FIFO could block the server or never end
    if not os.path.isfile(path):
        raise ValueError(f"not a file: {path}")
    with open(path, "rb") as fh:
        raw = fh.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError(f"file is too large (limit {MAX_BYTES} bytes)")
    return _decode(raw)


def _diagnose(args: dict) -> str:
    path, content = args.get("path"), args.get("content")
    cloud, lang = args.get("cloud"), args.get("lang", "en")
    if (path is None) == (content is None):
        raise ValueError("give exactly one of 'path' or 'content'")
    if not isinstance(path if content is None else content, str):
        raise TypeError("'path' and 'content' must be strings")
    if lang not in ("en", "es"):
        raise ValueError("'lang' must be 'en' or 'es'")
    data = json.loads(_read_file(path) if content is None else content)
    events = normalize(data, None if cloud is None else Cloud(cloud))
    return to_json(localize([diagnose(e) for e in events], lang), lang)


def _call_tool(params: dict) -> dict:
    if params.get("name") != _TOOL["name"]:
        raise _RPCError(-32602, f"Unknown tool: {redact(str(params.get('name')))}")
    args = params.get("arguments", {})
    if not isinstance(args, dict):
        raise _RPCError(-32602, "'arguments' must be an object")
    try:
        text, failed = _diagnose(args), False
    except RecursionError:
        text, failed = "error: JSON nesting too deep", True
    except (OSError, TypeError, ValueError) as exc:  # JSONDecodeError is a ValueError
        text, failed = redact(f"error: {exc}"), True
    return {"content": [{"type": "text", "text": text}], "isError": failed}


def _handle(method: str, params: dict) -> dict:
    meta = params.get("_meta")
    modern = isinstance(meta, dict) and _VERSION_KEY in meta
    if modern:
        if meta[_VERSION_KEY] != MODERN:
            data = {"supported": [MODERN], "requested": meta[_VERSION_KEY]}
            raise _RPCError(-32022, "Unsupported protocol version", data)
        if not isinstance(meta.get(_CAPS_KEY), dict):
            raise _RPCError(-32602, f"Missing _meta field: {_CAPS_KEY}")

    if method == "initialize" and not modern:
        asked = params.get("protocolVersion")
        return {
            "protocolVersion": asked if asked in LEGACY else LEGACY[0],
            "capabilities": {"tools": {}},
            "serverInfo": _SERVER,
            "instructions": _INSTRUCTIONS,
        }
    if method == "ping" and not modern:
        return {}
    if method == "server/discover" and modern:
        result = {
            "supportedVersions": [MODERN],
            "capabilities": {"tools": {}},
            "instructions": _INSTRUCTIONS,
            **_CACHE,
        }
    elif method == "tools/list":
        result = {"tools": [_TOOL], **(_CACHE if modern else {})}
    elif method == "tools/call":
        result = _call_tool(params)
    else:
        raise _RPCError(-32601, "Method not found")
    if modern:
        result["resultType"] = "complete"
        result["_meta"] = {"io.modelcontextprotocol/serverInfo": _SERVER}
    return result


def _respond(line: bytes) -> dict | None:
    """The reply to one input line, or None when the message must not be answered."""
    req_id = None
    try:
        try:
            msg = json.loads(line.decode("utf-8"))
        except (ValueError, RecursionError):
            raise _RPCError(-32700, "Parse error") from None
        if not isinstance(msg, dict):
            raise _RPCError(-32600, "Invalid request")
        method = msg.get("method")
        if method is None and ("result" in msg or "error" in msg):
            return None  # a response; this server sends no requests
        if "id" not in msg and isinstance(method, str):
            return None  # notification
        req_id = msg.get("id")
        if not isinstance(method, str) or not isinstance(req_id, (str, int)):
            req_id = None
            raise _RPCError(-32600, "Invalid request")
        params = msg.get("params", {})
        if not isinstance(params, dict):
            raise _RPCError(-32602, "'params' must be an object")
        return {"jsonrpc": "2.0", "id": req_id, "result": _handle(method, params)}
    except _RPCError as exc:
        return {"jsonrpc": "2.0", "id": req_id, "error": exc.error}
    except Exception as exc:  # noqa: BLE001 - one bad request must not end the session
        print(f"kagenagare mcp: {type(exc).__name__}", file=sys.stderr)
        error = {"code": -32603, "message": "Internal error"}
        return {"jsonrpc": "2.0", "id": req_id, "error": error}


def serve(stdin: BinaryIO | None = None, stdout: BinaryIO | None = None) -> int:
    """Answer messages until standard input closes."""
    stdin = stdin or sys.stdin.buffer
    stdout = stdout or sys.stdout.buffer
    try:
        for line in iter(stdin.readline, b""):
            if not line.strip():
                continue
            reply = _respond(line)
            if reply is not None:
                # ASCII JSON and a bare "\n": same bytes on every platform and console
                stdout.write(json.dumps(reply).encode("ascii") + b"\n")
                stdout.flush()
    except (KeyboardInterrupt, BrokenPipeError):
        pass
    return 0
