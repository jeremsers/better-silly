"""CIV-01.3 — Passe 3 : Atterrissage PJ, Habillage d'Ouverture & Archivage `civilization_registry`.

Garantit que la genèse complète (Passes 1 + 2 + 3) ne dépasse jamais 2 appels LLM au total
(1 en Passe 1 + 0 en Passe 2 + max 1 en Passe 3).
"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from typing import Any

from apps.rpg_engine.civilization.chronicle_extractor import ChronicleExtractor
from apps.rpg_engine.civilization.macro_genesis import MacroGenesisGenerator
from apps.rpg_engine.civilization.models import (
    ChronicleEvent,
    CivilizationGenesisBundle,
    LandingPassResult,
    MacroGenesisResult,
    SilentSimulationResult,
)
from apps.rpg_engine.civilization.silent_simulator import SilentCivilizationSimulator
from packages.schemas.cognitive import EntityCognitiveState, SimulationHyperparams

LANDING_PASS_GBNF = r'''
root ::= "{" ws "\"opening_scene_summary\"" ws ":" ws string "," ws "\"anchors\"" ws ":" ws anchor-map ws "}"
anchor-map ::= "{" ws pair ("," ws pair){1,2} ws "}"
pair ::= string ws ":" ws "[" ws string ("," ws string){6,6} ws "]"
string ::= "\"" [^"\\\n]{4,200} "\""
ws ::= [ \t\n\r]*
'''.strip()


class LandingPassGenerator:
    """Sélectionne le territoire d'atterrissage sous tension, habille 2–3 PNJ et archive les 20+ dormants."""

    @staticmethod
    def _pick_landing_territory(simulation: SilentSimulationResult) -> tuple[str, str, float]:
        # Priorise la Marche Frontière à plus haute tension
        ranked = sorted(
            simulation.territory_states,
            key=lambda t: (
                -(t.tension + (0.25 if t.zone_band == "borderland" else 0.0)),
                t.territory_id,
            ),
        )
        chosen = ranked[0]
        return chosen.territory_id, chosen.name, chosen.tension

    @staticmethod
    def _pick_opening_entities(
        simulation: SilentSimulationResult,
        landing_territory_id: str,
        count: int = 3,
    ) -> tuple[list[EntityCognitiveState], list[EntityCognitiveState]]:
        target_n = max(2, min(3, count))
        scored = sorted(
            simulation.final_entities,
            key=lambda e: (
                0 if simulation.entity_territories.get(e.entity_id) == landing_territory_id else 1,
                -len(e.historical_scars),
                e.entity_id,
            ),
        )
        chosen_ids = {e.entity_id for e in scored[:target_n]}
        opening = [e.model_copy(update={"is_materialized": True}) for e in simulation.final_entities if e.entity_id in chosen_ids]
        dormant = [e.model_copy(update={"is_materialized": False}) for e in simulation.final_entities if e.entity_id not in chosen_ids]
        return opening, dormant

    def generate_cpu(
        self,
        macro: MacroGenesisResult,
        simulation: SilentSimulationResult,
        chronicles: list[ChronicleEvent],
        *,
        opening_count: int = 3,
    ) -> LandingPassResult:
        """Passe 3 déterministe 100 % CPU (0 appel LLM, 0 Mo VRAM)."""
        terr_id, terr_name, tension = self._pick_landing_territory(simulation)
        opening, dormant = self._pick_opening_entities(simulation, terr_id, count=opening_count)

        faction_names = {f.faction_id: f.name for f in macro.factions}
        dressed_opening: list[EntityCognitiveState] = []
        for ent in opening:
            fname = faction_names.get(ent.faction, ent.faction)
            new_axes = [
                ax.model_copy(
                    update={
                        "anchor_phrase": f"{ax.anchor_phrase} (héritage de {fname} à {terr_name})",
                    }
                )
                for ax in ent.axes
            ]
            dressed_opening.append(ent.model_copy(update={"axes": new_axes, "is_materialized": True}))

        latest_chron = chronicles[-1].title if chronicles else f"tensions récentes à {terr_name}"
        opening_names = ", ".join(f"[[{e.name}]]" for e in dressed_opening)
        summary = (
            f"Vous arrivez à [[{terr_name}]] (tension {tension:.2f}) dans le sillage de « {latest_chron} ». "
            f"Entre {macro.pole_by_id('pole_a').name} et {macro.pole_by_id('pole_b').name}, "
            f"{opening_names} observent votre venue."
        )

        return LandingPassResult(
            landing_territory_id=terr_id,
            landing_territory_name=terr_name,
            opening_scene_summary=summary,
            opening_entities=dressed_opening,
            civilization_registry=dormant,
            chronicles=chronicles,
            llm_calls_used=0,
        )

    async def generate_with_llm(
        self,
        macro: MacroGenesisResult,
        simulation: SilentSimulationResult,
        chronicles: list[ChronicleEvent],
        llm_callable: Callable[[str, str], Awaitable[str]],
        *,
        opening_count: int = 3,
    ) -> LandingPassResult:
        """Passe 3 avec 1 seul appel LLM Slot 0 + GBNF pour habiller les 2–3 PNJ d'ouverture."""
        base = self.generate_cpu(macro, simulation, chronicles, opening_count=opening_count)
        prompt = (
            f"Territoire d'atterrissage : {base.landing_territory_name}\n"
            f"PNJ d'ouverture : {[e.name for e in base.opening_entities]}\n"
            "Rédige un résumé d'ouverture et 7 phrases d'ancrage incarnées par PNJ en JSON strict."
        )
        raw_json = await llm_callable(prompt, LANDING_PASS_GBNF)
        parsed: dict[str, Any] = json.loads(raw_json)
        anchors_map = parsed.get("anchors") or {}
        dressed: list[EntityCognitiveState] = []
        for ent in base.opening_entities:
            phrases = anchors_map.get(ent.name) or anchors_map.get(ent.entity_id)
            if isinstance(phrases, list) and len(phrases) == 7:
                new_axes = [
                    ax.model_copy(update={"anchor_phrase": str(phrases[i])[:200]})
                    for i, ax in enumerate(ent.axes)
                ]
                dressed.append(ent.model_copy(update={"axes": new_axes, "is_materialized": True}))
            else:
                dressed.append(ent)

        return base.model_copy(
            update={
                "opening_scene_summary": str(parsed.get("opening_scene_summary") or base.opening_scene_summary),
                "opening_entities": dressed,
                "llm_calls_used": 1,
            }
        )


async def run_full_civilization_genesis(
    founding_phrase: str,
    seed: int,
    *,
    hp: SimulationHyperparams | None = None,
    population_size: int = 28,
    pass1_llm: Callable[[str, str], Awaitable[str]] | None = None,
    pass3_llm: Callable[[str, str], Awaitable[str]] | None = None,
    memory_store: Any | None = None,
    session_id: str | None = None,
    node_id: str | None = None,
) -> CivilizationGenesisBundle:
    """Orchestre les Passes 1 + 2 + 3 + Pré-seeding décors (max 2 appels LLM au total)."""
    hp_obj = hp or SimulationHyperparams()
    progress: list[dict[str, Any]] = []

    # Passe 1 : Cristallisation macroscopique (0 ou 1 appel LLM)
    macro_gen = MacroGenesisGenerator()
    if pass1_llm is not None:
        macro = await macro_gen.generate_with_llm(founding_phrase, seed, pass1_llm, hp=hp_obj)
    else:
        macro = macro_gen.generate_cpu(founding_phrase, seed, hp=hp_obj)
    progress.append({"pass": 1, "name": "macro_genesis", "status": "done", "llm_calls": macro.llm_calls_used})

    # Passe 2 : Simulation silencieuse multi-générationnelle CPU (0 appel LLM)
    sim = SilentCivilizationSimulator().simulate(macro, hp=hp_obj, population_size=population_size, seed=seed)
    progress.append({"pass": 2, "name": "silent_simulation", "status": "done", "llm_calls": 0, "elapsed_ms": sim.elapsed_ms})

    # Extraction des chroniques + indexation LanceDB si MemoryStore fourni
    extractor = ChronicleExtractor()
    chronicles = extractor.extract(macro, sim, hp=hp_obj)
    if memory_store is not None and session_id and node_id:
        extractor.index_in_memory_store(memory_store, session_id=session_id, node_id=node_id, chronicles=chronicles)

    # Passe 3 : Atterrissage PJ & archivage civilization_registry (0 ou 1 appel LLM)
    landing_gen = LandingPassGenerator()
    if pass3_llm is not None:
        landing = await landing_gen.generate_with_llm(macro, sim, chronicles, pass3_llm)
    else:
        landing = landing_gen.generate_cpu(macro, sim, chronicles)
    progress.append({"pass": 3, "name": "landing_and_registry", "status": "done", "llm_calls": landing.llm_calls_used})

    # CIV-01.4 : Pré-seeding procédural des archétypes de décors
    from apps.rpg_engine.forge.location_seeder import LocationSeeder

    seeder = LocationSeeder()
    location_seeds = [card.model_dump(mode="json") for card in seeder.seed_world_locations(macro, sim, landing)]

    total_llm = macro.llm_calls_used + landing.llm_calls_used
    assert total_llm <= 2, f"Civilization genesis exceeded max 2 LLM calls: {total_llm}"

    return CivilizationGenesisBundle(
        seed=seed,
        founding_phrase=founding_phrase.strip(),
        macro=macro,
        simulation=sim,
        landing=landing,
        location_seeds=location_seeds,
        total_llm_calls=total_llm,
        pass_progress=progress,
    )
