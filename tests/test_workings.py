from dataclasses import replace
import pytest
from core.presets import preset
from core.membrane import solve_at_phi
from ui.math_steps import stage_calculations,optimization_calculations,evaluate,context
from core.optimization_report import report_values

def test_workings_do_not_expose_pressure_differences():
    for item in stage_calculations():
        assert item.key not in ('dp_a','dp_b')
        assert not {'dp_a','dp_b'} & {str(s) for s in item.expression.free_symbols}
        assert r'\Delta p' not in item.original+' '.join(item.algebra)

def test_workings_only_develop_area_by_a():
    keys=[item.key for item in stage_calculations()]
    assert 'area' in keys
    assert 'area_b' not in keys

def test_exports_omit_pressure_difference_columns():
    from io import BytesIO
    import pandas as pd
    from ui.exports import export_csv,export_excel
    rows=[dict(n_p=10,dp_a=2,dp_b=3)]
    assert list(pd.read_csv(BytesIO(export_csv(rows))).columns)==['n_p']
    assert list(pd.read_excel(BytesIO(export_excel({'resultados':rows},{})),sheet_name='resultados').columns)==['n_p']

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
