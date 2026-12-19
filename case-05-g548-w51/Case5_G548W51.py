"""Clean the G548 W51 CSVs, write the static report, and keep the interactive dashboard.

Cleaning rules
--------------
R1  Strip leading and trailing spaces from every text field.
R2  Drop fully empty rows. Reject any remaining empty cell.
R3  Convert sample counts, links, limits, and five-number summaries to numbers.
R4  Keep Samples > 0. Keep Minimum <= Q1 <= Median <= Q3 <= Maximum.
R5  Drop exact duplicate rows. Reject duplicate business keys.
R6  Thermal: keep w48-w51, known sites, three sensors, and 0-150 C.
R7  Cross-site: keep 2026-W51 PASS, GPU 0/1, link 0-17, BER in (0, 1].
R8  Vendor: keep PASS, PN 900-2G548-0081-000, UMT/VGT, W48-W51, link 0-17.
R9  PASS rows must have Samples above recorded limit == 0.

Final outputs
-------------
cleaned/thermal_four_weeks_clean.csv
cleaned/nvlink_cross_site_w51_clean.csv
cleaned/nvlink_vendor_four_weeks_clean.csv
cleaning_report.txt
G548_Thermal_2026-W51_violin_box.png
G548_NVLink_2026-W51_cross_site.png
G548_NVLink_2026-W51_four_week_vendor.png
Case5_G548W51.png
Case5_G548W51_report.html
Case5_G548W51.html
../reports/case-05-g548-w51.html
final_outputs.txt
"""

from pathlib import Path
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_data import CLEANING_RULES, clean_all  # noqa: E402
from common import FINAL_OUTPUTS, write_final_manifest  # noqa: E402
from write_report import write_reports  # noqa: E402

PLOT_SCRIPTS = (
    "plot_thermal_violin.py",
    "plot_nvlink_cross_site.py",
    "plot_nvlink_four_week.py",
)


def main():
    case_dir = Path(__file__).resolve().parent
    cleaned = clean_all()

    print("Cleaning rules:")
    for rule in CLEANING_RULES:
        print(" ", rule)

    for name in PLOT_SCRIPTS:
        runpy.run_path(str(case_dir / name), run_name="__main__")

    findings, report_files = write_reports(
        cleaned["thermal"], cleaned["cross_site"], cleaned["vendor"], cleaned["summaries"]
    )
    print(findings["headline"])

    final_paths = list(cleaned["files"]) + [
        FINAL_OUTPUTS["thermal_png"],
        FINAL_OUTPUTS["cross_site_png"],
        FINAL_OUTPUTS["vendor_png"],
        FINAL_OUTPUTS["report_png"],
        FINAL_OUTPUTS["report_html"],
        FINAL_OUTPUTS["dashboard_html"],
        FINAL_OUTPUTS["portfolio_report"],
    ]
    manifest = write_final_manifest(final_paths)
    print("Final outputs:")
    for path in final_paths:
        print(" ", path)
    print(" ", manifest)


if __name__ == "__main__":
    main()
