from dataclasses import fields
import streamlit as st
import sympy as sp
from core.models import StageResult
from core.cut_expression import NAMES
from core.notation import latex
from ui.math_steps import render_stage,render_composition
from core.procedure import physical_equations,substitutions,substituted_latex,diagnostics

def grouped(equations):
    return r'\begin{cases}'+r'\\[12pt]'.join(r'\displaystyle '+eq for eq in equations)+r'\end{cases}'

def render(feed,membrane,active,cut):
    s=st.session_state
    st.subheader('Resolución del sistema de ecuaciones')
    st.caption('Ejemplo 14.6 · Separación de gases por membranas · Procedimiento con los parámetros aplicados')
    options={'Punto operativo':active} if active is not None else {}
    for i,row in enumerate(s.results):
        options[f'Fila {i+1} · θ = {row["theta"]:.10g} · rama {row.get("branch") or "sin solución"}']=row
    if 'optimum' in s and not s.get('optimum_stale',False):
        options['Punto óptimo']=s.optimum.stage
    if not options:
        st.info('Resuelve el problema para inspeccionar su procedimiento.')
        return
    selected=st.selectbox('Seleccionar punto para inspeccionar',list(options),key='procedure_point')
    v=options[selected]
    if isinstance(v,dict):
        if v['status']!='válido':
            st.warning('Esta fila no tiene solución física: '+v['status'])
            return
        v=StageResult(**{f.name:v[f.name] for f in fields(StageResult)})
    conventional=cut.symbolic==NAMES['n_p']/NAMES['n_f']
    known,complete=substitutions(feed,membrane,v)
    equations=physical_equations(cut)
    report=diagnostics(feed,membrane,cut,v,s.solver_config.tolerance)
    f,m=feed,membrane
    n=lambda value:sp.latex(sp.Float(f'{value:.12g}',12))
    a,b=st.columns(2)
    with a:
        st.markdown('#### Datos conocidos y parámetros fijados')
        st.latex(fr'N_F={n(f.n_f)}\;\mathrm{{lbmol/h}}')
        st.latex(fr'x_{{FA}}={n(f.z)},\quad\theta={n(v.theta)}')
        st.latex(fr'P_R={n(f.p_r)}\;\mathrm{{psia}},\quad P_P={n(f.p_p)}\;\mathrm{{psia}}')
        st.latex(fr'PM_A={n(m.pm_a)}')
        st.latex(fr'PM_B={n(m.pm_b)}')
        st.caption('Permeabilidades en lbmol·ft/(ft²·h·psi).')
        st.latex(fr'l_M={n(m.thickness)}\;\mathrm{{ft}}')
    with b:
        st.markdown('#### Incógnitas y cierre del sistema')
        st.latex(r'\{N_P,\ y_{PA},\ x_{RA},\ \alpha_{A,B}\}')
        st.write('Cuatro ecuaciones independientes para cuatro incógnitas: cero grados de libertad, si el corte es no degenerado. Puede haber varias raíces; cada rama se inspecciona por separado.')
        if conventional:
            st.write('Al fijar θ, se obtiene directamente el flujo del permeado. Quedan tres ecuaciones y tres incógnitas; θ coincide con la fracción física permeada.')
            st.latex(r'N_P=\theta N_F')
        else:
            st.write('θ representa la definición elegida. φ siempre es la fracción de alimentación permeada; no son intercambiables para este corte.')
            st.latex(r'\phi=\frac{N_P}{N_F},\qquad N_P=\phi N_F')
        st.caption('Método del resultado: '+v.method+'. El motor usa internamente φ en lugar de N_P, mediante N_P = φ N_F.')

    t=r'\theta' if conventional else r'\phi'
    st.markdown('#### Ecuaciones que se resuelven conjuntamente')
    st.latex(grouped([latex(eq) for eq in equations]))
    st.caption('Parámetros conocidos sustituidos; las incógnitas permanecen simbólicas.')
    st.latex(grouped([substituted_latex(eq,known) for eq in equations]))
    st.markdown('#### Procedimiento de resolución real')
    if conventional:
        st.write('El corte fija directamente N_P. El motor elimina la composición del retenido con el balance, obtiene la cuadrática de y_PA y evalúa su raíz física racionalizada. Después calcula los restantes flujos y el área.')
    else:
        st.write('El corte personalizado se evalúa sobre soluciones físicas parametrizadas por φ. El motor explora una malla, detecta cambios de signo y posibles tangencias y refina las raíces con brentq o minimización escalar. No presupone una inversa analítica entre θ y φ. El desarrollo siguiente usa la φ de la rama seleccionada, que es un resultado numérico previo.')
        st.latex(r'\theta='+latex(cut.symbolic))
        st.latex(fr'\boxed{{\phi={n(v.phi)}}}')
    if 'least_squares' in v.method:
        st.write('El método 4×4 utiliza las raíces físicas como semillas y ajusta simultáneamente las cuatro incógnitas con least_squares y cotas físicas. Los despejes siguientes explican los cálculos explícitos y la semilla; no representan las iteraciones de least_squares.')
    st.write('La composición del permeado se obtiene de combinar el balance de A con el cociente de las leyes de transporte:')
    st.latex(r'x_{RA}=\frac{x_{FA}-y_{PA}\phi}{1-\phi}'.replace(r'\phi',t))
    st.latex(r'\frac{y_{PA}}{1-y_{PA}}=\alpha^{*}_{A,B}\frac{x_{RA}-ry_{PA}}{1-x_{RA}-r(1-y_{PA})}')
    st.latex(r'q=r+(1-r)\phi'.replace(r'\phi',t))
    st.latex(r'y_{PA}(1-q-x_{FA}+qy_{PA})=\alpha^{*}_{A,B}(1-y_{PA})(x_{FA}-qy_{PA})')
    st.latex(r'(\alpha^{*}_{A,B}-1)qy_{PA}^2-[1+(\alpha^{*}_{A,B}-1)(x_{FA}+q)]y_{PA}+\alpha^{*}_{A,B}x_{FA}=0')
    render_stage(f,m,v,t,keys=('alpha_star','r','n_p','n_r'))
    render_composition(f,m,v,t)
    render_stage(f,m,v,t,keys=('x_ra','alpha_ab','n_a','n_b','dp_a','dp_b','area','area_b','objective','recovery'))
    if not report['accepted']:st.error('El punto no supera las comprobaciones físicas; consulta el diagnóstico.')
    with st.expander('Diagnóstico del solucionador numérico'):
        if report['accepted']:st.success('Balances, ecuaciones originales y restricciones físicas verificados para este punto.')
        for eq in equations:st.latex(substituted_latex(eq,complete))
        st.caption(f'Diferencia relativa de áreas: {report["area_error"]:.8e}.')
        st.write('Los residuos del motor proceden de ecuaciones multiplicadas por sus denominadores y escaladas. Se comprueban además las ecuaciones físicas originales para descartar raíces espurias.')
        st.latex(r'c_\alpha=\max(1,\alpha^{*}_{A,B})')
        st.latex(grouped([
            r'f_1=\theta-'+latex(cut.symbolic),
            r'f_2=\frac{\alpha_{A,B}x_{RA}(1-y_{PA})-y_{PA}(1-x_{RA})}{c_\alpha}',
            r'f_3=\frac{\alpha_{A,B}[x_{RA}(\alpha_{A,B}-1)+1-r]-\alpha^{*}_{A,B}[x_{RA}(\alpha_{A,B}-1)+1-r\alpha_{A,B}]}{c_\alpha^2}',
            r'f_4=x_{FA}-x_{RA}(1-\phi)-y_{PA}\phi',
        ]))
        for i,(physical,normalized) in enumerate(zip(report['physical'],report['normalized']),1):
            st.write(f'Ecuación {i}: diferencia física = {physical:.8e}'+(' lbmol/h' if i==4 else ' adimensional')+f'; residuo del motor = {normalized:.8e} adimensional.')
        st.latex(fr'\|f\|_\infty={n(report["norm"])},\quad\varepsilon={n(s.solver_config.tolerance)}')
        st.write(f'Estado: {"aceptado" if report["accepted"] else "no aceptado"}. Método: {v.method}. Evaluaciones registradas: {v.evaluations}.')
        st.caption('Una evaluación de la raíz explícita no es una iteración. La búsqueda escalar no registra aquí el total de evaluaciones de su exploración; least_squares informa nfev.')
        for label,passed in report['checks'].items():st.write(f'{"Cumple" if passed else "No cumple"}: {label}.')
