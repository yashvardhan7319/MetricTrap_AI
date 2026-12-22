"""Split conformal uncertainty calibration and empirical coverage verification."""

import numpy as np


def calibrate_conformal_radii(y_cal: np.ndarray, pred_cal: np.ndarray, alpha: float = 0.10) -> np.ndarray:
    """Compute finite-sample conformal half-widths for (1 - alpha) prediction intervals."""
    residuals = np.abs(y_cal - pred_cal)
    n = len(residuals)
    if n == 0:
        return np.zeros(y_cal.shape[-1], dtype=float)
    rank = min(n, int(np.ceil((n + 1) * (1.0 - alpha))))
    return np.partition(residuals, rank - 1, axis=0)[rank - 1]


def evaluate_interval_coverage(y_true: np.ndarray, pred: np.ndarray, radii: np.ndarray) -> dict:
    lower = np.maximum(0.0, pred - radii)
    upper = pred + radii
    covered = (y_true >= lower) & (y_true <= upper)
    per_target = covered.mean(axis=0)
    return {
        "overall_coverage": round(float(covered.mean()), 4),
        "urgent_coverage": round(float(per_target[0]), 4),
        "routine_coverage": round(float(per_target[1]), 4),
        "radii": [round(float(r), 4) for r in radii],
    }
