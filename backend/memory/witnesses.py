"""Témoins épistémiques (COG-01) : normalisation des noms et présence sur scène reconstruite depuis le Stage.

Le monde ne porte pas de liste `active_characters` : la distribution est dérivée des `stage_cue` de la lignée
(mêmes règles que le Stage MM-03, `frontend/src/utils/stage.ts`) :
- `enter` / `update` mettent un personnage en scène, `exit` le fait sortir à l'issue du tour ;
- un locuteur `dialogue` absent de la scène y entre implicitement ;
- au tour suivant, les sorties du tour précédent sont effectives.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

PUBLIC = "*"  # événement public : connu de tous (et souvenirs antérieurs à M8)
PERSPECTIVE_MIN_IMPORTANCE = 0.65  # projections colorées réservées aux événements marquants (D10, P10)


def normalize_name(name: str) -> str:
    """Clé canonique d'un témoin : minuscules, accents retirés, espaces réduits."""
    folded = unicodedata.normalize("NFKD", str(name).strip().lower())
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", folded).strip()


def normalize_witnesses(names: Iterable[str], entity_names: Mapping[str, str] | None = None) -> list[str]:
    """Témoins normalisés, dédupliqués et triés ; un identifiant d'entité est remplacé par son nom."""
    entity_names = entity_names or {}
    keys = set()
    for name in names:
        raw = str(name).strip()
        if not raw:
            continue
        key = PUBLIC if raw == PUBLIC else normalize_name(entity_names.get(raw, raw))
        if key:
            keys.add(key)
    return sorted(keys)


def _events(node: Any) -> list[dict[str, Any]]:
    metadata = node.get("xray_metadata") if isinstance(node, Mapping) else getattr(node, "xray_metadata", None)
    events = (metadata or {}).get("events") or []
    return [e for e in events if isinstance(e, dict)]


def _cast(lineage: Sequence[Any], entity_names: Mapping[str, str] | None = None) -> dict[str, bool]:
    """Distribution à l'issue de la lignée : clé normalisée -> sortie pendant le dernier tour (`leaving`).

    Un LLM réel désigne parfois un personnage par son identifiant d'entité (lu au Bloc 1) : `entity_names`
    (id -> nom) le ramène au nom canonique.
    """
    names = entity_names or {}
    cast: dict[str, bool] = {}
    for position, node in enumerate(lineage):
        if position > 0:
            cast = {key: leaving for key, leaving in cast.items() if not leaving}
        for event in _events(node):
            data = event.get("data") or {}
            char = data.get("char").strip() if isinstance(data.get("char"), str) else ""
            key = normalize_name(names.get(char, char)) if char else ""
            if not key:
                continue
            if event.get("event") == "stage_cue":
                if data.get("action") == "exit":
                    if key in cast:
                        cast[key] = True
                else:
                    cast[key] = False
            elif event.get("event") == "text_chunk" and data.get("kind") == "dialogue" and key not in cast:
                cast[key] = False
    return cast


def turn_witnesses(lineage: Sequence[Any], entity_names: Mapping[str, str] | None = None) -> list[str]:
    """Témoins du dernier tour de la lignée : présents pendant le tour, sorties de ce tour comprises."""
    return sorted(_cast(lineage, entity_names))


def active_witnesses(lineage: Sequence[Any], entity_names: Mapping[str, str] | None = None) -> list[str]:
    """Personnages en scène à l'issue de la lignée (témoins actifs de la requête du tour suivant)."""
    return sorted(key for key, leaving in _cast(lineage, entity_names).items() if not leaving)


def matches(witnesses: Iterable[str], active: Iterable[str]) -> bool:
    """Un souvenir est accessible s'il est public ou si l'un de ses témoins est présent."""
    stored = set(witnesses)
    return PUBLIC in stored or bool(stored & set(active))
