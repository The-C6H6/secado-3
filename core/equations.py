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
    y_first=sp.diff(y,phi); y_second=sp.diff(y_first,phi)
    return dict(symbols=(phi,z,s,r,n_f),q=q,a=a,b=b,c=c,discriminant=b*b-4*a*c,
                y=y,y_first=y_first,y_second=y_second,objective=objective,first=first,second=second,
                report_functions=sp.lambdify((phi,z,s,r,n_f),(q,a,b,c,b*b-4*a*c,y_first,y_second,sp.diff(a,phi),sp.diff(b,phi)),modules='numpy'),
                functions=sp.lambdify((phi,z,s,r,n_f),(objective,first,second),modules='numpy'))
