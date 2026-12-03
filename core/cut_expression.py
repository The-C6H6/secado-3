import ast
from dataclasses import dataclass, field
from math import isfinite
import operator
import sympy as sp

NAMES = {n: sp.Symbol(n, real=True) for n in ('n_p','n_f','n_r','n_a','n_b','x_ra','y_pa','z','alpha_ab')}
OPS = {ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Pow:operator.pow}
CUT_PRESETS = {'Corte total':'n_p/n_f','Permeado / retentado':'n_p/n_r','Recuperación de A':'n_a/(z*n_f)','Personalizada':'n_p/n_f'}

def _power_weight(expr):
    if isinstance(expr,sp.Pow):
        return max(1,abs(float(expr.exp)))*_power_weight(expr.base)
    return max((_power_weight(arg) for arg in expr.args),default=1)

def _build(node, depth=0, guards=None):
    if guards is None:
        guards=[]
    if depth>16:
        raise ValueError('Profundidad máxima: 16.')
    if isinstance(node,ast.Name) and node.id in NAMES:
        return NAMES[node.id]
    if isinstance(node,ast.Constant) and type(node.value) in (int,float):
        if not isfinite(node.value) or abs(node.value)>1e12:
            raise ValueError('Constante no finita o demasiado grande.')
        return sp.Float(node.value)
    if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)):
        return (1 if isinstance(node.op,ast.UAdd) else -1)*_build(node.operand,depth+1,guards)
    if isinstance(node,ast.BinOp) and type(node.op) in OPS:
        left,right=_build(node.left,depth+1,guards),_build(node.right,depth+1,guards)
        if isinstance(node.op,ast.Pow) and (not isinstance(node.right,(ast.Constant,ast.UnaryOp)) or right.free_symbols or not right.is_real or abs(float(right))>8):
            raise ValueError('El exponente debe ser constante entre -8 y 8.')
        if isinstance(node.op,ast.Div) and right==0:
            raise ValueError('División por cero.')
        if isinstance(node.op,ast.Div):
            guards.append(right)
        if isinstance(node.op,ast.Pow) and float(right)<0:
            guards.append(left)
        result=OPS[type(node.op)](left,right)
        if _power_weight(result)>8:
            raise ValueError('Exponente acumulado demasiado grande; máximo 8.')
        return result
    raise ValueError('Usa variables conocidas, números y + - * / **; llamadas y atributos están prohibidos.')

@dataclass(frozen=True)
class CutSpec:
    expression: str = 'n_p/n_f'
    symbolic: object = field(init=False,repr=False,compare=False)
    denominators: tuple = field(init=False,repr=False,compare=False)

    def __post_init__(self):
        text=self.expression.strip()
        if len(text)>300:
            raise ValueError('Máximo 300 caracteres.')
        if '=' in text:
            parts=text.split('=')
            if len(parts)!=2 or parts[0].strip()!='theta':
                raise ValueError('Solo se permite theta = expresión.')
            text=parts[1].strip()
        try:
            tree=ast.parse(text,mode='eval')
            if len(list(ast.walk(tree)))>100:
                raise ValueError('Máximo 100 nodos.')
            guards=[]
            expr=_build(tree.body,guards=guards)
            if not expr.free_symbols-{NAMES['n_f'],NAMES['z']} or expr.has(sp.zoo,sp.oo,-sp.oo,sp.nan):
                raise ValueError('El corte debe depender de una incógnita y ser finito.')
        except (SyntaxError,TypeError,OverflowError,RecursionError,ZeroDivisionError) as exc:
            raise ValueError('Expresión inválida o división por cero.') from exc
        object.__setattr__(self,'symbolic',expr)
        object.__setattr__(self,'denominators',tuple(guards))

    @property
    def variables(self):
        return tuple(sorted(str(s) for s in self.symbolic.free_symbols))

    @property
    def latex(self):
        return sp.latex(self.symbolic)

    def evaluate(self,values):
        try:
            substitutions={NAMES[k]:sp.Float(v) for k,v in values.items() if k in NAMES}
            for denominator in self.denominators:
                d=float(denominator.xreplace(substitutions))
                if not isfinite(d) or d==0:
                    raise ValueError('Denominador nulo en la expresión original.')
            value=float(self.symbolic.xreplace(substitutions))
        except (TypeError,ValueError,OverflowError,ZeroDivisionError) as exc:
            raise ValueError('Corte no real, indefinido o división por cero.') from exc
        if not isfinite(value):
            raise ValueError('Corte no finito.')
        return value
