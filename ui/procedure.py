from dataclasses import fields
import streamlit as st
import sympy as sp
from core.models import StageResult
from core.cut_expression import NAMES
from core.notation import latex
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

    st.markdown('#### Parámetros derivados')
    st.latex(r'\alpha^{*}_{A,B}=\frac{PM_A}{PM_B}')
    st.latex(fr'\alpha^{{*}}_{{A,B}}=\frac{{{n(m.pm_a)}}}{{{n(m.pm_b)}}}={n(m.alpha_star)}')
    st.latex(r'r=\frac{P_P}{P_R}')
    st.latex(fr'r=\frac{{{n(f.p_p)}\;\mathrm{{psia}}}}{{{n(f.p_r)}\;\mathrm{{psia}}}}={n(f.r)}')
    titles=['1. Definición del corte','2. Factor de separación real','3. Influencia del material y las presiones','4. Balance de materia del componente A']
    explanations=[
        'La ecuación seleccionada fija la relación entre las corrientes. Se sustituyen N_A = N_P y_PA, N_B = N_P(1 − y_PA) y N_R = N_F − N_P cuando aparecen en el corte.',
        'El factor real mide la separación efectiva entre las composiciones del permeado y el retenido bajo las condiciones de operación.',
        'La selectividad ideal depende de las permeabilidades del material. La relación de presiones y la composición del retenido determinan cuánto de esa selectividad se alcanza.',
        'El componente A que entra se distribuye entre el retenido y el permeado; no se crea ni se consume materia.',
    ]
    for i,(title,description,eq) in enumerate(zip(titles,explanations,equations)):
        st.divider()
        st.markdown('#### '+title)
        st.write(description)
        if i==0:st.latex(r'\theta='+latex(cut.symbolic))
        if i==3:
            for tex in [r'x_{FA}N_F=x_{RA}N_R+y_{PA}N_P',r'N_F=N_R+N_P',r'N_R=N_F-N_P']:
                st.latex(tex)
        st.latex(latex(eq))
        st.caption('Sustitución de los parámetros conocidos')
        st.latex(substituted_latex(eq,known))
        if i==3:
            t=r'\theta' if conventional else r'\phi'
            for tex in [fr'N_P={t}\,N_F,\quad N_R=(1-{t})N_F',fr'x_{{FA}}=x_{{RA}}(1-{t})+y_{{PA}}{t}',r'\boxed{x_{RA}=\frac{x_{FA}-y_{PA}CUT}{1-CUT}}'.replace('CUT',t)]:
                st.latex(tex)
            st.latex(fr'{n(f.z)}=x_{{RA}}(1-{n(v.phi)})+y_{{PA}}({n(v.phi)})')
            st.latex(fr'{n(f.z)}=({n(1-v.phi)})x_{{RA}}+({n(v.phi)})y_{{PA}}')
        st.caption('Sustitución de la solución calculada')
        st.latex(substituted_latex(eq,complete))
        if i==3:
            st.latex(fr'x_{{RA}}=\frac{{{n(f.z)}-({n(v.y_pa)})({n(v.phi)})}}{{1-{n(v.phi)}}}={n(v.x_ra)}')
        lhs=float(eq.lhs.subs(complete)); rhs=float(eq.rhs.subs(complete))
        unit=r'\;\mathrm{lbmol/h}' if i==3 else ''
        st.latex(fr'\mathrm{{Lado\ izquierdo}}={n(lhs)}{unit},\quad\mathrm{{Lado\ derecho}}={n(rhs)}{unit}')
        st.caption(f'Diferencia sin redondear: {report["physical"][i]:.6e}'+(' lbmol/h' if i==3 else ' (adimensional)'))

    st.divider()
    st.markdown('#### Sistema completo de ecuaciones')
    st.latex(grouped([latex(eq) for eq in equations]))
    st.caption('Sistema con los parámetros conocidos sustituidos')
    st.latex(grouped([substituted_latex(eq,known) for eq in equations]))
    st.markdown('#### Solución')
    st.latex(fr'y_{{PA}}={n(v.y_pa)},\quad x_{{RA}}={n(v.x_ra)},\quad\alpha_{{A,B}}={n(v.alpha_ab)}')
    st.latex(fr'N_P={n(v.n_p)}\;\mathrm{{lbmol/h}},\quad A_M={n(v.area)}\;\mathrm{{ft^2}}')
    st.markdown('#### Flujos, fuerzas impulsoras y superficie')
    t=r'\theta' if conventional else r'\phi'
    calculations=[
        (fr'N_P={t}\,N_F',fr'N_P=({n(v.phi)})({n(f.n_f)})={n(v.n_p)}\;\mathrm{{lbmol/h}}'),
        (r'N_R=N_F-N_P',fr'N_R={n(f.n_f)}-{n(v.n_p)}={n(v.n_r)}\;\mathrm{{lbmol/h}}'),
        (r'N_A=N_Py_{PA}',fr'N_A=({n(v.n_p)})({n(v.y_pa)})={n(v.n_a)}\;\mathrm{{lbmol/h}}'),
        (r'N_B=N_P(1-y_{PA})',fr'N_B=({n(v.n_p)})(1-{n(v.y_pa)})={n(v.n_b)}\;\mathrm{{lbmol/h}}'),
        (r'\Delta p_A=x_{RA}P_R-y_{PA}P_P',fr'\Delta p_A=({n(v.x_ra)})({n(f.p_r)})-({n(v.y_pa)})({n(f.p_p)})={n(v.dp_a)}\;\mathrm{{psia}}'),
        (r'\Delta p_B=(1-x_{RA})P_R-(1-y_{PA})P_P',fr'\Delta p_B=(1-{n(v.x_ra)})({n(f.p_r)})-(1-{n(v.y_pa)})({n(f.p_p)})={n(v.dp_b)}\;\mathrm{{psia}}'),
        (r'A_M=\frac{N_Py_{PA}l_M}{PM_A(x_{RA}P_R-y_{PA}P_P)}',fr'A_M=\frac{{({n(v.n_p)})({n(v.y_pa)})({n(m.thickness)})}}{{({n(m.pm_a)})({n(v.dp_a)})}}={n(v.area)}\;\mathrm{{ft^2}}'),
        (r'A_{M,B}=\frac{N_P(1-y_{PA})l_M}{PM_B[(1-x_{RA})P_R-(1-y_{PA})P_P]}',fr'A_{{M,B}}=\frac{{({n(v.n_p)})(1-{n(v.y_pa)})({n(m.thickness)})}}{{({n(m.pm_b)})({n(v.dp_b)})}}={n(v.area_b)}\;\mathrm{{ft^2}}'),
    ]
    for original,numerical in calculations:
        st.latex(original)
        st.latex(numerical)
    st.caption(f'Diferencia relativa de áreas: {report["area_error"]:.6e}. Unidades internas convertidas mediante Pint; resultados mostrados con 12 cifras significativas, verificaciones con precisión completa.')
    if report['accepted']:st.success('Balances, ecuaciones originales y restricciones físicas verificados para este punto.')
    else:st.error('El punto no satisface todas las comprobaciones. Revisa el diagnóstico numérico.')
    with st.expander('Diagnóstico del solucionador numérico'):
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
