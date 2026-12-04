from dataclasses import asdict,replace
import pandas as pd
import streamlit as st
from core.cascade import CascadeConfig,simulate_cascade
from core.models import Membrane
from core.cut_expression import CutSpec
from ui.components import table
from ui.plots import curves,sankey
from ui.exports import export_csv
from ui.math_steps import render_stage,render_composition,calculation,render_calculation,context,number
from core.units import ureg

def render(feed,membrane):
    st.subheader('Permeado de una etapa, alimentación de la siguiente')
    st.write('Cada etapa usa su propia composición x_FA,i y caudal N_F,i. Los retentados salen del sistema. La maximización local de Ji no garantiza un óptimo global ni el menor número de etapas.')
    with st.form('cascade_form'):
        a,b=st.columns(2)
        mode=a.selectbox('Modo de cascada',['Número fijo','Pureza objetivo'])
        strategy=b.selectbox('Estrategia por etapa',['Máximo enriquecimiento neto J','Máxima pureza factible','Corte manual'])
        a,b,c=st.columns(3)
        count=a.number_input('Etapas fijas',min_value=1,max_value=100,value=3)
        target=b.number_input('Pureza objetivo [%]',min_value=.01,max_value=100.,value=80.)
        maximum=c.number_input('Límite de etapas',min_value=1,max_value=100,value=30)
        a,b,c=st.columns(3)
        flow=a.number_input('Flujo mínimo de producto [lbmol/h]',min_value=0.,value=0.)
        manual=b.number_input('φ manual',min_value=.0001,max_value=.9999,value=.4)
        recompress=c.checkbox('Recompresión entre etapas',value=True)
        a,b=st.columns(2)
        lo=a.number_input('φ mínimo por etapa',min_value=.0001,max_value=.9998,value=.1)
        hi=b.number_input('φ máximo por etapa',min_value=.0002,max_value=.9999,value=.9)
        per_stage=st.checkbox('Editar condiciones por etapa')
        st.caption('La tabla aplica a las primeras etapas; las restantes reutilizan las condiciones activas. Presiones en psia, PM en unidad inglesa y espesor en ft.')
        configs=st.data_editor(pd.DataFrame([dict(p_f=feed.p_f,p_r=feed.p_r,p_p=feed.p_p,pm_a=membrane.pm_a,pm_b=membrane.pm_b,thickness=membrane.thickness) for _ in range(3)]),num_rows='dynamic',key='stage_conditions',hide_index=True,
                               column_config={k:label for k,label in [('p_f','P_F [psia]'),('p_r','P_R [psia]'),('p_p','P_P [psia]'),('pm_a','PM_A [English]'),('pm_b','PM_B [English]'),('thickness','l_M [ft]')]})
        submitted=st.form_submit_button('Simular cascada',key='simulate',type='primary')
    if target==100:st.warning('100% exacto no es alcanzable en un número finito de etapas interiores con selectividad finita.')
    if submitted:
        try:
            config=CascadeConfig(mode='fixed' if mode=='Número fijo' else 'target',stages=int(count),target=target/100,max_stages=int(maximum),minimum_flow=flow,recompress=recompress,strategy={'Máximo enriquecimiento neto J':'enrichment','Máxima pureza factible':'purity','Corte manual':'manual'}[strategy],manual_phi=manual,domain=(lo,hi))
            stages=None
            if per_stage:
                if len(configs)>100:raise ValueError('Máximo 100 configuraciones de etapa.')
                stages=[(replace(feed,p_f=float(r.p_f),p_r=float(r.p_r),p_p=float(r.p_p)),Membrane(float(r.pm_a),float(r.pm_b),float(r.thickness))) for r in configs.itertuples()]
            with st.spinner('Calculando etapas y balances globales…'):
                st.session_state.cascade_result=simulate_cascade(feed,membrane,config,stages)
                st.session_state.cascade_config=config
                st.session_state.cascade_conditions=configs.to_dict('records') if per_stage else []
                st.session_state.cascade_stale=False
        except (ValueError,TypeError) as exc:
            st.session_state.cascade_stale=True
            st.error(str(exc))
    if 'cascade_result' not in st.session_state:
        st.info('Simula para inspeccionar los flujos, áreas y balances de cada etapa.')
        return
    result=st.session_state.cascade_result; config=st.session_state.cascade_config
    if st.session_state.get('cascade_stale',False):st.warning('Cascada histórica: la última solicitud fue inválida. Los resultados corresponden a la configuración anterior.')
    st.write(f'**Estado: {result.status}.** Etapas calculadas: {len(result.stages)}. Pureza final: {result.product_purity:.4%}. Flujo final: {result.product_flow:,.6f} lbmol/h.')
    st.write(f'Recuperación global A: {result.recovery:.4%} · Área total: {result.total_area:,.3f} ft² · J global: {result.global_objective:.6f} lbmol/h')
    st.caption('J global usa la composición de la alimentación inicial; no es la suma de los objetivos de cada etapa.')
    st.info('Recompresión y acondicionamiento sin pérdida de moles ni cambio de composición. Trabajo y costo no calculados.' if config.recompress else 'Sin recompresión: se verifica que cada presión de entrada sea compatible con el permeado previo.')
    if not result.stages:return
    rows=[]
    for i,(v,f) in enumerate(zip(result.stages,result.feeds),1):
        rows.append(dict(asdict(v),stage=i,p_r=f.p_r,p_p=f.p_p,cumulative_recovery=v.n_a/(feed.n_f*feed.z),cumulative_area=sum(s.area for s in result.stages[:i])))
    table(rows)
    basis=st.radio('Base del Sankey',['Flujo total','Componente A'],horizontal=True,label_visibility='collapsed')
    st.plotly_chart(sankey(result.stages,basis=='Componente A',config.recompress),width='stretch',key='cascade_sankey')
    st.plotly_chart(curves(rows,'stage',['y_pa'],'Pureza alcanzada en cada etapa',reference=config.target),width='stretch',key='cascade_purity')
    logarithmic=st.checkbox('Escala logarítmica de flujo')
    chart=curves(rows,'stage',['n_p'],'Pérdida de caudal al enriquecer')
    if logarithmic:chart.update_yaxes(type='log')
    st.plotly_chart(chart,width='stretch',key='cascade_flow')
    st.plotly_chart(curves(rows,'stage',['cumulative_recovery'],'Recuperación global acumulada',ylabel='Recuperación de A [fracción]'),width='stretch',key='cascade_recovery')
    st.plotly_chart(curves(rows,'stage',['cumulative_area'],'Superficie total acumulada',ylabel='Área [ft²]'),width='stretch',key='cascade_area')
    selected=st.selectbox('Inspeccionar etapa',range(len(result.stages)),format_func=lambda i:f'Etapa {i+1}')
    v=result.stages[selected]; f=result.feeds[selected]
    st.subheader(f'Desarrollo de la etapa {selected+1}')
    conditions=st.session_state.cascade_conditions
    material=membrane
    if selected<len(conditions):
        row=conditions[selected]
        material=Membrane(row['pm_a'],row['pm_b'],row['thickness'])
    st.write('El corte físico es una entrada manual.' if config.strategy=='manual' else 'El corte se obtiene mediante optimización numérica local: se comparan fronteras factibles, una malla y la búsqueda escalar acotada. Para enriquecimiento también se buscan raíces de J′. No es una optimización conjunta de todas las etapas.')
    st.latex(fr'\boxed{{\phi_{{{selected+1}}}={number(v.phi)}}}')
    if selected:
        previous=result.stages[selected-1]
        st.latex(fr'N_{{F,{selected+1}}}=N_{{P,{selected}}},\qquad x_{{FA,{selected+1}}}=y_{{PA,{selected}}}')
        st.latex(fr'\boxed{{N_{{F,{selected+1}}}={number(previous.n_p)}\;\mathrm{{lbmol/h}}}},\qquad\boxed{{x_{{FA,{selected+1}}}={number(previous.y_pa)}}}')
        st.caption('La conexión transfiere directamente el permeado: no agrega ni pierde moles.')
    render_stage(f,material,v,keys=('alpha_star','r','n_p','n_r'))
    render_composition(f,material,v)
    render_stage(f,material,v,keys=('x_ra','alpha_ab','n_a','n_b','dp_a','dp_b','area','area_b','objective','recovery'))
    st.subheader('Desarrollo global de la cascada')
    st.write('Se toma como producto el último permeado y como referencia la alimentación inicial.')
    final=result.stages[-1]
    values=context(feed,membrane,final,{'z':feed.z,'n_f':feed.n_f,'recovery':result.recovery,'objective':result.global_objective})
    global_items=[
        calculation('recovery','Recuperación global de A',r'R_{A,global}N_{F,0}x_{FA,0}=N_{P,final}y_{PA,final}',[r'R_{A,global}=\frac{N_{P,final}y_{PA,final}}{N_{F,0}x_{FA,0}}'],'n_p*y_pa/(n_f*z)','Fracción del A inicial que alcanza el producto final, después de retirar todos los retenidos.'),
        calculation('objective','Enriquecimiento global',r'J_{global}=N_{A,final}-N_{A,referencia}',[r'N_{A,referencia}=N_{P,final}x_{FA,0}',r'J_{global}=N_{P,final}(y_{PA,final}-x_{FA,0})'],'n_p*(y_pa-z)','Enriquecimiento del producto final respecto a la alimentación inicial.'),
    ]
    for item in global_items:render_calculation(item,values)
    st.markdown('##### Área total instalada')
    st.latex(r'A_{M,total}=\sum_{i=1}^{n}A_{M,i}=A_{M,1}+\cdots+A_{M,n}')
    st.caption('Sustitución de valores conocidos con unidades')
    st.latex(r'A_{M,total}='+ '+'.join(number(stage.area)+r'\;\mathrm{ft^2}' for stage in result.stages))
    st.caption('Operaciones intermedias: acumulación de las superficies de cada etapa.')
    for i in range(1,len(result.stages)):
        subtotal=sum(stage.area for stage in result.stages[:i])
        st.latex(fr'A_{{M,1:{i+1}}}=({number(subtotal)}+{number(result.stages[i].area)})\;\mathrm{{ft^2}}={number(subtotal+result.stages[i].area)}\;\mathrm{{ft^2}}')
    st.latex(fr'\boxed{{A_{{M,total}}={number(result.total_area)}\;\mathrm{{ft^2}}}}')
    st.caption('Superficie física acumulada; se suman áreas, no los enriquecimientos locales.')
    with st.expander('Diagnóstico del solucionador numérico'):
        st.caption(f'Residuos globales relativos: total {result.mass_residual:.3e}; A {result.component_residual:.3e}.')
        st.latex(r'N_{F,0}=N_{P,final}+\sum_i N_{R,i}')
        st.latex(r'N_{F,0}x_{FA,0}=N_{P,final}y_{PA,final}+\sum_i N_{R,i}x_{RA,i}')
        st.write(f'Balance total: {feed.n_f:.12g} = {final.n_p+sum(stage.n_r for stage in result.stages):.12g} lbmol/h.')
        st.write(f'Balance de A: {feed.n_f*feed.z:.12g} = {final.n_a+sum(stage.n_r*stage.x_ra for stage in result.stages):.12g} lbmol/h.')
        st.write(f'Etapa seleccionada: residuo {v.residual:.8e}; método {v.method}; evaluaciones {v.evaluations}.')
    exported=[dict(r,run_id=st.session_state.run_id,model_version='0.1.0',strategy=config.strategy,termination=result.status,units='lbmol/h; ft²; psia',configuration=str(asdict(config))) for r in rows]
    st.download_button('Descargar cascada CSV',export_csv(exported),file_name='cascada.csv',mime='text/csv')
