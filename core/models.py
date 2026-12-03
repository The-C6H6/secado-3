from dataclasses import dataclass
from math import isfinite


def finite(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(f"{label}: introduce un número real finito.")
    return float(value)


@dataclass(frozen=True)
class Feed:
    z: float = .21
    n_f: float = 20000 * 60 / 359
    p_f: float = 150
    p_r: float = 150
    p_p: float = 15
    temperature: float = 78

    def __post_init__(self):
        for key, value in vars(self).items():
            finite(value, key)
        if not 0 < self.z < 1:
            raise ValueError("La fracción de alimentación debe estar entre 0 y 1, sin extremos.")
        if self.n_f <= 0:
            raise ValueError("El caudal de alimentación debe ser positivo.")
        if not 0 <= self.p_p < self.p_r or self.p_f <= 0:
            raise ValueError("Se requieren presiones absolutas: 0 ≤ P_P < P_R y P_F > 0.")

    @property
    def r(self):
        return self.p_p / self.p_r


@dataclass(frozen=True)
class Membrane:
    pm_a: float
    pm_b: float
    thickness: float

    def __post_init__(self):
        for key, value in vars(self).items():
            if finite(value, key) <= 0:
                raise ValueError(f"{key} debe ser positivo.")
        if self.pm_a < self.pm_b:
            raise ValueError("A debe ser el componente más permeable; intercambia A/B y sus composiciones explícitamente.")

    @property
    def alpha_star(self):
        return self.pm_a / self.pm_b

    @property
    def perm_a(self):
        return self.pm_a / self.thickness

    @property
    def perm_b(self):
        return self.pm_b / self.thickness


@dataclass(frozen=True)
class StageResult:
    theta: float
    phi: float
    x_ra: float
    y_pa: float
    alpha_ab: float
    n_f: float
    z: float
    n_p: float
    n_r: float
    n_a: float
    n_b: float
    area: float
    area_b: float
    recovery: float
    objective: float
    dp_a: float
    dp_b: float
    residual: float
    status: str = "válido"
    evaluations: int = 1
    method: str = "raíz física explícita"


@dataclass(frozen=True)
class SolverConfig:
    tolerance: float = 1e-8
    grid_points: int = 401
    max_evaluations: int = 500

    def __post_init__(self):
        if not 1e-12 <= finite(self.tolerance, "tolerancia") <= 1e-5:
            raise ValueError("Tolerancia fuera de [1e-12, 1e-5].")
        if not isinstance(self.grid_points, int) or not 51 <= self.grid_points <= 2001:
            raise ValueError("Malla de búsqueda fuera de [51, 2001].")
        if not isinstance(self.max_evaluations, int) or not 10 <= self.max_evaluations <= 2000:
            raise ValueError("Evaluaciones fuera de [10, 2000].")
