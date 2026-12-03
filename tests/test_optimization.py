from dataclasses import replace
import pytest
from core.presets import preset
from core.optimization import optimize_stage, derivatives
from core.cut_expression import CutSpec
from core.membrane import solve_at_phi


def test_benchmark():
    f, m = preset("Benchmark redondeado")
    o = optimize_stage(f, m)
    assert o.stage.phi == pytest.approx(.43028795, abs=1e-5)
    assert o.stage.objective == pytest.approx(128.22991, abs=.001)
    assert o.stage.y_pa == pytest.approx(.29914434, abs=1e-7)
    assert o.stage.area == pytest.approx(1036308.37, rel=1e-6)
    assert abs(o.derivative) < 1e-8
    assert o.second_derivative < 0


def test_derivatives_boundaries_flat_and_scaling():
    f, m = preset()
    h, p = 1e-5, .35
    fd = (solve_at_phi(f, m, p+h).objective-solve_at_phi(f, m, p-h).objective)/(2*h)
    assert derivatives(f, m, p)[0] == pytest.approx(fd, rel=1e-7)
    assert optimize_stage(f, m, domain=(.6,.9)).stage.phi == pytest.approx(.6)
    assert optimize_stage(f, replace(m, pm_a=m.pm_b)).status == "sin óptimo único"
    assert optimize_stage(replace(f,n_f=2*f.n_f),m).stage.phi == pytest.approx(optimize_stage(f,m).stage.phi)


def test_custom_domain():
    f, m = preset()
    o = optimize_stage(f,m,CutSpec("4*(n_p/n_f)*(1-n_p/n_f)"),domain=(.1,.3))
    assert .1-1e-8 <= o.stage.theta <= .3+1e-8

def test_degenerate_cut_rejected_in_optimization():
    with pytest.raises(ValueError,match='degenerado'):
        optimize_stage(*preset(),CutSpec('(n_p+n_r)/n_f'),domain=(.9,1.1))
