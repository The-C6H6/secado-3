import streamlit as st
import sympy as sp
from core.optimization_report import report_values
from core.optimization import OPTIMIZATION_X_TOL
from core.models import SolverConfig
from core.procedure import diagnostics
from ui.optimization_theory import conventional,equation
from ui.plots import curves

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
    st.caption('Método: '+optimum.method+'. Tolerancia de posición en minimize_scalar: '+str(OPTIMIZATION_X_TOL)+'. Las comprobaciones físicas usan '+str(SolverConfig().tolerance)+'.')

    def calculation(title,formula,substitution,interpretation):
        st.markdown('##### '+title)
        equation(formula,cut)
        st.latex(substitution)
        st.caption(interpretation)

    calculation('Selectividad ideal',r'\alpha^{*}_{A,B}=PM_A/PM_B',fr'\alpha^{{*}}_{{A,B}}=\frac{{{n(membrane.pm_a)}}}{{{n(membrane.pm_b)}}}={n(membrane.alpha_star)}',
                'Cociente adimensional; las permeabilidades se expresan en la misma unidad inglesa.')
    calculation('Relación de presiones',r'r=P_P/P_R',fr'r=\frac{{{n(feed.p_p)}\;\mathrm{{psia}}}}{{{n(feed.p_r)}\;\mathrm{{psia}}}}={n(feed.r)}','Fracción adimensional de contrapresión.')
    calculation('Auxiliar algebraico',r'q=r+(1-r)@',fr'q={n(feed.r)}+(1-{n(feed.r)})({n(v.phi)})={n(d["q"])}','Agrupa el corte y la relación de presiones; es adimensional.')
    calculation('Coeficiente cuadrático',r'a=(\alpha^{*}_{A,B}-1)q',fr'a=({n(membrane.alpha_star)}-1)({n(d["q"])})={n(d["a"])}','Coeficiente adimensional del término cuadrático.')
    calculation('Coeficiente lineal',r'b=1+(\alpha^{*}_{A,B}-1)(x_{FA}+q)',fr'b=1+({n(membrane.alpha_star)}-1)({n(feed.z)}+{n(d["q"])})={n(d["b"])}','La cuadrática utiliza −b como coeficiente lineal.')
    calculation('Término independiente',r'c=\alpha^{*}_{A,B}x_{FA}',fr'c=({n(membrane.alpha_star)})({n(feed.z)})={n(d["c"])}','Constante durante la derivación respecto al corte.')
    calculation('Discriminante',r'\Delta=b^2-4ac',fr'\Delta=({n(d["b"])})^2-4({n(d["a"])})({n(d["c"])})={n(d["discriminant"])}','Un discriminante no negativo permite raíces reales; todavía deben verificarse físicamente.')
    if d['a']==0:
        calculation('Ecuación lineal degenerada',r'y_{PA}=c/b',fr'y_{{PA}}=\frac{{{n(d["c"])}}}{{{n(d["b"])}}}={n(v.y_pa)}','No se usa una fórmula que divida entre el coeficiente cuadrático nulo.')
    else:
        calculation('Raíz menor racionalizada',r'y_{PA,-}=\frac{2c}{b+\sqrt{\Delta}}',fr'y_{{PA,-}}=\frac{{2({n(d["c"])})}}{{{n(d["b"])}+\sqrt{{{n(d["discriminant"])}}}}}={n(v.y_pa)}','La racionalización evita cancelación numérica; la raíz coincide con la solución del modelo físico.')
        calculation('Segunda raíz',r'y_{PA,+}=\frac{b+\sqrt{\Delta}}{2a}',fr'y_{{PA,+}}=\frac{{{n(d["b"])}+\sqrt{{{n(d["discriminant"])}}}}}{{2({n(d["a"])})}}={n(d["roots"][1]["y_pa"])}','Se comprueba también la composición del retenido y las fuerzas impulsoras; una raíz algebraica no implica una operación válida.')
    st.dataframe([{'Raíz':root['root'],'y_PA':root['y_pa'],'x_RA':root['x_ra'],'Δp_A [psia]':root['dp_a'],'Δp_B [psia]':root['dp_b'],'Admisible':root['physical']} for root in d['roots']],hide_index=True,width='stretch')
    calculation('Composición del retenido',r'x_{RA}=\frac{x_{FA}-y_{PA}@}{1-@}',fr'x_{{RA}}=\frac{{{n(feed.z)}-({n(v.y_pa)})({n(v.phi)})}}{{1-{n(v.phi)}}}={n(v.x_ra)}','Fracción molar de A en la corriente retenida, consistente con el balance.')
    calculation('Derivadas de los coeficientes',r'a^{\prime}=b^{\prime}=(\alpha^{*}_{A,B}-1)(1-r)',fr'a^\prime=b^\prime=({n(membrane.alpha_star)}-1)(1-{n(feed.r)})={n(d["a_first"])}','Primas respecto a '+symbol+'; el corte es adimensional y c′ = 0.')
    calculation('Primera derivada de pureza',r'y_{PA}^{\prime}=\frac{a^{\prime}y_{PA}(1-y_{PA})}{2ay_{PA}-b}',fr'y_{{PA}}^\prime=\frac{{({n(d["a_first"])})({n(v.y_pa)})(1-{n(v.y_pa)})}}{{2({n(d["a"])})({n(v.y_pa)})-{n(d["b"])}}}={n(d["y_first"])}','Cambio de fracción molar por unidad de corte físico.')
    calculation('Primera derivada del objetivo',r'J^{\prime}=N_F[y_{PA}-x_{FA}+@\,y_{PA}^{\prime}]',fr'J^\prime=({n(feed.n_f)})[{n(v.y_pa)}-{n(feed.z)}+({n(v.phi)})({n(d["y_first"])})]={n(d["j_first"])}\;\mathrm{{lbmol/h}}','Residuo de estacionariedad con signo. Solo debe anularse en un máximo interior de J.')
    calculation('Segunda derivada de pureza',r'y_{PA}^{\prime\prime}=-\frac{2a(y_{PA}^{\prime})^2+2(2a^{\prime}y_{PA}-b^{\prime})y_{PA}^{\prime}}{2ay_{PA}-b}',fr'y_{{PA}}^{{\prime\prime}}=-\frac{{2({n(d["a"])})({n(d["y_first"])})^2+2[2({n(d["a_first"])})({n(v.y_pa)})-{n(d["b_first"])}]({n(d["y_first"])})}}{{2({n(d["a"])})({n(v.y_pa)})-{n(d["b"])}}}={n(d["y_second"])}','Curvatura de la pureza respecto a '+symbol+'.')
    calculation('Segunda derivada del objetivo',r'J^{\prime\prime}=N_F[2y_{PA}^{\prime}+@\,y_{PA}^{\prime\prime}]',fr'J^{{\prime\prime}}=({n(feed.n_f)})[2({n(d["y_first"])})+({n(v.phi)})({n(d["y_second"])})]={n(d["j_second"])}\;\mathrm{{lbmol/h}}','Una curvatura negativa confirma máximo local estricto si el punto es interior y estacionario.')
    if membrane.alpha_star==1:
        st.info('Selectividad ideal igual a uno: no existe enriquecimiento ni máximo único de J. Las derivadas son nulas; no corresponde declarar un máximo local estricto.')
    elif context['strategy']=='Enriquecimiento neto J' and 'máximo interior' in optimum.status:
        if abs(optimum.derivative/feed.n_f)<=SolverConfig().tolerance and optimum.second_derivative<0:
            st.success('El punto interior satisface estacionariedad y curvatura negativa. Se comparó con los candidatos y fronteras encontrados.')
        else:st.warning('El candidato interior no cumple la comprobación de estacionariedad estricta; revisa los residuos y las fronteras.')
    else:st.info('Este resultado corresponde a una frontera o a otro criterio. No se exige que J′ sea cero para aceptarlo.')
    for title,formula,substitution,meaning in [
        ('Flujo de permeado',r'N_P=@\,N_F',fr'N_P=({n(v.phi)})({n(feed.n_f)})={n(v.n_p)}\;\mathrm{{lbmol/h}}','Caudal de producto.'),
        ('Flujo de retenido',r'N_R=N_F-N_P',fr'N_R={n(feed.n_f)}-{n(v.n_p)}={n(v.n_r)}\;\mathrm{{lbmol/h}}','Caudal que no atraviesa la membrana.'),
        ('Área de membrana',r'A_M=\frac{N_Py_{PA}l_M}{PM_A(x_{RA}P_R-y_{PA}P_P)}',fr'A_M=\frac{{({n(v.n_p)})({n(v.y_pa)})({n(membrane.thickness)})}}{{({n(membrane.pm_a)})[({n(v.x_ra)})({n(feed.p_r)})-({n(v.y_pa)})({n(feed.p_p)})]}}={n(v.area)}\;\mathrm{{ft^2}}','Superficie necesaria para este punto; no es un mínimo de área.'),
        ('Enriquecimiento neto',r'J=N_P(y_{PA}-x_{FA})',fr'J=({n(v.n_p)})({n(v.y_pa)}-{n(feed.z)})={n(v.objective)}\;\mathrm{{lbmol/h}}','Valor de J; es el objetivo maximizado solo si se eligió enriquecimiento neto.'),
        ('Recuperación del componente A',r'R_A=\frac{N_Py_{PA}}{N_Fx_{FA}}',fr'R_A=\frac{{({n(v.n_p)})({n(v.y_pa)})}}{{({n(feed.n_f)})({n(feed.z)})}}={n(v.recovery)}','R_A es la fracción del A alimentado que se recupera en el permeado: '+f'{v.recovery:.6%}. No equivale a la pureza.'),
    ]:calculation(title,formula,substitution,meaning)
    st.caption('Todas las unidades son las del modelo interno, tras las conversiones con Pint. La concordancia de áreas A/B se comprueba con precisión completa.')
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
    st.latex(fr'{n(d["gain"])}\quad\mathrm{{frente\ a}}\quad {n(d["loss"])}')
    st.plotly_chart(curves(rows,'n_p',['y_pa'],'Compromiso entre pureza y caudal',selected=(v.n_p,v.y_pa)),width='stretch',key='report_pareto')
    st.caption('Elegir un punto requiere un criterio y restricciones; el máximo de J no es el máximo de pureza ni el de caudal.')
    with st.expander('Diagnóstico numérico avanzado'):
        st.write('Candidatos y fronteras comparados por el optimizador; el valor de criterio corresponde a la estrategia seleccionada.')
        st.dataframe([{symbol:p,'Criterio':score} for p,score in optimum.candidates],hide_index=True,width='stretch')
        st.write(f'Mejor criterio en malla: {optimum.grid_max:.12g}. Residuo de estacionariedad normalizado J′/N_F: {optimum.derivative/feed.n_f:.8e}. Norma residual del sistema físico: {validation["norm"]:.8e}.')
        st.caption('brentq usa tolerancia de posición 1e-13; búsqueda de raíces con malla de '+str(SolverConfig().grid_points)+' puntos y tolerancia residual '+str(SolverConfig().tolerance)+'. No se registra un total agregado de iteraciones de todas las búsquedas.')
        for label,valid in validation['checks'].items():st.write(('Cumple: ' if valid else 'No cumple: ')+label)
        st.write(f'Concordancia relativa de áreas A/B: {validation["area_error"]:.8e}.')
        if not standard:st.warning('Dominio personalizado explorado numéricamente: no se garantiza exhaustividad de ramas o regiones factibles para una expresión arbitraria.')
