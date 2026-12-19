from pathlib import Path

import pandas as pd
from matplotlib.figure import Figure
from matplotlib.patches import Patch

CSV_PATH = Path(__file__).with_suffix(".csv")
BOX_FIELDS = {"Minimum": "whislo", "Q1": "q1", "Median": "med", "Q3": "q3", "Maximum": "whishi"}
WEEK_STYLE = {
    "w48": (-0.22, "#255691", "#e7eff8"),
    "w49": (0.22, "#4a6718", "#edf3e3"),
}


def readTemperatureSummary(csvPath=CSV_PATH):
    # Keep week and facility as text, samples as integers, and box values as floats.
    types = {"Week": "string", "Facility": "string", "Samples": "int64"}
    # Read the two-week facility temperature summaries from the CSV.
    return pd.read_csv(csvPath, dtype={**types, **dict.fromkeys(BOX_FIELDS, "float64")})


def summarizeMedianShift(summary):
    # Put each facility's w48 and w49 medians on the same row.
    medians = summary.pivot(index="Facility", columns="Week", values="Median")
    shift = medians["w49"] - medians["w48"]
    # Pick the facility whose median changed the most between the two weeks.
    facility = shift.abs().idxmax()
    return f"Largest median shift: {facility}, {shift.loc[facility]:+.2f} °C (w49 minus w48)."


def plotTwoWeekComparison(summary=None) -> Figure:
    # Draw paired w48 and w49 box plots for each facility.
    if summary is None:
        summary = readTemperatureSummary()
    facilities = summary["Facility"].drop_duplicates().tolist()
    centers = {facility: i for i, facility in enumerate(facilities)}
    fig = Figure(figsize=(14, 3.8), facecolor="white")
    ax = fig.subplots()
    fig.subplots_adjust(left=0.065, right=0.98, bottom=0.16, top=0.64)
    fig.text(0.035, 0.95, "Two-week comparison", weight="bold", fontsize=13)

    legend = []
    for i, (week, (offset, color, fill)) in enumerate(WEEK_STYLE.items()):
        rows = summary.loc[summary["Week"].eq(week)]
        # Rename the five summary columns to the box-plot field names.
        stats = rows[list(BOX_FIELDS)].rename(columns=BOX_FIELDS).to_dict("records")
        line = {"color": color, "linewidth": 1.2}
        ax.bxp(
            stats, positions=[centers[f] + offset for f in rows["Facility"]],
            widths=0.17, capwidths=0.14, manage_ticks=False, showfliers=False, patch_artist=True,
            boxprops={"facecolor": fill, "edgecolor": color, "linewidth": 1.2},
            medianprops=line, whiskerprops=line, capprops=line,
        )
        legend.append(Patch(facecolor=color, edgecolor=color, label=week))
        total = rows["Samples"].sum()
        x = 0.035 + i * 0.21
        fig.text(x, 0.86, week, weight="bold", fontsize=10)
        fig.text(x, 0.80, f"{total:,} measurements · {len(rows)} facilities",
                 color="#4b5563", fontsize=10)

    fig.legend(handles=legend, loc="upper center", bbox_to_anchor=(0.5, 0.77),
               ncol=2, frameon=False, fontsize=10)
    ax.text(-0.02, 1.05, "°C", transform=ax.transAxes, fontsize=10, color="#4b5563")
    ax.set_xticks(list(centers.values()), facilities)
    ax.set_xlim(-0.5, len(facilities) - 0.5)
    ax.set_yticks(range(40, 101, 10))
    ax.set_ylim(40, 100)
    ax.set_xlabel("Facility", labelpad=8)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#e2e5e9", linewidth=0.8)
    ax.tick_params(axis="both", length=0, pad=5, labelsize=10, colors="#4b5563")
    ax.spines[["left", "right", "top"]].set_visible(False)
    ax.spines["bottom"].set_color("#9ca3af")
    return fig


if __name__ == "__main__":
    summary = readTemperatureSummary()
    print(summarizeMedianShift(summary))
    plotTwoWeekComparison(summary).savefig(CSV_PATH.with_suffix(".png"), dpi=160)
