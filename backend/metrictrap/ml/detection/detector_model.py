"""Trusted local detector checkpoints and inference-only reliability metrics."""

import base64
import hashlib
import pickle

import numpy as np
import sklearn
from sklearn.metrics import (average_precision_score, balanced_accuracy_score, brier_score_loss,
                             matthews_corrcoef, roc_auc_score, roc_curve, precision_recall_curve)

from ..evaluation.datasets import FEATURE_NAMES, fingerprint
from .anomaly_detection import _classification_metrics


def freeze_detector(name, model, threshold, seed, training, *, configuration, columns=None,
                    calibrator=None, training_groups=()):
    """Serialize a locally fitted estimator, threshold and immutable feature contract."""
    payload = pickle.dumps((model, calibrator), protocol=5)
    columns = list(range(len(FEATURE_NAMES))) if columns is None else list(columns)
    data = {
        "schema": 1, "name": name, "seed": seed, "threshold": float(threshold),
        "features": list(FEATURE_NAMES), "columns": columns,
        "sklearn": sklearn.__version__, "configuration": configuration,
        "training_groups": sorted(set(training_groups)),
        "training_min": np.min(training, axis=0).tolist(),
        "training_max": np.max(training, axis=0).tolist(),
        "calibrated": calibrator is not None,
        "sha256": hashlib.sha256(payload).hexdigest(),
        "payload": base64.b64encode(payload).decode("ascii"),
    }
    data["model_id"] = fingerprint({k: v for k, v in data.items() if k != "payload"})
    return data


def load_detector(checkpoint):
    """Read an artifact from our own local worker, never from uploaded model bytes."""
    if checkpoint["schema"] != 1 or checkpoint["features"] != list(FEATURE_NAMES):
        raise ValueError("Unsupported detector feature schema")
    if checkpoint["sklearn"] != sklearn.__version__:
        raise ValueError("Detector was fitted with a different scikit-learn version")
    metadata = {k: v for k, v in checkpoint.items() if k not in ("payload", "model_id")}
    if fingerprint(metadata) != checkpoint["model_id"]:
        raise ValueError("Detector metadata digest mismatch")
    payload = base64.b64decode(checkpoint["payload"], validate=True)
    if hashlib.sha256(payload).hexdigest() != checkpoint["sha256"]:
        raise ValueError("Detector payload digest mismatch")
    # Checkpoints are produced by this process and fetched from its local SQLite store.
    # Pickle is deliberately not accepted by an external API or dataset import path.
    return pickle.loads(payload)


def probabilities(model, calibrator, features):
    values = model.predict_proba(features)[:, 1]
    return calibrator.predict_proba(values.reshape(-1, 1))[:, 1] if calibrator is not None else values


def infer(checkpoint, features):
    model, calibrator = load_detector(checkpoint)
    values = np.asarray(features, dtype=float)
    if values.ndim != 2 or values.shape[1] != len(FEATURE_NAMES) or not len(values) or not np.isfinite(values).all():
        raise ValueError("Detector expects finite rows with the versioned feature order")
    scores = probabilities(model, calibrator, values[:, checkpoint["columns"]])
    beyond = ((values < checkpoint["training_min"]) | (values > checkpoint["training_max"])).sum(axis=1)
    abstain = (beyond >= 3) | (np.abs(scores - checkpoint["threshold"]) < 0.1)
    return scores, scores >= checkpoint["threshold"], abstain


def _safe_metrics(y, pred, score):
    result = _classification_metrics(y, pred)
    two_classes = len(np.unique(y)) == 2
    result.update(
        samples=len(y), positives=int(y.sum()),
        balanced_accuracy=round(float(balanced_accuracy_score(y, pred)), 4) if two_classes else None,
        mcc=round(float(matthews_corrcoef(y, pred)), 4) if two_classes else None,
        roc_auc=round(float(roc_auc_score(y, score)), 4) if two_classes else None,
        pr_auc=round(float(average_precision_score(y, score)), 4) if two_classes else None,
        brier=round(float(brier_score_loss(y, score, pos_label=1)), 4),
    )
    return result


def grouped_accuracy_interval(y, pred, groups, seed=1234, repetitions=500):
    """Bootstrap whole base/date groups, keeping correlated policy predictions together."""
    keys, inverse = np.unique(groups, return_inverse=True)
    if len(keys) < 2:
        return None
    correct = np.bincount(inverse, weights=(y == pred))
    counts = np.bincount(inverse)
    rng = np.random.default_rng(seed)
    picks = rng.integers(len(keys), size=(repetitions, len(keys)))
    rates = correct[picks].sum(axis=1) / counts[picks].sum(axis=1)
    return np.quantile(rates, [0.025, 0.975]).round(4).tolist()


def evaluate_frozen(checkpoint, features, labels, groups, *, observations=None):
    y = np.asarray(labels, dtype=int)
    if not np.isin(y, [0, 1]).all() or len(y) != len(groups):
        raise ValueError("Invalid evaluation labels or groups")
    score, pred, abstain = infer(checkpoint, features)
    if len(y) != len(pred):
        raise ValueError("Feature and label lengths differ")
    result = _safe_metrics(y, pred, score)
    result["groups"] = len(set(groups))
    result["accuracy_ci95"] = grouped_accuracy_interval(y, pred, groups)
    result["coverage"] = round(float((~abstain).mean()), 4)
    result["selective_accuracy"] = round(float((pred[~abstain] == y[~abstain]).mean()), 4) if (~abstain).any() else None
    result["calibration"] = []
    for index in range(10):
        mask = (score >= index / 10) & (score < (index + 1) / 10 if index < 9 else score <= 1)
        if mask.any():
            result["calibration"].append({"confidence": round(float(score[mask].mean()), 4),
                                          "frequency": round(float(y[mask].mean()), 4), "count": int(mask.sum())})
    if len(np.unique(y)) == 2:
        fpr, tpr, _ = roc_curve(y, score)
        precision, recall, _ = precision_recall_curve(y, score)
        result["roc_curve"] = [[round(float(a), 5), round(float(b), 5)] for a, b in zip(fpr, tpr)]
        result["pr_curve"] = [[round(float(a), 5), round(float(b), 5)] for a, b in zip(recall, precision)]
    if observations is not None:
        if len(observations) != len(y):
            raise ValueError("Observation metadata length differs from labels")
        result["predictions"] = [
            {"observation": obs, "label": int(label), "score": round(float(prob), 6),
             "prediction": int(p), "abstained": bool(a), "group": str(group)}
            for obs, label, prob, p, a, group in zip(observations, y, score, pred, abstain, groups)
        ]
    return result
