"""Gradient-boosted tree multi-output world model (Histogram GBDT)."""
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.multioutput import MultiOutputRegressor


class GBDTWorldModel:
    """Multi-output Histogram GBDT predicting [urgent, routine, throughput, utilization]."""

    def __init__(self, seed: int = 42, max_iter: int = 80, max_depth: int = 5):
        base = HistGradientBoostingRegressor(
            max_iter=max_iter,
            max_depth=max_depth,
            learning_rate=0.08,
            random_state=seed,
        )
        self.model = MultiOutputRegressor(base)

    def fit(self, x: np.ndarray, y: np.ndarray) -> "GBDTWorldModel":
        self.model.fit(x, y)
        return self

    def predict(self, x: np.ndarray) -> np.ndarray:
        return np.maximum(0.0, self.model.predict(x))
