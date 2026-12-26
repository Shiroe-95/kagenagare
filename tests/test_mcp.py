"""MCP server over stdio: both protocol eras, the diagnose tool and its failure modes."""

import io
import json
from pathlib import Path

import pytest

from kagenagare import mcp

_FIXTURE = Path(__file__).parent / "fixtures" / "aws_glue_failed.json"
_EMAIL = "ops" + "@" + "example.com"  # built at runtime: no literal address
_GLUE = json.dumps(
    {
        "JobRun": {
            "Id": "x",
            "JobName": "j",
            "JobRunState": "FAILED",
            "ErrorMessage": f"Access Denied for {_EMAIL}",
        }
    }
)


def _talk(*messages) -> list[dict]:
    raw = b"".join(
        (m if isinstance(m, bytes) else json.dumps(m).encode()) + b"\n" for m in messages
    )
    out = io.BytesIO()
    assert mcp.serve(io.BytesIO(raw), out) == 0
    return [json.loads(line) for line in out.getvalue().splitlines()]


def _req(method, params=None, id=1):
    msg = {"jsonrpc": "2.0", "id": id, "method": method}
    if params is not None:
        msg["params"] = params
    return msg


def _meta(version="2026-07-28"):
    return {
        "io.modelcontextprotocol/protocolVersion": version,
        "io.modelcontextprotocol/clientCapabilities": {},
    }


def _call(args, name="diagnose_pipeline_failure"):
    [res] = _talk(_req("tools/call", {"name": name, "arguments": args}))
    return res


def _text(res) -> str:
    return res["result"]["content"][0]["text"]


@pytest.mark.parametrize(
    "asked, answered",
    [("2025-11-25", "2025-11-25"), ("2025-06-18", "2025-06-18"), ("1999-01-01", "2025-11-25")],
)
def test_initialize_negotiates_version(asked, answered):
    [res] = _talk(_req("initialize", {"protocolVersion": asked, "capabilities": {}}))
    assert res["result"]["protocolVersion"] == answered
    assert res["result"]["capabilities"] == {"tools": {}}
    assert res["result"]["serverInfo"]["name"] == "kagenagare"


def test_notifications_and_client_responses_get_no_reply():
    out = _talk(
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 9, "result": {}},
        _req("ping", id="a"),
    )
    assert out == [{"jsonrpc": "2.0", "id": "a", "result": {}}]


def test_discover_and_list_modern():
    disc, listed = _talk(
        _req("server/discover", {"_meta": _meta()}),
        _req("tools/list", {"_meta": _meta()}, id=2),
    )
    assert disc["result"]["supportedVersions"] == ["2026-07-28"]
    for res in (disc, listed):
        assert res["result"]["resultType"] == "complete"
        assert res["result"]["ttlMs"] >= 0
        assert res["result"]["cacheScope"] == "public"
    [tool] = listed["result"]["tools"]
    assert tool["name"] == "diagnose_pipeline_failure"
    assert tool["inputSchema"]["type"] == "object"


def test_modern_unsupported_version_and_missing_capabilities():
    bad_version, no_caps = _talk(
        _req("tools/list", {"_meta": _meta("1900-01-01")}),
        _req("tools/list", {"_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28"}}),
    )
    assert bad_version["error"]["code"] == -32022
    assert bad_version["error"]["data"] == {"supported": ["2026-07-28"], "requested": "1900-01-01"}
    assert no_caps["error"]["code"] == -32602


@pytest.mark.parametrize(
    "line, code",
    [
        (b"not json", -32700),
        (b"\xff\xfe", -32700),
        (b"[" * 100_000, -32700),
        (b"[]", -32600),
        (json.dumps(_req("nope")).encode(), -32601),
        (json.dumps(_req("tools/list", [1])).encode(), -32602),
    ],
    ids=["garbage", "bad-utf8", "too-deep", "batch", "unknown-method", "params-not-object"],
)
def test_protocol_errors_do_not_stop_the_server(line, code):
    err, pong = _talk(line, _req("ping", id=2))
    assert err["error"]["code"] == code
    assert pong["result"] == {}


def test_unknown_tool():
    assert _call({}, name="delete_everything")["error"]["code"] == -32602


def test_diagnose_content_is_redacted():
    res = _call({"content": _GLUE})
    assert res["result"]["isError"] is False
    [dx] = json.loads(_text(res))
    assert dx["category"] == "permission_denied"
    assert _EMAIL not in json.dumps(res)


def test_diagnose_path_and_spanish():
    res = _call({"path": str(_FIXTURE), "lang": "es"})
    found = json.loads(_text(res))
    assert [d["category"] for d in found] == ["permission_denied", "out_of_memory"]
    assert "permiso" in found[0]["likely_causes"][0]


def test_modern_call_is_marked_complete():
    [res] = _talk(
        _req(
            "tools/call",
            {
                "name": "diagnose_pipeline_failure",
                "arguments": {"content": _GLUE},
                "_meta": _meta(),
            },
        )
    )
    assert res["result"]["resultType"] == "complete"


@pytest.mark.parametrize(
    "args",
    [
        {},
        {"path": "a", "content": "b"},
        {"content": 5},
        {"content": "{"},
        {"content": '{"hello": 1}'},
        {"content": _GLUE, "cloud": "oracle"},
        {"content": _GLUE, "lang": "fr"},
        {"path": "does-not-exist.json"},
    ],
)
def test_bad_arguments_are_tool_errors(args):
    res = _call(args)
    assert res["result"]["isError"] is True
    assert _text(res)


def test_path_to_a_secret_file_never_echoes_its_content(tmp_path):
    secret = tmp_path / "secrets.env"
    secret.write_text("DB_PASSWORD=hunter2-very-secret\n", encoding="utf-8")
    res = _call({"path": str(secret)})
    assert res["result"]["isError"] is True
    assert "hunter2" not in json.dumps(res)


def test_path_must_be_a_regular_file_of_sane_size(tmp_path, monkeypatch):
    assert _call({"path": str(tmp_path)})["result"]["isError"] is True
    monkeypatch.setattr(mcp, "MAX_BYTES", 10)
    assert "too large" in _text(_call({"path": str(_FIXTURE)}))
