from pathlib import Path

import pandas as pd
from matplotlib.figure import Figure

CSV_PATH = Path(__file__).with_suffix(".csv")
TARGET = 5e-7
LOG_FLOOR = 1e-12
BOX_FIELDS = {"Minimum": "whislo", "Q1": "q1", "Median": "med", "Q3": "q3", "Maximum": "whishi"}


def readBerSummary(csvPath=CSV_PATH):
    # Keep identifiers as text, counts as integers, and scientific notation as floats.
    types = {"Week": "string", "Facility": "string", "Samples": "int64"}
    data = pd.read_csv(csvPath, dtype={**types, **dict.fromkeys(BOX_FIELDS, "float64")})
    for column in ("Week", "Facility"):
        data[column] = data[column].str.strip()
    if data.empty or data.isna().any().any() or data["Facility"].eq("").any():
        raise ValueError("The CSV must contain complete facility-week summaries.")
    if not data["Week"].str.fullmatch(r"w\d{2}").all() or data["Samples"].le(0).any():
        raise ValueError("Expected week labels such as w46 and positive sample counts.")
    if data.duplicated(["Week", "Facility"]).any():
        raise ValueError("Expected one summary per facility and week.")
    ber = data[list(BOX_FIELDS)]
    if not ((ber >= 0) & (ber <= 1)).all().all() or ber.diff(axis=1).lt(0).any().any():
        raise ValueError("BER summaries must be ordered from minimum to maximum and within [0, 1].")
    return data.sort_values("Week", kind="stable", ignore_index=True)


def summarizeTarget(data, target=TARGET):
    # A group's maximum can reveal an exceedance, but not how many readings exceeded.
    above = data["Maximum"].gt(target)
    peak = data.loc[data["Maximum"].idxmax()]
    return (f"{above.sum()} of {len(data)} facility-week maxima exceed {target:.2g}. "
            f"Highest: {peak['Facility']} {peak['Week']} ({peak['Maximum']:.2g}).")


def plotBerByFacility(data, target=TARGET):
    weekly = data.groupby("Week", sort=True).agg(Samples=("Samples", "sum"),
                                                Facilities=("Facility", "nunique"))
    positions = {week: i for i, week in enumerate(weekly.index)}
    facilities = data["Facility"].drop_duplicates().tolist()
    fig = Figure(figsize=(13, 6), facecolor="white")
    axes = fig.subplots(len(facilities), sharex=True, sharey=True, squeeze=False)[:, 0]
    fig.subplots_adjust(left=0.085, right=0.90, top=0.755, bottom=0.16, hspace=0.47)
    fig.text(0.035, 0.94, "G548 · NVLink lane BER by facility", fontsize=15, weight="bold")
    fig.text(0.035, 0.89, "Four-week comparison · Pass · Archived-log summaries", fontsize=10)
    for i, (week, totals) in enumerate(weekly.iterrows()):
        x = 0.035 + i * 0.93 / len(weekly)
        fig.text(x, 0.837, week, fontsize=10, color="#45651b", weight="bold")
        fig.text(x, 0.804, f"{totals.Samples:,} measurements · {totals.Facilities} facilities",
                 fontsize=9, color="#475569")
    fig.text(0.018, 0.77, "Lane BER", fontsize=9, weight="bold")

    color = "#45651b"
    yTicks = [0, *(10.0 ** power for power in range(-12, -5))]
    for ax, facility in zip(axes, facilities, strict=True):
        rows = data.loc[data["Facility"].eq(facility)]
        # Draw only reported summaries; missing facility-week pairs remain blank.
        stats = rows[list(BOX_FIELDS)].rename(columns=BOX_FIELDS).to_dict("records")
        line = {"color": color, "linewidth": 1.15}
        ax.bxp(stats, positions=[positions[week] for week in rows["Week"]], widths=0.14,
               manage_ticks=False, showfliers=False, patch_artist=True,
               boxprops={"facecolor": "#e6efd9", "edgecolor": color},
               medianprops=line, whiskerprops=line, capprops=line)
        # A linear band below the log threshold preserves genuine zero minima.
        ax.set_yscale("symlog", linthresh=LOG_FLOOR, linscale=0.9)
        ax.set_yticks(yTicks, ["0", *(f"{value:.0e}" for value in yTicks[1:])])
        ax.set_ylim(0, 1.3 * max(1e-6, data["Maximum"].max(), target))
        ax.axhline(target, color="#aa2635", lw=1.1, ls="--", zorder=1)
        ax.text(1.012, 0.5, facility, transform=ax.transAxes, va="center", weight="bold", fontsize=9)
        ax.spines[["top", "left", "right"]].set_visible(False)
        ax.spines["bottom"].set_color("#9ca3af")
        ax.spines["bottom"].set_zorder(0)
        ax.tick_params(axis="both", which="both", length=0, labelsize=8, colors="#475569")

    axes[0].annotate(f"Target {target:.2g}", (1, target), xycoords=("axes fraction", "data"),
                     xytext=(0, 3), textcoords="offset points", ha="right", color="#aa2635", fontsize=9)
    axes[-1].set_xticks(list(positions.values()), list(positions))
    axes[-1].set_xlim(-0.5, len(positions) - 0.5)
    axes[-1].set_xlabel("Week", labelpad=5)
    fig.text(0.035, 0.055, "Box: Q1–Q3 with median. Whiskers: observed minimum and maximum. "
             "Blank: not reported. Linear from 0 to 1e-12; log above.", fontsize=9, color="#475569")
    return fig


if __name__ == "__main__":
    data = readBerSummary()
    print(summarizeTarget(data))
    plotBerByFacility(data).savefig(CSV_PATH.with_suffix(".png"), dpi=160)
