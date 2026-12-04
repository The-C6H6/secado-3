from dataclasses import asdict
from uuid import uuid4
import pandas as pd
import sympy as sp
import streamlit as st
from core.models import Feed,Membrane,SolverConfig
from core.units import convert_flow,convert_length,convert_pressure,convert_permeability,PERMEABILITY_UNITS,FLOW_UNITS,LENGTH_UNITS,PRESSURE_UNITS
from core.cut_expression import CutSpec,CUT_PRESETS,NAMES
from core.solver import make_grid,sweep,solve_at_theta,solve_4x4,residuals
from core.membrane import solve_at_phi
from core.presets import PROVENANCE,preset
from ui.components import dirty,table,metrics
from ui.plots import curves,sankey

def number(label,key):
    return st.text_input(label,key='input_'+key,on_change=dirty)

def set_cut():
    st.session_state.cut_text=CUT_PRESETS[st.session_state.cut_preset]
    dirty()

def insert_variable():
    st.session_state.cut_text+=' '+st.session_state.variable
    dirty()

def apply_inputs(use_seader=False):
    s=st.session_state
    try:
        value=lambda key:float(s['input_'+key])
        z=value('z')/(100 if s.composition_unit=='Porcentaje' else 1)
        f=Feed(z,convert_flow(value('flow'),s.flow_unit),convert_pressure(value('p_f'),s.pressure_unit),convert_pressure(value('p_r'),s.pressure_unit),convert_pressure(value('p_p'),s.pressure_unit),value('temperature'))
        m=Membrane(convert_permeability(value('pm_a'),s.pm_a_unit),convert_permeability(value('pm_b'),s.pm_b_unit),convert_length(value('thickness'),s.length_unit))
        cut=CutSpec(s.cut_text)
        config=SolverConfig(tolerance=value('tolerance'))
        theta=value('theta')
        grid=[.01,.2,.4,.6,.8,.99] if use_seader else make_grid(value('lo'),value('hi'),value('step'),s.extremes,int(s.point_limit))
        results=sweep(f,m,cut,grid,'4x4' if s.method=='Sistema 4×4' else 'explicit',config)
        if not any(r['status']=='válido' for r in results):
            raise ValueError('Ningún punto del rango es factible. '+results[0]['status'])
        s.update(feed=f,membrane=m,cut=cut,results=results,active_theta=theta,run_id=uuid4().hex[:12],dirty=False)
        s.active_method='4x4' if s.method=='Sistema 4×4' else 'explicit'
        s.solver_config=config
        reference_f,reference_m=preset(s.preset_name)
        if f!=reference_f or m!=reference_m:
            s.preset_name='Personalizado'
        for key in ('optimum','cascade_result','sensitivity','validation'):
            s.pop(key,None)
    except (ValueError,OverflowError) as exc:
        dirty()
        st.error(f'No se aplicaron los cambios: {exc}. Corrige las entradas; se conserva el último cálculo válido.')

def input_panel():
    st.subheader('Condiciones de operación')
    a,b,c=st.columns(3)
    with a:
        st.text_input('Componente A',key='component_a',on_change=dirty)
        number('Composición z','z')
        st.selectbox('Base de composición',['Fracción','Porcentaje'],key='composition_unit',on_change=dirty)
        number('Caudal de alimentación','flow')
        st.selectbox('Unidad de caudal',list(FLOW_UNITS),key='flow_unit',on_change=dirty)
    with b:
        st.text_input('Componente B',key='component_b',on_change=dirty)
        number('Presión de alimentación PF','p_f')
        number('Presión de retentado PR','p_r')
        number('Presión de permeado PP','p_p')
        st.selectbox('Unidad de presión absoluta',list(PRESSURE_UNITS),key='pressure_unit',on_change=dirty)
    with c:
        number('Temperatura [°F] · informativa','temperature')
        number('Espesor selectivo','thickness')
        st.selectbox('Unidad de espesor',list(LENGTH_UNITS),key='length_unit',on_change=dirty)
    a,b=st.columns(2)
    with a:
        number('Permeabilidad PM_A','pm_a')
        st.selectbox('Unidad PM_A',PERMEABILITY_UNITS,key='pm_a_unit',on_change=dirty)
    with b:
        number('Permeabilidad PM_B','pm_b')
        st.selectbox('Unidad PM_B',PERMEABILITY_UNITS,key='pm_b_unit',on_change=dirty)
    st.caption('English = lbmol·ft/(ft²·h·psi). Pa-base = cm³(STP)·cm/(cm²·s·Pa). STP: 0 °C y 1 atm; volumen molar convencional 359 ft³/lbmol. Temperatura informativa: no modifica PM.')
    with st.expander('Conversión de permeabilidad paso a paso'):
        st.latex(r'P[Barrer]=P[Pa\text{-base}]\frac{101325}{76}10^{10},\quad P[English]=P[Barrer]\,5.584\times10^{-12}')
        for component in ('a','b'):
            try:
                raw=float(st.session_state['input_pm_'+component]); unit=st.session_state['pm_'+component+'_unit']
                barrer=convert_permeability(raw,unit,'Barrer'); eng=convert_permeability(raw,unit)
                st.write(f'{component.upper()}: {raw:.10g} {unit} → {barrer:.10g} Barrer → {eng:.10g} lbmol·ft/(ft²·h·psi)')
                st.code(f'{eng:.12e}',language=None)
            except ValueError as exc:
                st.error(str(exc))
    st.subheader('Definición del corte')
    st.selectbox('Ecuación predefinida',list(CUT_PRESETS),key='cut_preset',on_change=set_cut)
    st.text_input('θ = expresión',key='cut_text',on_change=dirty)
    a,b=st.columns([3,1])
    a.selectbox('Variable para insertar',list(NAMES),key='variable',format_func=lambda n:f'{n} · '+{'n_p':'flujo permeado','n_f':'alimentación fija','n_r':'retentado','n_a':'A permeado','n_b':'B permeado','x_ra':'fracción A retentado','y_pa':'pureza A permeado','z':'fracción A alimentación','alpha_ab':'separación efectiva'}[n])
    b.button('Insertar variable',on_click=insert_variable)
    try:
        cut=CutSpec(st.session_state.cut_text)
        st.latex(r'\theta='+cut.latex)
        st.caption('Variables: '+', '.join(cut.variables)+'. Incógnita física de flujo: NP; NF permanece fijo. Dominio: 0 < φ < 1, sin denominadores nulos.')
        st.caption('Cortes personalizados: búsqueda finita por cambios de signo y tangencias; no garantiza encontrar todas las raíces de una expresión arbitraria. Las ramas se muestran por separado.')
    except ValueError as exc:
        st.error(str(exc))
    a,b,c,d=st.columns(4)
    with a:number('θ del punto operativo','theta')
    with b:number('θ mínimo','lo')
    with c:number('θ máximo','hi')
    with d:number('Incremento de θ','step')
    a,b,c=st.columns(3)
    with a:number('Tolerancia del solver','tolerance')
    b.selectbox('Método',['Raíz explícita / búsqueda escalar','Sistema 4×4'],key='method')
    c.number_input('Máximo de puntos',min_value=1,max_value=2000,value=2000,key='point_limit')
    st.checkbox('Agregar extremos de referencia 0.01 y 0.99',key='extremes')
    a,b=st.columns(2)
    if a.button('Resolver problema',key='solve',type='primary'):
        apply_inputs()
    if b.button('Rango Seader',key='seader_grid'):
        apply_inputs(True)

def equation_report(f,m,v,cut):
    st.write('Incógnitas: xRA, yPA, α efectivo y φ. El balance total elimina NR; NF es una entrada fija.')
    formulas=[r'\theta-g(N_P,N_F,N_R,N_A,N_B,x,y,z,\alpha)=0',r'\alpha x(1-y)-y(1-x)=0',r'\alpha[x(\alpha-1)+1-r]-s[x(\alpha-1)+1-r\alpha]=0',r'z-x(1-\phi)-y\phi=0']
    vals=residuals([v.x_ra,v.y_pa,v.alpha_ab,v.phi],f,m,cut,v.theta)
    for i,(formula,res) in enumerate(zip(formulas,vals),1):
        st.latex(formula)
        st.caption(f'Ecuación {i}: residuo adimensional escalado = {res:.3e}')
    substitutions={NAMES[k]:val for k,val in asdict(v).items() if k in NAMES}
    st.latex(fr'f_1={v.theta:.8g}-'+sp.latex(sp.Subs(cut.symbolic,tuple(substitutions),tuple(substitutions.values()))))
    x,y,a,p,r,ideal=v.x_ra,v.y_pa,v.alpha_ab,v.phi,f.r,m.alpha_star
    st.latex(fr'f_2=({a:.8g})({x:.8g})(1-{y:.8g})-({y:.8g})(1-{x:.8g})')
    st.latex(fr'f_3=({a:.8g})[({x:.8g})({a:.8g}-1)+1-{r:.8g}]-({ideal:.8g})[({x:.8g})({a:.8g}-1)+1-({r:.8g})({a:.8g})]')
    st.latex(fr'f_4={f.z:.8g}-({x:.8g})(1-{p:.8g})-({y:.8g})({p:.8g})')
    st.latex(fr'N_P={f.n_f:.8g}({v.phi:.8g})={v.n_p:.8g}\;\mathrm{{lbmol/h}}')
    st.latex(fr'{f.z:.8g}({f.n_f:.8g})={v.x_ra:.8g}({v.n_r:.8g})+{v.y_pa:.8g}({v.n_p:.8g})')
    st.latex(fr'A_M=\frac{{{v.n_a:.8g}}}{{({m.perm_a:.8g})({v.dp_a:.8g})}}={v.area:.8g}\;\mathrm{{ft^2}}')
    st.write(f'Área por B: {v.area_b:,.6f} ft². Diferencia relativa: {abs(v.area-v.area_b)/v.area:.3e}. Método: {v.method}; evaluaciones: {v.evaluations}.')

def validation(f,m):
    st.subheader('Datos publicados frente al modelo activo')
    name=st.selectbox('Referencia independiente',['Seader','Aula'])
    frame=pd.read_csv('data/seader_reference.csv' if name=='Seader' else 'data/classroom_reference.csv')
    rows=[]
    for ref in frame.to_dict('records'):
        v=solve_at_phi(f,m,ref['theta'])
        for field in ('x_ra','y_pa','alpha_ab','area_ft2'):
            calculated=v.area if field=='area_ft2' else getattr(v,field)
            rows.append(dict(theta=ref['theta'],variable=field,publicado=ref[field],calculado=calculated,diferencia=calculated-ref[field],diferencia_relativa=(calculated-ref[field])/ref[field]))
    st.session_state.validation=rows
    st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch')
    st.caption('Las referencias siempre usan θ=φ. Tolerancias Seader: composición 0.002, α 0.03, área 2%. Solo se espera concordancia al usar el preset Seader. Aula conserva discrepancias; no representa incertidumbre experimental medida.')
    st.write('Aula, θ=0.9: la transcripción xRA=0.0997 difiere del balance con yPA=0.2223, que da xRA=0.0993. El fixture se conserva.')

def render():
    s=st.session_state
    tabs=st.tabs(['Resumen','Datos y ecuaciones','Tabla y gráficas','Validación'])
    with tabs[1]:
        input_panel()
    f,m,cut=s.feed,s.membrane,s.cut
    with tabs[0]:
        st.subheader('Separar aire: más producto o mayor pureza')
        st.write('Una membrana más permeable al componente A enriquece el permeado. Aumentar el corte recupera más caudal, pero reduce su pureza. Ambas cámaras se modelan perfectamente mezcladas.')
        st.info(PROVENANCE.get(s.preset_name,'Parámetros personalizados.'))
        st.write(f'NF = {f.n_f:,.6f} lbmol/h · r = {f.r:.6g} · α* = {m.alpha_star:.6g} · espesor = {m.thickness:.8g} ft')
        if s.dirty:st.warning('Resultados históricos desactualizados: hay entradas sin aplicar o inválidas.')
        if f.p_p==0:st.warning('PP = 0 es un límite matemático idealizado de vacío.')
        if f.r>.99:st.warning('Presiones próximas: fuerzas impulsoras pequeñas; revisa acondicionamiento y residuos.')
        if f.p_f!=f.p_r:st.warning('PF ≠ PR: se usa mezcla completa a PR, no un perfil de caída de presión.')
        if min(f.z,1-f.z)<1e-5:st.warning('Composición cercana a un extremo puro; revisa la sensibilidad numérica.')
        try:
            point_solver=solve_4x4 if s.active_method=='4x4' else solve_at_theta
            solutions=point_solver(f,m,cut,s.active_theta,config=s.solver_config)
            if not solutions:st.warning('El punto operativo solicitado no tiene raíz física; consulta las filas factibles de la tabla.')
            else:
                branch=st.selectbox('Rama del punto operativo',range(len(solutions)),format_func=lambda i:f'Rama {i+1}: φ={solutions[i].phi:.6g}')
                v=solutions[branch]
                metrics(v)
                st.write(f'θ definido = {v.theta:.8g}; φ físico = {v.phi:.8g}. Recuperación de A: {v.recovery:.3%}.')
                st.plotly_chart(sankey([v],recompress=False),width='stretch',key='single_flow')
                with st.expander('Inspeccionar cuatro ecuaciones y sustituciones'):
                    equation_report(f,m,v,cut)
        except ValueError as exc:st.error(str(exc))
        st.caption('Modelo binario con permeabilidades constantes. Sin resistencias externas ni ley térmica. Requiere validación adicional para diseño industrial.')
    with tabs[2]:
        if s.dirty:st.warning('Tabla histórica: corresponde a la última corrida válida.')
        table(s.results)
        valid=[r for r in s.results if r['status']=='válido']
        if valid:
            axis=st.selectbox('Eje horizontal',['theta','phi'],format_func=lambda v:'θ definido' if v=='theta' else 'φ físico')
            if any(r.get('branch',1)>1 for r in valid):
                chosen=st.selectbox('Rama para gráficas',sorted(set(r['branch'] for r in valid)))
                valid=[r for r in valid if r['branch']==chosen]
            for i,(ys,title,reference) in enumerate([(['y_pa','x_ra'],'¿Cómo cambian las composiciones?',f.z),(['n_p','n_a'],'¿Cuánto producto y cuánto A se recuperan?',None),(['alpha_ab'],'¿Cómo varía la separación efectiva?',m.alpha_star),(['area'],'¿Qué superficie requiere el corte?',None),(['recovery','y_pa'],'Recuperación y pureza: magnitudes distintas',None)]):
                st.plotly_chart(curves(valid,axis,ys,title,reference=reference),width='stretch',key=f'resolution_plot_{i}')
    with tabs[3]:validation(f,m)
