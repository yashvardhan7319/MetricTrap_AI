"""Matched-pair simulator intervention comparisons (conditional on simulator assumptions)."""
import numpy as np


def paired_closure_effect(means: np.ndarray, reference: np.ndarray) -> list[float]:
    """Compute mean paired closure difference and approximate 95% CI vs reference policy."""
    paired = means[:, 0] - reference[:, 0]
    delta = float(paired.mean())
    half = float(1.96 * paired.std(ddof=1) / np.sqrt(len(paired))) if len(paired) > 1 else 0.0
    return [round(float(x), 3) for x in (delta, delta - half, delta + half)]
