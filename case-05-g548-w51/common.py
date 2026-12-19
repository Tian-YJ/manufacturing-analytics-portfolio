"""Shared paths, colors, and box-plot helpers for the G548 W51 charts."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT
OUTPUT_DIR = ROOT

THERMAL_CSV = DATA_DIR / "G548_Thermal_2026-W51_four_weeks.csv"
CROSS_SITE_CSV = DATA_DIR / "G548_NVLink_2026-W51_pass_by_link.csv"
VENDOR_CSV = DATA_DIR / "G548_NVLink_2026-W51_vendor_pass_4weeks.csv"

BOX_FIELDS = ("Minimum", "Q1", "Median", "Q3", "Maximum")
BX_MAP = {
    "Minimum": "whislo",
    "Q1": "q1",
    "Median": "med",
    "Q3": "q3",
    "Maximum": "whishi",
}

FACILITY_ORDER = ("FXHC", "FXG", "WIN2", "FXHT", "WIDT")
FACILITY_COLORS = {
    "FXHC": "#d62728",
    "FXG": "#e6b800",
    "WIN2": "#4c78a8",
    "FXHT": "#59a14f",
    "WIDT": "#b07aa1",
}
VENDOR_ORDER = ("UMT", "VGT")
VENDOR_COLORS = {"UMT": "#4c78a8", "VGT": "#d62728"}
WEEK_ORDER_THERMAL = ("w48", "w49", "w50", "w51")
WEEK_ORDER_NVLINK = ("2026-W48", "2026-W49", "2026-W50", "2026-W51")
SENSOR_ORDER = ("GPU Offset Max", "GPU Avg Max", "MEM Max")
METRIC_ORDER = ("FEC Lane 0 BER", "FEC Lane 1 BER", "Total BER")
METRIC_LIMITS = {
    "FEC Lane 0 BER": (5e-7, "Target 5E-7"),
    "FEC Lane 1 BER": (5e-7, "Target 5E-7"),
    "Total BER": (5e-6, "Log limit 5.00e-6"),
}
GPU_ORDER_CROSS = ("0", "1")
GPU_ORDER_VENDOR = ("GPU 0", "GPU 1")
LINKS = tuple(range(18))


FINAL_OUTPUTS = {
    "thermal_png": OUTPUT_DIR / "G548_Thermal_2026-W51_violin_box.png",
    "cross_site_png": OUTPUT_DIR / "G548_NVLink_2026-W51_cross_site.png",
    "vendor_png": OUTPUT_DIR / "G548_NVLink_2026-W51_four_week_vendor.png",
    "report_png": OUTPUT_DIR / "Case5_G548W51.png",
    "report_html": OUTPUT_DIR / "Case5_G548W51_report.html",
    "dashboard_html": OUTPUT_DIR / "Case5_G548W51.html",
    "portfolio_report": ROOT.parent / "reports" / "case-05-g548-w51.html",
    "cleaning_report": OUTPUT_DIR / "cleaning_report.txt",
    "final_manifest": OUTPUT_DIR / "final_outputs.txt",
}


def ensure_output_dir():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return OUTPUT_DIR


def write_final_manifest(paths):
    ensure_output_dir()
    lines = ["G548 W51 final outputs", ""]
    for path in paths:
        resolved = Path(path).resolve()
        try:
            lines.append(str(resolved.relative_to(ROOT.parent)))
        except ValueError:
            lines.append(str(resolved))
    FINAL_OUTPUTS["final_manifest"].write_text("\n".join(lines) + "\n", encoding="utf-8")
    return FINAL_OUTPUTS["final_manifest"]


def apply_chart_style():
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.unicode_minus": False,
            "figure.facecolor": "white",
            "savefig.facecolor": "white",
            "axes.facecolor": "#f4f5f7",
            "axes.edgecolor": "#d0d5dd",
            "axes.labelcolor": "#344054",
            "xtick.color": "#475467",
            "ytick.color": "#475467",
            "text.color": "#1d2939",
        }
    )


def read_csv(path, string_cols, numeric_cols):
    frame = pd.read_csv(path, dtype={column: "string" for column in string_cols})
    for column in string_cols:
        frame[column] = frame[column].str.strip()
    for column in numeric_cols:
        frame[column] = pd.to_numeric(frame[column], errors="raise")
    if frame.empty or frame.isna().any().any():
        raise ValueError(f"{path.name} contains empty cells.")
    return frame


def validate_five_number(frame, label):
    stats = frame.loc[:, list(BOX_FIELDS)]
    if not np.isfinite(stats.to_numpy()).all():
        raise ValueError(f"{label} summaries must be finite.")
    if stats.diff(axis=1).lt(0).any().any():
        raise ValueError(f"{label} summaries must rise from minimum to maximum.")
    return frame


def box_stats(row):
    return {BX_MAP[name]: float(row[name]) for name in BOX_FIELDS}


def draw_box(ax, stats, position, color, width=0.12):
    line = {"color": color, "linewidth": 1.05}
    ax.bxp(
        [stats],
        positions=[position],
        widths=width,
        manage_ticks=False,
        showfliers=False,
        patch_artist=True,
        boxprops={"facecolor": color, "edgecolor": color, "alpha": 0.45, "linewidth": 1.05},
        medianprops={"color": color, "linewidth": 1.35},
        whiskerprops=line,
        capprops=line,
    )


def legend_patches(labels, colors):
    return [
        Patch(facecolor=colors[label], edgecolor=colors[label], label=label, alpha=0.9)
        for label in labels
    ]


def style_ber_axis(ax, ylabel=False):
    ax.set_yscale("log")
    ax.set_ylim(1e-12, 1e-5)
    ax.set_yticks([1e-12, 1e-11, 1e-10, 1e-9, 1e-8, 1e-7, 1e-6, 1e-5])
    ax.set_yticklabels(["1e-12", "1e-11", "1e-10", "1e-9", "1e-8", "1e-7", "1e-6", "1e-5"])
    ax.set_xlim(-0.6, 17.6)
    ax.set_xticks(list(LINKS))
    ax.grid(axis="y", color="#e4e7ec", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    if ylabel:
        ax.set_ylabel("BER", fontsize=8)
    else:
        ax.tick_params(axis="y", labelleft=False)


def add_limit_line(ax, metric, annotate=False):
    limit, label = METRIC_LIMITS[metric]
    ax.axhline(limit, color="#d62728", linestyle="--", linewidth=0.9, zorder=1)
    if annotate:
        ax.annotate(
            label,
            xy=(17.4, limit),
            xytext=(0, 3),
            textcoords="offset points",
            ha="right",
            va="bottom",
            color="#d62728",
            fontsize=7,
        )
    return label
