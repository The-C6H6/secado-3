from dataclasses import replace
import pytest
from core.presets import preset
from core.cut_expression import CutSpec
from core.solver import solve_at_theta
from core.procedure import physical_equations,substitutions,diagnostics
from core.notation import latex

@pytest.mark.parametrize('expression',['n_p/n_f','n_p/n_r','n_a/(z*n_f)'])
def test_original_equations_match_solutions(expression):
    f,m=preset('Aula'); cut=CutSpec(expression)
    v=solve_at_theta(f,m,cut,.4)[0]
    known,complete=substitutions(f,m,v)
    for eq in physical_equations(cut):
        assert abs(float((eq.lhs-eq.rhs).subs(complete)))<1e-8
    report=diagnostics(f,m,cut,v,1e-8)
    assert report['accepted']
    assert report['norm']<1e-8
    assert 'x_{FA}' in latex(physical_equations(cut)[3])
    assert diagnostics(f,m,cut,replace(v,y_pa=v.y_pa+.01),1e-8)['accepted'] is False

def test_report_rejects_cancelled_original_denominator():
    f,m=preset('Aula')
    f=replace(f,n_f=100)
    v=solve_at_theta(f,m,CutSpec(),.4)[0]
    cut=CutSpec('(n_p/n_f)*(n_p-40)/(n_p-40)')
    assert not diagnostics(f,m,cut,v,1e-8)['accepted']
