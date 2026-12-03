from dataclasses import replace
import pytest
from core.presets import preset
from core.cascade import CascadeConfig, simulate_cascade


def test_six_stage_benchmark():
    f, m = preset("Benchmark redondeado")
    c = simulate_cascade(f,m,CascadeConfig(mode="target", target=.8))
    assert c.status == "objetivo alcanzado"
    assert len(c.stages) == 6
    assert [v.y_pa for v in c.stages] == pytest.approx([.299144,.408192,.528818,.647682,.751745,.833590],abs=5e-5)
    assert [v.n_p for v in c.stages] == pytest.approx([1438.46,647.09,307.29,154.81,82.56,46.22],rel=1e-3)
    assert c.mass_residual < 1e-8 and c.component_residual < 1e-8
    assert c.total_area == pytest.approx(sum(v.area for v in c.stages))


def test_termination_guards():
    f,m=preset()
    assert simulate_cascade(f,m,CascadeConfig(mode="target",target=.2)).status == "alimentación cumple objetivo"
    assert simulate_cascade(f,m,CascadeConfig(mode="target",max_stages=2)).status == "límite de etapas"
    assert simulate_cascade(f,m,CascadeConfig(recompress=False)).status == "presión incompatible sin recompresión"
    assert simulate_cascade(f,m,CascadeConfig(minimum_flow=1e6)).status == "flujo mínimo incumplido"
    assert simulate_cascade(f,replace(m,pm_a=m.pm_b),CascadeConfig(mode="target")).status == "sin progreso"

def test_exact_purity_is_not_satisfied_by_tolerance():
    f,m=preset()
    f=replace(f,z=1-1e-10)
    result=simulate_cascade(f,m,CascadeConfig(mode='target',target=1, max_stages=1))
    assert result.status not in ('alimentación cumple objetivo','objetivo alcanzado')
