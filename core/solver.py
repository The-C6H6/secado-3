from dataclasses import asdict, replace
import numpy as np
import sympy as sp
from scipy.optimize import brentq, minimize_scalar, least_squares
from core.models import SolverConfig, finite
from core.cut_expression import NAMES
from core.membrane import solve_at_phi

PHI_EPS=1e-9

def cut_value(cut,stage):
    return cut.evaluate(asdict(stage))

def make_grid(lo,hi,step,extremes=False,limit=2000):
    lo,hi,step=(finite(v,n) for v,n in zip((lo,hi,step),('mínimo','máximo','paso')))
    if hi<lo or step<=0 or not 1<=limit<=2000:
        raise ValueError('Rango inválido: máximo ≥ mínimo, paso positivo y límite ≤ 2000.')
    count=int(np.floor((hi-lo)/step+1e-10))+1
    if count+int(extremes)*2>limit:
        raise ValueError('La malla supera el límite de puntos.')
    values=list(lo+step*np.arange(count))
    if abs(values[-1]-hi)>1e-12:
        values.append(hi)
    if extremes:
        values.extend([.01,.99])
    result=sorted(set(round(float(v),14) for v in values))
    if len(result)>limit:
        raise ValueError('La malla supera el máximo de puntos.')
    return result

def find_roots(function,lo=PHI_EPS,hi=1-PHI_EPS,config=SolverConfig()):
    """Finite sign/tangency search; does not guarantee exhaustive arbitrary roots."""
    grid=np.linspace(lo,hi,config.grid_points)
    def safe(p):
        try:
            v=float(function(float(p)))
            return v if np.isfinite(v) else np.nan
        except (ValueError,ZeroDivisionError,OverflowError):
            return np.nan
    ys=[safe(p) for p in grid]
    roots=[]
    for i,(p,y) in enumerate(zip(grid,ys)):
        if np.isfinite(y) and abs(y)<=1e-11:
            roots.append(float(p))
        if i and np.isfinite(y) and np.isfinite(ys[i-1]) and y*ys[i-1]<0:
            try:
                roots.append(brentq(function,grid[i-1],p,xtol=1e-13,maxiter=config.max_evaluations))
            except (ValueError,RuntimeError,OverflowError):
                pass
        if 0<i<len(grid)-1 and np.isfinite(y) and abs(y)<abs(ys[i-1]) and abs(y)<abs(ys[i+1]):
            opt=minimize_scalar(lambda p:abs(safe(p)),bounds=(grid[i-1],grid[i+1]),method='bounded',options={'xatol':1e-14,'maxiter':config.max_evaluations})
            if opt.success and abs(safe(opt.x))<=1e-10:
                roots.append(float(opt.x))
    unique=[]
    for p in sorted(roots):
        if abs(safe(p))<=config.tolerance and (not unique or abs(p-unique[-1])>1e-7):
            unique.append(p)
    return unique

def ensure_determining(feed,membrane,cut_spec):
    """Reject algebraic constants after eliminating fixed inputs and balances."""
    p,y=sp.symbols('physical_phi physical_y')
    nf=sp.Rational(str(feed.n_f)); z=sp.Rational(str(feed.z))
    x=(z-p*y)/(1-p)
    alpha=sp.Rational(str(membrane.alpha_star)) if feed.r==0 else y*(1-x)/(x*(1-y))
    reduced=sp.cancel(cut_spec.symbolic.xreplace({NAMES['n_f']:nf,NAMES['z']:z,NAMES['n_p']:nf*p,NAMES['n_r']:nf*(1-p),NAMES['n_a']:nf*p*y,NAMES['n_b']:nf*p*(1-y),NAMES['x_ra']:x,NAMES['y_pa']:y,NAMES['alpha_ab']:alpha}))
    if membrane.alpha_star==1:
        reduced=sp.cancel(reduced.subs({y:z,NAMES['alpha_ab']:1}))
    if not reduced.free_symbols:
        raise ValueError('Corte degenerado tras sustituir los balances; no determina φ.')

def solve_at_theta(feed,membrane,cut_spec,theta,config=SolverConfig()):
    theta=finite(theta,'θ')
    ensure_determining(feed,membrane,cut_spec)
    if cut_spec.symbolic==NAMES['n_p']/NAMES['n_f']:
        if not 0<theta<1:
            return []
        stage=solve_at_phi(feed,membrane,theta)
        try:
            cut_value(cut_spec,stage)
        except ValueError:
            return []
        return [stage]
    def equation(phi):
        return cut_value(cut_spec,solve_at_phi(feed,membrane,phi))-theta
    return [replace(solve_at_phi(feed,membrane,p),theta=theta,method='búsqueda escalar por ramas') for p in find_roots(equation,config=config)]

def residuals(values,feed,membrane,cut,theta):
    x,y,alpha,phi=values
    n_p=feed.n_f*phi
    vals=dict(x_ra=x,y_pa=y,alpha_ab=alpha,n_p=n_p,n_r=feed.n_f*(1-phi),n_f=feed.n_f,n_a=y*n_p,n_b=(1-y)*n_p,z=feed.z)
    scale=max(1,membrane.alpha_star)
    return np.array([theta-cut.evaluate(vals),(alpha*x*(1-y)-y*(1-x))/scale,(alpha*(x*(alpha-1)+1-feed.r)-membrane.alpha_star*(x*(alpha-1)+1-feed.r*alpha))/scale**2,feed.z-x*(1-phi)-y*phi])

def solve_4x4(feed,membrane,cut_spec,theta,initial_guess=None,config=SolverConfig()):
    results=[]
    for seed in solve_at_theta(feed,membrane,cut_spec,theta,config):
        guess=initial_guess if initial_guess is not None else [seed.x_ra,seed.y_pa,seed.alpha_ab,seed.phi]
        opt=least_squares(residuals,guess,args=(feed,membrane,cut_spec,theta),bounds=([1e-12,1e-12,1e-10,1e-12],[1-1e-12,1-1e-12,max(2,membrane.alpha_star*2),1-1e-12]),xtol=1e-12,ftol=1e-12,gtol=1e-12,max_nfev=config.max_evaluations)
        norm=float(np.max(np.abs(opt.fun)))
        if not opt.success or norm>config.tolerance:
            raise ValueError('El sistema 4×4 no convergió con residuos aceptables.')
        physical=solve_at_phi(feed,membrane,float(opt.x[3]))
        if max(abs(physical.x_ra-opt.x[0]),abs(physical.y_pa-opt.x[1]),abs(physical.alpha_ab-opt.x[2])/max(1,membrane.alpha_star))>config.tolerance:
            raise ValueError('El sistema 4×4 no coincide con la raíz física.')
        results.append(replace(physical,theta=theta,residual=max(norm,physical.residual),evaluations=opt.nfev,method='least_squares 4×4'))
    return results

def sweep(feed,membrane,cut_spec,theta_values,method='explicit',config=SolverConfig()):
    rows=[]
    solver=solve_4x4 if method=='4x4' else solve_at_theta
    for theta in theta_values:
        try:
            solutions=solver(feed,membrane,cut_spec,float(theta),config=config)
            rows.extend(dict(asdict(v),branch=i+1) for i,v in enumerate(solutions))
            if not solutions:
                rows.append(dict(theta=theta,status='no factible',branch=None))
        except ValueError as exc:
            rows.append(dict(theta=theta,status=str(exc),branch=None))
    return rows
