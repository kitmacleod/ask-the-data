"""Loading NRFA records, with gaps, flags and rejected years kept visible."""
from dataclasses import dataclass, field
from functools import lru_cache

import pandas as pd

from .client import ACKNOWLEDGEMENT, Client

KINDS = {"gdf": "gauged daily flow", "ndf": "naturalised daily flow", "cdr": "catchment daily rainfall",
         "amax-flow": "annual maximum flow"}
STATION_FIELDS = ("id,name,river,location,catchment-area,lat-long,station-information,category,"
                  "catchment-information,gdf-statistics,peak-flow-statistics,peak-flow-rejected-amax-years")


class NoData(Exception):
    """The archive holds nothing for what was asked."""


class Incomplete(Exception):
    """Too many missing days for a fair calculation."""


@lru_cache(maxsize=1)
def _client():
    return Client()


def request_log():
    """Every API request made so far, for the answer's sources."""
    return list(_client().log)


def parse_stream(stream):
    """Turn an NRFA data-stream into (values, flags).

    Handles a date before every value, or only at the start of each unbroken
    daily run. A flagged value arrives as [value, flag].
    """
    dates, values, flags, current = [], [], [], None
    for item in stream:
        if isinstance(item, str):
            current = pd.Timestamp(item)
            continue
        value, flag = item if isinstance(item, list) else (item, "")
        dates.append(current)
        values.append(float("nan") if value is None else float(value))
        flags.append(flag or "")
        current += pd.Timedelta(days=1)
    idx = pd.DatetimeIndex(dates)
    return pd.Series(values, index=idx, dtype=float), pd.Series(flags, index=idx, dtype=object)


@dataclass
class Record:
    """One station's series. `values` has a row for every day; missing days are NaN."""
    station_id: int
    name: str
    data_type: str
    units: str
    values: pd.Series
    flags: pd.Series
    acknowledgement: str = field(default=ACKNOWLEDGEMENT, repr=False)

    @property
    def first(self):
        return self.values.index[0]

    @property
    def last(self):
        return self.values.index[-1]

    @property
    def missing(self):
        return int(self.values.isna().sum())

    @property
    def completeness(self):
        return 100 * (1 - self.missing / len(self.values))

    def gaps(self):
        """[(first missing day, last missing day, number of days)]"""
        gone = self.values.index[self.values.isna()]
        if gone.empty:
            return []
        run = (gone.to_series().diff() != pd.Timedelta(days=1)).cumsum()
        return [(str(g.iloc[0].date()), str(g.iloc[-1].date()), len(g)) for _, g in gone.to_series().groupby(run)]

    def between(self, start, end):
        """The part from start to end inclusive. Days outside the record count as missing."""
        start, end = pd.Timestamp(start), pd.Timestamp(end)
        if start > end:
            raise ValueError("start is after end")
        if end < self.first or start > self.last:
            raise NoData(f"{self.name}: {KINDS[self.data_type]} starts {self.first.date()} and ends "
                         f"{self.last.date()}, so there is nothing for {start.date()} to {end.date()}")
        idx = pd.date_range(start, end)
        return Record(self.station_id, self.name, self.data_type, self.units,
                      self.values.reindex(idx), self.flags.reindex(idx, fill_value=""))

    def summary(self):
        n = int((self.flags != "").sum())
        return (f"{self.name} ({self.station_id}), {KINDS[self.data_type]} in {self.units}, "
                f"{self.first.date()} to {self.last.date()}, {self.completeness:.1f}% complete "
                f"({self.missing} days missing, {n} flagged as estimated or suspect)")


@dataclass
class AnnualMaxima:
    """Highest flow of each water year. Years NRFA rejects are already removed."""
    station_id: int
    name: str
    units: str
    values: pd.Series
    rejected: list

    def by_water_year(self):
        from .stats import water_year
        return pd.Series(self.values.to_numpy(), index=water_year(self.values.index))

    def summary(self):
        y = self.by_water_year().index
        left_out = f"; rejected by NRFA and left out: {self.rejected}" if self.rejected else ""
        return (f"{self.name} ({self.station_id}), annual maximum flow in {self.units}, {len(y)} water years "
                f"from {y.min()} to {y.max()} (year in which each starts){left_out}")


def _series(station_id, data_type, start=None, end=None):
    period = {"date-range": f"{start}/{end}"} if start else {}
    reply = _client().get("time-series", format="json-object", station=int(station_id),
                          **{"data-type": data_type}, dates="false", flags="true", **period)
    values, flags = parse_stream(reply["data-stream"])
    name = reply["station"]["name"]
    if values.empty:
        raise NoData(f"{name} ({station_id}) has no {KINDS[data_type]}" + (f" for {start} to {end}" if start else ""))
    return name, reply["data-type"]["units"], values, flags


def _daily(station_id, data_type, start=None, end=None):
    if (start is None) != (end is None):
        raise ValueError("Give both start and end, or neither")
    name, units, values, flags = _series(station_id, data_type, start, end)
    idx = pd.date_range(start or values.index[0], end or values.index[-1])
    return Record(int(station_id), name, data_type, units, values.reindex(idx), flags.reindex(idx, fill_value=""))


def daily_flow(station_id, naturalised=False, start=None, end=None):
    """Daily mean flow. Gauged is what was measured; naturalised removes the
    estimated effect of abstractions, discharges and similar influences.

    With start and end (YYYY-MM-DD), only that period is downloaded, and days
    without data in it count as missing."""
    return _daily(station_id, "ndf" if naturalised else "gdf", start, end)


def catchment_rainfall(station_id, start=None, end=None):
    """Daily rainfall averaged over the station's catchment, in mm."""
    return _daily(station_id, "cdr", start, end)


def annual_maxima(station_id):
    """Peak flow of each water year, without the years NRFA rejects."""
    from .stats import water_year
    name, units, values, _ = _series(station_id, "amax-flow")
    rejected = (station(station_id)["peak-flow-rejected-amax-years"] or {}).get("excluded-years", [])
    keep = ~pd.Index(water_year(values.index)).isin(rejected)
    return AnnualMaxima(int(station_id), name, units, values[keep], rejected)


def _all_stations():
    rows = _client().get("station-info", station="*", format="json-object", fields=STATION_FIELDS)["data"]
    return pd.DataFrame(rows).set_index("id")


def station(station_id):
    """One station's details as a dictionary."""
    rows = _client().get("station-info", station=int(station_id), format="json-object", fields=STATION_FIELDS)["data"]
    return rows[0]


def find_stations(name=None, river=None, min_area=None, max_area=None, min_complete=None):
    """Stations matching every condition given, as a table indexed by station id.

    name matches any part of the station name; river must match exactly (ignoring
    capitals). Several matches usually means the question needs clarifying.
    """
    s = _all_stations()
    if name:
        s = s[s["name"].str.contains(name, case=False, regex=False)]
    if river:
        s = s[s["river"].fillna("").str.lower() == river.lower()]
    if min_area is not None:
        s = s[s["catchment-area"] > min_area]
    if max_area is not None:
        s = s[s["catchment-area"] < max_area]
    if min_complete is not None:
        s = s[s["gdf-percent-complete"] >= min_complete]
    return s
