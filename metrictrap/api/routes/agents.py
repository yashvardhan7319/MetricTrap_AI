"""Agent capability disclosure route."""
from fastapi import APIRouter

from ...ml.reinforcement_learning.trainer import FIXED_BASELINES, IMPLEMENTED_ALGORITHMS

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.get("/capabilities")
def capabilities():
    return {
        "implemented": list(IMPLEMENTED_ALGORITHMS),
        "planned": ["qmix"],
        "fixed_baselines": list(FIXED_BASELINES),
    }
