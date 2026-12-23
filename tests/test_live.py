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
    assert gauged.values.mean() == pytest.approx(A["q01"]["mean"])
    assert nt.exceedance_flow(gauged, 95) == pytest.approx(A["q01"]["q95"])


def test_q02(gauged, natural):
    g, n = (r.between("1976-01-01", "1976-12-31").values for r in (gauged, natural))
    assert (g.min(), str(g.idxmin().date())) == (A["q02"]["gauged_min"], A["q02"]["gauged_min_first"])
    assert (n.min(), str(n.idxmin().date())) == (A["q02"]["naturalised_min"], A["q02"]["naturalised_min_first"])
    assert nt.period_mean(gauged, "1976-08-01", "1976-08-31") == pytest.approx(A["q02"]["aug_gauged"])
    assert nt.period_mean(natural, "1976-08-01", "1976-08-31") == pytest.approx(A["q02"]["aug_naturalised"])


@pytest.mark.parametrize("year", [1976, 2022])
def test_q03(gauged, natural, year):
    for name, r in (("gauged", gauged), ("naturalised", natural)):
        assert nt.period_mean(r, f"{year}-06-01", f"{year}-08-31") == pytest.approx(A["q03"][f"{name}_{year}"])


def test_q04_q05():
    m = nt.annual_maxima(54001)
    top = m.values.nlargest(5)
    assert [[str(d.date()), v] for d, v in top.items()] == A["q04"]["top5"]
    t = nt.trend(m.by_water_year())
    assert t.n == A["q05"]["n"]
    assert t.p == pytest.approx(A["q05"]["p"], abs=0.001)
    assert t.per_decade == pytest.approx(A["q05"]["sen_slope_per_decade"])


def test_q06():
    s = nt.find_stations(min_area=100, min_complete=95).sort_values("gdf-base-flow-index", ascending=False)
    assert s.index[0] == A["q06"][0][0]
    assert set(s.index[:5]) == {r[0] for r in A["q06"][:5]}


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
