"""Hydrology calculations that are easy to get subtly wrong."""
import math
from dataclasses import dataclass

import pandas as pd
from scipy import stats as sps

from .data import Incomplete, NoData, catchment_rainfall, daily_flow, find_stations, station


def water_year(index):
    """The year in which each date's water year starts. UK water years run from
    1 October, so 30 September 1976 is in 1975 and 1 October 1976 is in 1976."""
    index = pd.DatetimeIndex(index)
    return pd.Index(index.year - (index.month < 10), name="water_year")


def water_year_label(start_year):
    return f"{start_year}/{(start_year + 1) % 100:02d}"


def exceedance_flow(record, percent):
    """Flow equalled or exceeded `percent`% of the time. Q95 is a LOW flow."""
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")
    return float(record.values.quantile(1 - percent / 100))


def period_mean(record, start, end, min_complete=100):
    """Mean over the period, refusing if too many days are missing."""
    part = record.between(start, end)
    if part.completeness < min_complete:
        raise Incomplete(f"{record.name}: only {part.completeness:.1f}% of days from {start} to {end} have data. "
                         "Choose another period, or lower min_complete and say so in the answer")
    return float(part.values.mean())


def annual_minima(record, days=7, min_complete=98):
    """Lowest `days`-day mean flow in each calendar year, skipping years with
    too much missing. Calendar years keep a summer low-flow season whole."""
    smooth = record.values.rolling(days).mean()
    out = {}
    for year, v in record.values.groupby(record.values.index.year):
        in_year = 366 if pd.Timestamp(year, 1, 1).is_leap_year else 365
        if 100 * v.notna().sum() / in_year >= min_complete:
            # Skip windows that began in the previous year
            out[year] = smooth[v.index[days - 1:]].min()
    return pd.Series(out, dtype=float, name=f"{days}-day minimum")


def annual_totals(record, min_complete=100):
    """Total for each calendar year, skipping years with too much missing.
    For rainfall, not flow: adding up flows in m3/s gives nothing meaningful."""
    out = {}
    for year, v in record.values.groupby(record.values.index.year):
        in_year = 366 if pd.Timestamp(year, 1, 1).is_leap_year else 365
        if 100 * v.notna().sum() / in_year >= min_complete:
            out[year] = v.sum()
    return pd.Series(out, dtype=float, name="annual total")


@dataclass
class Trend:
    n: int
    first: int
    last: int
    per_decade: float
    p: float

    @property
    def significant(self):
        return self.p < 0.05

    def summary(self):
        verdict = (f"a {'rising' if self.per_decade > 0 else 'falling'} trend" if self.significant
                   else "no clear trend")
        return (f"{verdict}, {self.first} to {self.last} ({self.n} years): {self.per_decade:+.3g} per decade "
                f"(Sen's slope), Mann-Kendall p = {self.p:.2g}")


def trend(yearly):
    """Mann-Kendall test and Sen's slope for a series indexed by year.

    Neither assumes a straight line or normal scatter. Both can mislead if
    values are correlated from year to year or the record changed method.
    """
    y = yearly.dropna()
    n = len(y)
    if n < 10:
        raise ValueError(f"A trend needs at least 10 years; this has {n}")
    v, x = y.to_numpy(), y.index.to_numpy(dtype=float)
    s = sum(int((v[i + 1:] > v[i]).sum()) - int((v[i + 1:] < v[i]).sum()) for i in range(n))
    counts = y.value_counts()
    var = (n * (n - 1) * (2 * n + 5) - (counts * (counts - 1) * (2 * counts + 5)).sum()) / 18
    z = 0.0 if s == 0 or var <= 0 else (s - math.copysign(1, s)) / math.sqrt(var)
    slope = sps.theilslopes(v, x)[0]
    return Trend(n, int(x.min()), int(x.max()), float(slope * 10), float(2 * sps.norm.sf(abs(z))))


def runoff_mm(mean_flow, days, area_km2):
    """Depth of water in mm over the catchment, from a mean flow in m3/s."""
    return mean_flow * 86400 * days / (area_km2 * 1e6) * 1000


def largest_runoff(start_year, n=10, min_area=100, margin=1.5):
    """Catchments with the most runoff (mm) in the water year starting in start_year.

    Returns a table, largest first, holding `n` believable catchments and any
    others that rank among them but have more runoff than rainfall. Those have
    believable = False: the usual cause is a gauge reading too high, so check
    the station before quoting them.

    Checking every station would take hundreds of requests, so this starts with
    the wettest on average and stops once a station would need more than `margin`
    times its average runoff to make the list. Stations with any day missing in
    the year are left out, and listed in table.attrs["incomplete"].
    """
    start, end = f"{start_year}-10-01", f"{start_year + 1}-09-30"
    days = (pd.Timestamp(end) - pd.Timestamp(start)).days + 1
    s = find_stations(min_area=min_area)
    # Published end dates can lag the daily record by months, so allow a year
    s = s[(s["gdf-end-date"].fillna("") >= str(start_year - 1)) & (s["gdf-start-date"].fillna("9999") <= start)]
    usual = (s["gdf-mean-flow"] * 86400 * 365.25 / (s["catchment-area"] * 1000)).dropna().sort_values(ascending=False)
    rows, incomplete, cut = [], [], 0.0
    for sid, average in usual.items():
        if average * margin < cut:
            break
        try:
            flow = daily_flow(sid, start=start, end=end)
        except NoData:
            incomplete.append(sid)
            continue
        if flow.missing:
            incomplete.append(sid)
            continue
        area = s.at[sid, "catchment-area"]
        depth = runoff_mm(flow.values.mean(), days, area)
        if depth <= cut:
            continue
        rain = float(catchment_rainfall(sid, start=start, end=end).values.sum(min_count=days))
        rows.append({"id": sid, "name": flow.name, "area_km2": area, "runoff_mm": depth, "rain_mm": rain,
                     "believable": depth <= rain})
        good = sorted((r["runoff_mm"] for r in rows if r["believable"]), reverse=True)
        cut = good[n - 1] if len(good) >= n else 0.0
    columns = ["id", "name", "area_km2", "runoff_mm", "rain_mm", "believable"]
    t = pd.DataFrame(rows, columns=columns).set_index("id").sort_values("runoff_mm", ascending=False)
    t = t[t["runoff_mm"] >= cut]
    t.attrs["incomplete"] = incomplete
    return t


def compare_with_published(station_id, tolerance=0.01):
    """Our statistics beside NRFA's, over the period NRFA used.

    NRFA's figures can stop before the daily record does. Comparing the two over
    different periods looks like an error when it isn't.
    """
    info = station(station_id)
    r = daily_flow(station_id).between(info["gdf-start-date"], info["gdf-end-date"])
    ours = {"mean": r.values.mean(), "min": r.values.min(), "max": r.values.max(),
            **{f"q{p:02d}": exceedance_flow(r, p) for p in (95, 70, 50, 10, 5)}}
    t = pd.DataFrame({"ours": ours, "published": {k: info[f"gdf-{k}-flow"] for k in ours}})
    t["difference_pct"] = 100 * (t["ours"] - t["published"]) / t["published"]
    t["agrees"] = [math.isclose(a, b, rel_tol=tolerance, abs_tol=0.0051) for a, b in zip(t["ours"], t["published"])]
    return t
