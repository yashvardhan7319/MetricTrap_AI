"""Evidence-backed analytics, reward-hacking discrepancy findings, and anomaly benchmark routes."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from ...ml.detection.anomaly_detection import evaluate_anomaly_detectors
from ...services.reporting import compute_findings
from ..dependencies import get_store

router = APIRouter(prefix="/api/runs", tags=["analytics"])


class AnomalyBenchmarkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    seed: int = Field(default=42, ge=1, le=999999)
    train_shifts: int = Field(default=150, ge=50, le=500)
    eval_shifts: int = Field(default=60, ge=20, le=200)


@router.post("/anomaly-benchmark")
def anomaly_benchmark(body: AnomalyBenchmarkRequest):
    return evaluate_anomaly_detectors(**body.model_dump())


@router.get("/{run_id}/findings")
def findings(run_id: str):
    database = get_store()
    try:
        report = database.artifact(run_id, "report")
    except KeyError:
        raise HTTPException(404, "Unknown run")
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    if "settings" not in report:
        raise HTTPException(409, "Select the parent experiment")
    return compute_findings(report)
