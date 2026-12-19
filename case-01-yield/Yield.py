from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import pandas as pd

CSV_PATH = Path(__file__).with_suffix(".csv")
YIELD_COLORS = {"FPY": "#D6A01D", "APY": "#1A7BC8", "LPY": "#55B54C"}


def readYield(csvPath=CSV_PATH):
    # Keep station IDs as text, inputs as integers, and yields as floats.
    types = {"Station": "string", "Inputs": "int64", **dict.fromkeys(YIELD_COLORS, "float64")}
    # Read the station yield rows from the CSV beside this script.
    return pd.read_csv(csvPath, dtype=types)


def summarizeYield(data, target=95):
    # Mark stations below the FPY target and find the lowest first-pass yield.
    belowTarget = data["FPY"] < target
    lowest = data.loc[data["FPY"].idxmin()]
    # Build one sentence from the lowest station and the below-target count.
    return (
        f"{lowest['Station']} has the lowest FPY ({lowest['FPY']:.2f}%). "
        f"{belowTarget.sum()} of {len(data)} stations are below {target:g}%."
    )


def plotYieldDashboard(yieldData, target=95):
    # Plot FPY, APY, and LPY lines over the station input bars.
    data = pd.DataFrame(yieldData)
    positions = range(len(data))
    fig, yieldAxis = plt.subplots(figsize=(14, 6))
    inputsAxis = yieldAxis.twinx()

    bars = inputsAxis.bar(positions, data["Inputs"], width=0.35, color="#2E5C41", label="Inputs")
    inputsAxis.set_ylim(0, max(4200, data["Inputs"].max() * 1.15))
    inputsAxis.set_ylabel("Inputs", loc="top", rotation=0)
    # Write each input count in white at the center of its bar.
    for bar, value in zip(bars, data["Inputs"], strict=True):
        inputsAxis.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() / 2,
            f"{int(value):,}",
            ha="center",
            va="center",
            color="white",
            fontsize=8,
            fontweight="bold",
            zorder=3,
        )
    inputsAxis.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
    inputsAxis.tick_params(axis="y", right=False)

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
