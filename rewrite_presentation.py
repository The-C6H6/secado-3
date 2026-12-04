from pathlib import Path

p=Path('ui/procedure.py')
s=p.read_text(encoding='utf-8').replace('from core.notation import latex','from core.notation import latex\nfrom ui.math_steps import render_stage,render_composition')
start=s.index("    st.markdown('#### Parámetros derivados')")
end=s.index("    with st.expander('Diagnóstico del solucionador numérico'):",start)
s=s[:start]+r'''    t=r'\theta' if conventional else r'\phi'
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
'''+s[end:]
anchor="    with st.expander('Diagnóstico del solucionador numérico'):\n"
s=s.replace(anchor,anchor+'''        if report['accepted']:st.success('Balances, ecuaciones originales y restricciones físicas verificados para este punto.')
        for eq in equations:st.latex(substituted_latex(eq,complete))
        st.caption(f'Diferencia relativa de áreas: {report["area_error"]:.8e}.')
''')
p.write_text(s,encoding='utf-8')

p=Path('ui/optimization_results.py'); s=p.read_text(encoding='utf-8')
s=s.replace('from ui.plots import curves','from ui.plots import curves\nfrom ui.math_steps import render_stage,render_composition')
start=s.index("    st.caption('Método: '")
end=s.index("    st.subheader('Visualización del punto seleccionado')",start)
s=s[:start]+r'''    st.write('El óptimo se obtiene numéricamente: se identifican fronteras del dominio factible, se buscan raíces de J′ y se aplica minimize_scalar acotado en cada intervalo explorado. Se comparan los candidatos con las fronteras y una malla. No se introduce un despeje analítico del corte óptimo.')
    st.latex(r'J^{\prime}=0\quad\text{(candidatos interiores de enriquecimiento neto)}')
    st.latex(fr'\boxed{{\theta_{{\mathrm{{opt}}}}={n(v.theta)}}}')
    if not standard:st.latex(fr'\boxed{{\phi_{{\mathrm{{opt}}}}={n(v.phi)}}}')
    t=r'\theta' if standard else r'\phi'
    render_stage(feed,membrane,v,t,keys=('alpha_star','r','n_p','n_r'))
    render_composition(feed,membrane,v,t,derivatives=True)
    render_stage(feed,membrane,v,t,keys=('x_ra','alpha_ab','n_a','n_b','dp_a','dp_b','area','area_b','objective','recovery'))
    st.caption('Las primas se refieren a '+symbol+'. Los valores conocidos se convierten mediante Pint; el corte óptimo es la entrada numérica de este desarrollo explícito.')
'''+s[end:]
s=s.replace("    st.latex(fr'{n(d[\"gain\"])}\\quad\\mathrm{{frente\\ a}}\\quad {n(d[\"loss\"])}')\n",'')
s=s.replace("with st.expander('Diagnóstico numérico avanzado'):","with st.expander('Diagnóstico del solucionador numérico'):")
anchor="    with st.expander('Diagnóstico del solucionador numérico'):\n"
s=s.replace(anchor,anchor+'''        st.caption('Método: '+optimum.method+'. Tolerancia de posición: '+str(OPTIMIZATION_X_TOL)+'. Tolerancia física: '+str(SolverConfig().tolerance)+'.')
        st.write(f'Estado del optimizador: {optimum.status}. J′={optimum.derivative:.8e}; J″={optimum.second_derivative:.8e}.')
        st.dataframe([{'Raíz':root['root'],'y_PA':root['y_pa'],'x_RA':root['x_ra'],'Admisible':root['physical']} for root in d['roots']],hide_index=True)
        st.write(f'Ganancia marginal: {d["gain"]:.12g}; pérdida marginal: {d["loss"]:.12g}.')
''')
p.write_text(s,encoding='utf-8')
