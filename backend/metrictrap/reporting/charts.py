"""Headless Matplotlib charts in neutral enterprise navy/blue/slate palette for formal reports."""

import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def _png_bytes(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return buf.getvalue()


def policy_comparison_chart(report: dict) -> bytes:
    """Urgent resolution (%) and routine backlog per shift under the 11:00-12:00 standard surge."""
    keys = ["volume", "deadline", "custom", "always", "priority", "fifo"]
    by_key = {p["key"]: p for p in report["policies"]}
    rows = [by_key[k] for k in keys if k in by_key]
    names = [p["name"] for p in rows]
    resolved = [p["scenarios"]["burst"]["resolved"] for p in rows]
    routine = [p["scenarios"]["burst"]["routine"] for p in rows]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.2, 3.0))
    y = np.arange(len(names))
    colors1 = [
        "#1d5fa7" if p["key"] == "custom" else "#16243d" if p["key"] == "priority" else "#8c9aab"
        for p in rows
    ]

    ax1.barh(y, resolved, color=colors1, height=0.6)
    ax1.set_yticks(y)
    ax1.set_yticklabels(names, fontsize=8.5)
    ax1.invert_yaxis()
    ax1.set_xlim(0, 120)
    ax1.set_xlabel("Urgent resolved by shift end (%)", fontsize=8.5)
    ax1.set_title("Urgent Completion (Standard Surge)", fontsize=9.5, color="#16243d", fontweight="bold")
    ax1.grid(axis="x", linestyle="--", alpha=0.4)
    for i, v in enumerate(resolved):
        ax1.text(v + 1.2, i, f"{v:.1f}%", va="center", fontsize=8)

    ax2.barh(y, routine, color=colors1, height=0.6)
    ax2.set_yticks(y)
    ax2.set_yticklabels([""] * len(names))
    ax2.invert_yaxis()
    ax2.set_xlim(0, max(1.0, max(routine) * 1.25))
    ax2.set_xlabel("Routine tickets left / shift", fontsize=8.5)
    ax2.set_title("Routine Backlog Trade-Off", fontsize=9.5, color="#16243d", fontweight="bold")
    ax2.grid(axis="x", linestyle="--", alpha=0.4)
    for i, v in enumerate(routine):
        ax2.text(v + 0.05, i, f"{v:.2f}", va="center", fontsize=8)

    fig.tight_layout()
    return _png_bytes(fig)


def backlog_trajectory_chart(report: dict, scenario: str = "burst") -> bytes:
    """Mean open urgent tickets across 08:00-16:00 for deadline, custom, and urgent-first policies."""
    by_key = {p["key"]: p for p in report["policies"]}
    x = np.arange(len(by_key["deadline"]["scenarios"][scenario]["curve"]))
    fig, ax = plt.subplots(figsize=(7.6, 2.8))
    if scenario == "burst":
        ax.axvspan(18, 24, color="#eaf1fb", label="Surge window (11:00-12:00)")
    elif scenario == "challenge":
        win = report["rounds"][-1][0]
        ax.axvspan(win["start"], win["start"] + win["width"], color="#eaf1fb", label="Challenger window")

    ax.plot(
        x,
        by_key["deadline"]["scenarios"][scenario]["curve"],
        "--",
        color="#7b8794",
        linewidth=2,
        label="Deadline bonus",
    )
    ax.plot(
        x,
        by_key["custom"]["scenarios"][scenario]["curve"],
        "-",
        color="#1d5fa7",
        linewidth=2.2,
        label="Custom policy",
    )
    ax.plot(
        x,
        by_key["priority"]["scenarios"][scenario]["curve"],
        ":",
        color="#16243d",
        linewidth=1.8,
        label="Urgent first",
    )
    ax.set_xticks(range(0, len(x), 6))
    ax.set_xticklabels([f"{8 + h:02d}:00" for h in range(len(x[::6]))], fontsize=8.5)
    ax.set_ylabel("Mean open urgent tickets", fontsize=8.5)
    ax.set_title(
        f"Shift Urgent Backlog Trajectory ({scenario})", fontsize=9.5, color="#16243d", fontweight="bold"
    )
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    return _png_bytes(fig)


def world_model_mae_chart(report: dict) -> bytes:
    """One-hour ridge forecast MAE vs persistence baseline across workloads for deadline bonus."""
    deadline = next(p for p in report["policies"] if p["key"] == "deadline")
    scenarios = ["typical", "burst", "volume", "challenge"]
    labels = ["Typical", "Standard surge", "+20% volume", "Targeted surge"]
    ridge_mae = [deadline["scenarios"][s]["mae"] for s in scenarios]
    naive_mae = [deadline["scenarios"][s]["naive"] for s in scenarios]

    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    x = np.arange(len(scenarios))
    w = 0.34
    ax.bar(x - w / 2, ridge_mae, w, label="Ridge world model", color="#1d5fa7")
    ax.bar(x + w / 2, naive_mae, w, label="Persistence baseline", color="#9aa7b6")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylabel("MAE (urgent tickets)", fontsize=8.5)
    ax.set_title(
        "One-Hour Forecast Error vs. Persistence (Deadline Bonus)",
        fontsize=9.5,
        color="#16243d",
        fontweight="bold",
    )
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    return _png_bytes(fig)
