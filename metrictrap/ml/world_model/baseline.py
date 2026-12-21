"""Persistence baseline for one-hour-ahead urgent backlog forecasting."""
import numpy as np


def persistence_forecast(queues: np.ndarray) -> np.ndarray:
    """Carry the last observed urgent backlog at each hour boundary forward."""
    return queues[:, :-1:6]


def persistence_mae(queues: np.ndarray, actual: np.ndarray) -> float:
    return float(np.abs(persistence_forecast(queues) - actual).mean())
