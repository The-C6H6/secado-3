from pathlib import Path

p=Path('ui/resolution.py')
s=p.read_text(encoding='utf-8')
start=s.index("    with st.expander('Conversión de permeabilidad paso a paso'):")
end=s.index("    st.subheader('Definición del corte')",start)
s=s[:start]+"    with st.expander('Conversiones de unidades paso a paso'):\n        from ui.conversions import render as conversion_report\n        conversion_report()\n"+s[end:]
p.write_text(s,encoding='utf-8')
p=Path('ui/optimization_theory.py')
s=p.read_text(encoding='utf-8')
start=s.index('    n=lambda value:')
end=s.index('    bars=go.Figure',start)
s=s[:start]+'''    from ui.math_steps import calculation,render_calculation,render_stage,context
    values=context(feed,membrane,v,example)
    reference=calculation('reference','Flujo de referencia',r'x_{FA}=N_{A,\\mathrm{referencia}}/N_P',
        [r'x_{FA}N_P=N_{A,\\mathrm{referencia}}',r'N_{A,\\mathrm{referencia}}=N_Px_{FA}'],
        'n_p*z','Caudal de A en una corriente del mismo flujo total que el permeado, conservando la composición de alimentación.')
    render_calculation(reference,values)
    render_stage(feed,membrane,v,r'\\theta' if standard else r'\\phi',keys=('n_a','objective'))
'''+s[end:]
p.write_text(s,encoding='utf-8')
p=Path('tests/test_app.py')
s=p.read_text(encoding='utf-8').replace('Diagnóstico numérico avanzado','Diagnóstico del solucionador numérico')
p.write_text(s,encoding='utf-8')
