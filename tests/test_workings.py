from dataclasses import replace
import pytest
from core.presets import preset
from core.membrane import solve_at_phi
from ui.math_steps import stage_calculations,optimization_calculations,evaluate,context
from core.optimization_report import report_values

@pytest.mark.parametrize('name',['Aula','Seader'])
def test_explicit_workings_match_solver_and_dimensions(name):
    f,m=preset(name); v=solve_at_phi(f,m,.3)
    values=context(f,m,v)
    for calculation in stage_calculations():
        actual=evaluate(calculation.expression,values)
        expected=values[calculation.key]
        assert actual.to(expected.units).magnitude==pytest.approx(expected.magnitude,rel=1e-8,abs=1e-10)
        assert calculation.algebra
        assert calculation.interpretation

@pytest.mark.parametrize('phi',[.01,.4,.99])
@pytest.mark.parametrize('selectivity',[1.,2.98,10.])
def test_derivation_arithmetic_matches_symbolic_model(phi,selectivity):
    f,m=preset('Aula')
    m=replace(m,pm_a=m.pm_b*selectivity)
    data=report_values(f,m,phi)
    values=context(f,m,data['stage'],data)
    for item in optimization_calculations(data['a']==0):
        actual=evaluate(item.expression,values)
        expected=values[item.key]
        assert actual.to(expected.units).magnitude==pytest.approx(expected.magnitude,rel=1e-8,abs=1e-9)
