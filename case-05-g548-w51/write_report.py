"""Write the Case 5 static report image, static report page, and portfolio page."""

from html import escape
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.image import imread

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_data import CLEANING_RULES  # noqa: E402
from common import FINAL_OUTPUTS, METRIC_LIMITS, apply_chart_style  # noqa: E402


def _median_change(thermal):
    medians = thermal.pivot(index=["Facility", "Sensor"], columns="Week", values="Median")
    changes = (medians["w51"] - medians["w48"]).dropna()
    facility, sensor = changes.abs().idxmax()
    return facility, sensor, float(changes.loc[(facility, sensor)])


def summarize_findings(thermal, cross_site, vendor):
    facility, sensor, change = _median_change(thermal)
    thermal_finding = (
        "Largest median change, w48 to w51: %s / %s %+.2f °C."
        % (facility, sensor, change)
    )

    fec_limit = METRIC_LIMITS["FEC Lane 0 BER"][0]
    total_limit = METRIC_LIMITS["Total BER"][0]
    fec_rows = cross_site.loc[cross_site["Metric"].str.startswith("FEC")]
    total_rows = cross_site.loc[cross_site["Metric"].eq("Total BER")]
    cross_peak = cross_site.loc[cross_site["Maximum"].idxmax()]
    cross_finding = (
        "W51 cross-site: %s of %s FEC maxima exceed %.0e; "
        "%s of %s Total BER maxima exceed %.0e. Highest: %s GPU %s link %s %s (%.2g)."
        % (
            int(fec_rows["Maximum"].gt(fec_limit).sum()),
            len(fec_rows),
            fec_limit,
            int(total_rows["Maximum"].gt(total_limit).sum()),
            len(total_rows),
            total_limit,
            cross_peak["Facility"],
            cross_peak["GPU"],
            int(cross_peak["Link"]),
            cross_peak["Metric"],
            float(cross_peak["Maximum"]),
        )
    )

    vendor_fec = vendor.loc[vendor["Metric"].str.startswith("FEC")]
    vendor_peak = vendor.loc[vendor["Maximum"].idxmax()]
    vendor_finding = (
        "Four-week vendor: %s of %s FEC maxima exceed %.0e. Highest: %s %s %s link %s %s (%.2g)."
        % (
            int(vendor_fec["Maximum"].gt(fec_limit).sum()),
            len(vendor_fec),
            fec_limit,
            vendor_peak["Week"],
            vendor_peak["Vendor"],
            vendor_peak["GPU"],
            int(vendor_peak["Link"]),
            vendor_peak["Metric"],
            float(vendor_peak["Maximum"]),
        )
    )
    headline = vendor_finding
    return {
        "headline": headline,
        "thermal": thermal_finding,
        "cross_site": cross_finding,
        "vendor": vendor_finding,
    }


def write_report_png(findings, chart_paths, output_path):
    apply_chart_style()
    images = [imread(path) for path in chart_paths]
    fig = plt.figure(figsize=(16.2, 28.4), facecolor="white")
    fig.text(0.04, 0.978, "Case 5 · G548 W51 manufacturing report", fontsize=18, fontweight="bold")
    fig.text(0.04, 0.962, findings["headline"], fontsize=10, color="#1f4d3a")
    fig.text(0.04, 0.948, findings["thermal"], fontsize=9, color="#475569")
    fig.text(0.04, 0.936, findings["cross_site"], fontsize=9, color="#475569")
    fig.text(
        0.04,
        0.922,
        "Static charts below are written by Case5_G548W51.py. The interactive dashboard stays in Case5_G548W51.html.",
        fontsize=9,
        color="#667085",
    )

    tops = (0.90, 0.60, 0.30)
    height = 0.28
    for image, top in zip(images, tops):
        ax = fig.add_axes([0.03, top - height, 0.94, height])
        ax.imshow(image)
        ax.set_axis_off()

    fig.savefig(output_path, dpi=140)
    plt.close(fig)
    return output_path


def _image_tag(path, alt):
    return '<img src="%s" alt="%s">' % (escape(path.name), escape(alt))


def write_report_html(findings, summaries, chart_paths, output_path):
    rule_items = "\n".join("<li>%s</li>" % escape(rule) for rule in CLEANING_RULES)
    count_items = "\n".join(
        "<li>%s: raw %s → clean %s</li>"
        % (escape(item["source"]), item["raw_rows"], item["clean_rows"])
        for item in summaries
    )
    charts = "\n".join(
        [
            "<h2>Thermal violin and box plots</h2>",
            "<p>%s</p>" % escape(findings["thermal"]),
            _image_tag(chart_paths[0], "G548 thermal violin and box plots"),
            "<h2>W51 cross-site NVLink BER</h2>",
            "<p>%s</p>" % escape(findings["cross_site"]),
            _image_tag(chart_paths[1], "W51 cross-site NVLink BER"),
            "<h2>Four-week vendor NVLink BER</h2>",
            "<p>%s</p>" % escape(findings["vendor"]),
            _image_tag(chart_paths[2], "Four-week vendor NVLink BER"),
        ]
    )
    html = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Case 5 · G548 W51 static report</title>
    <link rel="stylesheet" href="../styles.css">
    <style>
      .report img { margin: 0.8rem 0 1.4rem; }
      .rules, .counts { font-family: "Avenir Next", "Segoe UI", sans-serif; font-size: 0.92rem; }
    </style>
  </head>
  <body>
    <header class="site-header wrap">
      <p class="kicker">Case 5 static report</p>
      <h1>G548 W51 thermal and NVLink BER</h1>
      <p class="lede">This page is written by <code>Case5_G548W51.py</code>. Charts are PNG images generated in Python. The interactive dashboard is a separate file.</p>
    </header>
    <main class="wrap">
      <article class="report">
        <div class="report-head">
          <div>
            <h2>Findings</h2>
            <p>%(thermal)s</p>
            <p>%(cross_site)s</p>
          </div>
          <p class="finding">%(headline)s</p>
        </div>
        <h2>Cleaning rules</h2>
        <ol class="rules">
%(rules)s
        </ol>
        <h2>Cleaning row counts</h2>
        <ul class="counts">
%(counts)s
        </ul>
%(charts)s
        <p class="report-actions">
          <a href="Case5_G548W51.png">Open report image</a>
          <a href="Case5_G548W51.html">Open interactive dashboard</a>
          <a href="Case5_G548W51.py">Case5_G548W51.py</a>
        </p>
      </article>
    </main>
  </body>
</html>
""" % {
        "thermal": escape(findings["thermal"]),
        "cross_site": escape(findings["cross_site"]),
        "headline": escape(findings["headline"]),
        "rules": rule_items,
        "counts": count_items,
        "charts": charts,
    }
    output_path.write_text(html, encoding="utf-8")
    return output_path


def write_portfolio_report(findings, output_path):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    html = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Case 5 · G548 W51 thermal and NVLink BER</title>
    <link rel="stylesheet" href="../styles.css">
  </head>
  <body>
    <header class="site-header wrap">
      <p class="kicker">Case 5 report</p>
      <h1>G548 W51 thermal and NVLink BER</h1>
      <p class="lede">Final report image generated by <code>Case5_G548W51.py</code> from the three G548 W51 CSV files.</p>
    </header>
    <main class="wrap">
      <article class="report">
        <div class="report-head">
          <div>
            <h2>G548 W51 static report</h2>
            <p>Thermal violin plots, W51 cross-site BER, and four-week vendor BER.</p>
          </div>
          <p class="finding">%(headline)s</p>
        </div>
        <img src="../case-05-g548-w51/Case5_G548W51.png" alt="Case 5 report: G548 W51 thermal and NVLink BER">
        <p class="report-actions">
          <a href="../case-05-g548-w51/Case5_G548W51.png">Open full-size image</a>
          <a href="../case-05-g548-w51/Case5_G548W51_report.html">Open static report</a>
          <a href="../case-05-g548-w51/Case5_G548W51.html">Open interactive dashboard</a>
          <a href="../case-05-g548-w51/Case5_G548W51.py">Case5_G548W51.py</a>
        </p>
      </article>
      <nav class="page-nav">
        <a href="case-04-thermal.html">Previous: Case 4</a>
        <a href="../index.html">All reports</a>
      </nav>
    </main>
  </body>
</html>
""" % {"headline": escape(findings["headline"])}
    output_path.write_text(html, encoding="utf-8")
    return output_path


def write_reports(thermal, cross_site, vendor, summaries):
    findings = summarize_findings(thermal, cross_site, vendor)
    chart_paths = (
        FINAL_OUTPUTS["thermal_png"],
        FINAL_OUTPUTS["cross_site_png"],
        FINAL_OUTPUTS["vendor_png"],
    )
    report_png = write_report_png(findings, chart_paths, FINAL_OUTPUTS["report_png"])
    report_html = write_report_html(
        findings, summaries, chart_paths, FINAL_OUTPUTS["report_html"]
    )
    portfolio_html = write_portfolio_report(findings, FINAL_OUTPUTS["portfolio_report"])
    return findings, (report_png, report_html, portfolio_html)
