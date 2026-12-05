from dataclasses import asdict
from io import BytesIO

from openpyxl import load_workbook
from openpyxl.chart import ScatterChart

from core.presets import preset
from core.solver import sweep
from core.cut_expression import CutSpec
from core.cascade import CascadeConfig, simulate_cascade
from ui.exports import export_excel
from ui.table_schema import display_frame
from ui.excel_model import RESULT_HIDDEN


def model_book():
    feed, membrane = preset('Aula')
    config = CascadeConfig(mode='fixed', stages=3)
    cascade = simulate_cascade(feed, membrane, config)
    rows = [dict(asdict(v), stage=i, p_r=f.p_r, p_p=f.p_p,
                 cumulative_recovery=v.n_a/(feed.n_f*feed.z),
                 cumulative_area=sum(s.area for s in cascade.stages[:i]))
            for i, (v, f) in enumerate(zip(cascade.stages, cascade.feeds), 1)]
    metadata = dict(**asdict(feed), **asdict(membrane), cut='n_p/n_f',
                    cascade_target=config.target, cascade_stage_conditions=[])
    tables = {'resultados': sweep(feed, membrane, CutSpec(), [.1, .4, .9]), 'cascada': rows}
    return load_workbook(BytesIO(export_excel(tables, metadata)))


def test_model_export_has_live_formulas_and_summary_columns():
    book = model_book()
    headers = [c.value for c in book['resultados'][1]]
    assert headers[:3] == ['θ definido', 'y_PA [fracción]', 'x_RA [fracción]']
    assert 'A_M,B [ft²]' not in headers
    assert 'Método' not in headers
    assert 'NF [lbmol/h]' not in headers
    assert all(c.data_type == 'f' for c in book['resultados'][2])
    assert book['entradas']['B2'].data_type == 'n'
    assert book.calculation.fullCalcOnLoad


def test_cascade_charts_are_native_scatter_and_reference_formula_cells():
    book = model_book()
    charts = book['gráficas cascada']._charts
    assert len(charts) == 4
    assert all(isinstance(c, ScatterChart) for c in charts)
    assert len(charts[0].series) == 2
    for chart in charts:
        series = chart.series[0]
        assert 'cascada' in series.yVal.numRef.f
        assert 'cascada' in series.xVal.numRef.f
    assert book['cálculo cascada']['D3'].value == '=S2'
    assert book['cálculo cascada']['E3'].value == '=P2'


def test_units_custom_cuts_invalid_rows_and_stage_overrides():
    feed, membrane = preset('Aula')
    rows = sweep(feed, membrane, CutSpec('n_p/n_r'), [.2, .5])
    rows.append({'theta': -1, 'status': 'no factible', 'branch': None})
    metadata = dict(**asdict(feed), **asdict(membrane), cut='n_p/n_r',
                    display_flow='mol/s', display_area='m²', component_a='=1+1')
    book = load_workbook(BytesIO(export_excel({'resultados': rows}, metadata)))
    frame, _ = display_frame([{k:v for k,v in r.items() if k not in RESULT_HIDDEN} for r in rows], 'mol/s', 'm²')
    assert [c.value for c in book['resultados'][1]] == list(frame.columns)
    assert book['cálculo resultados']['C2'].value.startswith("='entradas'!")
    assert book['resultados']['B4'].value is None
    assert book['resultados']['A4'].value == -1
    assert '*0.09290304' in book['resultados']['G2'].value
    values = {r[0].value:r[1].value for r in book['entradas']}
    assert values['component_a'] == "'=1+1"

    stage = dict(rows[0], stage=1, p_r=180, p_p=10, cumulative_area=rows[0]['area'], cumulative_recovery=rows[0]['recovery'])
    metadata.update(cascade_stage_conditions=[{'p_r':180, 'p_p':10, 'pm_a':2e-11}])
    book = load_workbook(BytesIO(export_excel({'cascada':[stage]}, metadata)))
    inputs = {r[0].value:r[1].value for r in book['entradas']}
    assert inputs['Etapa 1: P_R [psia]'] == 180
    assert inputs['Etapa 1: PM_A [lbmol·ft/(h·ft²·psia)]'] == 2e-11
