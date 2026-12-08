import json
import pathlib
import xml.dom.minidom
from urllib.parse import urlparse

from kagenagare.classify import diagnose
from kagenagare.cli import main
from kagenagare.connectors import normalize
from kagenagare.guidance import DOCS, PLAIN, explain, references
from kagenagare.i18n import localize
from kagenagare.models import Category, Cloud, FailureEvent
from kagenagare.report import to_markdown
from kagenagare.report_html import to_html, to_junit

EVENT = FailureEvent(
    cloud=Cloud.AWS,
    service="glue",
    pipeline="orders-etl <b>",
    run_id="jr_1",
    status="FAILED",
    message="AccessDenied for AKIAABCDEFGHIJKLMNOP user bob@example.com",
    started_at="2026-12-01T00:00:00Z",
)


def test_every_category_and_cloud_has_plain_text_and_official_docs():
    for cat in Category:
        en, es = PLAIN[cat]
        assert en and es and en != es
        for cloud in Cloud:
            refs = DOCS[(cat, cloud)]
            assert 1 <= len(refs) <= 3
            for title, url in refs:
                assert title and url.startswith("https://")


def test_docs_point_to_the_right_vendor():
    hosts = {
        Cloud.AWS: "docs.aws.amazon.com",
        Cloud.AZURE: "learn.microsoft.com",
        Cloud.GCP: "cloud.google.com",
    }
    for (_cat, cloud), refs in DOCS.items():
        assert all(urlparse(u).hostname == hosts[cloud] for _t, u in refs)


def test_diagnosis_carries_explanation_and_references():
    d = diagnose(EVENT)
    assert d.explanation == explain(d.category)
    assert d.references == references(d.category, Cloud.AWS)
    assert d.to_dict()["references"][0]["url"].startswith("https://")


def test_spanish_localization_translates_explanation():
    d = diagnose(EVENT)
    (es,) = localize([d], "es")
    assert es.explanation == explain(d.category, "es") and es.explanation != d.explanation


def test_html_report_is_escaped_redacted_and_self_contained():
    html = to_html([diagnose(EVENT)])
    assert "<b>" not in html and "&lt;b&gt;" in html  # pipeline name escaped
    assert "AKIAABCDEFGHIJKLMNOP" not in html and "bob@example.com" not in html
    assert "<script" not in html.lower()
    assert "http://" not in html and "src=" not in html  # no external resources
    assert "In simple terms" in html
    refs = diagnose(EVENT).references
    assert refs and all(urlparse(r["url"]).hostname == "docs.aws.amazon.com" for r in refs)
    assert all(r["url"] in html for r in refs)


def test_html_report_spanish_and_empty():
    assert "En palabras sencillas" in to_html(localize([diagnose(EVENT)], "es"), "es")
    assert "No failed runs found" in to_html([])


def test_junit_is_valid_xml_with_one_failure_per_run():
    out = to_junit([diagnose(EVENT), diagnose(EVENT)])
    doc = xml.dom.minidom.parseString(out)
    assert len(doc.getElementsByTagName("failure")) == 2
    assert "AKIAABCDEFGHIJKLMNOP" not in out and "bob@example.com" not in out
    assert 'tests="2"' in out


def test_junit_survives_control_characters():
    ev = FailureEvent(Cloud.GCP, "dataflow", "p\x00\x08q", "r", "FAILED", "boom\x0b")
    xml.dom.minidom.parseString(to_junit([diagnose(ev)]))


def test_markdown_includes_official_docs():
    assert "**Official documentation**" in to_markdown([diagnose(EVENT)])


def test_cli_new_formats_and_lang(tmp_path, capsys):
    f = tmp_path / "g.json"
    f.write_text(
        json.dumps(
            {
                "JobRuns": [
                    {
                        "JobName": "j",
                        "Id": "1",
                        "JobRunState": "FAILED",
                        "ErrorMessage": "AccessDenied",
                    }
                ]
            }
        )
    )
    assert main(["diagnose", str(f), "--format", "html", "--lang", "es"]) == 1
    assert "En palabras sencillas" in capsys.readouterr().out
    assert main(["diagnose", str(f), "--format", "junit"]) == 1
    xml.dom.minidom.parseString(capsys.readouterr().out)


def test_existing_fixture_events_still_diagnose():
    path = pathlib.Path(__file__).parent / "fixtures" / "azure_adf_failed.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert all(diagnose(e).references for e in normalize(data))
