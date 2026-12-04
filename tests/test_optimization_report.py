from dataclasses import replace
import pytest
import sympy as sp
from core.presets import preset
from core.equations import symbolic_model
from core.optimization_report import report_values,report_curve
from core.optimization import derivatives,optimize_stage
from core.cut_expression import CutSpec

def test_quadratic_follows_from_transport_and_balance():
    model=symbolic_model()
    phi,z,s,r,nf=model['symbols']
    y=sp.Symbol('y_pa',real=True)
    x=(z-phi*y)/(1-phi)
    cross=s*(1-y)*(x-r*y)-y*(1-x-r*(1-y))
    assert sp.simplify((1-phi)*cross-(model['a']*y**2-model['b']*y+model['c']))==0

@pytest.mark.parametrize('name',['Seader','Aula','Benchmark redondeado'])
def test_report_derivatives_and_roots(name):
    f,m=preset(name)
    v=report_values(f,m,.4)
    h=1e-4
    left,right=report_values(f,m,.4-h),report_values(f,m,.4+h)
    assert v['y_first']==pytest.approx((right['stage'].y_pa-left['stage'].y_pa)/(2*h),rel=1e-6)
    assert v['y_second']==pytest.approx((right['stage'].y_pa-2*v['stage'].y_pa+left['stage'].y_pa)/h**2,rel=1e-5)
    assert (v['j_first'],v['j_second'])==pytest.approx(derivatives(f,m,.4))
    assert v['j_first']==pytest.approx((right['stage'].objective-left['stage'].objective)/(2*h),rel=1e-5)
    assert v['j_second']==pytest.approx((right['stage'].objective-2*v['stage'].objective+left['stage'].objective)/h**2,rel=1e-5)
    assert v['roots'][0]['physical']
    assert not v['roots'][1]['physical']
    assert v['stage'].objective==pytest.approx(v['stage'].n_a-v['reference'])
    y=v['stage'].y_pa
    implicit_first=v['a_first']*y*(1-y)/(2*v['a']*y-v['b'])
    implicit_second=-(2*v['a']*implicit_first**2+2*(2*v['a_first']*y-v['b_first'])*implicit_first)/(2*v['a']*y-v['b'])
    assert v['y_first']==pytest.approx(implicit_first)
    assert v['y_second']==pytest.approx(implicit_second)

def test_degenerate_and_custom_cut_report():
    f,m=preset('Aula')
    v=report_values(f,replace(m,pm_a=m.pm_b),.4)
    assert v['a']==0
    assert len(v['roots'])==1
    assert v['stage'].y_pa==pytest.approx(f.z)
    assert v['j_first']==pytest.approx(0,abs=1e-10)
    cut=CutSpec('n_p/n_r')
    optimum=optimize_stage(f,m,cut)
    v=report_values(f,m,optimum.stage.phi)
    assert v['stage'].objective==pytest.approx(optimum.stage.objective)
    assert optimum.stage.theta!=pytest.approx(optimum.stage.phi)
    rows=report_curve(f,m,count=9)
    assert len(rows)==9
    assert all(row['reference']==pytest.approx(row['n_p']*f.z) for row in rows)
