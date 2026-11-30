"""UI-02 — Boucle Low-Input (4 choix pondérés par les axes actifs) & Raffinement texte libre en 1 clic.

Garanties :
- 100 % CPU, 0 Mo VRAM, déterminisme strict par seed.
- Les 4 choix (`raison`, `empathie`, `audace`, `detour`) sont pondérés à partir des axes cognitifs
  actifs du personnage / de la scène sans JAMAIS exposer de jargon interne brut (`matiere_levier`,
  `theta_eff`, `J_total`, décimales brutes).
- Le raffinement en 1 clic préserve intégralement l'intention du joueur (zéro godmoding).
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from packages.schemas.cognitive import EntityCognitiveState
from packages.cognitive_core.transmission import contains_technical_leak, sanitize_no_leaks

ChoiceAxis = Literal["raison", "empathie", "audace", "detour"]


class WeightedActionChoice(BaseModel):
    """Un des 4 choix Low-Input pondérés par les axes actifs (sans jargon interne)."""

    model_config = ConfigDict(extra="forbid")

    axis: ChoiceAxis
    label: str = Field(min_length=2, max_length=60)
    text: str = Field(min_length=5, max_length=180)
    priority_weight: float = Field(ge=0.0, le=1.0)
    dominant_theme: str = Field(min_length=2, max_length=60)


class RefinedInputResult(BaseModel):
    """Résultat d'un raffinement en 1 clic de la saisie libre du joueur."""

    model_config = ConfigDict(extra="forbid")

    original_text: str
    refined_text: str
    changed: bool


def _clean_theme(raw: str) -> str:
    cleaned = sanitize_no_leaks(raw or "").strip(" .,:;")
    words = cleaned.split()[:5]
    return " ".join(words) if words else "la situation présente"


def generate_weighted_choices(
    entity: EntityCognitiveState | None = None,
    *,
    scene_context: str = "",
    active_subspace_coords: list[str] | None = None,
    seed: int = 42,
) -> list[WeightedActionChoice]:
    """Produit 4 choix invariants (`raison`, `empathie`, `audace`, `detour`) pondérés par les axes actifs."""
    _ = seed  # réservé pour variantes stylistiques déterministes futures
    active_set = set(active_subspace_coords or ())

    # Calcule des poids relatifs sur les 4 axes Low-Input depuis l'état cognitif 7D (jamais exposés en jargon)
    scores: dict[ChoiceAxis, float] = {
        "raison": 0.50,
        "empathie": 0.50,
        "audace": 0.50,
        "detour": 0.50,
    }
    themes: dict[ChoiceAxis, str] = {
        "raison": "les faits et les garanties",
        "empathie": "la confiance de l'interlocuteur",
        "audace": "l'enjeu immédiat de la scène",
        "detour": "les zones d'ombre de l'échange",
    }

    if entity is not None:
        for ax in entity.axes:
            boost = 1.25 if ax.coord_id in active_set else 1.0
            contrib = ax.weight * ax.density * boost
            short = _clean_theme(ax.short_label or ax.anchor_phrase)
            if ax.coord_id in ("regle_preuve", "regle_tradition", "matiere_sanctuaire"):
                if contrib > scores["raison"] * 0.8:
                    themes["raison"] = short
                scores["raison"] += 0.35 * contrib
            elif ax.coord_id in ("social_resonance", "social_pacte", "social_miroir", "loyal_bon", "neutre_bon"):
                if contrib > scores["empathie"] * 0.8:
                    themes["empathie"] = short
                scores["empathie"] += 0.35 * contrib
            elif ax.coord_id in ("matiere_rupture", "social_ascendant", "secret_revelation", "chaotique_bon", "chaotique_neutre"):
                if contrib > scores["audace"] * 0.8:
                    themes["audace"] = short
                scores["audace"] += 0.35 * contrib
            else:
                if contrib > scores["detour"] * 0.8:
                    themes["detour"] = short
                scores["detour"] += 0.35 * contrib

    # Normalise les poids sur [0.15, 0.98]
    max_s = max(scores.values()) or 1.0
    norm = {k: round(max(0.15, min(0.98, v / max_s)), 4) for k, v in scores.items()}

    ctx_hint = _clean_theme(scene_context) if scene_context.strip() else ""
    target_name = entity.name if entity is not None else "votre interlocuteur"

    templates: list[tuple[ChoiceAxis, str, str]] = [
        (
            "raison",
            "Demander des garanties",
            f"Je demande à {target_name} des éléments concrets autour de {themes['raison']}"
            + (f" ({ctx_hint})." if ctx_hint else "."),
        ),
        (
            "empathie",
            "Chercher un terrain d'entente",
            f"Je rassure {target_name} et propose d'apaiser les tensions autour de {themes['empathie']}.",
        ),
        (
            "audace",
            "Trancher sans détour",
            f"Je confronte directement {target_name} sur {themes['audace']} pour forcer une décision claire.",
        ),
        (
            "detour",
            "Sonder par le sous-texte",
            f"J'observe la réaction de {target_name} et glisse une question oblique sur {themes['detour']}.",
        ),
    ]

    choices: list[WeightedActionChoice] = []
    for axis, label, raw_text in templates:
        clean_text = sanitize_no_leaks(raw_text)[:178]
        assert contains_technical_leak(clean_text) == [], f"Technical leak in choice: {clean_text}"
        choices.append(
            WeightedActionChoice(
                axis=axis,
                label=label,
                text=clean_text,
                priority_weight=norm[axis],
                dominant_theme=themes[axis],
            )
        )
    return choices


def refine_player_input_once(
    raw_text: str,
    *,
    scene_cue: str = "",
    active_npc_name: str = "",
) -> RefinedInputResult:
    """Raffinement 1-clic CPU déterministe : nettoie, ancre et fluidifie la saisie libre sans godmoding."""
    original = raw_text or ""
    cleaned = re.sub(r"\s+", " ", original).strip()
    if not cleaned:
        return RefinedInputResult(original_text=original, refined_text="", changed=False)

    # Capitalisation initiale et ponctuation finale propre
    refined = cleaned[0].upper() + cleaned[1:]
    if refined[-1] not in ".!?…":
        refined += "."

    # Si l'input est très télégraphique (< 6 mots et sans pronom 'je'/'j''), ancre légèrement à la 1re personne
    words = refined.split()
    starts_first_person = bool(re.match(r"^(je\b|j'|moi\b|«|\")", refined, re.IGNORECASE))
    if len(words) <= 5 and not starts_first_person:
        body = refined[0].lower() + refined[1:]
        if active_npc_name:
            refined = f"Je me tourne vers {active_npc_name} : « {cleaned[0].upper() + cleaned[1:]}. »"
        elif scene_cue:
            refined = f"Dans le calme de {scene_cue}, j'entreprends de {body}"
        else:
            refined = f"Sans précipitation, je décide : {body}"

    refined = sanitize_no_leaks(refined)
    return RefinedInputResult(
        original_text=original,
        refined_text=refined,
        changed=(refined != original),
    )
