"""GCP Dataflow job JSON (optionally with a ``messages`` list of job messages)."""

from __future__ import annotations

from ..models import Cloud, FailureEvent

_FAILED = {"JOB_STATE_FAILED", "JOB_STATE_CANCELLED", "JOB_STATE_UPDATED"}
_BAD_IMPORTANCE = {"JOB_MESSAGE_ERROR", "JOB_MESSAGE_WARNING"}


def _jobs(data: object) -> list[dict]:
    if isinstance(data, dict):
        if isinstance(data.get("jobs"), list):
            return [j for j in data["jobs"] if isinstance(j, dict)]
        if "currentState" in data:
            return [data]
    if isinstance(data, list):
        return [j for j in data if isinstance(j, dict) and "currentState" in j]
    return []


def matches(data: object) -> bool:
    return bool(_jobs(data))


def parse(data: object) -> list[FailureEvent]:
    events = []
    for job in _jobs(data):
        state = str(job.get("currentState", ""))
        if state not in _FAILED:
            continue
        msgs = job.get("messages") or []
        errors = [
            str(m.get("messageText", "")) for m in msgs
            if isinstance(m, dict) and m.get("messageImportance") in _BAD_IMPORTANCE
        ]
        events.append(FailureEvent(
            cloud=Cloud.GCP,
            service="dataflow",
            pipeline=str(job.get("name", "unknown")),
            run_id=str(job.get("id", "")),
            status=state,
            message=" | ".join(errors) or str(job.get("statusMessage", "")),
            started_at=str(job.get("createTime", "")),
        ))
    return events
