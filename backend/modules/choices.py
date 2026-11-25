"""Mode « Flemme / Low-Input » (UI-01, M9) — 4 choix pondérés sur des axes invariants et prévisibles.

    raison   : observer, questionner précisément, négocier rationnellement, temporiser
    empathie : apaiser, rassurer, chercher un terrain d'entente, faire appel à la confiance
    audace   : confronter, exiger, intimider, agir sans détour
    detour   : esquiver, bluffer, changer de sujet, dissimuler ses intentions

Le World Updater (Sidecar, Contrat 3) propose ces choix à chaque tour. Le repli déterministe ci-dessous les complète
ou les remplace (World Updater coupé, mode pur, Sidecar en échec, choix LLM incomplets, anciens nœuds) : le mode
« Flemme » reste toujours utilisable, sans appel LLM.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from typing import Any

from backend.database import Database
from backend.memory.witnesses import active_witnesses, normalize_name
from backend.models.contracts import AXES, CHOICE_TEXT_MAX, clean_choices

# Gabarits par axe : (étiquette, texte avec PNJ, texte sans PNJ). `{npc}` : PNJ présent ; `{place}` : décor.
TEMPLATES: dict[str, list[tuple[str, str, str]]] = {
    "raison": [
        ("Observer attentivement", "J'observe {place} en silence, attentif au moindre détail, avant de parler à {npc}.",
         "J'observe {place} en silence, attentif au moindre détail."),
        ("Questionner précisément", "{npc}, une question précise : que s'est-il réellement passé ici ?",
         "Je cherche une explication précise à ce qui vient de se passer."),
        ("Négocier calmement", "Je propose calmement un arrangement raisonnable à {npc}.",
         "Je prends le temps de peser calmement chaque option."),
    ],
    "empathie": [
        ("Rassurer", "Je m'adresse doucement à {npc} : je ne suis pas venu en ennemi.",
         "Je respire lentement et j'essaie d'apaiser la tension."),
        ("Chercher un terrain d'entente", "Je dis à {npc} que nous voulons peut-être la même chose, au fond.",
         "Je cherche ce qui pourrait rapprocher chacun ici."),
        ("Inspirer confiance", "Je montre mes mains ouvertes à {npc} : il peut me faire confiance.",
         "J'adopte une attitude ouverte et bienveillante."),
    ],
    "audace": [
        ("Exiger des réponses", "J'exige des réponses de {npc}, tout de suite et sans détour.",
         "J'avance d'un pas décidé, prêt à forcer le destin."),
        ("Confronter", "Je soutiens le regard de {npc} : assez de mensonges.",
         "Je décide d'agir sans attendre la permission de personne."),
        ("Mettre la pression", "Je frappe du plat de la main : {npc}, ma patience a des limites.",
         "Je hausse le ton pour que chacun comprenne que je ne plaisante pas."),
    ],
    "detour": [
        ("Changer de sujet", "Je change de sujet avec un sourire pour gagner du temps face à {npc}.",
         "Je détourne l'attention vers un détail anodin de {place}."),
        ("Bluffer", "Je laisse entendre à {npc} que j'en sais bien plus que je ne le dis.",
         "Je fais semblant d'avoir déjà tout compris."),
        ("Feindre l'indifférence", "Je hausse les épaules devant {npc}, comme si tout cela m'était égal.",
         "Je feins l'indifférence et observe qui se trahit le premier."),
    ],
}


def _variant(seed: str, axis: str, count: int) -> int:
    return int.from_bytes(hashlib.sha1(f"{seed}:{axis}".encode()).digest()[:4], "big") % count


def fallback_choices(scene: str | None, present: Sequence[str], seed: str = "") -> list[dict[str, str]]:
    """4 choix déterministes (un par axe, dans l'ordre) construits sur le décor et le premier PNJ présent."""
    npc = next((name for name in present if name and name.strip()), None)
    place = (scene or "").split(",")[0].strip() or "les lieux"
    choices = []
    for axis in AXES:
        label, with_npc, alone = TEMPLATES[axis][_variant(seed, axis, len(TEMPLATES[axis]))]
        text = (with_npc if npc else alone).format(npc=npc or "", place=place)
        choices.append({"axis": axis, "label": label, "text": text[:CHOICE_TEXT_MAX], "source": "fallback"})
    return choices


def complete_choices(llm: Sequence[dict[str, Any]], fallback: Sequence[dict[str, str]]) -> dict[str, Any]:
    """Choix du LLM (nettoyés) complétés axe par axe par le repli : `{source: llm | mixed | fallback, items}`."""
    by_axis = {c["axis"]: {**c, "source": "llm"} for c in clean_choices(list(llm))}
    items = [by_axis.get(f["axis"], f) for f in fallback]
    sources = {item["source"] for item in items}
    return {"source": sources.pop() if len(sources) == 1 else "mixed", "items": items}


def presence(db: Database, node_id: str) -> list[str]:
    """Noms affichables des personnages en scène à l'issue du nœud (Stage, identifiants résolus)."""
    node = db.get_node(node_id)
    entities = db.list_entities(node.session_id, include_deleted=True)
    names = {e.id: e.name for e in entities}
    display = {normalize_name(e.name): e.name for e in entities}
    return [display.get(key, key.title()) for key in active_witnesses(db.get_lineage(node_id), names)]


def node_choices(db: Database, node_id: str) -> dict[str, Any] | None:
    """Choix exposés pour un nœud : ceux persistés par le Sidecar, sinon le repli déterministe. None si pas d'état."""
    state = db.get_node_state(node_id)
    if state is None:
        return None
    persisted = state.sidecar_metadata.get("choices")
    if isinstance(persisted, dict) and persisted.get("items"):
        return persisted
    scene = (state.sidecar_metadata.get("scene") or {}).get("cue")
    return {"source": "fallback", "items": fallback_choices(scene, presence(db, node_id), seed=node_id)}
