from dataclasses import asdict,replace
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from core.optimization import optimize_stage
from core.membrane import solve_at_phi
from core.optimization_report import report_curve
from ui.optimization_theory import render as render_theory
from ui.optimization_results import render as render_results
from ui.components import metrics
from ui.plots import curves
from ui.cascade import render as render_cascade

def render():
    s=st.session_state; f,m,cut=s.feed,s.membrane,s.cut
    st.caption('Parámetros compartidos con Resolución. La optimización es una extensión propuesta, no una ecuación adicional del libro.')
    if s.dirty:st.warning('Se usan los últimos parámetros válidos; aplica primero los cambios pendientes en Resolución.')
    tabs=st.tabs(['Deducción','Punto óptimo','Sensibilidad / Pareto','Membranas en serie'])
    rows=report_curve(f,m)
    with tabs[0]:
        render_theory(f,m,cut,rows)
    with tabs[1]:
        st.subheader('Buscar y comprobar el máximo')
        with st.form('optimization_form'):
            a,b=st.columns(2)
            lo=a.number_input('θ mínimo de optimización',value=.1,format='%.6f')
            hi=b.number_input('θ máximo de optimización',value=.9,format='%.6f')
            strategy=st.selectbox('Criterio',['Enriquecimiento neto J','Pureza con flujo mínimo','Flujo con pureza mínima'])
            flow=st.number_input('Flujo mínimo [lbmol/h]',min_value=0.,value=0.)
            purity=st.number_input('Pureza mínima [fracción]',min_value=0.,max_value=.999999,value=0.)
            submitted=st.form_submit_button('Calcular óptimo',key='optimize',type='primary')
        if submitted:
            try:
                s.optimum=optimize_stage(f,m,cut,(lo,hi),{'Enriquecimiento neto J':'enrichment','Pureza con flujo mínimo':'purity','Flujo con pureza mínima':'flow'}[strategy],flow,purity)
                s.optimum_context=dict(lo=lo,hi=hi,strategy=strategy,minimum_flow=flow,minimum_purity=purity)
                s.optimum_stale=False
            except ValueError as exc:
                s.optimum_stale=True
                st.error(str(exc))
        if 'optimum' in s:
            if s.get('optimum_stale',False):st.warning('Óptimo histórico: la última solicitud no fue válida. Se muestran las restricciones del cálculo anterior.')
            o=s.optimum; v=o.stage
            metrics(v)
            if st.button('Usar óptimo en calculadora'):
                s.active_theta=v.theta; s.input_theta=str(v.theta)
                st.success('Punto operativo actualizado. Está disponible en Resumen de Resolución.')
            render_results(f,m,cut,o,s.optimum_context,rows)
        else:st.info('Calcula el óptimo para ver sus candidatos, derivadas y curvas.')
    with tabs[2]:
        rows=[asdict(solve_at_phi(f,m,float(p))) for p in np.linspace(.01,.99,80)]
        selected=(s.optimum.stage.n_p,s.optimum.stage.y_pa) if 'optimum' in s else None
        st.plotly_chart(curves(rows,'n_p',['y_pa'],'Frente de compromiso: flujo frente a pureza',selected=selected),width='stretch',key='pareto')
        st.caption('Cada punto es una operación física. El criterio J elige un punto de este compromiso; no es el único criterio posible.')
        if st.button('Calcular sensibilidad · malla 6 × 6'):
            ss=np.linspace(1,6,6); rr=np.linspace(0,.8,6); values=[]
            with st.spinner('Resolviendo 36 problemas de optimización…'):
                for r in rr:
                    values.append([optimize_stage(replace(f,p_p=float(r*f.p_r)),replace(m,pm_a=float(alpha*m.pm_b))).stage.objective for alpha in ss])
            s.sensitivity=dict(s=ss,r=rr,j=values)
        if 'sensitivity' in s:
            d=s.sensitivity
            fig=go.Figure(go.Heatmap(x=d['s'],y=d['r'],z=d['j'],colorscale='Teal',colorbar_title='Jmax [lbmol/h]'))
            fig.update_layout(title='Sensibilidad de J máximo',xaxis_title='Selectividad ideal α*_A,B',yaxis_title='Relación de presiones r')
            st.plotly_chart(fig,width='stretch')
            st.caption('Corte estándar θ∈[0.1,0.9]; x_FA, N_F, P_R y PM_B activos. α*_A,B=1 tiene J=0 sin óptimo único. Solo se muestra dominio válido 0≤r<1, α*_A,B≥1.')
    with tabs[3]:render_cascade(f,m)
