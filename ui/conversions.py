"""Display conversion factors from the same unit functions used by input handling."""
import streamlit as st
from core.units import convert_flow,convert_pressure,convert_length,convert_permeability,STP_MOLAR_VOLUME
from ui.math_steps import number

UNIT_TEX={'English':r'\frac{\mathrm{lbmol}\,\mathrm{ft}}{\mathrm{ft}^{2}\,\mathrm{h}\,\mathrm{psi}}',
          'Pa-base':r'\frac{\mathrm{cm}^{3}(STP)\,\mathrm{cm}}{\mathrm{cm}^{2}\,\mathrm{s}\,\mathrm{Pa}}',
          'Barrer':r'\mathrm{Barrer}','ft³(STP)/min':r'\frac{\mathrm{ft}^{3}(STP)}{\mathrm{min}}',
          'µm':r'\mathrm{\mu m}'}

def unit_tex(unit):
    return UNIT_TEX.get(unit,r'\mathrm{'+unit+'}')

def render_conversion(symbol,value,source,target,converter,meaning):
    factor=converter(1.,source,target)
    result=converter(value,source,target)
    src,dst=unit_tex(source),unit_tex(target)
    st.markdown('##### '+meaning)
    st.latex(r'Q=q_s u_s=q_t u_t')
    st.latex(r'q_t=\frac{Q}{u_t}=q_s\frac{u_s}{u_t},\qquad u_s=C_{s\to t}u_t\quad\Longrightarrow\quad q_t=q_s C_{s\to t}')
    st.caption('Sustitución de valores conocidos con unidades')
    st.latex(symbol+'=('+number(value)+r'\;'+src+r')\frac{'+number(factor)+r'\;'+dst+r'}{1\;'+src+'}')
    st.caption('Operaciones intermedias: se cancela la unidad de origen y se multiplica por el factor de conversión.')
    st.latex(symbol+'=('+number(value)+r'\times '+number(factor)+r')\;'+dst)
    st.latex(r'\boxed{'+symbol+'='+number(result)+r'\;'+dst+'}')
    st.caption('La magnitud física se conserva; cambia su valor numérico al expresarse en la unidad de cálculo.')

def render():
    s=st.session_state
    st.write('Q representa la magnitud física; q es su valor numérico y u su unidad. Los factores proceden de las mismas conversiones que utiliza el cálculo.')
    try:
        raw=float(s.input_z); divisor=100 if s.composition_unit=='Porcentaje' else 1
        st.markdown('##### Composición de la alimentación')
        st.latex(r'p_A=100x_{FA}\quad\Longrightarrow\quad \frac{p_A}{100}=x_{FA}\quad\Longrightarrow\quad x_{FA}=\frac{p_A}{100}')
        st.latex(r'x_{FA}=\frac{'+number(raw)+'}{'+str(divisor)+'}='+number(raw/divisor))
        st.latex(r'\boxed{x_{FA}='+number(raw/divisor)+'}')
        st.caption('Fracción molar adimensional. Si la entrada ya es una fracción, el factor de conversión es uno.')
        if s.flow_unit=='ft³(STP)/min':
            st.latex(r'\dot V_{STP}=N_F V_{m,STP}\quad\Longrightarrow\quad N_F=\frac{\dot V_{STP}}{V_{m,STP}}')
            st.latex(r'C=\frac{60\;\mathrm{min/h}}{'+number(STP_MOLAR_VOLUME)+r'\;\mathrm{ft^3(STP)/lbmol}}')
            st.caption('El volumen estándar se convierte a moles con el volumen molar convencional declarado de STP, a 0 °C y 1 atm.')
        render_conversion('N_F',float(s.input_flow),s.flow_unit,'lbmol/h',convert_flow,'Caudal de alimentación')
        for key,symbol in [('p_f','P_F'),('p_r','P_R'),('p_p','P_P')]:
            render_conversion(symbol,float(s['input_'+key]),s.pressure_unit,'psia',convert_pressure,'Presión absoluta '+symbol)
        render_conversion('l_M',float(s.input_thickness),s.length_unit,'ft',convert_length,'Espesor selectivo')
        for component in ('a','b'):
            render_conversion('PM_'+component.upper(),float(s['input_pm_'+component]),s['pm_'+component+'_unit'],'English',convert_permeability,'Permeabilidad de '+component.upper())
        st.caption('La temperatura introducida se conserva en °F como información; no se aplica ninguna corrección térmica a la permeabilidad.')
    except (ValueError,OverflowError) as exc:
        st.error('No se puede desarrollar la conversión: '+str(exc))
