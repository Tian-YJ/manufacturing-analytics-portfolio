# Manufacturing Analytics Portfolio

Five reproducible Python case studies in production yield, thermal performance, and NVLink bit error rates. Each includes its source CSV, analysis code, and the final report image generated from the data.

Open [index.html](index.html) to browse the report gallery, or open a case report page directly:

| Case | Report page | Report image | Python | CSV input |
| --- | --- | --- | --- | --- |
| 1. Factory yield and inputs | [Case 1](reports/case-01-yield.html) | [Yield.png](case-01-yield/Yield.png) | [Yield.py](case-01-yield/Yield.py) | [Yield.csv](case-01-yield/Yield.csv) |
| 2. Two-week temperature comparison | [Case 2](reports/case-02-temperature.html) | [TwoWeekComparison.png](case-02-two-week-temperature/TwoWeekComparison.png) | [TwoWeekComparison.py](case-02-two-week-temperature/TwoWeekComparison.py) | [TwoWeekComparison.csv](case-02-two-week-temperature/TwoWeekComparison.csv) |
| 3. Four-week NVLink BER comparison | [Case 3](reports/case-03-nvlink-ber.html) | [Case3_NVLinkBER.png](case-03-nvlink-ber/Case3_NVLinkBER.png) | [Case3_NVLinkBER.py](case-03-nvlink-ber/Case3_NVLinkBER.py) | [Case3_NVLinkBER.csv](case-03-nvlink-ber/Case3_NVLinkBER.csv) |
| 4. Four-week thermal comparison with interactive box details | [Case 4](reports/case-04-thermal.html) | [Case4_Thermal.png](case-04-thermal/Case4_Thermal.png) | [Case4_Thermal.py](case-04-thermal/Case4_Thermal.py) | [Case4_Thermal.csv](case-04-thermal/Case4_Thermal.csv) |
| 5. G548 W51 thermal and NVLink BER with a static report and interactive dashboard | [Case 5](reports/case-05-g548-w51.html) | [Case5_G548W51.png](case-05-g548-w51/Case5_G548W51.png) | [Case5_G548W51.py](case-05-g548-w51/Case5_G548W51.py) | [thermal CSV](case-05-g548-w51/G548_Thermal_2026-W51_four_weeks.csv), [cross-site CSV](case-05-g548-w51/G548_NVLink_2026-W51_pass_by_link.csv), [vendor CSV](case-05-g548-w51/G548_NVLink_2026-W51_vendor_pass_4weeks.csv) |

## Case 1. Factory yield and inputs

FCT has the lowest FPY (69.47%). 3 of 8 stations are below 95%.

![Case 1 report: factory yield and inputs by station](case-01-yield/Yield.png)

## Case 2. Two-week temperature comparison

Largest median shift: FXSJ, −4.97 °C (w49 minus w48).

![Case 2 report: two-week facility temperature comparison](case-02-two-week-temperature/TwoWeekComparison.png)

## Case 3. Four-week NVLink BER comparison

1 of 10 facility-week maxima exceed 5e-07. Highest: FXHC w49 (1e-06).

![Case 3 report: NVLink lane BER by facility](case-03-nvlink-ber/Case3_NVLinkBER.png)

## Case 4. Four-week thermal comparison

Largest median change, w46 to w49: FXG / GPU Avg Max +5.15 °C. The [interactive report](case-04-thermal/Case4_Thermal.html) updates the detail panel when a box is hovered, clicked, or focused.

![Case 4 report: four-week thermal box plots](case-04-thermal/Case4_Thermal.png)

## Case 5. G548 W51 thermal and NVLink BER

Four-week vendor: 3 of 576 FEC maxima exceed 5e-07. Highest: 2026-W49 VGT GPU 1 link 0 FEC Lane 0 BER (4e-06). `Case5_G548W51.py` cleans the three CSVs, writes the static report image and [static report page](case-05-g548-w51/Case5_G548W51_report.html), and keeps the [interactive dashboard](case-05-g548-w51/Case5_G548W51.html).

![Case 5 report: G548 W51 thermal and NVLink BER](case-05-g548-w51/Case5_G548W51.png)

## Run the cases

With Python 3.10 or later, install the dependencies and run any case from the repository root:

```shell
python -m pip install -r requirements.txt
python case-01-yield/Yield.py
python case-02-two-week-temperature/TwoWeekComparison.py
python case-03-nvlink-ber/Case3_NVLinkBER.py
python case-04-thermal/Case4_Thermal.py
python case-05-g548-w51/Case5_G548W51.py
```

Each script reads the CSV beside it and writes a PNG into the same directory. Case 4 also writes an offline HTML file where hovering over a box updates its detail panel. Use `--panel left`, `--panel top`, or `--panel bottom` to move that panel. Case 5 writes the static report PNG and HTML from Python, and also writes the interactive dashboard.

To view the report pages locally:

```shell
python -m http.server 43187 --bind 127.0.0.1
```

Then open `index.html` in a browser.

The box plots use the supplied five-number summaries. Whiskers represent the reported minimum and maximum, not estimated outlier bounds.
