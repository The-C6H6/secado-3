import streamlit as st
import sympy as sp
from core.optimization_report import report_values
from core.optimization import OPTIMIZATION_X_TOL
from core.models import SolverConfig
from core.procedure import diagnostics
from ui.optimization_theory import conventional,equation
from ui.plots import curves
from ui.math_steps import render_stage,render_composition

def number(value):
    return sp.latex(sp.Float(f'{value:.12g}',12))

def render(feed,membrane,cut,optimum,context,rows):
    v=optimum.stage; d=report_values(feed,membrane,v.phi)
    n=number; standard=conventional(cut); axis='theta' if standard else 'phi'
    symbol='θ' if standard else 'φ'
    validation=diagnostics(feed,membrane,cut,v,SolverConfig().tolerance)
    st.subheader('Resolución numérica con los datos aplicados')
    st.write('Las sustituciones siguientes corresponden al punto seleccionado por el optimizador. Se calculan con los datos activos y se comprueban con el mismo modelo físico de resolución.')
    st.caption('Criterio calculado: '+context['strategy']+'. '+optimum.status+'.')
    st.latex(fr'\theta_{{\mathrm{{opt}}}}={n(v.theta)}')
    if not standard:st.latex(fr'\phi_{{\mathrm{{opt}}}}={n(v.phi)}')
    st.write(f'Intervalo solicitado de θ: [{context["lo"]:.10g}, {context["hi"]:.10g}]. Flujo mínimo: {context["minimum_flow"]:.10g} lbmol/h; pureza mínima: {context["minimum_purity"]:.10g}.')
    st.write('El óptimo se obtiene numéricamente: se identifican fronteras del dominio factible, se buscan raíces de J′ y se aplica minimize_scalar acotado en cada intervalo explorado. Se comparan los candidatos con las fronteras y una malla. No se introduce un despeje analítico del corte óptimo.')
    st.latex(r'J^{\prime}=0\quad\text{(candidatos interiores de enriquecimiento neto)}')
    st.latex(fr'\boxed{{\theta_{{\mathrm{{opt}}}}={n(v.theta)}}}')
    if not standard:st.latex(fr'\boxed{{\phi_{{\mathrm{{opt}}}}={n(v.phi)}}}')
    t=r'\theta' if standard else r'\phi'
    render_stage(feed,membrane,v,t,keys=('alpha_star','r','n_p','n_r'))
    render_composition(feed,membrane,v,t,derivatives=True)
    render_stage(feed,membrane,v,t,keys=('x_ra','alpha_ab','n_a','n_b','dp_a','dp_b','area','area_b','objective','recovery'))
    st.caption('Las primas se refieren a '+symbol+'. Los valores conocidos se convierten mediante Pint; el corte óptimo es la entrada numérica de este desarrollo explícito.')
    st.subheader('Visualización del punto seleccionado')
    selected_values=dict(objective=v.objective,derivative=d['j_first'],second=d['j_second'],n_p=v.n_p,y_pa=v.y_pa,n_a=v.n_a,reference=d['reference'],area=v.area)
    descriptions=[
        ('objective','Enriquecimiento neto J','El máximo de la curva puede quedar fuera del intervalo permitido. El marcador indica el resultado bajo las restricciones calculadas.'),
        ('derivative','Primera derivada de J','Un cambio de positivo a negativo identifica un máximo interior. En una frontera factible la derivada puede ser distinta de cero.'),
        ('second','Segunda derivada de J','La curvatura negativa confirma concavidad local; junto con estacionariedad demuestra un máximo local estricto interior.'),
        ('n_p','Flujo de permeado','La producción aumenta con la fracción física permeada.'),
        ('y_pa','Pureza del permeado','El aumento de producción reduce el enriquecimiento en el caso original.'),
        ('n_a','Producción del componente A','Es el caudal total de A recuperado, no su enriquecimiento neto.'),
        ('reference','Flujo de referencia sin separación','Se utiliza el mismo caudal que el permeado, pero con composición de alimentación.'),
        ('area','Área requerida por el corte','La curva convierte el compromiso de operación en requerimiento de superficie.'),
    ]
    for field,title,meaning in descriptions:
        chart=curves(rows,axis,[field],title,reference=0 if field in ('objective','derivative','second') else None,selected=(v.phi,selected_values[field]))
        if field in ('derivative','second'):
            label=('dJ/d'+symbol if field=='derivative' else 'd²J/d'+symbol+'²')+' [lbmol/h]'
            chart.update_yaxes(title_text=label)
            chart.data[0].name=label
        if standard:chart.add_vrect(x0=context['lo'],x1=context['hi'],fillcolor='#126B73',opacity=.07,line_width=0)
        st.plotly_chart(chart,width='stretch',key='report_'+field)
        st.caption(meaning)
    terms=curves(rows,axis,['gain','loss'],'Equilibrio entre producción y pérdida de pureza',ylabel='Contribución [adimensional]')
    terms.data[1].name='−'+symbol+'·dy_PA/d'+symbol+' [adimensional]'
    terms.add_vline(x=v.phi,line_dash='dot')
    st.plotly_chart(terms,width='stretch',key='report_terms')
    st.caption('En el máximo interior de J, el enriquecimiento y la pérdida marginal de pureza tienen la misma magnitud. Su diferencia, multiplicada por N_F, es J′.')
    equation(r'y_{PA}-x_{FA}=-@\,y_{PA}^{\prime}',cut)
    st.plotly_chart(curves(rows,'n_p',['y_pa'],'Compromiso entre pureza y caudal',selected=(v.n_p,v.y_pa)),width='stretch',key='report_pareto')
    st.caption('Elegir un punto requiere un criterio y restricciones; el máximo de J no es el máximo de pureza ni el de caudal.')
    with st.expander('Diagnóstico del solucionador numérico'):
        st.caption('Método: '+optimum.method+'. Tolerancia de posición: '+str(OPTIMIZATION_X_TOL)+'. Tolerancia física: '+str(SolverConfig().tolerance)+'.')
        st.write(f'Estado del optimizador: {optimum.status}. J′={optimum.derivative:.8e}; J″={optimum.second_derivative:.8e}.')
        st.dataframe([{'Raíz':root['root'],'y_PA':root['y_pa'],'x_RA':root['x_ra'],'Admisible':root['physical']} for root in d['roots']],hide_index=True)
        st.write(f'Ganancia marginal: {d["gain"]:.12g}; pérdida marginal: {d["loss"]:.12g}.')
        st.write('Candidatos y fronteras comparados por el optimizador; el valor de criterio corresponde a la estrategia seleccionada.')
        st.dataframe([{symbol:p,'Criterio':score} for p,score in optimum.candidates],hide_index=True,width='stretch')
        st.write(f'Mejor criterio en malla: {optimum.grid_max:.12g}. Residuo de estacionariedad normalizado J′/N_F: {optimum.derivative/feed.n_f:.8e}. Norma residual del sistema físico: {validation["norm"]:.8e}.')
        st.caption('brentq usa tolerancia de posición 1e-13; búsqueda de raíces con malla de '+str(SolverConfig().grid_points)+' puntos y tolerancia residual '+str(SolverConfig().tolerance)+'. No se registra un total agregado de iteraciones de todas las búsquedas.')
        for label,valid in validation['checks'].items():st.write(('Cumple: ' if valid else 'No cumple: ')+label)
        st.write(f'Concordancia relativa de áreas A/B: {validation["area_error"]:.8e}.')
        if not standard:st.warning('Dominio personalizado explorado numéricamente: no se garantiza exhaustividad de ramas o regiones factibles para una expresión arbitraria.')
