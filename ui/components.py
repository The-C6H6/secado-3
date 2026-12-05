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

from ui.table_schema import TABLE_LABELS,display_frame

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
    display,show_index=display_frame(rows,st.session_state.get('display_flow','lbmol/h'),st.session_state.get('display_area','ft²'))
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
        result=s.cascade_result
        tables['cascada']=[dict(asdict(v),stage=i,p_r=f.p_r,p_p=f.p_p,
            cumulative_recovery=v.n_a/(s.feed.n_f*s.feed.z),
            cumulative_area=sum(stage.area for stage in result.stages[:i]))
            for i,(v,f) in enumerate(zip(result.stages,result.feeds),1)]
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
    for key,default in [('display_flow','lbmol/h'),('display_area','ft²'),('display_precision',6)]:
        metadata[key]=s.get(key,default)
    csv_rows=[dict(r,run_id=s.run_id,model_version='0.1.0',units='lbmol/h; ft²; psia',cut=s.cut.expression,feed=str(asdict(s.feed)),membrane=str(asdict(s.membrane))) for r in s.results]
    st.download_button('Descargar resultados CSV',export_csv(csv_rows),file_name=f'membranas-{s.run_id}.csv',mime='text/csv')
    st.download_button('Descargar informe Excel',export_excel(tables,metadata),file_name=f'membranas-{s.run_id}.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
