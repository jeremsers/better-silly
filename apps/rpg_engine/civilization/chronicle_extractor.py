"""CIV-01.3 — Extracteur de Chroniques Historiques & Indexation LanceDB (`witnesses=["*"]`).

Filtre les événements majeurs de la Passe 2 dont `delta_magnitude >= milestone_delta_threshold`,
construit les `ChronicleEvent` enrichis de `[[wikilinks]]` et des lectures divergentes entre pôles,
puis les indexe dans LanceDB (`backend/memory/memory_store.py`, embeddings `bge-m3` CPU, 0 Mo VRAM).
"""

from __future__ import annotations

import time
from typing import Any

from apps.rpg_engine.civilization.models import (
    ChronicleEvent,
    MacroGenesisResult,
    SilentSimulationResult,
)
from apps.rpg_engine.civilization.silent_simulator import EVENT_KIND_LABELS_FR
from packages.schemas.cognitive import SimulationHyperparams


class ChronicleExtractor:
    """Extrait les jalons historiques et les indexe optionnellement dans LanceDB (`MemoryStore`)."""

    def extract(
        self,
        macro: MacroGenesisResult,
        simulation: SilentSimulationResult,
        *,
        hp: SimulationHyperparams | None = None,
        max_chronicles: int = 24,
    ) -> list[ChronicleEvent]:
        hp_obj = hp or SimulationHyperparams()
        threshold = hp_obj.milestone_delta_threshold

        faction_names = {f.faction_id: f.name for f in macro.factions}
        pole_a_name = macro.pole_by_id("pole_a").name
        pole_b_name = macro.pole_by_id("pole_b").name

        milestones = [ev for ev in simulation.events if ev.delta_magnitude >= threshold]
        # Si aucun événement n'a franchi le seuil (seuil extrême), conserve le plus fort pour éviter une chronique vide
        if not milestones and simulation.events:
            milestones = [max(simulation.events, key=lambda e: e.delta_magnitude)]

        milestones.sort(key=lambda e: (-e.delta_magnitude, e.generation, e.cycle))
        selected = sorted(milestones[:max_chronicles], key=lambda e: (e.generation, e.cycle))

        chronicles: list[ChronicleEvent] = []
        for idx, ev in enumerate(selected, start=1):
            fac_links = [f"[[{faction_names[fid]}]]" for fid in ev.affected_factions if fid in faction_names]
            wikilinks = [f"[[{ev.territory_name}]]", f"[[{pole_a_name}]]", f"[[{pole_b_name}]]", *fac_links]
            # Déduplique tout en préservant l'ordre
            seen: set[str] = set()
            unique_links = [w for w in wikilinks if not (w in seen or seen.add(w))]

            def _cap(s: str) -> str:
                s_clean = s.strip()
                return (s_clean[0].upper() + s_clean[1:]) if s_clean else s_clean

            pa_interp = _cap(ev.pole_a_narrative)
            pb_interp = _cap(ev.pole_b_narrative)
            fr_noun = EVENT_KIND_LABELS_FR.get(ev.event_kind, (ev.event_kind, ev.event_kind, f"de {ev.event_kind}"))[0]
            title = f"Chronique G{ev.generation}·C{ev.cycle} — {fr_noun.capitalize()} à {ev.territory_name}"
            summary_text = (
                f"{title} : {ev.objective_summary} "
                f"Lecture {_cap(pole_a_name)} : {pa_interp} "
                f"Lecture {_cap(pole_b_name)} : {pb_interp} "
                f"Liens : {' '.join(unique_links)}."
            )
            chronicles.append(
                ChronicleEvent(
                    chronicle_id=f"chr_{simulation.seed}_{idx:03d}",
                    generation=ev.generation,
                    cycle=ev.cycle,
                    territory_id=ev.territory_id,
                    territory_name=ev.territory_name,
                    title=title,
                    summary_text=summary_text,
                    pole_a_interpretation=pa_interp,
                    pole_b_interpretation=pb_interp,
                    divergence_gap=ev.divergence_gap,
                    delta_magnitude=ev.delta_magnitude,
                    wikilinks=unique_links,
                    witnesses=["*"],
                )
            )
        return chronicles

    def index_in_memory_store(
        self,
        memory_store: Any,
        *,
        session_id: str,
        node_id: str,
        chronicles: list[ChronicleEvent],
    ) -> list[str]:
        """Indexe chaque `ChronicleEvent` dans LanceDB (`MemoryStore.add_memory`) avec `witnesses=["*"]`."""
        inserted_ids: list[str] = []
        for ch in chronicles:
            importance = max(0.35, min(1.0, 0.45 + 0.40 * ch.delta_magnitude))
            perspectives = {
                "pole_a": ch.pole_a_interpretation,
                "pole_b": ch.pole_b_interpretation,
            }
            mid = memory_store.add_memory(
                session_id=session_id,
                node_id=node_id,
                text=ch.summary_text,
                importance=round(importance, 4),
                witnesses=list(ch.witnesses),
                perspective_notes=perspectives,
            )
            inserted_ids.append(mid)
        return inserted_ids
