"""Library results against answers worked out separately, on live data.

    pytest -m live
"""
import json
from pathlib import Path

import pytest

import nrfa_tools as nt

pytestmark = pytest.mark.live
A = json.loads((Path(__file__).parents[1] / "questions" / "worked_answers.json").read_text())


@pytest.fixture(scope="module")
def gauged():
    return nt.daily_flow(39001)


@pytest.fixture(scope="module")
def natural():
    return nt.daily_flow(39001, naturalised=True)


def test_q01(gauged):
    assert nt.exceedance_flow(gauged, 5) == pytest.approx(A["q01"]["q5"])
    assert nt.exceedance_flow(gauged, 95) == pytest.approx(A["q01"]["q95"])


@pytest.mark.parametrize("name", ["gauged", "naturalised"])
def test_q02(gauged, natural, name):
    v, a = (gauged if name == "gauged" else natural).values, A["q02"][name]
    low = v[v == v.min()]
    assert (v.min(), len(low)) == (a["lowest_day"], a["days"])
    assert [str(d.date()) for d in (low.index[0], low.index[-1])] == [a["first_on"], a["last_on"]]
    monthly = v.resample("MS").mean()
    assert str(monthly.idxmin().date()) == a["lowest_month"]
    # NRFA publishes monthly means to four significant figures
    assert monthly.min() == pytest.approx(a["lowest_month_mean"], rel=0.001)


def test_q03():
    totals = nt.annual_totals(nt.catchment_rainfall(39001))
    assert [totals.index.min(), totals.index.max()] == [A["q03"]["first"], A["q03"]["last"]]
    assert [[y, pytest.approx(v)] for y, v in totals.nsmallest(7).items()] == A["q03"]["driest"]


def test_q04_q05():
    m = nt.annual_maxima(54001)
    top = m.values.nlargest(5)
    assert [[str(d.date()), v] for d, v in top.items()] == A["q04"]["top5"]
    t = nt.trend(m.by_water_year())
    assert t.n == A["q05"]["n"]
    assert t.p == pytest.approx(A["q05"]["p"], abs=0.001)
    assert t.per_decade == pytest.approx(A["q05"]["sen_slope_per_decade"])


def test_q06():
    """The worked answer checked every station; the library's shortcut must agree."""
    t = nt.largest_runoff(2024)
    for believable, key in ((True, "believable"), (False, "more_runoff_than_rain")):
        part = t[t["believable"] == believable]
        assert list(part.index) == [r[0] for r in A["q06"][key]]
        assert list(part["runoff_mm"]) == pytest.approx([r[2] for r in A["q06"][key]])
        assert list(part["rain_mm"]) == pytest.approx([r[3] for r in A["q06"][key]])


def test_q07():
    r = nt.daily_flow(27009)
    assert (r.missing, len(r.gaps())) == (A["q07"]["missing_days"], A["q07"]["gaps"])
    assert max(r.gaps(), key=lambda g: g[2]) == ("1991-07-01", "1991-12-31", 184)


def test_q08():
    f = nt.period_mean(nt.daily_flow(54001), "1991-10-01", "2021-09-30")
    rain = nt.catchment_rainfall(54001).between("1991-10-01", "2021-09-30").values.sum() / 30
    q = nt.runoff_mm(f, days=10958 / 30, area_km2=nt.station(54001)["catchment-area"])
    assert q == pytest.approx(A["q08"]["runoff_mm"])
    assert rain == pytest.approx(A["q08"]["rain_mm"])


def test_q09(gauged):
    assert str(gauged.last.date()) == A["q09"]["last_daily"][0]
    with pytest.raises(nt.NoData):
        gauged.between("2026-12-23", "2026-12-23")


def test_q10():
    assert set(nt.find_stations(river="Avon").index) == {r[0] for r in A["q10"]}


@pytest.mark.parametrize("sid", [39001, 54001, 27009, 42016, 26009, 15006, 76007, 21009])
def test_published_statistics(sid):
    c = nt.compare_with_published(sid)
    assert c["agrees"].all(), c


def test_rejected_annual_maxima_are_left_out():
    m = nt.annual_maxima(27009)
    assert m.rejected == [1885] and 1885 not in m.by_water_year().index


def test_unknown_station():
    with pytest.raises(nt.NRFAError, match="999999"):
        nt.daily_flow(999999)
