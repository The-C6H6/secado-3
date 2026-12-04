"""Progressive derivation; @ denotes the physical cut in the displayed equations."""
import streamlit as st
import plotly.graph_objects as go
import sympy as sp
from core.optimization_report import report_values
from core.cut_expression import NAMES
from core.notation import latex
from ui.plots import curves

def conventional(cut):
    return cut.symbolic==NAMES['n_p']/NAMES['n_f']

def equation(tex,cut):
    st.latex(tex.replace('@',r'\theta' if conventional(cut) else r'\phi'))

def step(title,items,cut):
    st.markdown('#### '+title)
    for prose,tex in items:
        st.write(prose)
        if tex:equation(tex,cut)

def render(feed,membrane,cut,rows):
    standard=conventional(cut)
    axis='theta' if standard else 'phi'
    st.subheader('Optimización del proceso de permeación')
    st.write('El propósito es elegir una operación que combine cantidad de producto y enriquecimiento. El mejor punto depende del criterio elegido y de las restricciones; no existe un óptimo universal.')
    if not standard:
        st.info('El corte elegido no es la fracción permeada. El desarrollo y las derivadas siguientes usan φ; θ conserva la definición introducida y delimita la factibilidad.')
        st.latex(r'\theta='+latex(cut.symbolic))
        st.latex(r'\phi=N_P/N_F')
    step('1. Producción y pureza: el conflicto',[
        ('Con alimentación fija, aumentar la fracción permeada incrementa directamente el caudal de producto.',r'N_P=@\,N_F'),
        ('Para el sistema original, ese aumento reduce la pureza: se retira una mayor proporción de la alimentación y el retenido se empobrece en A. Con selectividad ideal igual a uno no hay separación y la pureza permanece constante.',None),
    ],cut)
    for field,title,caption in [
        ('n_p','Producción de permeado','La pendiente es el flujo de alimentación. Maximizar únicamente la producción favorece el mayor corte permitido.'),
        ('y_pa','Pureza del componente A','La pureza suele favorecer cortes pequeños, que entregan menos producto. Su máximo no coincide con el máximo de caudal en el caso de separación.')]:
        st.plotly_chart(curves(rows,axis,[field],title),width='stretch',key='theory_'+field)
        st.caption(caption)
    st.markdown('#### 2. Nomenclatura y condiciones del modelo')
    st.write('La alimentación, las presiones y las propiedades de la membrana son parámetros fijos. El corte físico es la variable independiente; composiciones, caudales y superficie son resultados dependientes. Se supone mezcla perfecta, mezcla binaria y permeabilidades constantes.')
    entries=[
        ('N_F','Alimentación',feed.n_f,'lbmol/h'),('x_FA','Composición de A en alimentación',feed.z,'fracción molar'),
        ('P_R','Presión del retenido',feed.p_r,'psia'),('P_P','Presión del permeado',feed.p_p,'psia'),
        ('PM_A','Permeabilidad de A',membrane.pm_a,'lbmol·ft/(ft²·h·psi)'),('PM_B','Permeabilidad de B',membrane.pm_b,'lbmol·ft/(ft²·h·psi)'),
        ('l_M','Espesor selectivo',membrane.thickness,'ft'),('α*_A,B','Selectividad ideal',membrane.alpha_star,'adimensional'),('r','Relación de presiones',feed.r,'adimensional'),
    ]
    st.dataframe([dict(Símbolo=s,Significado=d,Valor=f'{v:.12g}',Unidades=u) for s,d,v,u in entries],hide_index=True,width='stretch')
    for tex in [r'N_P,N_R,N_A,N_B:\ \mathrm{flujos\ de\ permeado,\ retenido,\ A\ y\ B}\ [\mathrm{lbmol/h}]',r'x_{RA},y_{PA}:\ \mathrm{fracciones\ molares\ de\ A\ en\ retenido\ y\ permeado}',r'\alpha_{A,B}:\ \mathrm{separacion\ real}\ [1],\quad A_M:\ \mathrm{area}\ [\mathrm{ft^2}]']:
        st.latex(tex)
    st.write('θ es el corte definido por el usuario. En el caso convencional coincide con la fracción de alimentación permeada. Los auxiliares algebraicos y la función objetivo se definen al introducirlos.')

    st.divider()
    st.subheader('3. Deducción de la composición del permeado')
    step('Paso 1 · Balance total',[
        ('La alimentación se reparte entre las dos corrientes de salida.',r'N_F=N_R+N_P'),
        ('La fracción permeada relaciona el producto con la alimentación.',r'@=\frac{N_P}{N_F}\quad\Longrightarrow\quad N_P=@\,N_F'),
        ('Sustituimos el permeado en el balance total.',r'N_F=N_R+@\,N_F'),
        ('Restamos el permeado y factorizamos la alimentación: la fracción restante abandona el módulo como retenido.',r'N_R=N_F-@\,N_F=N_F(1-@)'),
    ],cut)
    step('Paso 2 · Balance del componente A',[
        ('Se conserva el caudal molar de A.',r'x_{FA}N_F=x_{RA}N_R+y_{PA}N_P'),
        ('Sustituimos los dos caudales recién obtenidos.',r'x_{FA}N_F=x_{RA}N_F(1-@)+y_{PA}@\,N_F'),
        ('Dividimos por la alimentación positiva.',r'x_{FA}=x_{RA}(1-@)+y_{PA}@'),
        ('Aislamos la contribución del retenido.',r'x_{FA}-y_{PA}@=x_{RA}(1-@)'),
        ('El despeje elimina una incógnita. Requiere un corte distinto de uno, pues debe existir retenido.',r'\boxed{x_{RA}=\frac{x_{FA}-y_{PA}@}{1-@}}'),
    ],cut)
    step('Paso 3 · Transporte por la membrana',[
        ('La permeabilidad mide la capacidad del material para transportar un componente. Mayor área incrementa el transporte y mayor espesor lo dificulta. La diferencia de presiones parciales es la fuerza impulsora.',r'N_A=\frac{PM_A A_M}{l_M}(x_{RA}P_R-y_{PA}P_P)'),
        ('Para B se aplica la misma ley. x_RB e y_PB son sus fracciones molares en retenido y permeado.',r'N_B=\frac{PM_B A_M}{l_M}(x_{RB}P_R-y_{PB}P_P)'),
        ('En una mezcla binaria, las fracciones de cada corriente suman uno.',r'x_{RB}=1-x_{RA},\qquad y_{PB}=1-y_{PA}'),
        ('Multiplicar caudal total por composición entrega el caudal individual.',r'N_A=N_Py_{PA},\qquad N_B=N_P(1-y_{PA})'),
    ],cut)
    step('Paso 4 · Cociente de transporte',[
        ('Dividimos la ley de A entre la de B, conservando todos los factores antes de cancelar.',r'\frac{N_A}{N_B}=\frac{\frac{PM_A A_M}{l_M}(x_{RA}P_R-y_{PA}P_P)}{\frac{PM_B A_M}{l_M}[(1-x_{RA})P_R-(1-y_{PA})P_P]}'),
        ('Área y espesor son comunes y se cancelan. Definimos la selectividad ideal como cociente de permeabilidades, y dividimos las fuerzas impulsoras por la presión del retenido.',r'\alpha^{*}_{A,B}=\frac{PM_A}{PM_B},\qquad r=\frac{P_P}{P_R}'),
        ('Sustituimos los caudales individuales. El flujo de permeado, positivo, también se cancela.',r'\frac{N_Py_{PA}}{N_P(1-y_{PA})}=\alpha^{*}_{A,B}\frac{x_{RA}-ry_{PA}}{1-x_{RA}-r(1-y_{PA})}'),
        ('Así obtenemos una relación de composiciones independiente del área.',r'\boxed{\frac{y_{PA}}{1-y_{PA}}=\alpha^{*}_{A,B}\frac{x_{RA}-ry_{PA}}{1-x_{RA}-r(1-y_{PA})}}'),
        ('Las permeabilidades absolutas y el área siguen siendo necesarias para dimensionar el módulo. Este cociente, combinado con la definición de separación real, equivale a las ecuaciones de selectividad del sistema 4×4.',r'\alpha_{A,B}=\frac{y_{PA}(1-x_{RA})}{x_{RA}(1-y_{PA})}'),
    ],cut)
    step('Paso 5 · Sustitución del balance',[
        ('Eliminamos la composición del retenido usando el balance de A.',r'\frac{y_{PA}}{1-y_{PA}}=\alpha^{*}_{A,B}\frac{\frac{x_{FA}-y_{PA}@}{1-@}-ry_{PA}}{1-\frac{x_{FA}-y_{PA}@}{1-@}-r(1-y_{PA})}'),
        ('Multiplicamos numerador y denominador por la fracción retenida, no nula.',r'\frac{y_{PA}}{1-y_{PA}}=\alpha^{*}_{A,B}\frac{x_{FA}-y_{PA}@-ry_{PA}(1-@)}{(1-@)-x_{FA}+y_{PA}@-r(1-y_{PA})(1-@)}'),
        ('Distribuimos productos y agrupamos los términos con la composición del permeado.',r'\frac{y_{PA}}{1-y_{PA}}=\alpha^{*}_{A,B}\frac{x_{FA}-y_{PA}[@+r(1-@)]}{(1-r)(1-@)-x_{FA}+y_{PA}[@+r(1-@)]}'),
    ],cut)
    step('Paso 6 · Agrupación algebraica q',[
        ('q es un auxiliar adimensional que abrevia un grupo repetido; no es una nueva propiedad física del material.',r'q=@+r(1-@)=@+r-r@=r+(1-r)@'),
        ('La agrupación complementaria simplifica el denominador.',r'1-q=(1-r)(1-@)'),
        ('Reescribimos la relación usando el auxiliar.',r'\frac{y_{PA}}{1-y_{PA}}=\alpha^{*}_{A,B}\frac{x_{FA}-qy_{PA}}{1-q-x_{FA}+qy_{PA}}'),
    ],cut)
    step('Paso 7 · Obtención de la cuadrática',[
        ('Multiplicamos en cruz. Las soluciones se comprobarán después en las ecuaciones originales para excluir denominadores nulos.',r'y_{PA}(1-q-x_{FA}+qy_{PA})=\alpha^{*}_{A,B}(1-y_{PA})(x_{FA}-qy_{PA})'),
        ('Desarrollamos ambos miembros sin omitir los términos de segundo grado.',r'y_{PA}-qy_{PA}-x_{FA}y_{PA}+qy_{PA}^{2}=\alpha^{*}_{A,B}[x_{FA}-qy_{PA}-x_{FA}y_{PA}+qy_{PA}^{2}]'),
        ('Restamos el miembro izquierdo al derecho y agrupamos por potencias de la composición.',r'(\alpha^{*}_{A,B}-1)qy_{PA}^{2}-[1+(\alpha^{*}_{A,B}-1)(x_{FA}+q)]y_{PA}+\alpha^{*}_{A,B}x_{FA}=0'),
        ('Definimos a como coeficiente cuadrático, b como magnitud del coeficiente lineal negativo y c como término independiente. Los tres son adimensionales.',r'a=(\alpha^{*}_{A,B}-1)q,\quad b=1+(\alpha^{*}_{A,B}-1)(x_{FA}+q),\quad c=\alpha^{*}_{A,B}x_{FA}'),
        ('La incógnita de esta ecuación es la composición del permeado; sus coeficientes cambian con la operación.',r'\boxed{ay_{PA}^{2}-by_{PA}+c=0}'),
    ],cut)
    step('Paso 8 · Raíces y selección física',[
        ('Para coeficiente cuadrático no nulo aplicamos la fórmula general. Δ es el discriminante adimensional.',r'\Delta=b^2-4ac,\qquad y_{PA,\pm}=\frac{b\pm\sqrt{\Delta}}{2a}'),
        ('En el caso de Seader la raíz menor es la física. Racionalizamos para evitar restar números próximos.',r'\frac{b-\sqrt{\Delta}}{2a}\frac{b+\sqrt{\Delta}}{b+\sqrt{\Delta}}=\frac{b^2-\Delta}{2a(b+\sqrt{\Delta})}'),
        ('Sustituimos el discriminante y cancelamos el factor común.',r'\frac{4ac}{2a(b+\sqrt{\Delta})}=\boxed{\frac{2c}{b+\sqrt{\Delta}}}'),
        ('Si a es cero, la ecuación es lineal y no se divide entre a. Con selectividad ideal uno no hay enriquecimiento ni máximo único de J.',r'a=0\Longrightarrow y_{PA}=c/b;\qquad \alpha^{*}_{A,B}=1\Longrightarrow y_{PA}=x_{RA}=x_{FA}'),
        ('Una raíz entre cero y uno no basta: se exigen retenido válido, balances, flujos positivos, fuerzas impulsoras positivas y concordancia con las ecuaciones originales. La sección numérica evalúa ambas raíces.',None),
    ],cut)
    st.divider()
    st.subheader('4. Construcción de la función objetivo')
    step('Comparación a igual caudal',[
        ('El caudal de A recuperado contiene tanto el A que ya llevaba la alimentación como su enriquecimiento.',r'N_A=N_Py_{PA}'),
        ('Definimos una corriente hipotética sin separación, del mismo caudal de permeado. Usar el mismo caudal a ambos lados permite aislar el efecto de enriquecer.',r'N_{A,\mathrm{referencia}}=N_Px_{FA}'),
        ('J mide la diferencia entre ambas corrientes: es un flujo molar de enriquecimiento neto.',r'J=N_A-N_{A,\mathrm{referencia}}=N_Py_{PA}-N_Px_{FA}=N_P(y_{PA}-x_{FA})'),
        ('Este criterio fue propuesto para el proyecto; no es una ecuación original de Seader. Tiene unidades de lbmol/h: no representa eficiencia energética, fracción molar, flujo por área ni beneficio económico.',None),
        ('Sustituimos el caudal de permeado. La pureza depende del corte mediante la cuadrática, por lo que no puede tratarse como constante.',r'J(@)=N_F@\,[y_{PA}(@)-x_{FA}]'),
        ('Insertamos la solución racionalizada, con los coeficientes dependientes del corte.',r'J(@)=N_F@\left[\frac{2c}{b+\sqrt{b^2-4ac}}-x_{FA}\right]'),
        ('En el extremo sin permeado no existe producción. Cuando todo permea, el producto tiende a la composición original y desaparece el enriquecimiento. Son límites, no operaciones con dos corrientes positivas.',r'J(0)=0,\qquad\lim_{@\to1^-}J(@)=0'),
    ],cut)
    st.plotly_chart(curves(rows,axis,['objective'],'Enriquecimiento neto en el dominio físico',reference=0),width='stretch',key='theory_objective')
    st.caption('La curva cubre el interior del dominio físico. El óptimo permitido se busca dentro de las restricciones seleccionadas, que pueden excluir su máximo interior.')
    example_cut=st.slider('Corte del ejemplo de enriquecimiento ('+('θ' if standard else 'φ')+')',.001,.999,.1,.001,key='objective_example')
    example=report_values(feed,membrane,example_cut); v=example['stage']
    from ui.math_steps import calculation,render_calculation,render_stage,context
    values=context(feed,membrane,v,example)
    reference=calculation('reference','Flujo de referencia',r'x_{FA}=N_{A,\mathrm{referencia}}/N_P',
        [r'x_{FA}N_P=N_{A,\mathrm{referencia}}',r'N_{A,\mathrm{referencia}}=N_Px_{FA}'],
        'n_p*z','Caudal de A en una corriente del mismo flujo total que el permeado, conservando la composición de alimentación.')
    render_calculation(reference,values)
    render_stage(feed,membrane,v,r'\theta' if standard else r'\phi',keys=('n_a','objective'))
    bars=go.Figure(go.Bar(x=['Sin enriquecimiento','Con enriquecimiento','Diferencia J'],y=[example['reference'],v.n_a,v.objective],marker_color=['#475569','#126B73','#B45309'],name='Flujo molar de A'))
    bars.update_layout(title='Comparación de A a igual caudal de corriente',yaxis_title='Flujo molar [lbmol/h]',xaxis_title='Corriente o diferencia',showlegend=True)
    st.plotly_chart(bars,width='stretch',key='objective_bars')
    st.caption('La tercera barra es la diferencia de las dos primeras; no es una corriente adicional ni materia creada. Cambia el corte para recalcular este ejemplo.')
    st.divider()
    st.subheader('5. Derivadas y condiciones de máximo')
    step('Primera derivada · Regla del producto',[
        ('Durante la derivación permanecen constantes alimentación, composición inicial, presiones, permeabilidades y espesor. u y v son auxiliares de la regla del producto, no nuevas variables del proceso.',r'u=@,\quad v=y_{PA}(@)-x_{FA},\qquad (uv)^{\prime}=u^{\prime}v+uv^{\prime}'),
        ('La derivada de u es uno y la de v es la derivada de la pureza.',r'J^{\prime}=N_F[1\cdot(y_{PA}-x_{FA})+@\,y_{PA}^{\prime}]'),
        ('El primer término premia producir más permeado enriquecido; el segundo recoge la pérdida de pureza al aumentar el corte.',r'\boxed{J^{\prime}=N_F[y_{PA}-x_{FA}+@\,y_{PA}^{\prime}]}'),
    ],cut)
    step('Derivada de la pureza · Diferenciación implícita',[
        ('Las primas denotan derivadas respecto al corte físico mostrado. a y b varían con él, mientras que c permanece constante.',r'q^{\prime}=1-r,\quad a^{\prime}=b^{\prime}=(\alpha^{*}_{A,B}-1)(1-r),\quad c^{\prime}=0'),
        ('Derivamos cada producto de la cuadrática, incluyendo la dependencia de la composición.',r'a^{\prime}y_{PA}^2+2ay_{PA}y_{PA}^{\prime}-b^{\prime}y_{PA}-by_{PA}^{\prime}=0'),
        ('Agrupamos los términos con la derivada de la pureza.',r'(2ay_{PA}-b)y_{PA}^{\prime}=b^{\prime}y_{PA}-a^{\prime}y_{PA}^2'),
        ('Despejamos y usamos la igualdad de las derivadas de a y b.',r'\boxed{y_{PA}^{\prime}=\frac{(\alpha^{*}_{A,B}-1)(1-r)y_{PA}(1-y_{PA})}{2ay_{PA}-b}}'),
        ('Sustituimos la derivada de la composición en la del objetivo.',r'J^{\prime}=N_F\left[y_{PA}-x_{FA}+@\frac{(\alpha^{*}_{A,B}-1)(1-r)y_{PA}(1-y_{PA})}{2ay_{PA}-b}\right]'),
    ],cut)
    step('Segunda derivada · Curvatura',[
        ('Derivamos de nuevo la primera derivada del objetivo usando la regla del producto.',r'J^{\prime\prime}=N_F[y_{PA}^{\prime}+y_{PA}^{\prime}+@\,y_{PA}^{\prime\prime}]=N_F[2y_{PA}^{\prime}+@\,y_{PA}^{\prime\prime}]'),
        ('Como a y b son lineales en el corte, sus segundas derivadas son cero. Derivamos la ecuación implícita anterior sin omitir productos.',r'2a^{\prime}y_{PA}y_{PA}^{\prime}+2a^{\prime}y_{PA}y_{PA}^{\prime}+2a(y_{PA}^{\prime})^2+2ay_{PA}y_{PA}^{\prime\prime}-2b^{\prime}y_{PA}^{\prime}-by_{PA}^{\prime\prime}=0'),
        ('Agrupamos los términos con la segunda derivada.',r'(2ay_{PA}-b)y_{PA}^{\prime\prime}+2a(y_{PA}^{\prime})^2+2(2a^{\prime}y_{PA}-b^{\prime})y_{PA}^{\prime}=0'),
        ('Finalmente despejamos la curvatura de la pureza.',r'\boxed{y_{PA}^{\prime\prime}=-\frac{2a(y_{PA}^{\prime})^2+2(2a^{\prime}y_{PA}-b^{\prime})y_{PA}^{\prime}}{2ay_{PA}-b}}'),
    ],cut)
    step('Condición de estacionariedad y comparación de candidatos',[
        ('Un máximo interior diferenciable de J debe tener derivada nula. Como la alimentación es positiva, podemos dividir entre ella.',r'J^{\prime}=0\Longrightarrow N_F[y_{PA}-x_{FA}+@\,y_{PA}^{\prime}]=0\Longrightarrow y_{PA}-x_{FA}+@\,y_{PA}^{\prime}=0'),
        ('La condición queda explícita al sustituir la derivada de pureza.',r'y_{PA}-x_{FA}+@\frac{(\alpha^{*}_{A,B}-1)(1-r)y_{PA}(1-y_{PA})}{2ay_{PA}-b}=0'),
        ('SciPy busca puntos estacionarios, compara fronteras factibles y realiza optimización acotada. Una segunda derivada negativa confirma un máximo local estricto interior; la comparación de candidatos decide el mejor punto encontrado en el dominio permitido.',r'J^{\prime}(@_{\mathrm{opt}})=0,\qquad J^{\prime\prime}(@_{\mathrm{opt}})<0'),
        ('Las condiciones de estacionariedad no se imponen a máximos de frontera ni a otros criterios. Para cortes arbitrarios, la búsqueda por muestreo no garantiza descubrir todas las regiones factibles.',None),
    ],cut)
    if not standard:
        step('Cortes personalizados · Dominio y regla de la cadena',[
            ('El motor conserva φ como variable de búsqueda y evalúa el corte editable sobre cada solución física. No necesita invertir globalmente la transformación entre θ y φ.',None),
            ('Solo en una rama diferenciable e invertible se puede cambiar la variable de derivación mediante la regla de la cadena.',r'\frac{dJ}{d\theta}=\frac{dJ}{d\phi}\frac{d\phi}{d\theta}'),
            ('Si la expresión no tiene inversa explícita, se exploran numéricamente las ramas y las fronteras del corte, comprobando el sistema físico equivalente al 4×4 y los denominadores originales. Las derivadas mostradas siguen siendo respecto a φ.',None),
        ],cut)
