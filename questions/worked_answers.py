"""Worked answers to the test questions, calculated without nrfa_tools.

Uses only the Python standard library and the API's CSV format, so that a mistake
in the library (which reads JSON) can't hide by appearing on both sides.

    python questions/worked_answers.py > questions/worked_answers.json
"""
import calendar
import collections
import csv
import io
import json
import math
import statistics
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

BASE = "https://nrfaapps.ceh.ac.uk/nrfa/ws/"


def get(path):
    time.sleep(0.5)
    with urllib.request.urlopen(BASE + path, timeout=120) as r:
        return r.read().decode("utf-8")


def series(station, data_type, date_range=None):
    """[(date, value)] from the NRFA CSV; header rows don't start with a digit."""
    text = get(f"time-series?format=nrfa-csv&data-type={data_type}&station={station}"
               + (f"&date-range={date_range}" if date_range else ""))
    out = []
    for row in csv.reader(io.StringIO(text)):
        if row and row[0][:4].isdigit() and len(row) > 1 and row[1] != "":
            d = row[0][:10]
            out.append((date.fromisoformat(d if len(d) == 10 else d + "-01"), float(row[1])))
    return out


def info(station, fields):
    return json.loads(get(f"station-info?station={station}&format=json-object&fields={fields}"))["data"]


def exceeded(values, pct):
    """Flow equalled or exceeded pct% of the time, interpolating between ranks."""
    v = sorted(values)
    k = (1 - pct / 100) * (len(v) - 1)
    i = int(k)
    return v[i] + (v[min(i + 1, len(v) - 1)] - v[i]) * (k - i)


def mean_in(s, start, end):
    v = [x for d, x in s if start <= d <= end]
    assert len(v) == (end - start).days + 1, "period is incomplete"
    return statistics.fmean(v)


def water_year(d):
    """Year in which the water year starts: 1 Oct 1976 to 30 Sep 1977 is 1976."""
    return d.year if d.month >= 10 else d.year - 1


def mann_kendall(y):
    """Two-sided p-value (normal approximation, tie-corrected) and Sen's slope."""
    x, v = zip(*y)
    n = len(v)
    s = sum((v[j] > v[i]) - (v[j] < v[i]) for i in range(n) for j in range(i + 1, n))
    ties = sum(t * (t - 1) * (2 * t + 5) for t in (v.count(u) for u in set(v)))
    var = (n * (n - 1) * (2 * n + 5) - ties) / 18
    z = 0 if s == 0 else (s - math.copysign(1, s)) / math.sqrt(var)
    p = math.erfc(abs(z) / math.sqrt(2))
    slope = statistics.median((v[j] - v[i]) / (x[j] - x[i]) for i in range(n) for j in range(i + 1, n))
    return p, slope


a = {}
kg, kn = series(39001, "gdf"), series(39001, "ndf")
flows = [v for _, v in kg]
a["q01"] = {"q5": exceeded(flows, 5), "q95": exceeded(flows, 95), "first": kg[0][0], "last": kg[-1][0]}

a["q02"] = {}
for name, daily, monthly in (("gauged", kg, series(39001, "gmf")), ("naturalised", kn, series(39001, "nmf"))):
    low = min(v for _, v in daily)
    on = [d for d, v in daily if v == low]
    month, mean = min(monthly, key=lambda r: r[1])
    a["q02"][name] = {"lowest_day": low, "first_on": on[0], "last_on": on[-1], "days": len(on),
                      "lowest_month": month, "lowest_month_mean": mean}

rain = collections.defaultdict(list)
for d, v in series(39001, "cdr"):
    rain[d.year].append(v)
totals = sorted((sum(v), y) for y, v in rain.items() if len(v) == 365 + calendar.isleap(y))
a["q03"] = {"driest": [[y, v] for v, y in totals[:7]], "first": min(rain), "last": max(rain),
            "average": statistics.fmean(v for v, _ in totals)}

amax = series(54001, "amax-flow")
rejected = info(54001, "peak-flow-rejected-amax-years")[0]["peak-flow-rejected-amax-years"]
a["q04"] = {"top5": [(d, v) for d, v in sorted(amax, key=lambda r: -r[1])[:5]],
            "record": [amax[0][0], amax[-1][0], len(amax)], "rejected": rejected}
yrs = [(water_year(d), v) for d, v in amax]
p, slope = mann_kendall(yrs)
a["q05"] = {"p": p, "sen_slope_per_decade": slope * 10, "n": len(yrs),
            "years": [yrs[0][0], yrs[-1][0]], "years_unique": len({y for y, _ in yrs}) == len(yrs)}

# Every catchment over 100 km2 that could have data for October 2024 to September 2025
allst = info("*", "id,name,catchment-area,gdf-end-date")
large = [s for s in allst if (s["catchment-area"] or 0) > 100 and (s["gdf-end-date"] or "") >= "2023"]
with ThreadPoolExecutor(4) as pool:
    year = list(pool.map(lambda s: series(s["id"], "gdf", "2024-10-01/2025-09-30"), large))
depths = sorted(((sum(v for _, v in y) * 86400 / (s["catchment-area"] * 1000), s["id"], s["name"])
                 for s, y in zip(large, year) if len(y) == 365), reverse=True)
a["q06"] = {"checked": len(large), "complete": len(depths), "believable": [], "more_runoff_than_rain": []}
for depth, sid, name in depths:
    fell = sum(v for _, v in series(sid, "cdr", "2024-10-01/2025-09-30"))
    a["q06"]["believable" if depth <= fell else "more_runoff_than_rain"].append([sid, name, depth, fell])
    if len(a["q06"]["believable"]) == 10:
        break

sk = series(27009, "gdf")
span = (sk[-1][0] - sk[0][0]).days + 1
gaps = [((d2 - d1).days - 1, d1, d2) for (d1, _), (d2, _) in zip(sk, sk[1:]) if (d2 - d1).days > 1]
a["q07"] = {"first": sk[0][0], "last": sk[-1][0], "missing_days": span - len(sk), "complete_pct": 100 * len(sk) / span,
            "gaps": len(gaps), "longest": sorted(gaps, reverse=True)[:3]}

bg, br = series(54001, "gdf"), series(54001, "cdr")
area = info(54001, "catchment-area")[0]["catchment-area"]
w = (date(1991, 10, 1), date(2021, 9, 30))
flow = mean_in(bg, *w)
days = (w[1] - w[0]).days + 1
runoff = flow * 86400 * days / (area * 1e6) * 1000 / 30
rain = mean_in(br, *w) * days / 30
a["q08"] = {"mean_flow": flow, "runoff_mm": runoff, "rain_mm": rain, "ratio": runoff / rain, "area": area}

gm = series(39001, "gmf")
a["q09"] = {"last_daily": kg[-1], "last_monthly": gm[-1]}
a["q10"] = [[s["id"], s["name"]] for s in allst if s["name"].startswith("Avon at ")]
print(json.dumps(a, indent=1, default=str))
