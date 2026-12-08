import http.client
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from kagenagare.ui.server import MAX_BODY, make_server

FX = Path(__file__).parent / "fixtures"


@pytest.fixture()
def srv():
    s = make_server(0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s
    s.shutdown()
    s.server_close()


def req(s, method, path, body=None, headers=None, host=None):
    port = s.server_address[1]
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    h = {"Host": host or f"127.0.0.1:{port}"}
    h.update(headers or {})
    c.request(method, path, body=body, headers=h)
    r = c.getresponse()
    data = r.read()
    c.close()
    return r, data


def post(s, payload, **kw):
    body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    headers = {"Content-Type": "application/json"} | kw.pop("headers", {})
    return req(s, "POST", "/api/diagnose", body, headers, **kw)


def test_binds_loopback_only(srv):
    assert srv.server_address[0] == "127.0.0.1"


def test_static_assets_and_security_headers(srv):
    for path in ("/", "/app.js", "/style.css", "/logo.svg", "/examples/aws.json"):
        r, data = req(srv, "GET", path)
        assert r.status == 200 and data
    r, _ = req(srv, "GET", "/")
    assert "default-src 'none'" in r.getheader("Content-Security-Policy")
    assert "unsafe-inline" not in r.getheader("Content-Security-Policy")
    assert r.getheader("X-Content-Type-Options") == "nosniff"


def test_unknown_path_and_traversal(srv):
    assert req(srv, "GET", "/../pyproject.toml")[0].status == 404
    assert req(srv, "GET", "/examples/../../secrets")[0].status == 404


def test_diagnose_returns_redacted_json(srv):
    r, data = post(srv, json.loads((FX / "aws_glue_failed.json").read_text(encoding="utf-8")))
    body = data.decode()
    assert r.status == 200
    assert "AKIAABCDEFGHIJKLMNOP" not in body and "ops@example.com" not in body
    assert json.loads(body)[0]["category"] == "permission_denied"


def test_rejects_dns_rebinding_host(srv):
    assert req(srv, "GET", "/", host="evil.example.com")[0].status == 403
    assert post(srv, {"a": 1}, host="evil.example.com")[0].status == 403


def test_rejects_cross_site_origin(srv):
    r, _ = post(srv, {"a": 1}, headers={"Origin": "https://evil.example.com"})
    assert r.status == 403


def test_rejects_wrong_content_type(srv):
    r, _ = req(srv, "POST", "/api/diagnose", b"{}", {"Content-Type": "text/plain"})
    assert r.status == 415


def test_invalid_and_unrecognised_json_give_friendly_errors(srv):
    r, data = post(srv, b"not json")
    assert r.status == 400 and "not valid JSON" in json.loads(data)["error"]
    r, data = post(srv, {"hello": "world"})
    assert r.status == 422 and "recognise" in json.loads(data)["error"]


def test_body_size_cap(srv):
    r, _ = req(
        srv,
        "POST",
        "/api/diagnose",
        b"{}",
        {"Content-Type": "application/json", "Content-Length": str(MAX_BODY + 1)},
    )
    assert r.status == 413


def test_frontend_never_uses_innerhtml():
    js = (Path(__file__).parents[1] / "src/kagenagare/ui/static/app.js").read_text(encoding="utf-8")
    for banned in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
        assert banned not in js


def test_help_survives_cp1252_pipe():
    env = {
        "PYTHONIOENCODING": "cp1252",
        "PATH": os.environ["PATH"],
        "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
    }
    r = subprocess.run(
        [sys.executable, "-m", "kagenagare", "--help"],
        check=False,
        capture_output=True,
        env=env,
        timeout=30,
    )
    assert r.returncode == 0, r.stderr.decode(errors="replace")


def test_every_rule_sentence_has_a_spanish_translation():
    from kagenagare.classify import RULES
    from kagenagare.i18n import ES

    sentences = {s for r in RULES for s in (*r.causes, *r.actions)}
    sentences |= {
        "Error text did not match any built-in rule.",
        "Inspect full logs for the run id; consider running with --llm.",
    }
    missing = sorted(s for s in sentences if s not in ES)
    assert not missing, f"add Spanish translations in kagenagare/i18n.py for: {missing}"


def test_api_translates_when_lang_es(srv):
    data = json.loads((FX / "aws_glue_failed.json").read_text(encoding="utf-8"))
    r, body = req(
        srv,
        "POST",
        "/api/diagnose?lang=es",
        json.dumps(data).encode(),
        {"Content-Type": "application/json"},
    )
    out = json.loads(body)
    assert r.status == 200
    assert out[0]["suggested_actions"][0].startswith("Identifica")
    r, body = req(
        srv,
        "POST",
        "/api/diagnose",
        json.dumps(data).encode(),
        {"Content-Type": "application/json"},
    )
    assert json.loads(body)[0]["suggested_actions"][0].startswith("Identify")


def test_report_endpoint_serves_downloads_and_rejects_unknown_format(srv):
    data = json.loads((FX / "aws_glue_failed.json").read_text(encoding="utf-8"))
    body = json.dumps(data).encode()
    hdr = {"Content-Type": "application/json"}
    r, out = req(srv, "POST", "/api/report?format=html&lang=es", body, hdr)
    assert r.status == 200 and "text/html" in r.getheader("Content-Type")
    assert b"En palabras sencillas" in out and b"<script" not in out.lower()
    r, out = req(srv, "POST", "/api/report?format=junit", body, hdr)
    assert r.status == 200 and b"<testsuites" in out
    r, _ = req(srv, "POST", "/api/report?format=exe", body, hdr)
    assert r.status == 400
