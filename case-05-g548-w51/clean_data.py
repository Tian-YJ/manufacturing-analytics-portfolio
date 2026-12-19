"""Clean the G548 W51 source CSVs and write the cleaned tables.

Cleaning rules
--------------
R1  Strip leading and trailing spaces from every text field.
R2  Drop fully empty rows. Reject any remaining empty cell.
R3  Convert sample counts, links, limits, and five-number summaries to numbers.
R4  Keep Samples > 0. Keep five-number summaries finite and ordered:
    Minimum <= Q1 <= Median <= Q3 <= Maximum.
R5  Drop exact duplicate rows. Reject duplicate business keys.
R6  Thermal: keep weeks w48-w51, known sites, and the three screenshot sensors.
    Temperatures must stay inside 0-150 C.
R7  Cross-site NVLink: keep 2026-W51 and PASS only. GPU becomes "0"/"1".
    Link must be 0-17. BER must stay inside (0, 1].
R8  Vendor NVLink: keep PASS and board 900-2G548-0081-000. Keep UMT/VGT,
    GPU 0/1, weeks 2026-W48 to 2026-W51, and links 0-17. BER in (0, 1].
R9  PASS rows must have Samples above recorded limit == 0.

Final cleaned outputs
---------------------
cleaned/thermal_four_weeks_clean.csv
cleaned/nvlink_cross_site_w51_clean.csv
cleaned/nvlink_vendor_four_weeks_clean.csv
cleaning_report.txt
"""

from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    BOX_FIELDS,
    CROSS_SITE_CSV,
    FACILITY_ORDER,
    METRIC_ORDER,
    OUTPUT_DIR,
    SENSOR_ORDER,
    THERMAL_CSV,
    VENDOR_CSV,
    VENDOR_ORDER,
    WEEK_ORDER_NVLINK,
    WEEK_ORDER_THERMAL,
    ensure_output_dir,
)

CLEANED_DIR = OUTPUT_DIR / "cleaned"
THERMAL_CLEAN = CLEANED_DIR / "thermal_four_weeks_clean.csv"
CROSS_SITE_CLEAN = CLEANED_DIR / "nvlink_cross_site_w51_clean.csv"
VENDOR_CLEAN = CLEANED_DIR / "nvlink_vendor_four_weeks_clean.csv"
CLEANING_REPORT = OUTPUT_DIR / "cleaning_report.txt"

CLEANING_RULES = (
    "R1 Strip leading and trailing spaces from every text field.",
    "R2 Drop fully empty rows. Reject any remaining empty cell.",
    "R3 Convert sample counts, links, limits, and five-number summaries to numbers.",
    "R4 Keep Samples > 0. Keep Minimum <= Q1 <= Median <= Q3 <= Maximum.",
    "R5 Drop exact duplicate rows. Reject duplicate business keys.",
    "R6 Thermal: keep w48-w51, known sites, three sensors, and 0-150 C.",
    "R7 Cross-site: keep 2026-W51 PASS, GPU 0/1, link 0-17, BER in (0, 1].",
    "R8 Vendor: keep PASS, PN 900-2G548-0081-000, UMT/VGT, W48-W51, link 0-17.",
    "R9 PASS rows must have Samples above recorded limit == 0.",
)


def _strip_text(frame):
    cleaned = frame.copy()
    for column in cleaned.columns:
        if cleaned[column].dtype == object or str(cleaned[column].dtype) == "string":
            cleaned[column] = cleaned[column].astype("string").str.strip()
    return cleaned


def _drop_empty_rows(frame):
    return frame.dropna(how="all").copy()


def _require_complete(frame, label):
    if frame.empty:
        raise ValueError("%s is empty after cleaning." % label)
    if frame.isna().any().any():
        missing = frame.columns[frame.isna().any()].tolist()
        raise ValueError("%s still has empty cells in %s." % (label, missing))
    return frame


def _to_numeric(frame, columns):
    cleaned = frame.copy()
    for column in columns:
        cleaned[column] = pd.to_numeric(cleaned[column], errors="raise")
    return cleaned


def _require_positive_samples(frame, label):
    if (frame["Samples"] <= 0).any():
        raise ValueError("%s has non-positive sample counts." % label)
    return frame


def _require_ordered_summary(frame, label):
    stats = frame.loc[:, list(BOX_FIELDS)]
    if not stats.apply(lambda column: column.map(pd.notna)).all().all():
        raise ValueError("%s summaries must be finite." % label)
    if (stats.diff(axis=1) < 0).any().any():
        raise ValueError("%s summaries must rise from minimum to maximum." % label)
    return frame


def _drop_duplicate_rows(frame):
    return frame.drop_duplicates().copy()


def _reject_duplicate_keys(frame, keys, label):
    if frame.duplicated(keys).any():
        raise ValueError("%s has duplicate keys: %s." % (label, ", ".join(keys)))
    return frame


def _require_ber_range(frame, label):
    stats = frame.loc[:, list(BOX_FIELDS)]
    if ((stats <= 0) | (stats > 1)).any().any():
        raise ValueError("%s BER summaries must stay inside (0, 1]." % label)
    return frame


def _require_pass_limits(frame, label):
    if "Samples above recorded limit" not in frame.columns:
        return frame
    if (frame["Samples above recorded limit"] != 0).any():
        raise ValueError("%s PASS rows cannot exceed the recorded limit." % label)
    return frame


def clean_thermal(csv_path=THERMAL_CSV):
    raw = pd.read_csv(csv_path)
    raw_rows = len(raw)
    frame = _drop_empty_rows(_strip_text(raw))
    frame = _to_numeric(frame, ("Samples",) + BOX_FIELDS)
    frame = _require_complete(frame, "Thermal")
    frame = _require_positive_samples(frame, "Thermal")
    frame = _require_ordered_summary(frame, "Thermal")
    frame = _drop_duplicate_rows(frame)
    frame = frame.loc[
        frame["Week"].isin(WEEK_ORDER_THERMAL)
        & frame["Facility"].isin(FACILITY_ORDER)
        & frame["Sensor"].isin(SENSOR_ORDER)
    ].copy()
    temps = frame.loc[:, list(BOX_FIELDS)]
    if ((temps < 0) | (temps > 150)).any().any():
        raise ValueError("Thermal summaries must stay inside 0-150 C.")
    frame = _reject_duplicate_keys(frame, ["Week", "Facility", "Sensor"], "Thermal")
    frame["Week"] = pd.Categorical(frame["Week"], WEEK_ORDER_THERMAL, ordered=True)
    frame["Facility"] = pd.Categorical(frame["Facility"], FACILITY_ORDER, ordered=True)
    frame["Sensor"] = pd.Categorical(frame["Sensor"], SENSOR_ORDER, ordered=True)
    frame = frame.sort_values(["Week", "Facility", "Sensor"]).reset_index(drop=True)
    frame["Week"] = frame["Week"].astype(str)
    frame["Facility"] = frame["Facility"].astype(str)
    frame["Sensor"] = frame["Sensor"].astype(str)
    return frame, {"source": csv_path.name, "raw_rows": raw_rows, "clean_rows": len(frame)}


def clean_cross_site(csv_path=CROSS_SITE_CSV):
    raw = pd.read_csv(csv_path)
    raw_rows = len(raw)
    frame = _drop_empty_rows(_strip_text(raw))
    numeric_cols = (
        "Link",
        "Samples",
        "Final log limits",
        "Samples with recorded limit",
        "Samples above recorded limit",
    ) + BOX_FIELDS
    frame = _to_numeric(frame, numeric_cols)
    frame = _require_complete(frame, "Cross-site")
    frame = frame.loc[frame["Week"].eq("2026-W51") & frame["Result"].eq("PASS")].copy()
    frame["GPU"] = frame["GPU"].astype(int).astype(str)
    frame["Link"] = frame["Link"].astype(int)
    frame = frame.loc[
        frame["Facility"].isin(FACILITY_ORDER)
        & frame["GPU"].isin(("0", "1"))
        & frame["Link"].between(0, 17)
        & frame["Metric"].isin(METRIC_ORDER)
    ].copy()
    frame = _require_positive_samples(frame, "Cross-site")
    frame = _require_ordered_summary(frame, "Cross-site")
    frame = _require_ber_range(frame, "Cross-site")
    frame = _require_pass_limits(frame, "Cross-site")
    frame = _drop_duplicate_rows(frame)
    frame = _reject_duplicate_keys(
        frame, ["Facility", "GPU", "Link", "Metric"], "Cross-site"
    )
    frame = frame.sort_values(["Facility", "GPU", "Link", "Metric"]).reset_index(drop=True)
    return frame, {"source": csv_path.name, "raw_rows": raw_rows, "clean_rows": len(frame)}


def clean_vendor(csv_path=VENDOR_CSV):
    raw = pd.read_csv(csv_path)
    raw_rows = len(raw)
    frame = _drop_empty_rows(_strip_text(raw))
    numeric_cols = (
        "Link",
        "Samples",
        "Final log limits",
        "Samples with recorded limit",
        "Samples above recorded limit",
    ) + BOX_FIELDS
    frame = _to_numeric(frame, numeric_cols)
    frame = _require_complete(frame, "Vendor")
    frame = frame.loc[
        frame["SFC result"].eq("PASS")
        & frame["Board part number"].eq("900-2G548-0081-000")
        & frame["Vendor"].isin(VENDOR_ORDER)
        & frame["Week"].isin(WEEK_ORDER_NVLINK)
        & frame["GPU"].isin(("GPU 0", "GPU 1"))
        & frame["Metric"].isin(METRIC_ORDER)
    ].copy()
    frame["Link"] = frame["Link"].astype(int)
    frame = frame.loc[frame["Link"].between(0, 17)].copy()
    frame = _require_positive_samples(frame, "Vendor")
    frame = _require_ordered_summary(frame, "Vendor")
    frame = _require_ber_range(frame, "Vendor")
    frame = _require_pass_limits(frame, "Vendor")
    frame = _drop_duplicate_rows(frame)
    frame = _reject_duplicate_keys(
        frame, ["Week", "Vendor", "GPU", "Link", "Metric"], "Vendor"
    )
    frame = frame.sort_values(["Week", "Vendor", "GPU", "Link", "Metric"]).reset_index(drop=True)
    return frame, {"source": csv_path.name, "raw_rows": raw_rows, "clean_rows": len(frame)}


def write_cleaning_report(summaries):
    lines = ["G548 W51 cleaning report", "", "Cleaning rules:"]
    lines.extend(CLEANING_RULES)
    lines.append("")
    lines.append("Row counts:")
    for item in summaries:
        lines.append(
            "%s: raw %s -> clean %s"
            % (item["source"], item["raw_rows"], item["clean_rows"])
        )
    lines.append("")
    lines.append("Cleaned files:")
    lines.append(THERMAL_CLEAN.name)
    lines.append(CROSS_SITE_CLEAN.name)
    lines.append(VENDOR_CLEAN.name)
    CLEANING_REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return CLEANING_REPORT


def clean_all():
    ensure_output_dir()
    CLEANED_DIR.mkdir(parents=True, exist_ok=True)
    thermal, thermal_summary = clean_thermal()
    cross_site, cross_summary = clean_cross_site()
    vendor, vendor_summary = clean_vendor()
    thermal.to_csv(THERMAL_CLEAN, index=False)
    cross_site.to_csv(CROSS_SITE_CLEAN, index=False)
    vendor.to_csv(VENDOR_CLEAN, index=False)
    summaries = [thermal_summary, cross_summary, vendor_summary]
    report = write_cleaning_report(summaries)
    return {
        "thermal": thermal,
        "cross_site": cross_site,
        "vendor": vendor,
        "report": report,
        "summaries": summaries,
        "files": (THERMAL_CLEAN, CROSS_SITE_CLEAN, VENDOR_CLEAN, report),
    }


def main():
    result = clean_all()
    print("Cleaning rules:")
    for rule in CLEANING_RULES:
        print(" ", rule)
    print("Final cleaned outputs:")
    for path in result["files"]:
        print(" ", path)


if __name__ == "__main__":
    main()
