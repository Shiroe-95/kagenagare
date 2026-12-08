"""Common, cloud-neutral data model."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum


class Cloud(str, Enum):
    AWS = "aws"
    AZURE = "azure"
    GCP = "gcp"


class Category(str, Enum):
    PERMISSION = "permission_denied"
    OUT_OF_MEMORY = "out_of_memory"
    SCHEMA = "schema_mismatch"
    TIMEOUT = "timeout"
    THROTTLING = "throttling_or_quota"
    NETWORK = "network_or_connectivity"
    MISSING_RESOURCE = "missing_resource"
    DATA_QUALITY = "data_quality"
    CONFIG = "configuration_error"
    UNKNOWN = "unknown"


@dataclass
class FailureEvent:
    """One failed pipeline/job/activity run, normalized across clouds."""

    cloud: Cloud
    service: str  # e.g. "glue", "data-factory", "dataflow"
    pipeline: str
    run_id: str
    status: str
    message: str
    error_code: str = ""
    started_at: str = ""
    activity: str = ""

    def to_dict(self) -> dict:
        d = asdict(self)
        d["cloud"] = self.cloud.value
        return d


@dataclass
class Diagnosis:
    event: FailureEvent
    category: Category
    confidence: float  # 0..1, heuristic
    summary: str
    likely_causes: list[str] = field(default_factory=list)
    suggested_actions: list[str] = field(default_factory=list)
    evidence: list[str] = field(default_factory=list)
    source: str = "rules"  # "rules" or "rules+llm"
    ai_analysis: str = ""
    explanation: str = ""  # plain-language meaning of the category
    references: list[dict[str, str]] = field(default_factory=list)  # official docs

    def to_dict(self) -> dict:
        return {
            "event": self.event.to_dict(),
            "category": self.category.value,
            "confidence": round(self.confidence, 2),
            "summary": self.summary,
            "likely_causes": self.likely_causes,
            "suggested_actions": self.suggested_actions,
            "evidence": self.evidence,
            "source": self.source,
            "ai_analysis": self.ai_analysis,
            "explanation": self.explanation,
            "references": self.references,
        }
