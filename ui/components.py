from dataclasses import asdict
import json
import pandas as pd
import streamlit as st
from core.presets import preset,PROVENANCE
from core.models import SolverConfig
from core.cut_expression import CutSpec
from core.solver import sweep
from core.units import convert_flow
from ui.exports import export_csv,export_excel
from core.notation import TEXT

TABLE_LABELS={'theta':'θ definido','phi':'φ = NP/NF','y_pa':'yPA [fracción]','x_ra':'xRA [fracción]','alpha_ab':'α efectivo','n_p':'NP [lbmol/h]','n_a':'NA [lbmol/h]','area':'Área [ft²]','n_r':'NR [lbmol/h]','n_b':'NB [lbmol/h]','recovery':'Recuperación A','objective':'J [lbmol/h]','dp_a':'ΔpA [psia]','dp_b':'ΔpB [psia]','residual':'Residuo máximo','status':'Estado','branch':'Rama','evaluations':'Evaluaciones','method':'Método','n_f':'NF [lbmol/h]','z':'z alimentación','area_b':'Área por B [ft²]'}
TABLE_LABELS.update({k:TEXT[k]+suffix for keys,suffix in [
    (('n_f','n_p','n_r','n_a','n_b'),' [lbmol/h]'),
    (('z','y_pa','x_ra'),' [fracción]'),(('area','area_b'),' [ft²]'),
    (('p_r','p_p','dp_a','dp_b'),' [psia]'),(('alpha_ab',),' [adimensional]')]
    for k in keys})
TABLE_LABELS['phi']='φ = N_P/N_F'

def initialize():
    f,m=preset('Aula')
    st.session_state.update(feed=f,membrane=m,cut=CutSpec(),preset_name='Aula',classroom_only=True,inputs_modified=False,results=sweep(f,m,CutSpec(),[i/10 for i in range(1,10)]),run_id=__import__('uuid').uuid4().hex[:12],dirty=False,active_theta=.1)
    st.session_state.update(active_method='explicit',solver_config=SolverConfig())
    values={'z':f.z,'flow':f.n_f,'p_f':f.p_f,'p_r':f.p_r,'p_p':f.p_p,'temperature':f.temperature,'thickness':.2,'pm_a':m.pm_a,'pm_b':m.pm_b,'theta':.1,'lo':.1,'hi':.9,'step':.1,'tolerance':1e-8}
    for k,v in values.items():
        st.session_state['input_'+k]=str(v)
    for k,v in dict(flow_unit='lbmol/h',pressure_unit='psia',length_unit='µm',pm_a_unit='English',pm_b_unit='English',cut_text='n_p/n_f',component_a='O₂',component_b='N₂',composition_unit='Fracción').items():
        st.session_state[k]=v
    clear_results()

def clear_results():
    for key in ('optimum','optimum_context','optimum_stale','cascade_result','cascade_config','cascade_conditions','cascade_stale','sensitivity','validation'):
        st.session_state.pop(key,None)

def dirty():
    st.session_state.dirty=True

def table(rows,key=None):
    frame=pd.DataFrame(rows).drop(columns=['dp_a','dp_b','area_b','method'],errors='ignore')
    show_index='stage' in frame
    if show_index:
        frame=frame.set_index('stage').rename_axis(None)
        frame=frame.drop(columns=['residual','evaluations','status'],errors='ignore')
    labels=dict(TABLE_LABELS)
    flow_unit=st.session_state.get('display_flow','lbmol/h')
    area_unit=st.session_state.get('display_area','ft²')
    for column in ('n_f','n_p','n_r','n_a','n_b','objective'):
        if column in frame:
            frame[column]=frame[column]*convert_flow(1,'lbmol/h',flow_unit)
            labels[column]=labels[column].replace('lbmol/h',flow_unit)
    for column in ('area','area_b'):
        if column in frame and area_unit=='m²':
            frame[column]=frame[column]*.3048**2
            labels[column]=labels[column].replace('ft²','m²')
    first=['theta','y_pa','x_ra','alpha_ab','n_p','n_a','area','phi','branch','status']
    columns=[c for c in first if c in frame]+[c for c in frame if c not in first]
    display=frame[columns].rename(columns=labels)
    precision=int(st.session_state.get('display_precision',6))
    formats={c:f'{{:.{precision}f}}' for c in display.select_dtypes('number').columns}
    st.dataframe(display.style.format(formats,na_rep='—'),hide_index=not show_index,width='stretch',key=key)

def metrics(v):
    cols=list(st.columns(2))+list(st.columns(2))
    for col,label,value in zip(cols,['Pureza del permeado','Flujo del permeado [lbmol/h]','Área de membrana [ft²]','Enriquecimiento neto [lbmol/h]'],[f'{v.y_pa:.3%}',f'{v.n_p:,.3f}',f'{v.area:,.1f}',f'{v.objective:,.4f}']):
        col.metric(label,value)

def exports():
    s=st.session_state
    tables={'resultados':s.results}
    if 'optimum' in s:
        tables['optimización']=[asdict(s.optimum.stage)]
    if 'cascade_result' in s:
        tables['cascada']=[asdict(v) for v in s.cascade_result.stages]
    metadata=dict(run_id=s.run_id,model_version='0.1.0',preset=s.preset_name,**asdict(s.feed),**asdict(s.membrane),cut=s.cut.expression,units='lbmol/h; ft; ft²; psia',criterion='J=NP(y-z)',status='histórico desactualizado' if s.dirty else 'vigente')
    metadata['inputs_modified']=s.inputs_modified
    metadata['optimization']=json.dumps(s.get('optimum_context',{}),ensure_ascii=False)
    if 'optimum_context' in s:
        metadata['criterion']=s.optimum_context['strategy']
    metadata['optimization_status']='histórico' if s.get('optimum_stale',False) else 'vigente'
    if 'cascade_config' in s:
        metadata['cascade_config']=json.dumps(asdict(s.cascade_config),ensure_ascii=False)
        metadata['cascade_stage_conditions']=json.dumps(s.get('cascade_conditions',[]),ensure_ascii=False)
        metadata['cascade_status']=s.cascade_result.status
        metadata['cascade_historical']=s.get('cascade_stale',False)
    metadata['component_a']=s.component_a
    metadata['component_b']=s.component_b
    metadata['solver']=asdict(s.solver_config)
    metadata['method']=s.active_method
    csv_rows=[dict(r,run_id=s.run_id,model_version='0.1.0',units='lbmol/h; ft²; psia',cut=s.cut.expression,feed=str(asdict(s.feed)),membrane=str(asdict(s.membrane))) for r in s.results]
    st.download_button('Descargar resultados CSV',export_csv(csv_rows),file_name=f'membranas-{s.run_id}.csv',mime='text/csv')
    st.download_button('Descargar informe Excel',export_excel(tables,metadata),file_name=f'membranas-{s.run_id}.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
