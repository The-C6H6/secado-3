from dataclasses import replace
import pandas as pd
import pytest
from core.models import Feed, Membrane
from core.presets import preset
from core.membrane import solve_at_phi


@pytest.mark.parametrize("phi", [.01, .1, .4, .6, .9, .99, 1-1e-10])
def test_balances_and_transport(phi):
    f, m = preset("Seader")
    v = solve_at_phi(f, m, phi)
    assert v.n_p + v.n_r == pytest.approx(f.n_f)
    assert v.x_ra*v.n_r + v.y_pa*v.n_p == pytest.approx(f.z*f.n_f, rel=1e-8)
    assert v.area == pytest.approx(v.area_b, rel=1e-7)
    assert v.x_ra < f.z < v.y_pa
    assert v.residual < 1e-8


def test_printed_reference_and_scaling():
    f, m = preset("Seader")
    for row in pd.read_csv("data/seader_reference.csv").itertuples():
        v = solve_at_phi(f, m, row.theta)
        assert v.y_pa == pytest.approx(row.y_pa, abs=.002)
        assert v.x_ra == pytest.approx(row.x_ra, abs=.002)
        assert v.alpha_ab == pytest.approx(row.alpha_ab, abs=.03)
        assert v.area == pytest.approx(row.area_ft2, rel=.02)
    a = solve_at_phi(f, m, .4)
    b = solve_at_phi(replace(f, n_f=2*f.n_f), replace(m, thickness=2*m.thickness), .4)
    assert b.y_pa == a.y_pa
    assert b.area == pytest.approx(4*a.area)


def test_no_separation_and_vacuum():
    f, m = preset("Seader")
    v = solve_at_phi(f, replace(m, pm_a=m.pm_b), .5)
    assert v.y_pa == pytest.approx(f.z)
    assert v.objective == pytest.approx(0)
    assert solve_at_phi(replace(f, p_p=0), m, .5).area > 0


@pytest.mark.parametrize("changes", [{"z": 0}, {"n_f": -1}, {"p_p": 150}, {"p_r": float("nan")}])
def test_invalid_feed(changes):
    f, _ = preset("Seader")
    with pytest.raises(ValueError):
        replace(f, **changes)


@pytest.mark.parametrize("phi", [0, 1, -1, float("nan")])
def test_invalid_cut(phi):
    with pytest.raises(ValueError):
        solve_at_phi(*preset("Seader"), phi)
