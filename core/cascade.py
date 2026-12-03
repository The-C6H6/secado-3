from dataclasses import dataclass, replace
from core.models import finite
from core.membrane import solve_at_phi
from core.optimization import optimize_stage

@dataclass(frozen=True)
class CascadeConfig:
    mode: str = 'fixed'
    stages: int = 3
    target: float = .8
    max_stages: int = 30
    minimum_flow: float = 0
    recompress: bool = True
    strategy: str = 'enrichment'
    manual_phi: float = .4
    domain: tuple = (.1,.9)

    def __post_init__(self):
        if self.mode not in ('fixed','target') or self.strategy not in ('enrichment','purity','manual'):
            raise ValueError('Modo o estrategia de cascada inválidos.')
        if not all(isinstance(n,int) and 1<=n<=100 for n in (self.stages,self.max_stages)):
            raise ValueError('Etapas: entero entre 1 y 100.')
        if not 0<finite(self.target,'pureza objetivo')<=1 or finite(self.minimum_flow,'flujo mínimo')<0 or not 0<finite(self.manual_phi,'corte')<1:
            raise ValueError('Pureza, flujo mínimo o corte inválidos.')
        if len(self.domain)!=2 or not 0<self.domain[0]<self.domain[1]<1:
            raise ValueError('El rango de φ debe estar dentro de (0,1).')

@dataclass(frozen=True)
class CascadeResult:
    stages: tuple
    feeds: tuple
    status: str
    product_flow: float
    product_purity: float
    total_area: float
    recovery: float
    global_objective: float
    mass_residual: float
    component_residual: float

def simulate_cascade(initial_feed,membrane,config=CascadeConfig(),stage_configs=None):
    """Permeate-fed stages; optional (Feed, Membrane) pairs set per-stage conditions."""
    stages,feeds=[],[]
    feed=initial_feed
    status='número de etapas completado'
    count=config.stages if config.mode=='fixed' else config.max_stages
    if config.mode=='target' and config.target<1 and feed.z>=config.target-1e-8:
        status='alimentación cumple objetivo'
        count=0
    for i in range(count):
        template,mat=(stage_configs[i] if stage_configs and i<len(stage_configs) else (initial_feed,membrane))
        if i and not config.recompress and template.p_r>feeds[-1].p_p+1e-10:
            status='presión incompatible sin recompresión'
            break
        feed=replace(template,z=feed.z,n_f=feed.n_f)
        if feed.n_f<1e-12:
            status='límite numérico de flujo'
            break
        if mat.alpha_star==1 and config.mode=='target':
            status='sin progreso'
            break
        try:
            stage=(solve_at_phi(feed,mat,config.manual_phi) if config.strategy=='manual' else optimize_stage(feed,mat,domain=config.domain,strategy=config.strategy,minimum_flow=config.minimum_flow).stage)
        except ValueError as exc:
            status='flujo mínimo incumplido' if config.minimum_flow>feed.n_f*config.domain[1] else f'no factible: {exc}'
            break
        if stage.n_p<config.minimum_flow:
            status='flujo mínimo incumplido'
            break
        stages.append(stage)
        feeds.append(feed)
        if config.mode=='target' and config.target<1 and stage.y_pa>=config.target-1e-8:
            status='objetivo alcanzado'
            break
        if stage.y_pa-feed.z<=1e-9:
            status='sin progreso'
            break
        feed=replace(feed,z=stage.y_pa,n_f=stage.n_p)
    else:
        if count and config.mode=='target':
            status='límite de etapas'
    flow=stages[-1].n_p if stages else initial_feed.n_f
    purity=stages[-1].y_pa if stages else initial_feed.z
    mass=abs(initial_feed.n_f-flow-sum(s.n_r for s in stages))/initial_feed.n_f
    comp=abs(initial_feed.n_f*initial_feed.z-flow*purity-sum(s.n_r*s.x_ra for s in stages))/(initial_feed.n_f*initial_feed.z)
    if max(mass,comp)>1e-8:
        raise ValueError('La cascada no conserva el balance global.')
    return CascadeResult(tuple(stages),tuple(feeds),status,flow,purity,sum(s.area for s in stages),flow*purity/(initial_feed.n_f*initial_feed.z),flow*(purity-initial_feed.z),mass,comp)
