"""Reproduce the four-week vendor NVLink BER comparison and write a dashboard."""

from pathlib import Path
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_data import VENDOR_CLEAN, clean_vendor  # noqa: E402
from common import (  # noqa: E402
    BOX_FIELDS,
    FINAL_OUTPUTS,
    GPU_ORDER_VENDOR,
    METRIC_LIMITS,
    METRIC_ORDER,
    VENDOR_COLORS,
    VENDOR_ORDER,
    WEEK_ORDER_NVLINK,
    add_limit_line,
    apply_chart_style,
    box_stats,
    draw_box,
    ensure_output_dir,
    legend_patches,
    style_ber_axis,
)
from plot_nvlink_cross_site import read_cross_site  # noqa: E402


def read_vendor():
    import pandas as pd

    if VENDOR_CLEAN.exists():
        frame = pd.read_csv(VENDOR_CLEAN)
    else:
        frame, _ = clean_vendor()
    frame["Link"] = frame["Link"].astype(int)
    return frame


def plot_vendor_week(frame):
    apply_chart_style()
    fig, axes = plt.subplots(3, 2, figsize=(16.4, 9.2), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.06, right=0.985, top=0.84, bottom=0.10, hspace=0.32, wspace=0.08)
    fig.suptitle("Four-week NVLink BER comparison", fontsize=16, fontweight="bold", x=0.06, ha="left")
    fig.text(0.06, 0.905, "900_2G548-0081-000", fontsize=10, color="#667085")

    series = [(week, vendor) for week in WEEK_ORDER_NVLINK for vendor in VENDOR_ORDER]
    offsets = {
        key: (index - (len(series) - 1) / 2) * 0.09
        for index, key in enumerate(series)
    }

    for row_index, metric in enumerate(METRIC_ORDER):
        for col_index, gpu in enumerate(GPU_ORDER_VENDOR):
            ax = axes[row_index, col_index]
            subset = frame.loc[frame["Metric"].eq(metric) & frame["GPU"].eq(gpu)]
            for _, record in subset.iterrows():
                key = (record["Week"], record["Vendor"])
                position = int(record["Link"]) + offsets[key]
                draw_box(ax, box_stats(record), position, VENDOR_COLORS[record["Vendor"]], width=0.07)
            style_ber_axis(ax, ylabel=col_index == 0)
            add_limit_line(ax, metric, annotate=col_index == 1)
            if row_index == 0:
                ax.set_title(gpu, fontsize=12, pad=10)
            if col_index == 0:
                _, limit_label = METRIC_LIMITS[metric]
                ax.set_title(f"{metric} · {limit_label}", fontsize=10, loc="left", color="#344054")

    fig.legend(
        handles=legend_patches(list(VENDOR_ORDER), VENDOR_COLORS),
        loc="upper center",
        bbox_to_anchor=(0.52, 0.90),
        ncol=2,
        frameon=False,
        fontsize=9,
    )
    fig.text(
        0.06,
        0.025,
        "Each link shows 2026-W48 to 2026-W51. Blue = UMT, red = VGT.",
        fontsize=8,
        color="#667085",
    )
    return fig


def dashboard_payload(vendor, cross_site):
    def records(frame, fields):
        rows = []
        for record in frame.to_dict("records"):
            item = {field: record[field] for field in fields}
            for name in BOX_FIELDS:
                item[name] = float(record[name])
            item["Link"] = int(record["Link"])
            item["Samples"] = int(record["Samples"])
            rows.append(item)
        return rows

    return {
        "vendor": records(
            vendor,
            ("Week", "SFC result", "Vendor", "GPU", "Link", "Metric"),
        ),
        "crossSite": records(
            cross_site,
            ("Week", "Result", "Facility", "GPU", "Link", "Metric"),
        ),
        "limits": {metric: METRIC_LIMITS[metric][0] for metric in METRIC_ORDER},
        "limitLabels": {metric: METRIC_LIMITS[metric][1] for metric in METRIC_ORDER},
    }


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Four-week NVLink BER comparison</title>
  <style>
    body { margin: 0; font-family: "Segoe UI", sans-serif; background: #fff; color: #1d2939; }
    header { display: flex; justify-content: space-between; align-items: flex-start; padding: 18px 24px 8px; }
    h1 { margin: 0; font-size: 22px; }
    .sub { color: #667085; font-size: 13px; margin-top: 4px; }
    .toolbar { display: flex; gap: 8px; flex-wrap: wrap; }
    button { border: 1px solid #d0d5dd; background: #fff; border-radius: 6px; padding: 6px 10px; cursor: pointer; }
    button.active { background: #1f7a4d; color: #fff; border-color: #1f7a4d; }
    .weeks { display: flex; gap: 16px; padding: 0 24px 8px; color: #344054; font-size: 13px; }
    .legend { display: flex; gap: 14px; padding: 0 24px 8px; font-size: 13px; }
    .swatch { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 6px; }
    .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px 18px; padding: 8px 18px 24px; }
    .panel { background: #f4f5f7; border-radius: 8px; padding: 8px 8px 4px; }
    .panel h2 { margin: 0 0 4px; font-size: 13px; font-weight: 600; text-align: center; }
    svg { width: 100%; height: 210px; display: block; }
    .note { padding: 0 24px 20px; color: #667085; font-size: 12px; }
  </style>
</head>
<body>
  <header>
    <div>
      <h1>Four-week NVLink BER comparison</h1>
      <div class="sub" id="subtitle">900_2G548-0081-000</div>
    </div>
    <div class="toolbar">
      <button data-view="cross">Cross-site</button>
      <button data-view="facility">Facility</button>
      <button data-view="vendor" class="active">Vendor</button>
      <button data-result="PASS" class="active">Pass</button>
      <button data-result="FAIL">Fail</button>
      <button id="exportCsv">Export CSV</button>
    </div>
  </header>
  <div class="weeks" id="weeks"></div>
  <div class="legend" id="legend"></div>
  <div class="grid" id="grid"></div>
  <div class="note">Pass is the only result in the supplied CSVs. Fail stays empty. Cross-site uses the W51 facility file; Vendor uses the four-week vendor file.</div>
  <script>
    const DATA = __PAYLOAD__;
    const METRICS = ["FEC Lane 0 BER", "FEC Lane 1 BER", "Total BER"];
    const WEEKS = ["2026-W48", "2026-W49", "2026-W50", "2026-W51"];
    const FACILITY_COLORS = {FXHC:"#d62728", FXG:"#e6b800", WIN2:"#4c78a8", FXHT:"#59a14f", WIDT:"#b07aa1"};
    const VENDOR_COLORS = {UMT:"#4c78a8", VGT:"#d62728"};
    let view = "vendor";
    let result = "PASS";
    let week = "all";

    function currentRows() {
      if (result !== "PASS") return [];
      if (view === "vendor") {
        return DATA.vendor.filter(row => week === "all" || row.Week === week);
      }
      return DATA.crossSite.filter(row => week === "all" || row.Week === week || (week === "2026-W51" && row.Week === "2026-W51"));
    }

    function groupsFor(rows) {
      if (view === "vendor") {
        const weeks = week === "all" ? WEEKS : [week];
        return weeks.flatMap(item => ["UMT", "VGT"].map(vendor => ({key: item + "|" + vendor, color: VENDOR_COLORS[vendor], match: row => row.Week === item && row.Vendor === vendor})));
      }
      const facilities = ["FXHC", "FXG", "WIN2", "FXHT", "WIDT"];
      return facilities.map(facility => ({key: facility, color: FACILITY_COLORS[facility], match: row => row.Facility === facility}));
    }

    function yScale(value, top, height) {
      const min = Math.log10(1e-12);
      const max = Math.log10(1e-5);
      const clamped = Math.min(1e-5, Math.max(1e-12, value));
      return top + (max - Math.log10(clamped)) / (max - min) * height;
    }

    function drawPanel(svg, rows, gpu, metric) {
      const width = 640, height = 210, left = 46, right = 10, top = 16, bottom = 24;
      const plotW = width - left - right, plotH = height - top - bottom;
      const groups = groupsFor(rows);
      const ns = "http://www.w3.org/2000/svg";
      svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
      svg.innerHTML = "";
      const add = (name, attrs) => {
        const node = document.createElementNS(ns, name);
        Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
        svg.appendChild(node);
        return node;
      };
      [1e-12,1e-11,1e-10,1e-9,1e-8,1e-7,1e-6,1e-5].forEach(tick => {
        const y = yScale(tick, top, plotH);
        add("line", {x1:left, x2:width-right, y1:y, y2:y, stroke:"#e4e7ec"});
        add("text", {x:left-6, y:y+3, "text-anchor":"end", "font-size":"9", fill:"#667085"}).textContent = tick.toExponential(0);
      });
      const limit = DATA.limits[metric];
      const ly = yScale(limit, top, plotH);
      add("line", {x1:left, x2:width-right, y1:ly, y2:ly, stroke:"#d62728", "stroke-dasharray":"4 3"});
      for (let link = 0; link < 18; link++) {
        const cx = left + (link + 0.5) / 18 * plotW;
        add("text", {x:cx, y:height-8, "text-anchor":"middle", "font-size":"9", fill:"#667085"}).textContent = String(link);
        const linkRows = rows.filter(row => row.GPU === gpu && row.Metric === metric && row.Link === link);
        groups.forEach((group, index) => {
          const row = linkRows.find(group.match);
          if (!row) return;
          const x = cx + (index - (groups.length - 1) / 2) * Math.min(7, 70 / groups.length);
          const yMax = yScale(row.Maximum, top, plotH);
          const yMin = yScale(row.Minimum, top, plotH);
          const yQ3 = yScale(row.Q3, top, plotH);
          const yQ1 = yScale(row.Q1, top, plotH);
          const yMed = yScale(row.Median, top, plotH);
          add("line", {x1:x, x2:x, y1:yMax, y2:yMin, stroke:group.color, "stroke-width":"1"});
          add("rect", {x:x-2.4, y:yQ3, width:4.8, height:Math.max(1, yQ1-yQ3), fill:group.color, opacity:"0.28", stroke:group.color});
          add("line", {x1:x-2.4, x2:x+2.4, y1:yMed, y2:yMed, stroke:group.color, "stroke-width":"1.4"});
        });
      }
    }

    function render() {
      const rows = currentRows();
      document.getElementById("weeks").innerHTML = ["all", ...WEEKS].map(item =>
        `<button data-week="${item}" class="${week===item?"active":""}">${item === "all" ? "All weeks" : item}</button>`
      ).join("");
      const legendItems = view === "vendor"
        ? [["UMT", VENDOR_COLORS.UMT], ["VGT", VENDOR_COLORS.VGT]]
        : Object.entries(FACILITY_COLORS);
      document.getElementById("legend").innerHTML = legendItems.map(([label, color]) =>
        `<span><i class="swatch" style="background:${color}"></i>${label}</span>`
      ).join("");
      const grid = document.getElementById("grid");
      grid.innerHTML = "";
      METRICS.forEach(metric => {
        ["GPU 0", "GPU 1"].forEach(gpu => {
          const panel = document.createElement("div");
          panel.className = "panel";
          panel.innerHTML = `<h2>${gpu} · ${metric} · ${DATA.limitLabels[metric]}</h2>`;
          const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
          panel.appendChild(svg);
          grid.appendChild(panel);
          const gpuKey = view === "vendor" ? gpu : gpu.slice(-1);
          drawPanel(svg, rows, gpuKey, metric);
        });
      });
      document.querySelectorAll("[data-week]").forEach(button => {
        button.onclick = () => { week = button.dataset.week; render(); };
      });
    }

    document.querySelectorAll("[data-view]").forEach(button => {
      button.onclick = () => {
        view = button.dataset.view;
        document.querySelectorAll("[data-view]").forEach(item => item.classList.toggle("active", item === button));
        render();
      };
    });
    document.querySelectorAll("[data-result]").forEach(button => {
      button.onclick = () => {
        result = button.dataset.result;
        document.querySelectorAll("[data-result]").forEach(item => item.classList.toggle("active", item === button));
        render();
      };
    });
    document.getElementById("exportCsv").onclick = () => {
      const rows = currentRows();
      if (!rows.length) return;
      const headers = Object.keys(rows[0]);
      const csv = [headers.join(",")].concat(rows.map(row => headers.map(key => JSON.stringify(row[key] ?? "")).join(","))).join("\\n");
      const blob = new Blob([csv], {type:"text/csv"});
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = "nvlink_ber_filtered.csv";
      link.click();
    };
    render();
  </script>
</body>
</html>
"""


def write_dashboard(vendor, cross_site, output_path):
    payload = json.dumps(dashboard_payload(vendor, cross_site), ensure_ascii=True)
    output_path.write_text(HTML_TEMPLATE.replace("__PAYLOAD__", payload), encoding="utf-8")


def main():
    vendor = read_vendor()
    cross_site = read_cross_site()
    ensure_output_dir()
    png_path = FINAL_OUTPUTS["vendor_png"]
    html_path = FINAL_OUTPUTS["dashboard_html"]
    plot_vendor_week(vendor).savefig(png_path, dpi=160)
    write_dashboard(vendor, cross_site, html_path)
    print("Final output:", png_path)
    print("Final output:", html_path)


if __name__ == "__main__":
    main()
