from dataclasses import asdict,replace
import numpy as np
import plotly.graph_objects as go
import sympy as sp
import streamlit as st
from core.optimization import optimize_stage,derivatives
from core.membrane import solve_at_phi,compositions
from core.equations import symbolic_model
from core.cut_expression import NAMES
from core.solver import cut_value
from core.notation import latex
from ui.components import metrics,table
from ui.plots import curves
from ui.cascade import render as render_cascade

def render():
    s=st.session_state; f,m,cut=s.feed,s.membrane,s.cut
    st.caption('Parámetros compartidos con Resolución. La optimización es una extensión propuesta, no una ecuación adicional del libro.')
    if s.dirty:st.warning('Se usan los últimos parámetros válidos; aplica primero los cambios pendientes en Resolución.')
    tabs=st.tabs(['Deducción','Punto óptimo','Sensibilidad / Pareto','Membranas en serie'])
    with tabs[0]:
        st.subheader('Un criterio explícito para el compromiso')
        st.write('El balance total fija el caudal de producto. El balance de A conecta las composiciones. El cociente de transporte elimina el área y determina la raíz física.')
        for tex in [r'N_F=N_R+N_P,\quad \phi=N_P/N_F',r'x_{FA}=x_{RA}(1-\phi)+y_{PA}\phi',r'\frac{y_{PA}}{1-y_{PA}}=\alpha^{*}_{A,B}\frac{x_{RA}-ry_{PA}}{1-x_{RA}-r(1-y_{PA})}',r'q=r+(1-r)\phi,\quad a=(\alpha^{*}_{A,B}-1)q',r'b=1+(\alpha^{*}_{A,B}-1)(x_{FA}+q),\quad c=\alpha^{*}_{A,B}x_{FA}',r'ay_{PA}^2-by_{PA}+c=0,\quad y_{PA}=\frac{2c}{b+\sqrt{b^2-4ac}}']:
            st.latex(tex)
        st.latex(fr'J(\phi)={f.n_f:.8g}\phi[y_{{PA}}(\phi)-{f.z:.8g}]\quad\mathrm{{lbmol/h}}')
        st.write(f'Restar x_FA={f.z:.6g} compara el A del permeado con el A de una corriente sin separar de igual caudal. J no es dinero, masa creada ni máxima pureza. Por balance también J=N_R(x_FA−x_RA).')
        for tex in [r"a'=b'=(\alpha^{*}_{A,B}-1)(1-r)",r"y_{PA}'=\frac{a'y_{PA}(1-y_{PA})}{2ay_{PA}-b}",r"J'=N_F[y_{PA}-x_{FA}+\phi y_{PA}']",r"y_{PA}''=-\frac{2a(y_{PA}')^2+(4a'y_{PA}-2b')y_{PA}'}{2ay_{PA}-b}",r"J''=N_F[2y_{PA}'+\phi y_{PA}'']"]:st.latex(tex)
        with st.expander('Expresiones generadas por SymPy con parámetros activos'):
            symbolic=symbolic_model(); symbols=symbolic['symbols']; subs=dict(zip(symbols[1:],(f.z,m.alpha_star,f.r,f.n_f)))
            for name in ('y','objective','first','second'):
                st.latex(latex(symbolic[name].subs(subs)))
        st.info('Las derivadas se toman respecto a φ. Solo para el corte estándar θ=φ se pueden leer como derivadas respecto a θ. En los extremos J→0; φ=0 no entrega producto y φ=1 no conserva retentado.')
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
            st.write(f'{o.status}. θ={v.theta:.9f}; φ={v.phi:.9f}. J′={o.derivative:.6g}; J″={o.second_derivative:.6g} lbmol/h. Criterio calculado: {s.optimum_context["strategy"]}.')
            st.caption(o.method+'. J′=0 solo es necesario para máximo interior de J; no para fronteras ni otros objetivos.')
            st.caption(f'Restricciones calculadas: {s.optimum_context}')
            st.write(f'Máximo en malla del criterio seleccionado: {o.grid_max:.8g}. Residuo físico: {v.residual:.3e}.')
            with st.expander('Candidatos y fronteras'):
                st.dataframe([{'φ':p,'criterio':score} for p,score in o.candidates],hide_index=True)
            if st.button('Usar óptimo en calculadora'):
                s.active_theta=v.theta; s.input_theta=str(v.theta)
                st.success('Punto operativo actualizado. Está disponible en Resumen de Resolución.')
            phi=st.slider('Explorar φ físico',.001,.999,float(v.phi),.001)
            current=solve_at_phi(f,m,phi)
            st.write(f'En φ={phi:.4f}: y_PA={current.y_pa:.4%}, N_P={current.n_p:.4f} lbmol/h, J={current.objective:.5f} lbmol/h.')
            rows=[]
            for p in np.linspace(.001,.999,101):
                row=asdict(solve_at_phi(f,m,float(p))); row['derivative']=derivatives(f,m,p)[0]; row['enrichment']=row['y_pa']-f.z; rows.append(row)
            for i,(ys,title,ref) in enumerate([(['n_p'],'El corte aumenta el caudal',None),(['y_pa'],'El caudal adicional reduce la pureza',f.z),(['enrichment'],'Enriquecimiento sobre la alimentación',0),(['objective'],'Compromiso: máximo de J',0),(['derivative'],'Derivada: cambio de signo',0)]):
                selected=(v.phi,getattr(v,ys[0])) if ys[0] in ('n_p','y_pa','objective') else None
                axis='theta' if cut.symbolic==NAMES['n_p']/NAMES['n_f'] else 'phi'
                chart=curves(rows,axis,ys,title,reference=ref,selected=selected)
                if ys[0]=='objective':
                    chart.add_trace(go.Scatter(x=[current.phi],y=[current.objective],mode='markers',marker=dict(size=11,color='#B45309',symbol='diamond'),name='Exploración actual'))
                    if axis=='theta':
                        chart.add_vrect(x0=s.optimum_context['lo'],x1=s.optimum_context['hi'],fillcolor='#126B73',opacity=.08,line_width=0,annotation_text='Rango de θ solicitado')
                st.plotly_chart(chart,width='stretch',key=f'optplot{i}')
            st.caption(f'Límites teóricos: y_PA(φ→0)={compositions(f,m,0)[1]:.6f}; y_PA(φ→1)={compositions(f,m,1)[1]:.6f}. No son dos corrientes operables; J→0 en ambos límites.')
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
            st.caption('Corte estándar φ∈[0.1,0.9]; x_FA, N_F, P_R y PM_B activos. α*_A,B=1 tiene J=0 sin óptimo único. Solo se muestra dominio válido 0≤r<1, α*_A,B≥1.')
    with tabs[3]:render_cascade(f,m)
