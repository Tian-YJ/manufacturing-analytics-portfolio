"""Reproduce the W51 cross-site NVLink BER box plots."""

from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_data import CROSS_SITE_CLEAN, clean_cross_site  # noqa: E402
from common import (  # noqa: E402
    FACILITY_COLORS,
    FACILITY_ORDER,
    FINAL_OUTPUTS,
    GPU_ORDER_CROSS,
    METRIC_ORDER,
    add_limit_line,
    apply_chart_style,
    box_stats,
    draw_box,
    ensure_output_dir,
    legend_patches,
    style_ber_axis,
)


def read_cross_site():
    import pandas as pd

    if CROSS_SITE_CLEAN.exists():
        frame = pd.read_csv(CROSS_SITE_CLEAN)
    else:
        frame, _ = clean_cross_site()
    frame["GPU"] = frame["GPU"].astype(str)
    frame["Link"] = frame["Link"].astype(int)
    return frame


def plot_cross_site(frame):
    apply_chart_style()
    fig, axes = plt.subplots(3, 2, figsize=(16.4, 9.2), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.06, right=0.985, top=0.86, bottom=0.12, hspace=0.32, wspace=0.08)
    week = frame["Week"].iloc[0]
    fig.suptitle("G548 · Cross-site NVLink BER", fontsize=16, fontweight="bold", x=0.06, ha="left")
    fig.text(0.06, 0.915, f"{week} · SFC_Pass · pass · none", fontsize=10, color="#667085")

    facilities = [name for name in FACILITY_ORDER if name in set(frame["Facility"])]
    offsets = {
        facility: (index - (len(facilities) - 1) / 2) * 0.16
        for index, facility in enumerate(facilities)
    }

    for row_index, metric in enumerate(METRIC_ORDER):
        for col_index, gpu in enumerate(GPU_ORDER_CROSS):
            ax = axes[row_index, col_index]
            subset = frame.loc[frame["Metric"].eq(metric) & frame["GPU"].eq(gpu)]
            for _, record in subset.iterrows():
                position = int(record["Link"]) + offsets[record["Facility"]]
                draw_box(ax, box_stats(record), position, FACILITY_COLORS[record["Facility"]], width=0.13)
            style_ber_axis(ax, ylabel=col_index == 0)
            add_limit_line(ax, metric, annotate=col_index == 1)
            if row_index == 0:
                ax.set_title(f"GPU {gpu}", fontsize=12, pad=10)
            if col_index == 0:
                ax.set_ylabel(f"{metric}\nBER", fontsize=8)

    fig.legend(
        handles=legend_patches(list(FACILITY_ORDER), FACILITY_COLORS),
        loc="lower center",
        bbox_to_anchor=(0.52, 0.035),
        ncol=5,
        frameon=False,
        fontsize=9,
    )
    fig.text(0.06, 0.012, "Final NVLinkPolicy BER by GPU and physical Link.", fontsize=8, color="#667085")
    return fig


def main():
    frame = read_cross_site()
    ensure_output_dir()
    output = FINAL_OUTPUTS["cross_site_png"]
    plot_cross_site(frame).savefig(output, dpi=160)
    print("Final output:", output)


if __name__ == "__main__":
    main()
