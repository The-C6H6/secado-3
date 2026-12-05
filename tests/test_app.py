from streamlit.testing.v1 import AppTest
from pathlib import Path

APP=Path(__file__).resolve().parents[1]/'app.py'

def test_cascade_initial_proposed_values():
    at=AppTest.from_file(APP,default_timeout=60).run()
    at.radio(key='module').set_value('Optimización').run()
    assert next(w for w in at.selectbox if w.label=='Modo de cascada').value=='Pureza objetivo'
    assert next(w for w in at.number_input if w.label=='Pureza objetivo [%]').value==60.
    assert next(w for w in at.number_input if w.label=='Etapas fijas').value==3
    assert next(w for w in at.checkbox if w.label=='Recompresión entre etapas').value

def test_main_workings_are_not_equality_checks():
    at=AppTest.from_file(APP,default_timeout=60).run()
    assert all('A_M,B [ft²]' not in frame.value.columns for frame in at.dataframe)
    assert any('A_M [ft²]' in frame.value.columns for frame in at.dataframe)
    assert not any('Lado' in e.value for e in at.latex)
    assert any('Operaciones intermedias' in e.value for e in at.caption)
    assert any(r'\boxed{A_M=' in e.value for e in at.latex)
    at.radio(key='module').set_value('Optimización').run()
    at.button(key='optimize').click().run()
    assert not at.exception
    assert any(e.label=='Diagnóstico del solucionador numérico' for e in at.expander)
    next(w for w in at.selectbox if w.label=='Modo de cascada').set_value('Número fijo')
    at.button(key='simulate').click().run()
    assert not at.exception
    assert any('Desarrollo de la etapa' in e.value for e in at.subheader)
    cascade_table=next(frame for frame in at.dataframe if 'cumulative_area' in frame.value.columns)
    assert {'Residuo máximo','Evaluaciones','Estado','stage','Método'}.isdisjoint(cascade_table.value.columns)
    assert list(cascade_table.value.index)==[1,2,3]
    assert all('A_M,B [ft²]' not in frame.value.columns for frame in at.dataframe)

def test_optimization_narrative_and_dynamic_derivatives():
    at=AppTest.from_file(APP,default_timeout=60).run()
    at.radio(key='module').set_value('Optimización').run()
    assert not at.exception
    assert any('Paso 7' in e.value for e in at.markdown)
    assert any(r'\Delta=b^2-4ac' in e.value for e in at.latex)
    assert not any(r'\phi' in e.value for e in at.latex)
    at.button(key='optimize').click().run()
    assert not at.exception
    assert any(e.label=='Diagnóstico del solucionador numérico' for e in at.expander)
    assert len(at.get('plotly_chart'))>=14
    at.radio(key='module').set_value('Resolución 14.6').run()
    at.text_input(key='cut_text').set_value('n_p/n_r').run()
    at.button(key='solve').click().run()
    at.radio(key='module').set_value('Optimización').run()
    at.button(key='optimize').click().run()
    assert not at.exception
    assert any(r'\frac{dJ}{d\theta}' in e.value for e in at.latex)
    assert any('no se garantiza exhaustividad' in e.value for e in at.warning)

def test_procedure_latex_separates_cut_from_feed_symbol():
    import re
    at=AppTest.from_file(APP,default_timeout=30).run()
    for expression,symbol in [('n_p/n_f','theta'),('n_p/n_r','phi')]:
        at.text_input(key='cut_text').set_value(expression).run()
        at.button(key='solve').click().run()
        assert not at.exception
        formulas=[element.value for element in at.latex]
        assert not any(re.search(r'\\(?:theta|phi)[A-Za-z]',formula) for formula in formulas)
        assert any('N_P=\\'+symbol+r'\,N_F' in formula for formula in formulas)

def test_procedure_rows_custom_cut_and_optimum():
    at=AppTest.from_file(APP,default_timeout=45).run()
    selector=at.selectbox(key='procedure_point')
    at.selectbox(key='procedure_point').set_value(selector.options[-1]).run()
    assert not at.exception
    assert any('Diagnóstico del solucionador numérico'==e.label for e in at.expander)
    assert any('y_{PA}' in e.value and 'x_{RA}' in e.value for e in at.latex)
    at.text_input(key='cut_text').set_value('n_a/(z*n_f)').run()
    at.button(key='solve').click().run()
    assert not at.exception
    assert any('no son intercambiables' in e.value for e in at.markdown)
    at.radio(key='module').set_value('Optimización').run()
    at.button(key='optimize').click().run()
    at.radio(key='module').set_value('Resolución 14.6').run()
    at.selectbox(key='procedure_point').set_value('Punto óptimo').run()
    assert not at.exception
    assert any('Balances, ecuaciones originales' in e.value for e in at.success)

def test_summary_operating_point_selection():
    from core.solver import solve_at_theta
    at=AppTest.from_file(APP,default_timeout=30).run()
    selector=at.selectbox(key='summary_theta')
    assert selector.value==.1
    assert at.text_input(key='input_theta').value=='0.1'
    assert selector.options==[f'{i/10:.1f}' for i in range(1,10)]
    for theta in (.1,.9):
        at.selectbox(key='summary_theta').set_value(theta).run()
        assert not at.exception
        assert at.session_state['active_theta']==theta
        assert float(at.text_input(key='input_theta').value)==theta
        result=solve_at_theta(at.session_state['feed'],at.session_state['membrane'],at.session_state['cut'],theta)[0]
        assert at.metric[0].value==f'{result.y_pa:.3%}'
    assert not any(s.label=='Rama del punto operativo' for s in at.selectbox)
    assert not any('Separar aire:' in s.value for s in at.subheader)
    assert not any('Recuperación de A:' in s.value for s in at.markdown)
    at.text_input(key='input_theta').set_value('0.43').run()
    at.button(key='solve').click().run()
    assert not at.exception
    assert at.session_state['active_theta']==.43
    assert at.selectbox(key='summary_theta').value is None
    at.selectbox(key='summary_theta').set_value(.2).run()
    assert not at.exception
    assert at.session_state['active_theta']==.2
    at.button(key='restore_aula').click().run()
    assert at.selectbox(key='summary_theta').value==.1
    assert at.text_input(key='input_theta').value=='0.1'

def test_app_initial_and_changed_inputs():
    at=AppTest.from_file(APP,default_timeout=30).run()
    assert not at.exception
    assert [tab.label for tab in at.tabs]==['Resumen','Datos y ecuaciones','Tabla y gráficas']
    assert not any(s.label=='Referencia independiente' for s in at.selectbox)
    assert at.session_state['feed'].z == .21
    hidden={'z alimentación','NF [lbmol/h]','Estado','Rama','J [lbmol/h]',
            'ΔpA [psia]','ΔpB [psia]','Residuo máximo','Evaluaciones','Método'}
    assert hidden.isdisjoint(at.dataframe[0].value.columns)
    assert 'y_PA [fracción]' in at.dataframe[0].value.columns
    at.text_input(key='input_z').set_value('0.30').run()
    at.button(key='solve').click().run()
    assert not at.exception
    assert at.session_state['feed'].z == .30
    assert at.session_state['preset_name']=='Aula'
    assert at.session_state['inputs_modified']
    assert at.session_state['results'][0]['y_pa'] > .30
    at.text_input(key='input_z').set_value('abc').run()
    at.button(key='solve').click().run()
    assert at.error
    assert at.session_state['feed'].z == .30

def test_optimization_and_cascade_ui():
    at=AppTest.from_file(APP,default_timeout=45).run()
    at.radio(key='module').set_value('Optimización').run()
    at.button(key='optimize').click().run()
    assert not at.exception
    assert at.session_state['optimum'].stage.objective > 0
    next(w for w in at.selectbox if w.label=='Modo de cascada').set_value('Número fijo')
    at.button(key='simulate').click().run()
    assert not at.exception
    assert len(at.session_state['cascade_result'].stages)==3
    at.button(key='restore_aula').click().run()
    assert not at.exception

def test_navigation_preserves_pending_inputs():
    at=AppTest.from_file(APP,default_timeout=30).run()
    at.text_input(key='input_z').set_value('0.3').run()
    at.radio(key='module').set_value('Optimización').run()
    at.radio(key='module').set_value('Resolución 14.6').run()
    assert not at.exception
    assert at.text_input(key='input_z').value=='0.3'

def test_mixed_units_and_restore_preset():
    from core.units import convert_permeability
    at=AppTest.from_file(APP,default_timeout=30).run()
    a=at.session_state['membrane'].pm_a
    at.selectbox(key='pm_a_unit').select('Barrer').run()
    at.text_input(key='input_pm_a').set_value(str(convert_permeability(a,'English','Barrer'))).run()
    at.button(key='solve').click().run()
    assert not at.exception
    assert abs(at.session_state['membrane'].pm_a/a-1)<1e-12
    at.button(key='restore_aula').click().run()
    assert at.session_state['preset_name']=='Aula'
    assert not at.session_state['inputs_modified']

def test_only_classroom_defaults_are_exposed():
    from core.presets import preset
    at=AppTest.from_file(APP,default_timeout=30).run()
    f,m=preset('Aula')
    assert at.session_state['feed']==f
    assert at.session_state['membrane']==m
    assert not any(s.label=='Preset' for s in at.selectbox)
    assert not any(b.label=='Aplicar preset' for b in at.button)
    at.text_input(key='input_pm_a').set_value(str(m.pm_a*2)).run()
    at.button(key='solve').click().run()
    at.button(key='restore_aula').click().run()
    assert at.session_state['membrane']==m

def test_old_session_is_migrated_to_classroom():
    from core.presets import preset
    at=AppTest.from_file(APP,default_timeout=30).run()
    at.session_state['classroom_only']=False
    at.session_state['feed'],at.session_state['membrane']=preset('Seader')
    at.session_state['preset_name']='Seader'
    at.run()
    assert at.session_state['membrane']==preset('Aula')[1]
    assert at.session_state['preset_name']=='Aula'

def test_failed_optimization_marks_history():
    at=AppTest.from_file(APP,default_timeout=30).run()
    at.radio(key='module').set_value('Optimización').run()
    at.button(key='optimize').click().run()
    next(n for n in at.number_input if n.label=='θ mínimo de optimización').set_value(.95)
    at.button(key='optimize').click().run()
    assert at.session_state['optimum_stale']
    assert at.warning
