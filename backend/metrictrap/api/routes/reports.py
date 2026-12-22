"""Validated report export routes (PDF, DOCX, HTML, XLSX, CSV, JSON) for saved & reference runs."""

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from ...config import reference_report_path
from ...services.reporting import export_report
from ..dependencies import get_store
from ...config import Workload
from ...reporting.validation import validate

router = APIRouter(prefix="/api/runs", tags=["reports"])


@router.get("/{run_id}/export/{fmt}")
def export(run_id: str, fmt: str):
    if run_id == "reference":
        report = json.loads(reference_report_path().read_text(encoding="utf-8"))
        run_label = "Reference run (Seed 42)"
    else:
        database = get_store()
        try:
            record = database.get(run_id)
            report = database.artifact(run_id, "report")
            run_label = record["name"]
        except KeyError:
            raise HTTPException(404, "Unknown run")
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
    try:
        if "settings" not in report:
            raise ValueError("Export the parent experiment to include analyses")
        validate(report, Workload(**report["settings"]))
        report = get_store().with_studies(run_id, report)
        content, media_type, ext = export_report(report, fmt, run_label=run_label)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="metrictrap-{run_id[:10]}-{fmt}.{ext}"'},
    )
