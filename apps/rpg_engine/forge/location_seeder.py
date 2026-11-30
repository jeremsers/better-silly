"""CIV-01.4 — Pré-Seeding Procédural des Archétypes de Décors & Aliasing Déterministe.

Pour chaque territoire de la grille 4×4, pré-calcule des fiches de décors structurées par facettes :
- `location_type` : exterieur, interieur, marchand, taverne, maison, quais, sanctuaire, bureau
- `time_cycle`    : jour, crepuscule, nuit, brouillard_orage
- `civilizational_color` : architecture, usure, abondance/pénurie héritée de la Passe 2
- `wikilinks`     : maillage résolvable contre `civilization_registry` ou `chronicle_events`
- `alias`         : `loc_<territoire>_<type>_<cycle>_<seed>` (déterministe)
"""

from __future__ import annotations

import random
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from apps.rpg_engine.civilization.models import (
    LandingPassResult,
    MacroGenesisResult,
    SilentSimulationResult,
    TerritoryCell,
)

LocationType = Literal["exterieur", "interieur", "marchand", "taverne", "maison", "quais", "sanctuaire", "bureau"]
TimeCycle = Literal["jour", "crepuscule", "nuit", "brouillard_orage"]

LOCATION_TYPES: tuple[LocationType, ...] = (
    "exterieur",
    "interieur",
    "marchand",
    "taverne",
    "maison",
    "quais",
    "sanctuaire",
    "bureau",
)
TIME_CYCLES: tuple[TimeCycle, ...] = ("jour", "crepuscule", "nuit", "brouillard_orage")

_TYPE_VISUAL_HINTS: dict[LocationType, str] = {
    "exterieur": "place publique pavée, façades historiques et perspective ouverte",
    "interieur": "salle voûtée en pierre, boiseries anciennes et éclairage d'appoint",
    "marchand": "halles couvertes, étals de marchandises, balances et caisses scellées",
    "taverne": "salle enfumée aux poutres sombres, comptoir usé et tables de chêne",
    "maison": "demeure domestique modeste, âtre tiède et volets clos",
    "quais": "jetées humides, amarres, entrepôts portuaires et coques amarrées",
    "sanctuaire": "nef silencieuse, colonnades sculptées, bannières votives et lutrins",
    "bureau": "étude d'archives, rayonnages de registres, cire à cacheter et pupitre",
}

_CYCLE_LIGHTING: dict[TimeCycle, str] = {
    "jour": "lumière naturelle claire et ombres franches",
    "crepuscule": "lueur ambrée rasante et ombres allongées",
    "nuit": "pénombre nocturne percée de lanternes chaudes",
    "brouillard_orage": "brume dense, ciel plombé et reflets d'averse sur les pierres",
}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:28] or "zone"


def build_location_alias(territory_slug: str, location_type: LocationType, time_cycle: TimeCycle, seed: int) -> str:
    """Construit l'alias déterministe `loc_<territoire>_<type>_<cycle>_<seed>`."""
    return f"loc_{_slug(territory_slug)}_{location_type}_{time_cycle}_{seed}"


class LocationSeedCard(BaseModel):
    model_config = ConfigDict(extra="forbid")

    alias: str
    seed: int
    territory_id: str
    territory_name: str
    location_type: LocationType
    time_cycle: TimeCycle
    controlling_faction_id: str
    controlling_faction_name: str
    base_architecture: str
    biome: str
    wear_state: str
    prosperity_state: str
    lighting_cue: str
    type_visual_cue: str
    wikilinks: list[str] = Field(default_factory=list)


class LocationSeeder:
    """Pré-calcule sur CPU (0 Mo VRAM) les fiches de décors aliasées pour toute la grille 4×4."""

    def seed_world_locations(
        self,
        macro: MacroGenesisResult,
        simulation: SilentSimulationResult,
        landing: LandingPassResult,
        *,
        types_per_territory: int = 3,
        cycles_per_type: int = 2,
    ) -> list[LocationSeedCard]:
        rng = random.Random(macro.seed * 4099 + 31)
        faction_names = {f.faction_id: f.name for f in macro.factions}

        # Indexe les PNJ dormants / actifs et les chroniques par territoire pour un maillage [[wikilinks]] 100 % valide
        all_entities = list(landing.opening_entities) + list(landing.civilization_registry)
        entities_by_terr: dict[str, list[str]] = {}
        for ent in all_entities:
            tid = simulation.entity_territories.get(ent.entity_id)
            if tid:
                entities_by_terr.setdefault(tid, []).append(ent.name)

        chronicles_by_terr: dict[str, list[str]] = {}
        for ch in landing.chronicles:
            chronicles_by_terr.setdefault(ch.territory_id, []).append(ch.title)

        fallback_npc = all_entities[0].name if all_entities else None
        fallback_chr = landing.chronicles[0].title if landing.chronicles else None

        cards: list[LocationSeedCard] = []
        n_types = max(1, min(len(LOCATION_TYPES), int(types_per_territory)))
        n_cycles = max(1, min(len(TIME_CYCLES), int(cycles_per_type)))

        for terr in simulation.territory_states:
            chosen_types = self._pick_types_for_territory(terr, n_types, rng)
            chosen_cycles = list(TIME_CYCLES[:n_cycles])
            fname = faction_names.get(terr.controlling_faction_id, terr.controlling_faction_id)
            wear = self._wear_from_tension(terr.tension)
            prosp = self._prosperity_label(terr.prosperity)

            # Garantit au moins un [[wikilink]] résolvable contre civilization_registry ou chronicle_events
            terr_npcs = entities_by_terr.get(terr.territory_id, [])
            terr_chrs = chronicles_by_terr.get(terr.territory_id, [])
            links: list[str] = [f"[[{fname}]]"]
            if terr_npcs:
                links.append(f"[[{terr_npcs[0]}]]")
            elif fallback_npc:
                links.append(f"[[{fallback_npc}]]")
            if terr_chrs:
                links.append(f"[[{terr_chrs[0]}]]")
            elif fallback_chr:
                links.append(f"[[{fallback_chr}]]")

            for ltype in chosen_types:
                for tcycle in chosen_cycles:
                    alias = build_location_alias(terr.name, ltype, tcycle, macro.seed)
                    cards.append(
                        LocationSeedCard(
                            alias=alias,
                            seed=macro.seed,
                            territory_id=terr.territory_id,
                            territory_name=terr.name,
                            location_type=ltype,
                            time_cycle=tcycle,
                            controlling_faction_id=terr.controlling_faction_id,
                            controlling_faction_name=fname,
                            base_architecture=terr.architecture_style,
                            biome=terr.biome,
                            wear_state=wear,
                            prosperity_state=prosp,
                            lighting_cue=_CYCLE_LIGHTING[tcycle],
                            type_visual_cue=_TYPE_VISUAL_HINTS[ltype],
                            wikilinks=list(links),
                        )
                    )
        return cards

    @staticmethod
    def _pick_types_for_territory(terr: TerritoryCell, n_types: int, rng: random.Random) -> list[LocationType]:
        preferred: list[LocationType] = ["exterieur"]
        if "quai" in terr.name.lower() or "port" in terr.name.lower() or "côte" in terr.biome.lower():
            preferred.append("quais")
        if terr.zone_band == "pole_a":
            preferred.extend(["bureau", "marchand", "interieur"])
        elif terr.zone_band == "pole_b":
            preferred.extend(["sanctuaire", "taverne", "maison"])
        else:
            preferred.extend(["taverne", "marchand", "maison"])
        pool = list(dict.fromkeys(preferred + list(LOCATION_TYPES)))
        if n_types < len(pool):
            tail = pool[1:]
            rng.shuffle(tail)
            return [pool[0], *tail[: n_types - 1]]
        return pool[:n_types]

    @staticmethod
    def _wear_from_tension(tension: float) -> str:
        if tension >= 0.70:
            return "murs marqués par les escarmouches, barricades et suie récente"
        if tension >= 0.45:
            return "pierre patinée, patrouilles visibles et volets mi-clos"
        return "édifices entretenus et circulation paisible"

    @staticmethod
    def _prosperity_label(prosperity: float) -> str:
        if prosperity >= 0.68:
            return "abondance marchande, étals fournis et bannières neuves"
        if prosperity >= 0.40:
            return "activité mesurée et échanges prudents"
        return "pénurie visible, échoppes closes et rationnement"
