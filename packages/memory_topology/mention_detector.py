"""LAZY-01.1 (A) — Détecteur rapide de mentions (`[[wikilinks]]`, noms, lignées, alias de décors).

Exécution 100 % CPU (< 2 ms sur 500 mots contre 50+ entités) par regex pré-compilée
insensible à la casse et aux accents (NFKD folding).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Literal, Sequence

from packages.schemas.cognitive import EntityCognitiveState

MentionKind = Literal["wikilink", "direct_name", "lineage", "location_alias", "stage_cue_enter"]

_WIKILINK_RE = re.compile(r"\[\[([^\[\]]{2,80})\]\]")
_STAGE_ENTER_RE = re.compile(
    r"(?:stage_cue\s*[:=]\s*enter|entre\s+en\s+sc[èe]ne|fait\s+son\s+entr[ée]e|"
    r"\"action\"\s*:\s*\"enter\"|je\s+m'adresse\s+[àa]|interpelle)",
    re.IGNORECASE,
)


def fold_text(text: str) -> str:
    """Normalise casse + accents pour appariement rapide insensible aux diacritiques."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return stripped.lower()


@dataclass(frozen=True)
class DetectedMention:
    entity_id: str
    entity_name: str
    matched_text: str
    mention_kind: MentionKind
    is_materialized: bool
    is_direct_cue: bool = False


class MentionDetector:
    """Index léger pré-compilé sur `civilization_registry` et les alias de lieux."""

    def __init__(
        self,
        entities: Sequence[EntityCognitiveState],
        *,
        location_aliases: Sequence[str] = (),
    ):
        self._entities_by_id: dict[str, EntityCognitiveState] = {e.entity_id: e for e in entities}
        # Map terme normalisé -> liste d'entités (gère les lignées partagées / homonymes)
        self._term_to_targets: dict[str, list[tuple[str, MentionKind]]] = {}
        self._location_aliases: set[str] = {fold_text(a) for a in location_aliases if a.strip()}

        for ent in entities:
            full_norm = fold_text(ent.name).strip()
            if len(full_norm) >= 2:
                self._register_term(full_norm, ent.entity_id, "direct_name")

            # Prénom et nom de famille / titre (mots >= 4 caractères pour éviter les faux positifs)
            parts = [p for p in re.split(r"[\s'\-]+", full_norm) if len(p) >= 4]
            if len(parts) >= 2:
                # Nom de famille (dernier token) -> lineage
                self._register_term(parts[-1], ent.entity_id, "lineage")

            # Lignée explicite (ex: "lin_03_brumeval" -> "brumeval")
            if ent.lineage:
                lin_norm = fold_text(ent.lineage).strip()
                self._register_term(lin_norm, ent.entity_id, "lineage")
                lin_tail = lin_norm.split("_")[-1]
                if len(lin_tail) >= 4:
                    self._register_term(lin_tail, ent.entity_id, "lineage")

        # Regex union triée par longueur décroissante (longest match first, bornes de mots strictes)
        all_terms = sorted(
            set(self._term_to_targets.keys()) | self._location_aliases,
            key=len,
            reverse=True,
        )
        if all_terms:
            pattern = r"(?<![a-z0-9_])(?:" + "|".join(re.escape(t) for t in all_terms) + r")(?![a-z0-9_])"
            self._regex: re.Pattern[str] | None = re.compile(pattern)
        else:
            self._regex = None

    def _register_term(self, term: str, entity_id: str, kind: MentionKind) -> None:
        bucket = self._term_to_targets.setdefault(term, [])
        entry = (entity_id, kind)
        if entry not in bucket:
            bucket.append(entry)

    def detect(self, text: str) -> list[DetectedMention]:
        """Retourne toutes les mentions détectées (dédupliquées par `entity_id`, priorité `stage_cue`/`wikilink`)."""
        if not text:
            return []
        has_enter_cue = _STAGE_ENTER_RE.search(text) is not None
        found: dict[str, DetectedMention] = {}
        priority = {"stage_cue_enter": 4, "wikilink": 3, "direct_name": 2, "lineage": 1, "location_alias": 0}

        # 1. Wikilinks explicites `[[Nom]]`
        for m in _WIKILINK_RE.finditer(text):
            raw_inner = m.group(1).strip()
            norm_inner = fold_text(raw_inner)
            targets = self._term_to_targets.get(norm_inner, [])
            if not targets:
                # Tente sous-tokens dans le wikilink (ex: `[[Archiviste Vane]]` -> `vane`)
                for tok in re.split(r"[\s'\-]+", norm_inner):
                    if tok in self._term_to_targets:
                        targets = self._term_to_targets[tok]
                        break
            for eid, _kind in targets:
                ent = self._entities_by_id[eid]
                mk: MentionKind = "stage_cue_enter" if has_enter_cue else "wikilink"
                cand = DetectedMention(
                    entity_id=eid,
                    entity_name=ent.name,
                    matched_text=raw_inner,
                    mention_kind=mk,
                    is_materialized=ent.is_materialized,
                    is_direct_cue=has_enter_cue,
                )
                prev = found.get(eid)
                if prev is None or priority[mk] > priority[prev.mention_kind]:
                    found[eid] = cand

        # 2. Balayage texte libre (noms, lignées, alias de lieux)
        if self._regex is not None:
            folded = fold_text(text)
            for m in self._regex.finditer(folded):
                term = m.group(0)
                if term in self._location_aliases and term not in self._term_to_targets:
                    key = f"loc::{term}"
                    if key not in found:
                        found[key] = DetectedMention(
                            entity_id=key,
                            entity_name=term,
                            matched_text=term,
                            mention_kind="location_alias",
                            is_materialized=True,
                            is_direct_cue=False,
                        )
                    continue
                for eid, kind in self._term_to_targets.get(term, []):
                    ent = self._entities_by_id[eid]
                    mk = "stage_cue_enter" if has_enter_cue else kind
                    cand = DetectedMention(
                        entity_id=eid,
                        entity_name=ent.name,
                        matched_text=term,
                        mention_kind=mk,
                        is_materialized=ent.is_materialized,
                        is_direct_cue=has_enter_cue,
                    )
                    prev = found.get(eid)
                    if prev is None or priority[mk] > priority[prev.mention_kind]:
                        found[eid] = cand

        return sorted(found.values(), key=lambda x: (-priority[x.mention_kind], x.entity_id))
