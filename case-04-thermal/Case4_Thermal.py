import argparse
from io import StringIO
import json
from pathlib import Path

import matplotlib as mpl
from matplotlib.figure import Figure
from matplotlib.patches import Patch, Rectangle
import numpy as np
import pandas as pd

CSV_PATH = Path(__file__).with_suffix(".csv")
BOX_FIELDS = {"Minimum": "whislo", "Q1": "q1", "Median": "med", "Q3": "q3", "Maximum": "whishi"}
SENSOR_STYLE = {
    "GPU Offset Max": (-0.29, "#ad6517", "#ffda99"),
    "GPU Avg Max": (0, "#2869ad", "#b8dafa"),
    "MEM Max": (0.29, "#237c64", "#ade0d1"),
}
# Chart edges (left, bottom, right, top) and a separate details panel (x, y, w, h).
LAYOUT = {
    "right": ((0.09, 0.13, 0.742, 0.84), (0.79, 0.32, 0.183, 0.45)),
    "left": ((0.30, 0.13, 0.94, 0.84), (0.03, 0.32, 0.183, 0.45)),
    "top": ((0.09, 0.13, 0.94, 0.67), (0.09, 0.715, 0.85, 0.126)),
    "bottom": ((0.09, 0.30, 0.94, 0.84), (0.09, 0.09, 0.85, 0.135)),
}


def readThermalSummary(csvPath=CSV_PATH):
    types = dict.fromkeys(("Week", "Facility", "Sensor"), "string")
    data = pd.read_csv(csvPath, dtype={**types, "Samples": "int64",
                                      **dict.fromkeys(BOX_FIELDS, "float64")})
    for column in types:
        data[column] = data[column].str.strip()
    key = ["Week", "Facility", "Sensor"]
    stats = data[list(BOX_FIELDS)]
    if data.empty or data.isna().any().any() or data[key].eq("").any().any():
        raise ValueError("The CSV must contain complete temperature summaries.")
    if not data["Week"].str.fullmatch(r"w\d{2}").all() or not data["Sensor"].isin(SENSOR_STYLE).all():
        raise ValueError("Unexpected week label or sensor name.")
    if data.duplicated(key).any() or data["Samples"].le(0).any():
        raise ValueError("Each week/facility/sensor must be unique and have samples.")
    if not np.isfinite(stats.to_numpy()).all() or stats.diff(axis=1).lt(0).any().any():
        raise ValueError("Five-number summaries must be finite and in ascending order.")
    return data.sort_values("Week", kind="stable", ignore_index=True)


def compareMedians(data):
    # Align medians by facility and sensor before comparing the first and last weeks.
    medians = data.pivot(index=["Facility", "Sensor"], columns="Week", values="Median")
    first, last = medians.columns[0], medians.columns[-1]
    changes = (medians[last] - medians[first]).dropna()
    if first == last or changes.empty:
        raise ValueError("At least one facility/sensor must occur in both endpoint weeks.")
    facility, sensor = changes.abs().idxmax()
    row = data.loc[data["Facility"].eq(facility) & data["Sensor"].eq(sensor)
                   & data["Week"].eq(last)].iloc[0]
    summary = (f"Largest median change, {first} to {last}: "
               f"{facility} / {sensor} {changes.loc[(facility, sensor)]:+.2f} °C")
    return row.name, summary


def boxDetails(row):
    return {"Selection": f"{row.Week} · {row.Facility} · {row.Sensor}",
            "Samples": f"{row.Samples:,}",
            **{name: f"{getattr(row, name):.2f} °C" for name in BOX_FIELDS}}


def drawDetails(fig, bounds, details, vertical):
    ax = fig.add_axes(bounds, frame_on=False)
    ax.set_axis_off()
    ax.add_patch(Rectangle((0, 0), 1, 1, facecolor="#f5f8fc", edgecolor="#c8d6e5", clip_on=False))
    pad = 0.07 if vertical else 0.025
    ax.text(pad, 0.88, "Box details", fontsize=12, weight="bold", va="top")
    ax.text(pad, 0.75 if vertical else 0.59, details["Selection"],
            fontsize=10, gid="value-Selection", va="top")
    for i, key in enumerate(("Samples", *BOX_FIELDS)):
        if vertical:
            y = 0.61 - 0.087 * i
            ax.text(pad, y, key, fontsize=9, color="#475569")
            ax.text(0.93, y, details[key], ha="right", fontsize=10, gid=f"value-{key}")
        else:
            x = pad + 0.16 * i
            ax.text(x, 0.30, key, fontsize=8, color="#475569")
            ax.text(x, 0.10, details[key], fontsize=10, gid=f"value-{key}")


def plotThermal(data, active, summary, panel="right"):
    chart, panelBounds = LAYOUT[panel]
    left, bottom, right, top = chart
    facilities = data["Facility"].drop_duplicates().tolist()
    weeks = {week: i for i, week in enumerate(data["Week"].unique())}
    fig = Figure(figsize=(15, 8), facecolor="white")
    grid = fig.add_gridspec(len(facilities), 1, left=left, right=right,
                           bottom=bottom, top=top, hspace=0.28)
    axes = grid.subplots(sharex=True, sharey=True, squeeze=False)[:, 0]
    fig.text(0.03, 0.95, "G548 · Thermal · Four-week box plots", fontsize=16, weight="bold")
    fig.text(0.03, 0.913, summary, fontsize=10, color="#475569")
    legend = [Patch(facecolor=fill, edgecolor=color, label=sensor)
              for sensor, (_, color, fill) in SENSOR_STYLE.items()]
    fig.legend(handles=legend, loc="upper left", bbox_to_anchor=(0.026, 0.898),
               ncol=3, frameon=False, fontsize=9)

    for ax, facility in zip(axes, facilities, strict=True):
        subset = data.loc[data["Facility"].eq(facility)]
        for sensor, (offset, color, fill) in SENSOR_STYLE.items():
            rows = subset.loc[subset["Sensor"].eq(sensor)]
            if rows.empty:
                continue
            # Use observed extremes as whiskers; no raw samples are fabricated.
            stats = rows[list(BOX_FIELDS)].rename(columns=BOX_FIELDS).to_dict("records")
            positions = [weeks[week] + offset for week in rows["Week"]]
            line = {"color": color, "linewidth": 1.15}
            result = ax.bxp(stats, positions=positions, widths=0.12, capwidths=0.11,
                            manage_ticks=False, showfliers=False, patch_artist=True,
                            boxprops={"facecolor": fill, "edgecolor": color, "linewidth": 1.1},
                            medianprops=line, whiskerprops=line, capprops=line)
            for box, x, row in zip(result["boxes"], positions, rows.itertuples(), strict=True):
                box.set(gid=f"box-{row.Index}", linewidth=2.5 if row.Index == active else 1.1)
                # The transparent hit area covers the box and whiskers, not neighboring boxes.
                low, high = min(row.Minimum, row.Median - 0.5), max(row.Maximum, row.Median + 0.5)
                ax.add_patch(Rectangle((x - 0.10, low), 0.20, high - low, color="none",
                                       gid=f"hit-{row.Index}", zorder=10))
        ax.set_ylabel(facility, rotation=0, labelpad=19, va="center", weight="bold", fontsize=9)
        ax.yaxis.tick_right()
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#e5e9ef", linewidth=0.7)
        ax.spines[["top", "left", "right"]].set_visible(False)
        ax.spines["bottom"].set_color("#aeb8c3")
        ax.tick_params(axis="both", length=0, labelsize=8, colors="#475569")
    axes[0].set_yticks([40, 60, 80, 100, 110])
    axes[0].set_ylim(min(39, data["Minimum"].min()), max(111, data["Maximum"].max()))
    axes[-1].set_xticks(list(weeks.values()), list(weeks))
    axes[-1].set_xlim(-0.5, len(weeks) - 0.5)
    axes[-1].set_xlabel("Week", fontsize=9)
    fig.text(right, top + 0.007, "°C", fontsize=9)
    fig.text(0.03, 0.035, "Box: Q1–Q3 with median. Whiskers: observed minimum and maximum. "
             "Hover, click, or tab to a box in the HTML to update the details.", fontsize=9, color="#475569")
    drawDetails(fig, panelBounds, boxDetails(data.loc[active]), panel in {"right", "left"})
    return fig


def writeInteractive(fig, data, active, output):
    # Keep the SVG and its hover behavior in one offline HTML file.
    buffer = StringIO()
    with mpl.rc_context({"svg.fonttype": "none"}):
        fig.savefig(buffer, format="svg")
    svg = buffer.getvalue()
    svg = svg[svg.index("<svg"):]
    fields = {row.Index: boxDetails(row) for row in data.itertuples()}
    payload = json.dumps(fields, ensure_ascii=True).replace("<", "\\u003c")
    output.write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>G548 Thermal — Case 4</title>'
        '<style>body{margin:0}main{max-width:1600px;margin:auto}svg{display:block;width:100%;'
        'height:auto;min-width:800px}g[id^="hit-"] path{pointer-events:all;cursor:crosshair}</style>'
        '<main aria-label="Interactive thermal box plots">' + svg + '</main>\n<script>\n'
        + f"var details = {payload};\nvar selected = {json.dumps(int(active))};\n"
        + """
function selectBox(key) {
    document.querySelector("#box-" + selected + " path").style.strokeWidth = "1.1";
    document.querySelector("#box-" + key + " path").style.strokeWidth = "2.5";
    for (var field in details[key]) {
        document.querySelector("#value-" + field + " text").textContent = details[key][field];
    }
    selected = key;
}
function connectBox(key) {
    var hit = document.getElementById("hit-" + key);
    hit.setAttribute("tabindex", "0");
    hit.setAttribute("aria-label", details[key].Selection + ", median " + details[key].Median);
    ["pointerenter", "focus", "click"].forEach(function (event) {
        hit.addEventListener(event, function () { selectBox(key); });
    });
}
for (var key in details) { connectBox(key); }
"""
        + "</script></html>", encoding="utf-8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Plot G548 thermal summaries with box details.")
    parser.add_argument("--panel", choices=LAYOUT, default="right", help="Details panel location")
    options = parser.parse_args()
    data = readThermalSummary()
    active, summary = compareMedians(data)
    print(summary)
    figure = plotThermal(data, active, summary, options.panel)
    figure.savefig(CSV_PATH.with_suffix(".png"), dpi=160)
    writeInteractive(figure, data, active, CSV_PATH.with_suffix(".html"))
