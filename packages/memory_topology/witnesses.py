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


_LEADING_ARTICLE = re.compile(r"^(?:l['’]\s*|(?:le|la|les|the)\s+)")


def normalize_name(name: str) -> str:
    """Clé canonique d'un témoin : minuscules, accents retirés, espaces réduits, article de tête retiré
    (« L'aubergiste » et « aubergiste » désignent le même personnage — défaut révélé par l'essai réel M9)."""
    folded = unicodedata.normalize("NFKD", str(name).strip().lower())
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    folded = re.sub(r"\s+", " ", folded).strip()
    stripped = _LEADING_ARTICLE.sub("", folded).strip()
    return stripped or folded


PLAYER_ALIASES: frozenset[str] = frozenset({
    "joueur", "le joueur", "joueuse", "la joueuse", "player", "the player", "user", "utilisateur", "narrateur",
    "narrator", "moi", "me",
})  # CLN-01 : le joueur (et le narrateur) ne sont jamais des témoins PNJ
MIN_ID_PREFIX = 8  # préfixe d'identifiant d'entité accepté par `resolve_speaker_name`


def _entity_name(value: Any) -> str | None:
    name = value.get("name") if isinstance(value, Mapping) else value
    return name if isinstance(name, str) and name.strip() else None


def resolve_speaker_name(speaker: str, entities: Mapping[str, Any]) -> str:
    """Nom canonique d'un locuteur (CLN-01) : `speaker` égal à l'identifiant d'une entité (casse ignorée), ou préfixe
    non ambigu d'au moins 8 caractères d'un identifiant, devient le nom de l'entité ; sinon il est rendu inchangé.

    `entities` : identifiant -> nom, ou identifiant -> entité (dict portant `name`, comme `world_state.entities`).
    """
    if not isinstance(speaker, str) or not speaker.strip():
        return speaker
    wanted = speaker.strip().casefold()
    names = {str(entity_id).casefold(): name for entity_id, value in entities.items()
             if (name := _entity_name(value)) is not None}
    if wanted in names:
        return names[wanted]
    if len(wanted) >= MIN_ID_PREFIX:
        matches = {name for entity_id, name in names.items() if entity_id.startswith(wanted)}
        if len(matches) == 1:
            return matches.pop()
    return speaker


def normalize_witnesses(names: Iterable[str], entity_names: Mapping[str, Any] | None = None) -> list[str]:
    """Témoins normalisés, dédupliqués et triés ; un identifiant d'entité devient son nom, le joueur est retiré."""
    entity_names = entity_names or {}
    keys = set()
    for name in names:
        raw = str(name).strip()
        if not raw:
            continue
        key = PUBLIC if raw == PUBLIC else normalize_name(resolve_speaker_name(raw, entity_names))
        if key and key not in PLAYER_ALIASES:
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
            key = normalize_name(resolve_speaker_name(char, names)) if char else ""
            if not key or key in PLAYER_ALIASES:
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


def active_witnesses(lineage: Sequence[Any], entity_names: Mapping[str, str] | None = None,
                     locations: Mapping[str, str] | None = None, current_location: str | None = None) -> list[str]:
    """Personnages en scène à l'issue de la lignée (témoins actifs de la requête du tour suivant).

    Recoupement de lieu (CLN-01) : avec `locations` (témoin normalisé -> `location` du World State) et le décor
    courant, un PNJ localisé ailleurs (aucun token significatif commun) est écarté. Lieu inconnu : conservé.
    """
    present = sorted(key for key, leaving in _cast(lineage, entity_names).items() if not leaving)
    if not locations or not current_location:
        return present
    from packages.memory_topology.graph_rag import tokenize_significant  # import local : graph_rag dépend de ce module

    here = tokenize_significant(current_location)
    if not here:
        return present
    kept = []
    for key in present:
        where = tokenize_significant(locations.get(key) or "")
        if not where or where & here:
            kept.append(key)
    return kept


def matches(witnesses: Iterable[str], active: Iterable[str]) -> bool:
    """Un souvenir est accessible s'il est public ou si l'un de ses témoins est présent."""
    stored = set(witnesses)
    return PUBLIC in stored or bool(stored & set(active))
