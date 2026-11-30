"""CIV-01.4 — Résolveur *Forge* Situé (`SituatedForgeResolver`).

Croise une fiche d'alias pré-seedée (`LocationSeedCard`) avec le delta courant du `world_state`
(bascule de faction, état de siège, dégâts récents, PNJ et `[[wikilinks]]` actifs dans la scène,
changement de cycle temporel) pour produire un payload de prompt visuel prêt pour ComfyUI
(`backend/multimodal/comfy_bridge.py`) sans jamais perdre l'identité architecturale de base.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from apps.rpg_engine.forge.location_seeder import _CYCLE_LIGHTING, LocationSeedCard, TimeCycle


class ForgeResolvedPrompt(BaseModel):
    model_config = ConfigDict(extra="forbid")

    alias: str
    seed: int
    territory_id: str
    territory_name: str
    base_architecture: str
    controlling_faction: str
    time_cycle: TimeCycle
    positive_prompt: str
    negative_prompt: str
    applied_mutations: list[str] = Field(default_factory=list)
    active_wikilinks: list[str] = Field(default_factory=list)
    comfy_payload: dict[str, Any] = Field(default_factory=dict)


class SituatedForgeResolver:
    """Résout un appel *Forge* en préservant l'identité architecturale tout en appliquant le delta `world_state`."""

    DEFAULT_NEGATIVE = (
        "text, watermark, modern cars, neon signs, low quality, blurry, deformed architecture, duplicate characters"
    )

    def resolve(
        self,
        card: LocationSeedCard,
        world_state: dict[str, Any] | None = None,
        *,
        active_npcs: list[str] | None = None,
        time_cycle_override: TimeCycle | None = None,
    ) -> ForgeResolvedPrompt:
        ws = world_state or {}
        terr_deltas = (ws.get("territories") or {}).get(card.territory_id, {})
        if not isinstance(terr_deltas, dict):
            terr_deltas = {}

        applied_mutations: list[str] = []
        controlling_faction = str(
            terr_deltas.get("controlling_faction")
            or ws.get("controlling_faction")
            or card.controlling_faction_name
        )
        if controlling_faction != card.controlling_faction_name:
            applied_mutations.append(f"faction_shift:{card.controlling_faction_name}->{controlling_faction}")

        under_siege = bool(terr_deltas.get("under_siege") or ws.get("under_siege"))
        if under_siege:
            applied_mutations.append("under_siege")

        recent_damage = str(terr_deltas.get("recent_damage") or ws.get("recent_damage") or "").strip()
        if recent_damage:
            applied_mutations.append(f"damage:{recent_damage}")

        scarcity = bool(terr_deltas.get("scarcity") or ws.get("scarcity"))
        if scarcity:
            applied_mutations.append("scarcity")

        effective_cycle: TimeCycle = time_cycle_override or terr_deltas.get("time_cycle") or card.time_cycle
        if effective_cycle != card.time_cycle:
            applied_mutations.append(f"time_cycle:{card.time_cycle}->{effective_cycle}")

        npcs = list(active_npcs or terr_deltas.get("active_npcs") or ws.get("active_npcs") or [])
        if npcs:
            applied_mutations.append(f"active_npcs:{len(npcs)}")

        # Maillage wikilinks enrichi sans doublons
        links = list(card.wikilinks)
        if f"[[{controlling_faction}]]" not in links:
            links.append(f"[[{controlling_faction}]]")
        for n in npcs:
            wl = f"[[{n}]]"
            if wl not in links:
                links.append(wl)

        # Construction du prompt positif : identité architecturale de base TOUJOURS en tête
        clauses: list[str] = [
            f"{card.territory_name}, {card.base_architecture}",
            card.type_visual_cue,
            f"biome : {card.biome}",
            f"bannières et présence de {controlling_faction}",
            _CYCLE_LIGHTING[effective_cycle],
            card.wear_state,
            "pénurie marquée, étals vides et rations" if scarcity else card.prosperity_state,
        ]
        if under_siege:
            clauses.append("état de siège actif, barricades fraîchement dressées, fumée à l'horizon, gardes en alerte")
        if recent_damage:
            clauses.append(f"dégâts récents visibles : {recent_damage}")
        if npcs:
            clauses.append(f"silhouettes présentes dans la scène : {', '.join(npcs[:3])}")

        positive_prompt = ", ".join(c for c in clauses if c)

        comfy_payload = {
            "alias": card.alias,
            "seed": card.seed,
            "positive": positive_prompt,
            "negative": self.DEFAULT_NEGATIVE,
            "territory_id": card.territory_id,
            "location_type": card.location_type,
            "time_cycle": effective_cycle,
            "mutations": list(applied_mutations),
        }

        return ForgeResolvedPrompt(
            alias=card.alias,
            seed=card.seed,
            territory_id=card.territory_id,
            territory_name=card.territory_name,
            base_architecture=card.base_architecture,
            controlling_faction=controlling_faction,
            time_cycle=effective_cycle,
            positive_prompt=positive_prompt,
            negative_prompt=self.DEFAULT_NEGATIVE,
            applied_mutations=applied_mutations,
            active_wikilinks=links,
            comfy_payload=comfy_payload,
        )
