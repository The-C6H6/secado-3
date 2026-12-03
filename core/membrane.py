from math import sqrt, isfinite
from scipy.optimize import brentq
from core.models import StageResult, finite


def compositions(feed, membrane, phi):
    """Return physical compositions, including endpoint limits (not operating streams)."""
    phi = finite(phi, "φ")
    if not 0 <= phi <= 1:
        raise ValueError("φ debe estar en [0, 1].")
    z, s, r = feed.z, membrane.alpha_star, feed.r
    q = r + (1-r)*phi
    a, b, c = (s-1)*q, 1+(s-1)*(z+q), s*z
    scale = max(abs(a), abs(b), abs(c))
    aa, bb, cc = a/scale, b/scale, c/scale
    disc = bb*bb-4*aa*cc
    if disc < 0:
        y = brentq(lambda y: aa*y*y-bb*y+cc, 0, 1, xtol=1e-14)
    else:
        y = 2*cc/(bb+sqrt(disc))
    x = r*y+(1-r)*y/(s-(s-1)*y)
    return x, y


def solve_at_phi(feed, membrane, phi):
    phi = finite(phi, "φ")
    if not 0 < phi < 1:
        raise ValueError("La operación requiere 0 < φ < 1; los extremos son límites sin ambas corrientes.")
    x, y = compositions(feed, membrane, phi)
    dp_a = x*feed.p_r-y*feed.p_p
    dp_b = (1-x)*feed.p_r-(1-y)*feed.p_p
    if not 0 < x < 1 or not 0 < y < 1 or min(dp_a, dp_b) <= 0:
        raise ValueError("No existe transporte físico positivo para estos parámetros.")
    n_p, n_r = feed.n_f*phi, feed.n_f*(1-phi)
    n_a, n_b = n_p*y, n_p*(1-y)
    area, area_b = n_a/(membrane.perm_a*dp_a), n_b/(membrane.perm_b*dp_b)
    alpha = y*(1-x)/(x*(1-y))
    den = x*(alpha-1)+1-feed.r
    if abs(den) < 1e-14:
        raise ValueError("Ecuación de transporte mal condicionada: denominador casi nulo.")
    residual = max(abs(feed.z-x*(1-phi)-y*phi), abs(area-area_b)/max(area, area_b), abs(alpha-membrane.alpha_star*(x*(alpha-1)+1-feed.r*alpha)/den)/max(1, membrane.alpha_star))
    if not all(isfinite(v) for v in (area, area_b, alpha, residual)) or residual > 1e-8:
        raise ValueError(f"La solución no supera la verificación física (residuo {residual:.3g}).")
    if membrane.alpha_star > 1 and not x <= feed.z+1e-10 <= y+2e-10:
        raise ValueError("Las composiciones no cumplen x ≤ z ≤ y.")
    return StageResult(phi, phi, x, y, alpha, feed.n_f, feed.z, n_p, n_r, n_a, n_b, area, area_b, n_a/(feed.z*feed.n_f), n_p*(y-feed.z), dp_a, dp_b, residual)
