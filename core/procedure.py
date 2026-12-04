"""Physical equations and diagnostics for reports; the existing solvers own solutions."""
from dataclasses import asdict
import numpy as np
import sympy as sp
from core.cut_expression import NAMES
from core.notation import LATEX,latex
from core.solver import residuals

SYMBOLS={k:NAMES.get(k,sp.Symbol(k,real=True)) for k in LATEX}

def physical_equations(cut):
    s=SYMBOLS
    x,y,a=s['x_ra'],s['y_pa'],s['alpha_ab']
    nf,np_,nr=s['n_f'],s['n_p'],s['n_r']
    cut_expression=cut.symbolic.xreplace({s['n_r']:nf-np_,s['n_a']:np_*y,s['n_b']:np_*(1-y)})
    return (
        sp.Eq(s['theta'],cut_expression,evaluate=False),
        sp.Eq(a,y*(1-x)/(x*(1-y)),evaluate=False),
        sp.Eq(a,s['alpha_star']*(x*(a-1)+1-s['r']*a)/(x*(a-1)+1-s['r']),evaluate=False),
        sp.Eq(s['z']*nf,x*(nf-np_)+y*np_,evaluate=False),
    )

def substitutions(feed,membrane,stage):
    known={**asdict(feed),**asdict(membrane),'alpha_star':membrane.alpha_star,'r':feed.r,'theta':stage.theta}
    complete={**known,**asdict(stage)}
    return ({SYMBOLS[k]:sp.Float(v,16) for k,v in values.items() if k in SYMBOLS}
            for values in (known,complete))

def substituted_latex(expression,values):
    # Replace printed symbols rather than evaluating operations, preserving the numerical working.
    names={s:('('+sp.latex(sp.Float(f'{float(values[s]):.12g}',12))+')') if s in values else LATEX.get(str(s),str(s))
           for s in expression.free_symbols}
    return sp.latex(expression,symbol_names=names)

def diagnostics(feed,membrane,cut,stage,tolerance):
    known,complete=substitutions(feed,membrane,stage)
    equations=physical_equations(cut)
    physical=[float((eq.lhs-eq.rhs).subs(complete)) for eq in equations]
    try:
        normalized=residuals([stage.x_ra,stage.y_pa,stage.alpha_ab,stage.phi],feed,membrane,cut,stage.theta)
    except ValueError:
        normalized=np.full(4,np.inf)
    # Evaluate the original AST guards even if symbolic cancellation removed a denominator.
    try:
        cut_ok=abs(cut.evaluate(asdict(stage))-stage.theta)<=tolerance
    except ValueError:
        cut_ok=False
    x,y,a=stage.x_ra,stage.y_pa,stage.alpha_ab
    denominators_ok=abs(x*(1-y))>0 and abs(x*(a-1)+1-feed.r)>=1e-14
    area_error=abs(stage.area-stage.area_b)/max(stage.area,stage.area_b)
    checks={
        'Denominadores originales y definición de corte':cut_ok and denominators_ok,
        'Fracciones molares y fracción permeada interiores':all(0<v<1 for v in (x,y,stage.phi)),
        'Flujos, fuerzas impulsoras y áreas positivos':min(stage.n_p,stage.n_r,stage.dp_a,stage.dp_b,stage.area,stage.area_b)>0,
        'Orden físico de composiciones':x<=feed.z+1e-10<=y+2e-10,
        'Balance total':abs(feed.n_f-stage.n_p-stage.n_r)/feed.n_f<=tolerance,
        'Ecuaciones físicas originales':max(abs(physical[0]),abs(physical[1])/max(1,membrane.alpha_star),abs(physical[2])/max(1,membrane.alpha_star),abs(physical[3])/feed.n_f)<=tolerance,
        'Concordancia de áreas A/B':area_error<=1e-7,
    }
    return dict(physical=physical,normalized=normalized,norm=float(np.max(np.abs(normalized))),
                checks=checks,accepted=all(checks.values()) and max(abs(normalized))<=tolerance,area_error=area_error)
