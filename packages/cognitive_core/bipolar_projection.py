"""Projection sémantique typée `BIPOLAR` vs `UNIDIRECTIONAL` — COG-01.2 (0 Mo VRAM).

Évite toute inversion artificielle négative sur les axes d'intensité pure
(urgence, menace, gravité matérielle) tout en préservant à 100 % la formule
différentielle bipolaire `v2.0.0` sur les axes `BIPOLAR` :

- `BIPOLAR` (défaut) :
    s_k^brut = clip(kappa * (cos(x, e_k^+) - cos(x, e_k^-)), -1.0, +1.0)
- `UNIDIRECTIONAL` :
    s_k^brut = clip(kappa_uni * max(0.0, cos(x, e_k^+) - ambient_floor_k), 0.0, 1.0)
"""

from __future__ import annotations

import numpy as np

from packages.schemas.cognitive import AxisState


def project_axis_bipolar(
    cos_pos: float,
    cos_neg: float,
    *,
    bipolar_gain_kappa: float = 3.1,
) -> float:
    """Projection différentielle bipolaire dans [-1.0, +1.0]."""
    diff = float(bipolar_gain_kappa) * (float(cos_pos) - float(cos_neg))
    return float(np.clip(diff, -1.0, 1.0))


def project_axis_unidirectional(
    cos_pos: float,
    *,
    ambient_floor: float = 0.20,
    kappa_uni: float = 2.5,
) -> float:
    """Projection unidirectionnelle d'intensité pure dans [0.0, 1.0] sans valeur négative."""
    excess = max(0.0, float(cos_pos) - float(ambient_floor))
    return float(np.clip(float(kappa_uni) * excess, 0.0, 1.0))


def project_axis_value(
    axis: AxisState,
    cos_pos: float,
    cos_neg: float,
    *,
    bipolar_gain_kappa: float = 3.1,
) -> float:
    """Dispatche la projection brute selon `axis.polarity_mode` (`BIPOLAR` | `UNIDIRECTIONAL`)."""
    if axis.polarity_mode == "UNIDIRECTIONAL":
        return project_axis_unidirectional(
            cos_pos,
            ambient_floor=axis.ambient_floor,
            kappa_uni=axis.kappa_uni,
        )
    return project_axis_bipolar(
        cos_pos,
        cos_neg,
        bipolar_gain_kappa=bipolar_gain_kappa,
    )


def clamp_precomputed_projection(axis: AxisState, value: float) -> float:
    """Borne une projection précalculée selon le domaine valide de `axis.polarity_mode`."""
    if axis.polarity_mode == "UNIDIRECTIONAL":
        return float(np.clip(float(value), 0.0, 1.0))
    return float(np.clip(float(value), -1.0, 1.0))
