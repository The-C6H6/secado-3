from core.models import Feed, Membrane
from core.units import convert_length, convert_permeability

PROVENANCE = {
    "Seader": "Seader 14.6: permeabilidades impresas, espesor exacto 0.2 µm; NF=20000×60/359. α* y permeancias derivados, sin imponer redondeos incompatibles.",
    "Aula": "Transcripción del aula: A=2.2e-13 y B=0.73e-13 Pa-base; espesor 0.2 µm. La fotografía tiene discrepancias de redondeo.",
    "Benchmark redondeado": "Diagnóstico separado: s=2.98, NF=3343, permeancia A=24.55e-6. B se deriva de s para conservar coherencia; no es el preset normal de Seader.",
}


def preset(name="Seader"):
    thickness = convert_length(.2, "µm")
    if name == "Aula":
        return Feed(), Membrane(convert_permeability(2.2e-13, "Pa-base"), convert_permeability(.73e-13, "Pa-base"), thickness)
    if name == "Benchmark redondeado":
        return Feed(n_f=3343), Membrane(24.55e-6*thickness, 24.55e-6*thickness/2.98, thickness)
    if name not in ("Seader", "Personalizado"):
        raise ValueError("Preset desconocido.")
    return Feed(), Membrane(16.2e-12, 5.43e-12, thickness)
