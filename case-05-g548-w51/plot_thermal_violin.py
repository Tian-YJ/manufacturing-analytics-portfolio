"""Reproduce the G548 thermal violin and box plot from four-week summaries."""

from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_data import THERMAL_CLEAN, clean_thermal  # noqa: E402
from common import (  # noqa: E402
    BOX_FIELDS,
    FACILITY_COLORS,
    FACILITY_ORDER,
    FINAL_OUTPUTS,
    SENSOR_ORDER,
    WEEK_ORDER_THERMAL,
    apply_chart_style,
    ensure_output_dir,
    legend_patches,
)


def read_thermal():
    if THERMAL_CLEAN.exists():
        return pd_read_clean(THERMAL_CLEAN)
    frame, _ = clean_thermal()
    return frame


def pd_read_clean(path):
    import pandas as pd

    return pd.read_csv(path)


def reconstruct_samples(row, points=401):
    """Estimate a density from the reported five-number summary.

    The CSV does not include raw readings. The violin uses a piecewise
    distribution that preserves the observed minimum, quartiles, and maximum.
    """
    knots_x = np.array([0.0, 0.25, 0.50, 0.75, 1.0])
    knots_y = np.array([row[name] for name in BOX_FIELDS], dtype=float)
    ranks = np.linspace(0.0, 1.0, points)
    return np.interp(ranks, knots_x, knots_y)


def plot_thermal(frame):
    apply_chart_style()
    fig, axes = plt.subplots(3, 1, figsize=(16.2, 9.4), sharex=True)
    fig.subplots_adjust(left=0.055, right=0.985, top=0.88, bottom=0.12, hspace=0.28)
    fig.suptitle("G548 · Thermal · Violin and box plots", fontsize=16, fontweight="bold", x=0.055, ha="left")
    fig.text(0.055, 0.925, "Temperature distribution (°C)", fontsize=10, color="#667085")

    facilities = [name for name in FACILITY_ORDER if name in set(frame["Facility"])]
    week_centers = np.arange(len(WEEK_ORDER_THERMAL), dtype=float)
    offsets = np.linspace(-0.32, 0.32, len(facilities))

    for ax, sensor in zip(axes, SENSOR_ORDER):
        subset = frame.loc[frame["Sensor"].eq(sensor)]
        sample_total = int(subset["Samples"].sum())
        ax.set_title(f"{sensor}  (n={sample_total:,})", fontsize=11, pad=8)
        violin_data = []
        violin_pos = []
        violin_colors = []
        box_specs = []

        for week_index, week in enumerate(WEEK_ORDER_THERMAL):
            for facility, offset in zip(facilities, offsets):
                rows = subset.loc[subset["Week"].eq(week) & subset["Facility"].eq(facility)]
                if rows.empty:
                    continue
                row = rows.iloc[0]
                position = week_centers[week_index] + offset
                violin_data.append(reconstruct_samples(row))
                violin_pos.append(position)
                violin_colors.append(FACILITY_COLORS[facility])
                box_specs.append((position, row, FACILITY_COLORS[facility]))

        parts = ax.violinplot(
            violin_data,
            positions=violin_pos,
            widths=0.13,
            showmeans=False,
            showmedians=False,
            showextrema=False,
        )
        for body, color in zip(parts["bodies"], violin_colors):
            body.set_facecolor(color)
            body.set_edgecolor(color)
            body.set_alpha(0.28)
            body.set_linewidth(0.8)

        for position, row, color in box_specs:
            ax.vlines(position, row["Minimum"], row["Maximum"], color=color, linewidth=1.0, zorder=3)
            ax.vlines(position, row["Q1"], row["Q3"], color=color, linewidth=5.0, zorder=4)
            ax.hlines(row["Median"], position - 0.045, position + 0.045, color="white", linewidth=1.6, zorder=5)
            ax.hlines([row["Minimum"], row["Maximum"]], position - 0.03, position + 0.03, color=color, linewidth=1.0, zorder=3)

        ax.set_ylabel("Temperature (°C)", fontsize=9)
        ax.set_ylim(40, 120)
        ax.set_yticks([40, 60, 80, 100, 120])
        ax.grid(axis="y", color="#e4e7ec", linewidth=0.7)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        for week_index in range(len(WEEK_ORDER_THERMAL) - 1):
            ax.axvline(week_index + 0.5, color="#d0d5dd", linewidth=0.8)

    axes[-1].set_xticks(week_centers, WEEK_ORDER_THERMAL)
    axes[-1].set_xlabel("Work week", fontsize=10)
    fig.legend(
        handles=legend_patches(facilities, FACILITY_COLORS),
        loc="lower center",
        bbox_to_anchor=(0.52, 0.035),
        ncol=len(facilities),
        frameon=False,
        title="Site",
        fontsize=9,
    )
    fig.text(
        0.055,
        0.012,
        "Violin width shows estimated density. Boxes show the observed quartiles and range.",
        fontsize=8,
        color="#667085",
    )
    return fig


def main():
    frame = read_thermal()
    ensure_output_dir()
    output = FINAL_OUTPUTS["thermal_png"]
    plot_thermal(frame).savefig(output, dpi=160)
    print("Final output:", output)


if __name__ == "__main__":
    main()
