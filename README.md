# Manufacturing Analytics Portfolio

Four reproducible Python case studies in production yield, thermal performance, and NVLink bit error rates. Each includes its source CSV, analysis code, and a visualization generated from the data.

| Case | Python | CSV input |
| --- | --- | --- |
| 1. Factory yield and inputs | [Yield.py](case-01-yield/Yield.py) | [Yield.csv](case-01-yield/Yield.csv) |
| 2. Two-week temperature comparison | [TwoWeekComparison.py](case-02-two-week-temperature/TwoWeekComparison.py) | [TwoWeekComparison.csv](case-02-two-week-temperature/TwoWeekComparison.csv) |
| 3. Four-week NVLink BER comparison | [Case3_NVLinkBER.py](case-03-nvlink-ber/Case3_NVLinkBER.py) | [Case3_NVLinkBER.csv](case-03-nvlink-ber/Case3_NVLinkBER.csv) |
| 4. Four-week thermal comparison with interactive box details | [Case4_Thermal.py](case-04-thermal/Case4_Thermal.py) | [Case4_Thermal.csv](case-04-thermal/Case4_Thermal.csv) |

With Python 3.10 or later, install the dependencies and run any case from the repository root:

```shell
python -m pip install -r requirements.txt
python case-01-yield/Yield.py
python case-02-two-week-temperature/TwoWeekComparison.py
python case-03-nvlink-ber/Case3_NVLinkBER.py
python case-04-thermal/Case4_Thermal.py
```

Each script reads the CSV beside it and writes a PNG into the same directory. Case 4 also writes an offline HTML file where hovering over a box updates its detail panel. Use `--panel left`, `--panel top`, or `--panel bottom` to move that panel.

The box plots use the supplied five-number summaries. Whiskers represent the reported minimum and maximum, not estimated outlier bounds.
