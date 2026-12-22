"""Environment profile metadata and CSV arrival profile import routes."""
from fastapi import APIRouter, HTTPException

from ...simulation.workload import parse_arrival_csv, partitions, profiles
from ..schemas.requests import ArrivalCsvImportRequest

router = APIRouter(prefix="/api/environments", tags=["environments"])


@router.get("/profiles")
def get_profiles_summary():
    data = profiles()
    train_days, val_days, test_days = partitions()
    return {
        "source": data["source"],
        "events": data["events"],
        "incidents": data["incidents"],
        "eligible_days": len(data["days"]),
        "split_counts": [len(train_days), len(val_days), len(test_days)],
        "split_ranges": [
            [train_days[0]["date"], train_days[-1]["date"]],
            [val_days[0]["date"], val_days[-1]["date"]],
            [test_days[0]["date"], test_days[-1]["date"]],
        ],
        "priority_counts": data["priority_counts"],
        "sha256": data["sha256"],
        "configurable_ranges": {
            "num_agents": [1, 20],
            "shift_minutes": [240, 720],
            "routine_minutes": [10, 30],
            "urgent_minutes": [10, 60],
            "deadline_minutes": [10, 120],
            "cooperation_modes": ["independent", "team_shared_bonus"],
            "service_variability": ["deterministic", "bounded_stochastic"],
        },
    }


@router.post("/profiles/import")
def import_arrival_profile(body: ArrivalCsvImportRequest):
    try:
        parsed = parse_arrival_csv(body.csv_text)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"name": body.name, **parsed}
