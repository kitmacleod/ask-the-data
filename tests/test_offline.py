"""Made-up data only: no NRFA data is stored in this project."""
import json
import math
import os
import time

import pandas as pd
import pytest

import nrfa_tools as nt
from nrfa_tools import client as client_mod
from nrfa_tools.data import Record, parse_stream


def rec(values, start="2000-01-01", flags=None, data_type="gdf"):
    idx = pd.date_range(start, periods=len(values))
    f = pd.Series(flags if flags else [""] * len(values), index=idx, dtype=object)
    return Record(1, "Test at Testing", data_type, "m3/s", pd.Series(values, index=idx, dtype=float), f)


def test_parse_dates_on_every_value():
    v, f = parse_stream(["2000-01-01", 1, "2000-01-02", 2.5])
    assert list(v) == [1, 2.5] and list(f) == ["", ""]


def test_parse_compact_dates_restart_after_a_gap():
    v, _ = parse_stream(["2000-01-01", 1, 2, "2000-01-05", 5, 6])
    assert [d.day for d in v.index] == [1, 2, 5, 6]


def test_parse_flags():
    v, f = parse_stream(["2000-01-01", [1.5, "S"], 2, [3, "E"]])
    assert list(v) == [1.5, 2, 3] and list(f) == ["S", "", "E"]


def test_parse_empty():
    v, _ = parse_stream([])
    assert v.empty


def test_gaps_are_restored_as_missing(monkeypatch):
    reply = {"station": {"id": 1, "name": "T"}, "data-type": {"id": "gdf", "units": "m3/s"},
             "data-stream": ["2000-01-01", 1, 2, "2000-01-05", 5]}
    monkeypatch.setattr(nt.data, "_client", lambda: type("C", (), {"get": lambda s, *a, **k: reply})())
    r = nt.daily_flow(1)
    assert len(r.values) == 5 and r.missing == 2 and r.completeness == 60.0
    assert r.gaps() == [("2000-01-03", "2000-01-04", 2)]


def test_no_data_is_an_error_not_an_empty_answer(monkeypatch):
    reply = {"station": {"id": 1, "name": "T"}, "data-type": {"id": "gdf", "units": "m3/s"}, "data-stream": []}
    monkeypatch.setattr(nt.data, "_client", lambda: type("C", (), {"get": lambda s, *a, **k: reply})())
    with pytest.raises(nt.NoData):
        nt.daily_flow(1)


def test_between_outside_record_refuses():
    with pytest.raises(nt.NoData, match="ends 2000-01-03"):
        rec([1, 2, 3]).between("2001-01-01", "2001-02-01")


def test_between_partly_outside_record_counts_as_missing():
    r = rec([1, 2, 3]).between("2000-01-02", "2000-01-05")
    assert len(r.values) == 4 and r.missing == 2


def test_exceedance_is_low_for_q95():
    r = rec(range(1, 102))
    assert nt.exceedance_flow(r, 95) == pytest.approx(6)
    assert nt.exceedance_flow(r, 5) == pytest.approx(96)


def test_period_mean_refuses_incomplete_period():
    r = rec([1, math.nan, 3, 4])
    with pytest.raises(nt.Incomplete):
        nt.period_mean(r, "2000-01-01", "2000-01-04")
    assert nt.period_mean(r, "2000-01-01", "2000-01-04", min_complete=70) == pytest.approx(8 / 3)


def test_water_year_starts_in_october():
    idx = pd.to_datetime(["1976-09-30", "1976-10-01", "1977-09-30"])
    assert list(nt.water_year(idx)) == [1975, 1976, 1976]
    assert nt.water_year_label(1999) == "1999/00"


def test_annual_minima_drops_incomplete_years():
    r = rec(range(1, 367 + 200), start="2000-01-01")
    m = nt.annual_minima(r, days=7)
    assert list(m.index) == [2000] and m.iloc[0] == pytest.approx(4)


def test_n_day_minimum_does_not_bridge_a_gap():
    v = [9.0] * 366
    v[100:103] = [1, math.nan, 1]
    m = nt.annual_minima(rec(v), days=3, min_complete=90)
    assert m.iloc[0] > 1


def test_annual_totals_skip_incomplete_years():
    v = [1.0] * (366 + 365 + 100)
    v[400] = math.nan
    assert nt.annual_totals(rec(v, data_type="cdr")).to_dict() == {2000: 366}


def test_asking_for_a_period_shows_days_missing_at_its_ends(monkeypatch):
    reply = {"station": {"id": 1, "name": "T"}, "data-type": {"id": "gdf", "units": "m3/s"},
             "data-stream": ["2000-01-02", 1, 2]}
    asked = {}
    monkeypatch.setattr(nt.data, "_client", lambda: type("C", (), {"get": lambda s, *a, **k: asked.update(k) or reply})())
    r = nt.daily_flow(1, start="2000-01-01", end="2000-01-05")
    assert asked["date-range"] == "2000-01-01/2000-01-05"
    assert len(r.values) == 5 and r.missing == 3
    with pytest.raises(ValueError, match="both"):
        nt.daily_flow(1, start="2000-01-01")


def test_largest_runoff(monkeypatch):
    # Area 86.4 km2, so 1 m3/s for a day is 1 mm. id: (usual flow, flow this year, rain a day, days missing)
    made_up = {1: (5, 5, 6, 0), 2: (4, 4.5, 2, 0), 3: (3, 4, 5, 0), 4: (2.9, 9, 9, 1), 5: (2.8, 3, 5, 0), 6: (1, 1, 5, 0)}
    table = pd.DataFrame({"gdf-mean-flow": {k: v[0] for k, v in made_up.items()}, "catchment-area": 86.4,
                          "gdf-start-date": "1990-01-01", "gdf-end-date": "2001-09-30"})
    asked = []

    def flow(sid, start, end):
        asked.append(sid)
        _, q, _, gone = made_up[sid]
        return rec([math.nan] * gone + [float(q)] * (365 - gone), start=start)

    monkeypatch.setattr(nt.stats, "find_stations", lambda **k: table)
    monkeypatch.setattr(nt.stats, "daily_flow", flow)
    monkeypatch.setattr(nt.stats, "catchment_rainfall", lambda sid, start, end: rec([float(made_up[sid][2])] * 365, start=start))
    t = nt.largest_runoff(2000, n=2)
    assert list(t.index) == [1, 2, 3] and list(t["believable"]) == [True, False, True]
    assert t.at[1, "runoff_mm"] == pytest.approx(5 * 365)
    assert t.attrs["incomplete"] == [4]
    assert 6 not in asked  # too dry on average to make the list


def test_trend():
    up = nt.trend(pd.Series(range(30), index=range(1990, 2020), dtype=float))
    assert up.per_decade == pytest.approx(10) and up.significant
    flat = nt.trend(pd.Series([5, 6] * 15, index=range(1990, 2020), dtype=float))
    assert not flat.significant and "no clear trend" in flat.summary()


def test_trend_refuses_short_series():
    with pytest.raises(ValueError, match="at least 10"):
        nt.trend(pd.Series([1.0, 2, 3], index=[1, 2, 3]))


def test_runoff_depth():
    # 1 m3/s for one day over 86.4 km2 is exactly 1 mm
    assert nt.runoff_mm(1.0, days=1, area_km2=86.4) == pytest.approx(1.0)


def test_summary_says_what_was_used():
    s = rec([1, 2, 3], flags=["S", "", ""], data_type="ndf").summary()
    for part in ("Test at Testing", "naturalised", "2000-01-01", "100.0% complete", "1 flagged"):
        assert part in s


def test_client_caches_logs_and_expires(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(client_mod, "_fetch", lambda url: calls.append(url) or json.dumps({"n": len(calls)}))
    c = client_mod.Client(cache_dir=tmp_path, min_interval=0)
    assert c.get("x", station=1) == c.get("x", station=1) == {"n": 1}
    assert [e["cached"] for e in c.log] == [False, True]
    old = time.time() - 25 * 3600
    for f in tmp_path.iterdir():
        os.utime(f, (old, old))
    assert c.get("x", station=1) == {"n": 2}


def test_client_deletes_expired_copies_on_start(tmp_path):
    f = tmp_path / "nrfa-old.json"
    f.write_text("{}")
    os.utime(f, (0, 0))
    client_mod.Client(cache_dir=tmp_path)
    assert not f.exists()


def test_cache_life_cannot_break_the_licence(tmp_path):
    with pytest.raises(ValueError, match="30 days"):
        client_mod.Client(cache_dir=tmp_path, max_age_hours=24 * 31)
