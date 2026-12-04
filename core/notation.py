import sympy as sp

LATEX={
    'n_f':r'N_F','n_p':r'N_P','n_r':r'N_R','n_a':r'N_A','n_b':r'N_B',
    'z':r'x_{FA}','x_ra':r'x_{RA}','y_pa':r'y_{PA}',
    'alpha_ab':r'\alpha_{A,B}','alpha_star':r'\alpha^{*}_{A,B}',
    'pm_a':r'PM_A','pm_b':r'PM_B','p_f':r'P_F','p_r':r'P_R','p_p':r'P_P',
    'area':r'A_M','area_b':r'A_{M,B}','thickness':r'l_M',
    'r':'r','theta':r'\theta','phi':r'\phi','dp_a':r'\Delta p_A','dp_b':r'\Delta p_B',
}
TEXT={k:v.replace('\\alpha^{*}_{A,B}','α*_A,B').replace('\\alpha_{A,B}','α_A,B')
      .replace('\\theta','θ').replace('\\phi','φ').replace('\\Delta','Δ')
      .replace('{','').replace('}','') for k,v in LATEX.items()}
LATEX.update({'s':LATEX['alpha_star'],'N_F':LATEX['n_f']})

def latex(expression):
    return sp.latex(expression,symbol_names={s:LATEX.get(str(s),str(s)) for s in expression.free_symbols})
