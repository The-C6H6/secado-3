from dataclasses import dataclass, replace
import numpy as np
from scipy.optimize import minimize_scalar
from core.models import StageResult, finite
from core.cut_expression import CutSpec, NAMES
from core.solver import cut_value, find_roots, PHI_EPS, ensure_determining
from core.membrane import solve_at_phi
from core.equations import symbolic_model

OPTIMIZATION_X_TOL=1e-13

@dataclass(frozen=True)
class OptimizationResult:
    stage: StageResult
    status: str
    derivative: float
    second_derivative: float
    candidates: tuple
    grid_max: float
    method: str = 'fronteras, malla, brentq de J′ y minimize_scalar acotado'

def derivatives(feed,membrane,phi):
    _,first,second=symbolic_model()['functions'](phi,feed.z,membrane.alpha_star,feed.r,feed.n_f)
    return float(first),float(second)

def optimize_stage(feed,membrane,cut_spec=CutSpec(),domain=(.1,.9),strategy='enrichment',minimum_flow=0,minimum_purity=0):
    ensure_determining(feed,membrane,cut_spec)
    lo,hi=(finite(v,'rango') for v in domain)
    if lo>=hi or minimum_flow<0 or not 0<=minimum_purity<1:
        raise ValueError('Restricciones de optimización inválidas.')
    standard=cut_spec.symbolic==NAMES['n_p']/NAMES['n_f']
    if standard and not 0<lo<hi<1:
        raise ValueError('El rango de corte físico debe quedar dentro de (0,1).')
    def theta(p):
        return cut_value(cut_spec,solve_at_phi(feed,membrane,p))
    bounds=[lo,hi] if standard else [PHI_EPS,1-PHI_EPS]+find_roots(lambda p:theta(p)-lo)+find_roots(lambda p:theta(p)-hi)
    if minimum_flow>0:
        bounds.append(minimum_flow/feed.n_f)
    if minimum_purity>0:
        bounds+=find_roots(lambda p:solve_at_phi(feed,membrane,p).y_pa-minimum_purity)
    bounds=sorted(set(p for p in bounds if PHI_EPS<=p<=1-PHI_EPS))
    def feasible(p):
        try:
            st=solve_at_phi(feed,membrane,p)
            return lo-1e-9<=theta(p)<=hi+1e-9 and st.n_p>=minimum_flow-1e-8 and st.y_pa>=minimum_purity-1e-10
        except ValueError:
            return False
    if strategy not in ('enrichment','purity','flow'):
        raise ValueError('Estrategia desconocida.')
    def score(p):
        v=solve_at_phi(feed,membrane,p)
        return {'enrichment':v.objective,'purity':v.y_pa,'flow':v.n_p}[strategy]
    candidates=[p for p in bounds if feasible(p)]
    sampled=[]
    for a,b in zip(bounds,bounds[1:]):
        if not feasible((a+b)/2):
            continue
        sampled.extend(p for p in np.linspace(a,b,101) if feasible(p))
        opt=minimize_scalar(lambda p:-score(p),bounds=(a,b),method='bounded',options={'xatol':OPTIMIZATION_X_TOL})
        if opt.success and feasible(opt.x):
            candidates.append(float(opt.x))
        if strategy=='enrichment' and membrane.alpha_star>1:
            candidates+=find_roots(lambda p:derivatives(feed,membrane,p)[0],a,b)
    candidates=[p for p in candidates if feasible(p)]
    if not candidates and not sampled:
        raise ValueError('No hay intervalo factible bajo las restricciones seleccionadas.')
    best=max(candidates+sampled,key=score)
    if strategy=='enrichment' and membrane.alpha_star>1:
        # Objective roundoff can make a bounded minimizer appear marginally better
        # than an independently bracketed stationary point. Prefer stationarity
        # only among numerically indistinguishable scores.
        tied=[p for p in candidates if score(p)>=score(best)-1e-12*max(1,abs(score(best)))]
        if tied:
            best=min(tied,key=lambda p:abs(derivatives(feed,membrane,p)[0]))
    stage=replace(solve_at_phi(feed,membrane,best),theta=theta(best))
    first,second=derivatives(feed,membrane,best)
    status='sin óptimo único' if membrane.alpha_star==1 and strategy!='flow' else ('máximo en frontera' if any(abs(best-b)<1e-7 for b in bounds) else 'máximo interior')
    if not standard:
        status+='; dominio explorado por muestreo, sin garantía exhaustiva'
    return OptimizationResult(stage,status,first,second,tuple((float(p),float(score(p))) for p in sorted(set(candidates))),max((score(p) for p in sampled),default=score(best)))
