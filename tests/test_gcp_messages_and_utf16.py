import json

from kagenagare.classify import diagnose
from kagenagare.cli import main
from kagenagare.connectors import detect_cloud, normalize
from kagenagare.models import Category, Cloud

# Shape documented for projects.locations.jobs.messages.list (ListJobMessagesResponse).
RESPONSE = {
    "jobMessages": [
        {
            "id": "1",
            "time": "2026-12-01T00:00:01Z",
            "messageText": "Worker pool started.",
            "messageImportance": "JOB_MESSAGE_BASIC",
        },
        {
            "id": "2",
            "time": "2026-12-01T00:01:00Z",
            "messageImportance": "JOB_MESSAGE_WARNING",
            "messageText": "Autoscaling is slow.",
        },
        {
            "id": "3",
            "time": "2026-12-01T00:02:00Z",
            "messageImportance": "JOB_MESSAGE_ERROR",
            "messageText": "RESOURCE_EXHAUSTED: Quota 'CPUS' exceeded. Limit 24 in region us-central1.",
        },
    ],
    "nextPageToken": "",
}


def test_job_messages_response_is_detected_as_gcp():
    assert detect_cloud(RESPONSE) == Cloud.GCP


def test_only_error_messages_become_the_failure_text():
    (event,) = normalize(RESPONSE)
    assert "RESOURCE_EXHAUSTED" in event.message
    assert "Worker pool started" not in event.message and "Autoscaling" not in event.message
    assert event.started_at == "2026-12-01T00:02:00Z"
    assert diagnose(event).category == Category.THROTTLING


def test_messages_without_errors_report_nothing():
    quiet = {"jobMessages": [dict(RESPONSE["jobMessages"][0]), dict(RESPONSE["jobMessages"][1])]}
    assert normalize(quiet) == []


def test_empty_and_malformed_message_lists_do_not_crash():
    assert normalize({"jobMessages": []}) == []
    assert (
        normalize({"jobMessages": [None, 3, "x", {"messageImportance": "JOB_MESSAGE_ERROR"}]}) == []
    )


def test_job_with_messages_still_works():
    job = {
        "id": "j1",
        "name": "stream",
        "currentState": "JOB_STATE_FAILED",
        "messages": RESPONSE["jobMessages"],
    }
    (event,) = normalize(job)
    assert event.pipeline == "stream" and "RESOURCE_EXHAUSTED" in event.message


def test_cli_reads_utf16_file_like_windows_powershell_5(tmp_path, capsys):
    payload = json.dumps(RESPONSE)
    for name, data in {
        "le": b"\xff\xfe" + payload.encode("utf-16-le"),
        "be": b"\xfe\xff" + payload.encode("utf-16-be"),
        "utf8bom": b"\xef\xbb\xbf" + payload.encode("utf-8"),
    }.items():
        f = tmp_path / f"{name}.json"
        f.write_bytes(data)
        assert main(["diagnose", str(f), "--format", "json"]) == 1, name
        assert json.loads(capsys.readouterr().out)[0]["category"] == "throttling_or_quota", name
