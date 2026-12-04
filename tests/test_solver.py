import pytest
from core.cut_expression import CutSpec
from core.presets import preset
from core.solver import solve_at_theta, solve_4x4, make_grid, sweep
from dataclasses import replace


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

def test_poles_do_not_hide_other_roots():
    roots=solve_at_theta(*preset(),CutSpec('1/(n_p/n_f-0.2)'),5)
    assert [v.phi for v in roots]==pytest.approx([.4])

def test_four_probe_zeros_are_not_degenerate():
    roots=solve_at_theta(*preset(),CutSpec('(n_p/n_f-0.2)*(n_p/n_f-0.4)*(n_p/n_f-0.6)*(n_p/n_f-0.8)'),0)
    assert [v.phi for v in roots]==pytest.approx([.2,.4,.6,.8],abs=1e-7)

def test_cancelled_pole_remains_outside_domain():
    roots=solve_at_theta(*preset(),CutSpec('(n_p/n_f-0.2)/(n_p/n_f-0.2)*(n_p/n_f)'),.2)
    assert roots==[]

@pytest.mark.parametrize('z,s,r,nf',[(.4,5,.3,20),(.05,1.01,.95,10000),(.8,10,0,100)])
def test_4x4_modified_feed_with_perturbed_seed(z,s,r,nf):
    f,m=preset(); f=replace(f,z=z,p_p=r*f.p_r,n_f=nf); m=replace(m,pm_a=s*m.pm_b)
    explicit=solve_at_theta(f,m,CutSpec(),.4)[0]
    guess=[explicit.x_ra*.99,explicit.y_pa*.99,explicit.alpha_ab*1.01,.401]
    result=solve_4x4(f,m,CutSpec(),.4,initial_guess=guess)[0]
    assert result.y_pa==pytest.approx(explicit.y_pa,abs=1e-8)

def test_balance_degenerate_expression_rejected():
    with pytest.raises(ValueError,match='degenerado'):
        solve_at_theta(*preset(),CutSpec('(n_p+n_r)/n_f'),1)

def test_transport_degenerate_cuts_rejected():
    f,m=preset()
    with pytest.raises(ValueError,match='degenerado'):
        solve_at_theta(replace(f,p_p=0),m,CutSpec('alpha_ab'),m.alpha_star)
    with pytest.raises(ValueError,match='degenerado'):
        solve_at_theta(f,m,CutSpec('alpha_ab*x_ra*(1-y_pa)-y_pa*(1-x_ra)'),0)
