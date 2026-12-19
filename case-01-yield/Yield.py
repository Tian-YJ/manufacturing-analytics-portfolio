from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import pandas as pd

CSV_PATH = Path(__file__).with_suffix(".csv")
YIELD_COLORS = {"FPY": "#D6A01D", "APY": "#1A7BC8", "LPY": "#55B54C"}
# Distinct label colors so each station's input count stays readable on the green bars.
INPUT_LABEL_COLORS = (
    "#9A3412",
    "#1D4ED8",
    "#7C3AED",
    "#BE185D",
    "#0F766E",
    "#B45309",
    "#4338CA",
    "#B91C1C",
)


def readYield(csvPath=CSV_PATH):
    # Keep station IDs as text, counts as integers, and yields as percentages.
    types = {"Station": "string", "Inputs": "int64", **dict.fromkeys(YIELD_COLORS, "float64")}
    return pd.read_csv(csvPath, dtype=types)


def summarizeYield(data, target=95):
    # Count stations below target and identify the lowest first-pass yield.
    belowTarget = data["FPY"] < target
    lowest = data.loc[data["FPY"].idxmin()]
    return (
        f"{lowest['Station']} has the lowest FPY ({lowest['FPY']:.2f}%). "
        f"{belowTarget.sum()} of {len(data)} stations are below {target:g}%."
    )


def plotYieldDashboard(yieldData, target=95):
    data = pd.DataFrame(yieldData)
    positions = range(len(data))
    fig, yieldAxis = plt.subplots(figsize=(14, 6))
    inputsAxis = yieldAxis.twinx()

    # Put counts and percentages on separate axes with a shared station order.
    bars = inputsAxis.bar(positions, data["Inputs"], width=0.35, color="#2E5C41", label="Inputs")
    inputsAxis.set_ylim(0, max(4200, data["Inputs"].max() * 1.22))
    inputsAxis.set_ylabel("Inputs", loc="top", rotation=0)
    # Label each green bar with its input count, using a different color per station.
    for bar, value, color in zip(bars, data["Inputs"], INPUT_LABEL_COLORS, strict=True):
        inputsAxis.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 40,
            f"{int(value):,}",
            ha="center",
            va="bottom",
            color=color,
            fontsize=9,
            fontweight="bold",
            clip_on=False,
        )
    inputsAxis.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
    inputsAxis.tick_params(axis="y", right=False)  # Tick marks can look like minus signs.

    for metric, color in YIELD_COLORS.items():
        yieldAxis.plot(positions, data[metric], "D-", color=color, lw=1.5, ms=6, label=metric)
    yieldAxis.axhline(target, color="#BA1B25", ls="--", lw=2, label=f"Target {target:g}%", zorder=1)
    yieldAxis.set_ylabel("Yield (%)", loc="top", rotation=0)
    yieldAxis.set_ylim(0, 105)
    yieldAxis.set_yticks([0, 25, 50, 75, 100])
    yieldAxis.yaxis.set_major_formatter(ticker.PercentFormatter())
    yieldAxis.set_xticks(positions, data["Station"])
    yieldAxis.set_axisbelow(True)
    yieldAxis.grid(axis="y", color="#e0e0e0")
    for axis in (yieldAxis, inputsAxis):
        axis.spines[["top", "left", "right"]].set_visible(False)
    yieldAxis.spines["bottom"].set_color("#cccccc")
    lines, _ = yieldAxis.get_legend_handles_labels()
    yieldAxis.legend(handles=[bars, *lines], loc="upper center", bbox_to_anchor=(0.5, 1.12),
                     ncol=5, frameon=False)
    fig.tight_layout()
    return fig


if __name__ == "__main__":
    data = readYield()
    print(summarizeYield(data))
    plotYieldDashboard(data).savefig(CSV_PATH.with_suffix(".png"), dpi=160)
    plt.show()