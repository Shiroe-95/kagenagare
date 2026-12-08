"""Normalizers: turn raw cloud API/CLI JSON into :class:`FailureEvent` objects.

They are pure functions over already-fetched JSON (``aws glue get-job-runs``,
``az datafactory pipeline-run query-by-factory``, ``gcloud dataflow jobs ...``),
so they need no credentials and no cloud SDKs.
"""

from __future__ import annotations

from ..models import Cloud, FailureEvent
from . import aws_glue, azure_adf, gcp_dataflow

__all__ = ["detect_cloud", "normalize"]


def detect_cloud(data: object) -> Cloud | None:
    if aws_glue.matches(data):
        return Cloud.AWS
    if azure_adf.matches(data):
        return Cloud.AZURE
    if gcp_dataflow.matches(data):
        return Cloud.GCP
    return None


def normalize(data: object, cloud: Cloud | None = None) -> list[FailureEvent]:
    cloud = cloud or detect_cloud(data)
    if cloud is None:
        raise ValueError(
            "Could not detect the cloud from the input; pass --cloud aws|azure|gcp."
        )
    mod = {Cloud.AWS: aws_glue, Cloud.AZURE: azure_adf, Cloud.GCP: gcp_dataflow}[cloud]
    return mod.parse(data)
