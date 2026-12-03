import pytest
from core.cut_expression import CutSpec
from core.presets import preset
from core.solver import solve_at_theta, solve_4x4, make_grid, sweep


@pytest.mark.parametrize("expression, theta, expected", [("n_p/n_f", .4, [.4]), ("n_p/n_r", .5, [1/3]), ("4*(n_p/n_f)*(1-n_p/n_f)", .75, [.25, .75]), ("4*(n_p/n_f)*(1-n_p/n_f)", 1, [.5])])
def test_cut_roots(expression, theta, expected):
    f, m = preset()
    c = CutSpec(expression)
    roots = solve_at_theta(f, m, c, theta)
    assert [v.phi for v in roots] == pytest.approx(expected, abs=1e-7)
    numerical = solve_4x4(f, m, c, theta)
    assert [v.phi for v in numerical] == pytest.approx(expected, abs=1e-7)
    assert all(v.residual <= 1e-8 for v in numerical)


def test_recovery_and_infeasible():
    f, m = preset()
    assert solve_at_theta(f, m, CutSpec("n_a/(z*n_f)"), .5)[0].recovery == pytest.approx(.5)
    assert solve_at_theta(f, m, CutSpec("n_p/n_f"), 2) == []
    assert sweep(f, m, CutSpec("n_p/n_f"), [2])[0]["status"] == "no factible"


def test_grid():
    assert len(make_grid(.1, .9, .1)) == 9
    assert make_grid(.1, .9, .3) == pytest.approx([.1, .4, .7, .9])
    assert len(make_grid(.1, .9, .1, extremes=True)) == 11
    with pytest.raises(ValueError):
        make_grid(.1, .9, 1e-9)
