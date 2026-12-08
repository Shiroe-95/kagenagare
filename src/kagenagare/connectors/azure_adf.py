"""Azure Data Factory: pipeline runs and activity runs (``az datafactory ... query``)."""

from __future__ import annotations

from ..models import Cloud, FailureEvent

_FAILED = {"failed", "cancelled", "canceling", "timedout"}


def _items(data: object) -> list[dict]:
    if isinstance(data, dict):
        if isinstance(data.get("value"), list):
            return [r for r in data["value"] if isinstance(r, dict)]
        if "runId" in data or "activityRunId" in data:
            return [data]
    if isinstance(data, list):
        return [r for r in data if isinstance(r, dict)]
    return []


def matches(data: object) -> bool:
    return any(
        "runId" in r or "pipelineRunId" in r or "activityRunId" in r for r in _items(data)
    ) and any("pipelineName" in r or "activityName" in r for r in _items(data))


def parse(data: object) -> list[FailureEvent]:
    events = []
    for r in _items(data):
        status = str(r.get("status", ""))
        if status.lower() not in _FAILED:
            continue
        raw_err = r.get("error")
        err: dict = raw_err if isinstance(raw_err, dict) else {}
        is_activity = "activityRunId" in r
        events.append(FailureEvent(
            cloud=Cloud.AZURE,
            service="data-factory",
            pipeline=str(r.get("pipelineName", "unknown")),
            run_id=str(r.get("activityRunId" if is_activity else "runId", r.get("runId", ""))),
            status=status,
            message=str(err.get("message") or r.get("message") or ""),
            error_code=str(err.get("errorCode") or ""),
            started_at=str(r.get("activityRunStart") or r.get("runStart") or ""),
            activity=str(r.get("activityName", "")),
        ))
    return events
