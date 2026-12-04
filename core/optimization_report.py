"""Numerical report data derived from the shared symbolic model and physical solver."""
from dataclasses import asdict
from math import sqrt,isfinite
import numpy as np
from core.equations import symbolic_model
from core.membrane import solve_at_phi
from core.optimization import derivatives
from core.procedure import diagnostics
from core.cut_expression import CutSpec

def report_values(feed,membrane,phi):
    stage=solve_at_phi(feed,membrane,phi)
    names=('q','a','b','c','discriminant','y_first','y_second','a_first','b_first')
    values=symbolic_model()['report_functions'](phi,feed.z,membrane.alpha_star,feed.r,feed.n_f)
    data=dict(zip(names,map(float,values)))
    a,b,c,delta=(data[k] for k in ('a','b','c','discriminant'))
    roots=[('lineal',c/b)] if a==0 else [('− (racionalizada)',stage.y_pa),('+',(b+sqrt(max(0,delta)))/(2*a))]
    checked=[]
    for label,y in roots:
        x=(feed.z-y*phi)/(1-phi)
        dp_a=x*feed.p_r-y*feed.p_p
        dp_b=(1-x)*feed.p_r-(1-y)*feed.p_p
        ratio_error=abs(y*dp_b-membrane.alpha_star*(1-y)*dp_a)/feed.p_r
        physical=all(isfinite(v) for v in (x,y,dp_a,dp_b)) and 0<x<1 and 0<y<1 and min(dp_a,dp_b)>0 and ratio_error<1e-8
        checked.append(dict(root=label,y_pa=y,x_ra=x,dp_a=dp_a,dp_b=dp_b,physical=physical))
    first,second=derivatives(feed,membrane,phi)
    data.update(stage=stage,roots=checked,reference=stage.n_p*feed.z,j_first=first,j_second=second,
                gain=stage.y_pa-feed.z,loss=-phi*data['y_first'],
                validation=diagnostics(feed,membrane,CutSpec(),stage,1e-8))
    return data

def report_curve(feed,membrane,count=101):
    rows=[]
    for p in np.linspace(.001,.999,count):
        stage=solve_at_phi(feed,membrane,float(p))
        first,second=derivatives(feed,membrane,p)
        y_first=float(symbolic_model()['report_functions'](p,feed.z,membrane.alpha_star,feed.r,feed.n_f)[5])
        rows.append(dict(asdict(stage),reference=stage.n_p*feed.z,derivative=first,second=second,
                         gain=stage.y_pa-feed.z,loss=-p*y_first))
    return rows
