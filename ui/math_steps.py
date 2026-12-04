"""Dimensional arithmetic for displaying already-solved quantities, never a solver."""
from dataclasses import dataclass,asdict
import sympy as sp
import streamlit as st
from core.notation import LATEX,latex
from core.units import ureg

UNITS={**{k:'lbmol/hour' for k in ('n_f','n_p','n_r','n_a','n_b','objective','reference','j_first','j_second')},
       **{k:'psi' for k in ('p_r','p_p','dp_a','dp_b')},'thickness':'foot','area':'foot**2','area_b':'foot**2',
       'pm_a':'lbmol*foot/(foot**2*hour*psi)','pm_b':'lbmol*foot/(foot**2*hour*psi)'}
NAMES={**LATEX,'objective':'J','reference':r'N_{A,\mathrm{referencia}}','recovery':r'R_A',
       'q':'q','a':'a','b':'b','c':'c','discriminant':r'\Delta','a_first':r'a^{\prime}','b_first':r'b^{\prime}',
       'y_first':r'y_{PA}^{\prime}','y_second':r'y_{PA}^{\prime\prime}','j_first':r'J^{\prime}','j_second':r'J^{\prime\prime}'}

def number(value):
    return sp.latex(sp.Float(f'{float(value):.12g}',12))

def quantity(value):
    return number(value.magnitude)+(r'\;'+format(value.units,'~L') if not value.dimensionless else '')

def context(feed,membrane,stage,extra=None):
    values={**asdict(feed),**asdict(membrane),**asdict(stage),'alpha_star':membrane.alpha_star,'r':feed.r}
    values.update(extra or {})
    return {k:ureg.Quantity(v,UNITS.get(k,'')) for k,v in values.items() if isinstance(v,(int,float))}

def evaluate(expression,values):
    if expression.is_Symbol:return values[str(expression)]
    if expression.is_Number:return ureg.Quantity(float(expression),'')
    if expression.is_Add:return sum(evaluate(a,values) for a in expression.args)
    if expression.is_Mul:
        result=ureg.Quantity(1,'')
        for a in expression.args:result*=evaluate(a,values)
        return result
    if expression.is_Pow:
        return evaluate(expression.base,values)**float(expression.exp)
    raise ValueError('Unsupported presentation arithmetic.')

@dataclass(frozen=True)
class Calculation:
    key: str
    title: str
    original: str
    algebra: tuple
    expression: object
    interpretation: str

def calculation(key,title,original,algebra,expression,interpretation):
    return Calculation(key,title,original,tuple(algebra),sp.sympify(expression,locals={key:sp.Symbol(key) for key in NAMES}),interpretation)

def render_calculation(item,values,cut_symbol=r'\phi'):
    st.markdown('##### '+item.title)
    st.latex(item.original.replace('@',cut_symbol))
    st.caption('Desarrollo algebraico')
    for line in item.algebra:st.latex(line.replace('@',cut_symbol))
    lhs=NAMES.get(item.key,item.key)
    expr=item.expression
    names={s:'('+quantity(values[str(s)])+')' for s in expr.free_symbols}
    st.caption('Sustitución de valores conocidos con unidades')
    st.latex(lhs+'='+sp.latex(expr,symbol_names=names))
    st.caption('Operaciones intermedias')
    numerator,denominator=sp.fraction(expr)
    if denominator!=1:
        st.latex(lhs+r'=\frac{'+quantity(evaluate(numerator,values))+'}{'+quantity(evaluate(denominator,values))+'}')
    else:
        substitutions={arg:sp.Symbol('partial_'+str(i)) for i,arg in enumerate(expr.args) if not arg.is_Atom}
        partial_names={symbol:'('+quantity(evaluate(arg,values))+')' for arg,symbol in substitutions.items()}
        st.latex(lhs+'='+sp.latex(expr.xreplace(substitutions),symbol_names={**names,**partial_names}))
    result=values[item.key]
    st.latex(r'\boxed{'+lhs+'='+quantity(result)+'}')
    st.caption(item.interpretation)

def stage_calculations():
    return [
        calculation('alpha_star','Selectividad ideal',r'PM_A=\alpha^{*}_{A,B}PM_B',[r'\frac{PM_A}{PM_B}=\alpha^{*}_{A,B}',r'\alpha^{*}_{A,B}=\frac{PM_A}{PM_B}'],'pm_a/pm_b','Relación entre capacidades de transporte del material; las unidades de permeabilidad se cancelan.'),
        calculation('r','Relación de presiones',r'P_P=rP_R',[r'\frac{P_P}{P_R}=r',r'r=\frac{P_P}{P_R}'],'p_p/p_r','La contrapresión se expresa como fracción de la presión del retenido.'),
        calculation('n_p','Flujo del permeado',r'@=\frac{N_P}{N_F}',[r'@\,N_F=N_P',r'N_P=@\,N_F'],'phi*n_f','Caudal que atraviesa la membrana. En un corte personalizado se usa la fracción física ya obtenida por el solucionador.'),
        calculation('n_r','Flujo del retenido',r'N_F=N_R+N_P',[r'N_F-N_P=N_R',r'N_R=N_F-N_P'],'n_f-n_p','Caudal que permanece del lado de alimentación.'),
        calculation('x_ra','Composición del retenido',r'x_{FA}N_F=x_{RA}N_R+y_{PA}N_P',[r'x_{FA}N_F-y_{PA}N_P=x_{RA}N_R',r'x_{RA}=\frac{x_{FA}N_F-y_{PA}N_P}{N_R}'],'(z*n_f-y_pa*n_p)/n_r','Fracción molar de A en el retenido; requiere un caudal retenido positivo.'),
        calculation('alpha_ab','Separación real',r'\alpha_{A,B}x_{RA}(1-y_{PA})=y_{PA}(1-x_{RA})',[r'\alpha_{A,B}=\frac{y_{PA}(1-x_{RA})}{x_{RA}(1-y_{PA})}'],'y_pa*(1-x_ra)/(x_ra*(1-y_pa))','Separación efectiva entre las dos corrientes, una vez calculadas sus composiciones.'),
        calculation('n_a','Flujo de A permeado',r'y_{PA}=\frac{N_A}{N_P}',[r'y_{PA}N_P=N_A',r'N_A=N_Py_{PA}'],'n_p*y_pa','Cantidad de A recuperada por unidad de tiempo.'),
        calculation('n_b','Flujo de B permeado',r'N_P=N_A+N_B',[r'N_B=N_P-N_A',r'N_B=N_P-N_Py_{PA}=N_P(1-y_{PA})'],'n_p*(1-y_pa)','Cantidad de B que acompaña al componente A en el permeado.'),
        calculation('dp_a','Fuerza impulsora de A',r'\Delta p_A=p_{RA}-p_{PA}',[r'p_{RA}=x_{RA}P_R,\quad p_{PA}=y_{PA}P_P',r'\Delta p_A=x_{RA}P_R-y_{PA}P_P'],'x_ra*p_r-y_pa*p_p','Diferencia de presiones parciales de A que impulsa el transporte.'),
        calculation('dp_b','Fuerza impulsora de B',r'\Delta p_B=p_{RB}-p_{PB}',[r'p_{RB}=(1-x_{RA})P_R,\quad p_{PB}=(1-y_{PA})P_P',r'\Delta p_B=(1-x_{RA})P_R-(1-y_{PA})P_P'],'(1-x_ra)*p_r-(1-y_pa)*p_p','Diferencia de presiones parciales de B; las fracciones binarias suman uno.'),
        calculation('area','Área de membrana por A',r'N_A=\frac{PM_A A_M}{l_M}\Delta p_A',[r'N_A l_M=PM_A A_M\Delta p_A',r'\frac{N_A l_M}{PM_A\Delta p_A}=A_M',r'A_M=\frac{N_A l_M}{PM_A\Delta p_A}'],'n_a*thickness/(pm_a*dp_a)','Superficie necesaria para transportar el flujo de A bajo la fuerza impulsora calculada.'),
        calculation('area_b','Área de membrana por B',r'N_B=\frac{PM_B A_{M,B}}{l_M}\Delta p_B',[r'N_B l_M=PM_B A_{M,B}\Delta p_B',r'A_{M,B}=\frac{N_B l_M}{PM_B\Delta p_B}'],'n_b*thickness/(pm_b*dp_b)','Dimensionamiento por B; la comparación de ambas áreas pertenece al diagnóstico.'),
        calculation('objective','Enriquecimiento neto',r'J=N_A-N_{A,\mathrm{referencia}}',[r'N_A=N_Py_{PA},\quad N_{A,\mathrm{referencia}}=N_Px_{FA}',r'J=N_Py_{PA}-N_Px_{FA}',r'J=N_P(y_{PA}-x_{FA})'],'n_p*(y_pa-z)','Flujo molar adicional de A respecto a una corriente sin separar del mismo caudal.'),
        calculation('recovery','Recuperación de A',r'R_A(N_Fx_{FA})=N_A',[r'R_A=\frac{N_A}{N_Fx_{FA}}',r'R_A=\frac{N_Py_{PA}}{N_Fx_{FA}}'],'n_p*y_pa/(n_f*z)','Fracción del A alimentado que se obtiene en el permeado; no equivale a la pureza.'),
    ]

def render_stage(feed,membrane,stage,cut_symbol=r'\phi',keys=None):
    values=context(feed,membrane,stage)
    # Use the conventional cut symbol only for the presentation of physical permeation.
    for item in stage_calculations():
        if keys is None or item.key in keys:
            if cut_symbol==r'\theta':
                item=Calculation(item.key,item.title,item.original,item.algebra,item.expression.subs(sp.Symbol('phi'),sp.Symbol('theta')),item.interpretation)
            render_calculation(item,values,cut_symbol)

def optimization_calculations(linear=False):
    items=[
        calculation('q','Agrupación del corte y las presiones',r'q=@+r(1-@)',[r'q=@+r-r@',r'q=r+(1-r)@'],'r+(1-r)*phi','Agrupación algebraica adimensional; no es una propiedad adicional de la membrana.'),
        calculation('a','Coeficiente cuadrático',r'(\alpha^{*}_{A,B}-1)qy_{PA}^2-by_{PA}+c=0',[r'a=(\alpha^{*}_{A,B}-1)q'],'(alpha_star-1)*q','Coeficiente del término cuadrático; es adimensional.'),
        calculation('b','Coeficiente lineal',r'ay_{PA}^2-[1+(\alpha^{*}_{A,B}-1)(x_{FA}+q)]y_{PA}+c=0',[r'b=1+(\alpha^{*}_{A,B}-1)(x_{FA}+q)'],'1+(alpha_star-1)*(z+q)','Magnitud del coeficiente lineal negativo.'),
        calculation('c','Término independiente',r'ay_{PA}^2-by_{PA}+\alpha^{*}_{A,B}x_{FA}=0',[r'c=\alpha^{*}_{A,B}x_{FA}'],'alpha_star*z','Término constante cuando alimentación y selectividad permanecen fijas.'),
        calculation('discriminant','Discriminante',r'ay_{PA}^2-by_{PA}+c=0',[r'\Delta=(-b)^2-4ac',r'\Delta=b^2-4ac'],'b**2-4*a*c','Determina si las raíces algebraicas son reales.'),
    ]
    if linear:
        items.append(calculation('y_pa','Composición del permeado',r'-by_{PA}+c=0',[r'by_{PA}=c',r'y_{PA}=c/b'],'c/b','Caso lineal: no se divide entre a cuando a es cero.'))
    else:
        items.append(calculation('y_pa','Composición del permeado',r'ay_{PA}^2-by_{PA}+c=0',[r'y_{PA,\pm}=\frac{b\pm\sqrt{\Delta}}{2a}',r'y_{PA,-}=\frac{b-\sqrt{\Delta}}{2a}\frac{b+\sqrt{\Delta}}{b+\sqrt{\Delta}}',r'y_{PA,-}=\frac{b^2-\Delta}{2a(b+\sqrt{\Delta})}=\frac{4ac}{2a(b+\sqrt{\Delta})}',r'y_{PA}=\frac{2c}{b+\sqrt{\Delta}}'],'2*c/(b+sqrt(discriminant))','Raíz menor racionalizada. La admisibilidad física se revisa en el diagnóstico, no se decide solo por estar entre cero y uno.'))
    items.extend([
        calculation('a_first','Derivada del coeficiente cuadrático',r'a=(\alpha^{*}_{A,B}-1)[r+(1-r)@]',[r'a^{\prime}=(\alpha^{*}_{A,B}-1)\frac{d}{d@}[r+(1-r)@]',r'a^{\prime}=(\alpha^{*}_{A,B}-1)(1-r)'],'(alpha_star-1)*(1-r)','Derivada respecto al corte físico, manteniendo el material y las presiones constantes.'),
        calculation('b_first','Derivada del coeficiente lineal',r'b=1+(\alpha^{*}_{A,B}-1)(x_{FA}+q)',[r'b^{\prime}=(\alpha^{*}_{A,B}-1)q^{\prime}',r'b^{\prime}=(\alpha^{*}_{A,B}-1)(1-r)'],'(alpha_star-1)*(1-r)','La composición inicial es constante durante la derivación.'),
        calculation('y_first','Primera derivada de pureza',r'ay_{PA}^2-by_{PA}+c=0',[r'a^{\prime}y_{PA}^2+2ay_{PA}y_{PA}^{\prime}-b^{\prime}y_{PA}-by_{PA}^{\prime}=0',r'(2ay_{PA}-b)y_{PA}^{\prime}=b^{\prime}y_{PA}-a^{\prime}y_{PA}^2',r'y_{PA}^{\prime}=\frac{a^{\prime}y_{PA}(1-y_{PA})}{2ay_{PA}-b}'],'a_first*y_pa*(1-y_pa)/(2*a*y_pa-b)','Cambio marginal de pureza; se ha usado a′ = b′.'),
        calculation('j_first','Primera derivada del objetivo',r'J=N_F@\,(y_{PA}-x_{FA})',[r'J^{\prime}=N_F[1\cdot(y_{PA}-x_{FA})+@\,y_{PA}^{\prime}]',r'J^{\prime}=N_F[y_{PA}-x_{FA}+@\,y_{PA}^{\prime}]'],'n_f*(y_pa-z+phi*y_first)','Balance marginal entre producir más permeado y perder enriquecimiento. Su signo describe el cambio de J.'),
        calculation('y_second','Segunda derivada de pureza',r'(2ay_{PA}-b)y_{PA}^{\prime}=b^{\prime}y_{PA}-a^{\prime}y_{PA}^2',[r'(2a^{\prime}y_{PA}+2ay_{PA}^{\prime}-b^{\prime})y_{PA}^{\prime}+(2ay_{PA}-b)y_{PA}^{\prime\prime}=b^{\prime}y_{PA}^{\prime}-2a^{\prime}y_{PA}y_{PA}^{\prime}',r'(2ay_{PA}-b)y_{PA}^{\prime\prime}=-2a(y_{PA}^{\prime})^2-2(2a^{\prime}y_{PA}-b^{\prime})y_{PA}^{\prime}',r'y_{PA}^{\prime\prime}=-\frac{2a(y_{PA}^{\prime})^2+2(2a^{\prime}y_{PA}-b^{\prime})y_{PA}^{\prime}}{2ay_{PA}-b}'],'-(2*a*y_first**2+2*(2*a_first*y_pa-b_first)*y_first)/(2*a*y_pa-b)','Curvatura de la composición respecto al corte físico.'),
        calculation('j_second','Segunda derivada del objetivo',r'J^{\prime}=N_F[y_{PA}-x_{FA}+@\,y_{PA}^{\prime}]',[r'J^{\prime\prime}=N_F[y_{PA}^{\prime}+y_{PA}^{\prime}+@\,y_{PA}^{\prime\prime}]',r'J^{\prime\prime}=N_F[2y_{PA}^{\prime}+@\,y_{PA}^{\prime\prime}]'],'n_f*(2*y_first+phi*y_second)','Curvatura del objetivo: para un punto interior estacionario, el signo negativo indica máximo local estricto.'),
    ])
    return items

def render_composition(feed,membrane,stage,cut_symbol=r'\phi',derivatives=False):
    from core.optimization_report import report_values
    data=report_values(feed,membrane,stage.phi)
    values=context(feed,membrane,stage,data)
    for item in optimization_calculations(data['a']==0):
        if not derivatives and item.key in ('a_first','b_first','y_first','y_second','j_first','j_second'):continue
        if cut_symbol==r'\theta':
            item=Calculation(item.key,item.title,item.original,item.algebra,item.expression.subs(sp.Symbol('phi'),sp.Symbol('theta')),item.interpretation)
        render_calculation(item,values,cut_symbol)
