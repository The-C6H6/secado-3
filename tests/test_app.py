from streamlit.testing.v1 import AppTest
from pathlib import Path

APP=Path(__file__).resolve().parents[1]/'app.py'

def test_app_initial_and_changed_inputs():
    at=AppTest.from_file(APP,default_timeout=30).run()
    assert not at.exception
    assert at.session_state['feed'].z == .21
    at.text_input(key='input_z').set_value('0.30').run()
    at.button(key='solve').click().run()
    assert not at.exception
    assert at.session_state['feed'].z == .30
    assert at.session_state['preset_name']=='Personalizado'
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
    at.button(key='simulate').click().run()
    assert not at.exception
    assert len(at.session_state['cascade_result'].stages)==3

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
    at.selectbox(key='chosen_preset').select('Aula').run()
    next(b for b in at.button if b.label=='Aplicar preset').click().run()
    assert at.session_state['preset_name']=='Aula'

def test_failed_optimization_marks_history():
    at=AppTest.from_file(APP,default_timeout=30).run()
    at.radio(key='module').set_value('Optimización').run()
    at.button(key='optimize').click().run()
    next(n for n in at.number_input if n.label=='θ mínimo de optimización').set_value(.95)
    at.button(key='optimize').click().run()
    assert at.session_state['optimum_stale']
    assert at.warning
