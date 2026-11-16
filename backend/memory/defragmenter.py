"""« Sommeil profond » de lignée (COG-03) — défragmentation mémorielle 100 % CPU, sans appel LLM.

Exécuté en fin de Sidecar (MOD-E1), après l'indexation du souvenir du nœud courant. Ce souvenir est comparé aux
souvenirs actifs de la même lignée qui partagent au moins un témoin (`*` partage avec tous) :

- Cas A — fusion par suréchantillonnage (Société miniature, P26) : cos ≥ 0,85 ET ≥ 1 token significatif commun.
  Le souvenir courant devient la synthèse (résumé + « — Rappel : … » si l'ancien apporte un détail, borné à 600
  caractères et ré-encodé sur CPU ; union des témoins, wikilinks et projections — la plus récente prévaut ;
  importance = min(1, max(I_old, I_new) + 0,05)).
- Cas B — évolution d'arbitrage (P49, P52, P53) : 0,72 ≤ cos < 0,85, importance du nouveau ≥ 0,70 et un témoin
  commun doté d'une projection dans les deux souvenirs : la projection devient
  `[Évolution d'Arbitrage] (Avant : …) -> Maintenant : …`.

Dans les deux cas, l'ancien souvenir n'est jamais réécrit : il reçoit le nœud courant dans `superseded_by_json`, ce qui ne le
masque que dans les lignées contenant ce nœud (immuabilité du DAG, P53).
"""

from __future__ import annotations

import json
import logging
import math
from collections.abc import Sequence
from typing import Any

from backend.memory.graph_rag import extract_wikilinks, tokenize_significant
from backend.memory.memory_store import MemoryStore
from backend.memory.witnesses import PUBLIC, normalize_name

logger = logging.getLogger("orchestrator.memory.defrag")

MERGE_COSINE = 0.85
ARBITRAGE_COSINE = 0.72
ARBITRAGE_MIN_IMPORTANCE = 0.70
IMPORTANCE_BOOST = 0.05
MAX_SUMMARY_CHARS = 600
ARBITRAGE_TAG = "[Évolution d'Arbitrage]"
_NOW = "-> Maintenant : "


def cosine_similarity(v1: Sequence[float], v2: Sequence[float]) -> float:
    """Similarité cosinus en pur Python (`math.sqrt`) — aucun accélérateur, 0 Mo de VRAM."""
    dot = sum(a * b for a, b in zip(v1, v2, strict=False))
    norm1 = math.sqrt(sum(a * a for a in v1))
    norm2 = math.sqrt(sum(b * b for b in v2))
    if norm1 == 0.0 or norm2 == 0.0:
        return 0.0
    return dot / (norm1 * norm2)


def _latest(note: str) -> str:
    """Posture courante d'une projection, sans imbriquer les marqueurs d'arbitrage successifs."""
    return note.rsplit(_NOW, 1)[1].strip() if ARBITRAGE_TAG in note and _NOW in note else note.strip()


def _recall(summary: str, old: str) -> str:
    """Synthèse déterministe : résumé courant + rappel de l'ancien, bornée à `MAX_SUMMARY_CHARS`."""
    combined = f"{summary} — Rappel : {old}"
    if len(combined) <= MAX_SUMMARY_CHARS:
        return combined
    room = MAX_SUMMARY_CHARS - len(summary) - len(" — Rappel : …")
    return f"{summary} — Rappel : {old[:room].rstrip()}…" if room > 20 else summary


class LineageDefragmenter:
    def __init__(self, store: MemoryStore):
        self._store = store

    def consolidate_branch_memories(self, session_id: str, current_node_id: str, ancestor_ids: Sequence[str],
                                    new_memory: dict[str, Any]) -> dict[str, Any]:
        row = self._store.get_memory(new_memory["memory_id"])
        if row is None:
            return {"status": "skipped", "reason": "memory not found"}
        olds = self._store.lineage_rows(session_id, [a for a in ancestor_ids if a != current_node_id])
        new_vector = list(row["vector"])
        new_importance = float(row["importance_score"])
        new_witnesses = set(json.loads(row["witnesses_json"] or "[]"))
        summary = row["summary_text"]
        importance = new_importance
        witnesses = set(new_witnesses)
        perspectives: dict[str, str] = json.loads(row["perspective_json"] or "{}")
        links: list[str] = json.loads(row["wikilinks_json"] or "[]")
        merged: list[dict[str, Any]] = []
        arbitrage: list[dict[str, Any]] = []

        ranked = sorted(((cosine_similarity(new_vector, list(old["vector"])), old) for old in olds),
                        key=lambda item: (-item[0], item[1]["memory_id"]))
        for cos, old in ranked:
            old_witnesses = set(json.loads(old["witnesses_json"] or "[]"))
            if not (PUBLIC in old_witnesses or PUBLIC in new_witnesses or old_witnesses & new_witnesses):
                continue
            entry = {"node_id": old["node_id"], "memory_id": old["memory_id"], "cosine": round(cos, 4)}
            old_perspectives: dict[str, str] = json.loads(old["perspective_json"] or "{}")
            if cos >= MERGE_COSINE and tokenize_significant(row["summary_text"]) & tokenize_significant(
                    old["summary_text"]):
                # Cas A : le détail complémentaire de l'ancien souvenir est conservé dans la synthèse.
                if tokenize_significant(old["summary_text"]) - tokenize_significant(summary):
                    summary = _recall(summary, old["summary_text"])
                witnesses |= old_witnesses
                links += [link for link in json.loads(old["wikilinks_json"] or "[]")
                          if normalize_name(link) not in {normalize_name(x) for x in links}]
                perspectives = {**old_perspectives, **perspectives}
                importance = min(1.0, max(importance, float(old["importance_score"])) + IMPORTANCE_BOOST)
                self._store.mark_superseded(old["memory_id"], current_node_id)
                merged.append(entry)
            elif ARBITRAGE_COSINE <= cos < MERGE_COSINE and new_importance >= ARBITRAGE_MIN_IMPORTANCE:
                shared = sorted(k for k in (old_witnesses & new_witnesses) - {PUBLIC}
                                if k in old_perspectives and k in perspectives)
                if not shared:
                    continue
                # Cas B : le PNJ garde la mémoire de son évolution dans un seul slot.
                for key in shared:
                    perspectives[key] = (f"{ARBITRAGE_TAG} (Avant : {_latest(old_perspectives[key])}) "
                                         f"{_NOW}{_latest(perspectives[key])}")
                self._store.mark_superseded(old["memory_id"], current_node_id)
                arbitrage.append({**entry, "witnesses": shared})

        if not merged and not arbitrage:
            return {"status": "unchanged", "compared": len(olds), "merged": [], "arbitrage": []}
        links += [link for link in extract_wikilinks("\n".join([summary, *perspectives.values()]))
                  if normalize_name(link) not in {normalize_name(x) for x in links}]
        values: dict[str, Any] = {
            "importance_score": float(importance),
            "witnesses_json": json.dumps(sorted(witnesses), ensure_ascii=False),
            "perspective_json": json.dumps(dict(sorted(perspectives.items())), ensure_ascii=False),
            "wikilinks_json": json.dumps(links, ensure_ascii=False),
        }
        if summary != row["summary_text"]:
            values["summary_text"] = summary
            values["vector"] = self._store.embedder.embed([summary])[0].tolist()  # ré-encodage CPU (bge-m3)
        self._store.update_memory(row["memory_id"], values)
        logger.info("lineage defrag at node %s: %d merged, %d arbitrage", current_node_id, len(merged),
                    len(arbitrage))
        return {"status": "consolidated", "compared": len(olds), "merged": merged, "arbitrage": arbitrage,
                "importance": round(importance, 4), "summary_rewritten": "summary_text" in values}
