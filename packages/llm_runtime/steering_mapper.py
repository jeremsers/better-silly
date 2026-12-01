"""Couplage Déterministe CPU -> `alpha_steer` & Garde-Fous GBNF (`STEER-01.3`).

Relie de façon purement déterministe et monotone les variables d'état CPU :
- `delta_theta` (marge décisionnelle de la porte binaire)
- `hot_dissonance` & `is_seam_zone` (tension / zone de couture)
- `delta_act` (choc d'actualisation émotionnelle PSY-01.1)
- `lying_friction_added` & `is_lying` (contrainte de façade sociale)
- `k` & `cognitive_mode` (précision analytique / mode AMPLIFICATION)

vers les 4 gains bornés `alpha_i` tels que `sum(|alpha_i|) <= alpha_budget`,
sans jamais contourner GBNF ni dépasser `temperature <= 0.85`.
"""

from __future__ import annotations

from dataclasses import dataclass

from packages.llm_runtime.steering import (
    SteeringMode,
    SteeringPayload,
)
from packages.schemas.cognitive import CognitiveMode, TurnCognitiveTrace


@dataclass(frozen=True)
class CpuSteeringSignals:
    """Projection minimale des variables CPU pilotant les gains `alpha_steer`."""

    delta_theta: float = 0.0
    hot_dissonance: bool = False
    is_seam_zone: bool = False
    delta_act: float = 0.0
    lying_friction_cost: float = 0.0
    is_lying: bool = False
    k: int = 2
    cognitive_mode: CognitiveMode = "EMULATION"
    cumulative_load: float = 0.0


def extract_cpu_steering_signals(trace: TurnCognitiveTrace) -> CpuSteeringSignals:
    """Extrait les signaux CPU déterministes depuis un `TurnCognitiveTrace`."""
    d_act = trace.update_delta.delta_act if trace.update_delta is not None else 0.0
    return CpuSteeringSignals(
        delta_theta=trace.binary_gate.delta_theta,
        hot_dissonance=trace.dual_integral.hot_dissonance,
        is_seam_zone=trace.binary_gate.is_seam_zone,
        delta_act=d_act,
        lying_friction_cost=trace.binary_gate.lying_friction_added,
        is_lying=trace.binary_gate.is_lying,
        k=trace.regime.k,
        cognitive_mode=trace.cognitive_mode,
        cumulative_load=trace.regime.cognitive_charge,
    )


def compute_steering_gains(
    signals: CpuSteeringSignals,
    *,
    alpha_budget: float,
    mode: SteeringMode = "control_vector",
    vector_paths: dict[str, str] | None = None,
) -> SteeringPayload | None:
    """Calcule de façon déterministe et monotone les 4 gains `alpha_i` bornés par `alpha_budget`.

    Garde-fous :
    - Si `alpha_budget <= 0.0` : retourne `None` (`NullSteerer`, comportement v2.0.0 strict).
    - Monotonie stricte sur chaque composante brute avant normalisation proportionnelle L1.
    - Amortissement anti-boucle sous forte charge cumulée (`cumulative_load > 1.0`) pour prévenir
      toute dérive syntaxique ou boucle répétitive.
    """
    if alpha_budget <= 0.0:
        return None

    # 1. Retenue défensive (monotone avec -delta_theta et choc négatif)
    refusal_drive = max(0.0, -float(signals.delta_theta))
    shock_drive = max(0.0, -float(signals.delta_act))
    raw_restraint = min(1.0, 0.75 * refusal_drive + 0.30 * shock_drive)

    # 2. Tension cognitive (dissonance à chaud + zone de couture + choc d'actualisation)
    raw_tension = min(
        1.0,
        (0.45 if signals.hot_dissonance else 0.0)
        + (0.25 if signals.is_seam_zone else 0.0)
        + 0.45 * shock_drive,
    )

    # 3. Précision analytique (croissante avec K de Halford et mode AMPLIFICATION)
    k_norm = max(0.0, min(1.0, (int(signals.k) - 1) / 2.0))
    amp_bonus = 0.25 if signals.cognitive_mode == "AMPLIFICATION" else 0.0
    raw_precision = min(1.0, 0.45 * k_norm + amp_bonus)

    # 4. Sous-texte oblique (monotone avec lying_friction_cost et is_lying)
    raw_oblique = min(
        1.0,
        (0.40 if signals.is_lying else 0.0) + 1.40 * max(0.0, float(signals.lying_friction_cost)),
    )

    # Amortissement anti-boucle si charge cumulée extrême (> 1.0)
    damping = 1.0 / (1.0 + 0.25 * max(0.0, float(signals.cumulative_load) - 1.0))

    raw = {
        "v_defensive_restraint": round(raw_restraint * damping, 6),
        "v_cognitive_tension": round(raw_tension * damping, 6),
        "v_analytical_precision": round(raw_precision * damping, 6),
        "v_oblique_subtext": round(raw_oblique * damping, 6),
    }

    total_l1 = sum(abs(v) for v in raw.values())
    if total_l1 > alpha_budget and total_l1 > 1e-12:
        scale = (alpha_budget - 1e-6) / total_l1 if alpha_budget > 1e-5 else alpha_budget / total_l1
        gains = {k: round(v * scale, 6) for k, v in raw.items()}
    else:
        gains = raw

    return SteeringPayload(
        alpha_budget=round(float(alpha_budget), 6),
        gains=gains,
        vector_paths=dict(vector_paths or {}),
        layer_range=(12, 24),
        mode=mode,
    )


def map_trace_to_steering_gains(
    trace: TurnCognitiveTrace,
    *,
    alpha_budget: float,
    mode: SteeringMode = "control_vector",
    vector_paths: dict[str, str] | None = None,
) -> SteeringPayload | None:
    """Raccourci direct depuis `TurnCognitiveTrace` vers `SteeringPayload` borné."""
    if alpha_budget <= 0.0:
        return None
    signals = extract_cpu_steering_signals(trace)
    return compute_steering_gains(
        signals,
        alpha_budget=alpha_budget,
        mode=mode,
        vector_paths=vector_paths,
    )


def render_steering_modulation_hint(payload: SteeringPayload | None) -> str:
    """Fallback stylistique ultra-concis (0 décimale, 0 jargon technique) lorsque `llama-server`
    ne supporte pas l'injection dynamique par requête de vecteurs binaires (`prompt_modulation_fallback`).
    """
    if payload is None or payload.alpha_budget <= 0.0:
        return ""
    gains = payload.active_gains(eps=0.05)
    if not gains:
        return ""
    # Retient au plus les 2 orientations dominantes sous forme de tonalité incarnée pure (0 chiffre)
    ordered = sorted(gains.items(), key=lambda item: (-abs(item[1]), item[0]))[:2]
    cues: list[str] = []
    for name, _val in ordered:
        if name == "v_defensive_restraint":
            cues.append("ton sobre et ferme, sans complaisance ni concession hâtive")
        elif name == "v_cognitive_tension":
            cues.append("légère tension contenue dans le phrasé, marques d'hésitation mesurée")
        elif name == "v_analytical_precision":
            cues.append("formulation précise et structurée autour des faits concrets")
        elif name == "v_oblique_subtext":
            cues.append("politesse retenue laissant affleurer une réserve implicite")
    if not cues:
        return ""
    return "Inflexion de registre : " + " ; ".join(cues) + "."
