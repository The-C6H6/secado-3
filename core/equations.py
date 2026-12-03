from functools import lru_cache
import sympy as sp

@lru_cache(maxsize=1)
def symbolic_model():
    phi,z,s,r,n_f=sp.symbols('phi z s r N_F',real=True)
    q=r+(1-r)*phi
    a,b,c=(s-1)*q,1+(s-1)*(z+q),s*z
    y=2*c/(b+sp.sqrt(b*b-4*a*c))
    objective=n_f*phi*(y-z)
    first=sp.diff(objective,phi)
    second=sp.diff(first,phi)
    return dict(symbols=(phi,z,s,r,n_f),y=y,objective=objective,first=first,second=second,functions=sp.lambdify((phi,z,s,r,n_f),(objective,first,second),modules='numpy'))
