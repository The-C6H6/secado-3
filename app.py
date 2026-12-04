import streamlit as st
from ui.components import initialize,exports
from ui import resolution,optimization

st.set_page_config(page_title='Membrane Optimization Lab',layout='wide',initial_sidebar_state='auto')
if 'feed' not in st.session_state or not st.session_state.get('classroom_only',False):
    initialize()

# Reassign model-input widget state before rendering so navigation does not delete it.
for key in list(st.session_state):
    if key.startswith('input_') or key in ('flow_unit','pressure_unit','length_unit','pm_a_unit','pm_b_unit','cut_text','component_a','component_b','composition_unit'):
        st.session_state[key]=st.session_state[key]

with st.sidebar:
    st.title('Membrane Lab')
    st.caption('Permeación binaria de gases · Seader 14.6')
    module=st.radio('Módulo',['Resolución 14.6','Optimización'],key='module')
    st.caption('Valores iniciales: Aula')
    if st.button('Restaurar valores de Aula',key='restore_aula'):
        initialize()
        st.rerun()
    st.divider()
    st.caption('Modelo local · unidades internas inglesas · temperatura informativa')
    with st.expander('Presentación de tablas'):
        st.selectbox('Unidad de flujos',['lbmol/h','mol/s','kmol/h'],key='display_flow')
        st.selectbox('Unidad de áreas',['ft²','m²'],key='display_area')
        st.number_input('Decimales',min_value=2,max_value=10,value=6,key='display_precision')

st.title('Separación por membranas' if module=='Resolución 14.6' else 'Optimización del enriquecimiento')
state_label='Aula · valores modificados' if st.session_state.inputs_modified else 'Aula'
st.caption(f'Configuración: {state_label} · Corrida {st.session_state.run_id}')
if module=='Resolución 14.6':
    resolution.render()
else:
    optimization.render()
with st.sidebar:
    st.divider()
    st.subheader('Exportar última corrida')
    exports()
