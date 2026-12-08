import json
from pathlib import Path

import pytest

from kagenagare import llm
from kagenagare.classify import diagnose
from kagenagare.cli import main
from kagenagare.connectors import detect_cloud, normalize
from kagenagare.models import Category, Cloud, Diagnosis
from kagenagare.redact import redact

FX = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FX / name).read_text(encoding="utf-8"))


# ---- redaction -------------------------------------------------------------
@pytest.mark.parametrize(
    "secret",
    [
        "AKIAABCDEFGHIJKLMNOP",
        "ops@example.com",
        "10.20.30.40",
        "AccountKey=abc123SECRETvalue==",
        "https://x.blob.core.windows.net/c?sv=2024&sig=SUPERSECRET%3D&se=2026",
        "Bearer abcdefghijklmnop12345",
        "ghp_" + "a" * 36,
        "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTYifQ.abcdefghijklmnop",
    ],
)
def test_redact_removes_secret(secret):
    assert secret not in redact(f"failed with {secret} here")


def test_redact_keeps_arn_but_hides_account():
    out = redact("arn:aws:iam::123456789012:role/etl")
    assert "123456789012" not in out and "role/etl" in out


def test_redact_pem_block():
    pem = "-----BEGIN " + "PRIVATE KEY-----\nMIIabc\n-----END " + "PRIVATE KEY-----"
    assert "MIIabc" not in redact(pem)


# ---- detection / normalization ----------------------------------------------
def test_detect_each_cloud():
    assert detect_cloud(load("aws_glue_failed.json")) == Cloud.AWS
    assert detect_cloud(load("azure_adf_failed.json")) == Cloud.AZURE
    assert detect_cloud(load("gcp_dataflow_failed.json")) == Cloud.GCP
    assert detect_cloud({"hello": "world"}) is None


def test_only_failed_runs_are_returned():
    assert [e.run_id for e in normalize(load("aws_glue_failed.json"))] == ["jr_111", "jr_113"]
    assert [e.run_id for e in normalize(load("azure_adf_failed.json"))] == ["adf-1"]


def test_unknown_input_raises():
    with pytest.raises(ValueError):
        normalize({"foo": 1})


# ---- classification ---------------------------------------------------------
def test_classification_per_cloud():
    cats = {
        e.run_id: diagnose(e).category
        for f in ("aws_glue_failed.json", "azure_adf_failed.json", "gcp_dataflow_failed.json")
        for e in normalize(load(f))
    }
    assert cats["jr_111"] == Category.PERMISSION
    assert cats["jr_113"] == Category.OUT_OF_MEMORY
    assert cats["adf-1"] == Category.SCHEMA
    assert cats["2026-12-01_00_00_00-123"] == Category.THROTTLING


def test_unknown_error_is_low_confidence():
    e = normalize(
        {"JobRun": {"Id": "x", "JobName": "j", "JobRunState": "FAILED", "ErrorMessage": "zzz qqq"}}
    )[0]
    d = diagnose(e)
    assert d.category == Category.UNKNOWN and d.confidence < 0.5


# ---- privacy: what the LLM would receive ------------------------------------
def test_llm_prompt_is_redacted():
    e = normalize(load("aws_glue_failed.json"))[0]
    prompt = llm.build_prompt(diagnose(e))
    for leaked in ("AKIAABCDEFGHIJKLMNOP", "ops@example.com", "123456789012"):
        assert leaked not in prompt


def test_llm_requires_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    e = normalize(load("aws_glue_failed.json"))[0]
    with pytest.raises(llm.LLMError):
        llm.analyze(diagnose(e))


# ---- CLI ----------------------------------------------------------------------
def test_cli_text_and_exit_code(capsys):
    rc = main(["diagnose", str(FX / "aws_glue_failed.json")])
    out = capsys.readouterr().out
    assert rc == 1 and "permission_denied" in out
    assert "AKIAABCDEFGHIJKLMNOP" not in out and "ops@example.com" not in out


def test_cli_json_is_valid(capsys):
    main(["diagnose", str(FX / "gcp_dataflow_failed.json"), "--format", "json"])
    data = json.loads(capsys.readouterr().out)
    assert data[0]["category"] == "throttling_or_quota"


def test_cli_bad_input_returns_2(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("not json")
    assert main(["diagnose", str(bad)]) == 2


def test_diagnosis_type():
    e = normalize(load("azure_adf_failed.json"))[0]
    assert isinstance(diagnose(e), Diagnosis)
