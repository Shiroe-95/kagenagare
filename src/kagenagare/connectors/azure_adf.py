"""Azure Data Factory: pipeline runs and activity runs (``az datafactory ... query``)."""

from __future__ import annotations

from ..models import Cloud, FailureEvent
from ._util import text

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
        status = text(r.get("status"))
        if status.lower() not in _FAILED:
            continue
        raw_err = r.get("error")
        err: dict = raw_err if isinstance(raw_err, dict) else {}
        is_activity = "activityRunId" in r
        events.append(
            FailureEvent(
                cloud=Cloud.AZURE,
                service="data-factory",
                pipeline=text(r.get("pipelineName"), "unknown"),
                run_id=text(r.get("activityRunId") if is_activity else r.get("runId")),
                status=status,
                message=text(err.get("message") or r.get("message")),
                error_code=text(err.get("errorCode")),
                started_at=text(r.get("activityRunStart") or r.get("runStart")),
                activity=text(r.get("activityName")),
            )
        )
    return events
