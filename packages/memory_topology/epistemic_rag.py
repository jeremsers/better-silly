"""LAZY-01.1 (B) — RAG Épistémique Modulé par `I_eff` et Re-classé par le Sous-Espace Actif `S(T)`.

- Respecte strictement le plafond `top_k` et `history_turns` dicté par `CognitiveRegime` :
    * `I_eff < low_th` (K=1)  -> `top_k = 1`, `history_turns = 2`
    * `I_eff` médian (K=2)    -> `top_k = 3`, `history_turns = 5`
    * `I_eff > high_th` (K=3) -> `top_k = 6`, `history_turns = 10`
- Re-classe les souvenirs candidats LanceDB selon leur résonance cosinus avec les `anchor_phrase`
  du sous-espace actif `S(T)` du PNJ (deux PNJ aux sous-espaces `S(T)` différents recevant le
  même input priorisent des chroniques différentes).
- 100 % CPU, 0 Mo VRAM.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np

from packages.memory_topology.embedding_bridge import EmbeddingProvider
from packages.schemas.cognitive import ActiveAxisEntry, CognitiveRegime, EntityCognitiveState


@dataclass(frozen=True)
class EpistemicMemoryHit:
    memory_id: str
    node_id: str
    summary_text: str
    base_score: float
    subspace_resonance: float
    final_score: float
    perspective: dict[str, str]
    wikilinks: list[str]


@dataclass(frozen=True)
class EpistemicRecallOutput:
    hits: list[EpistemicMemoryHit]
    applied_top_k: int
    applied_history_turns: int
    active_subspace_coords: list[str]


class EpistemicRagRetriever:
    """Retriever LanceDB conditionné par l'état cognitif `(regime, active_subspace)` du PNJ."""

    def __init__(
        self,
        memory_store: Any,
        embedder: EmbeddingProvider,
        *,
        subspace_weight: float = 0.55,
    ):
        self.memory_store = memory_store
        self.embedder = embedder
        self.subspace_weight = float(np.clip(subspace_weight, 0.0, 1.0))

    def retrieve(
        self,
        *,
        session_id: str,
        ancestor_ids: Sequence[str],
        query: str,
        entity: EntityCognitiveState,
        regime: CognitiveRegime,
        active_subspace: Sequence[ActiveAxisEntry],
        active_witnesses: Sequence[str] | None = None,
        exclude_node_ids: Sequence[str] = (),
        dormant_excluded_ids: set[str] | None = None,
    ) -> EpistemicRecallOutput:
        """Exécute le rappel LanceDB plafonné par `regime.rag_top_k` et re-classé par `S(T)`."""
        top_k = max(1, int(regime.rag_top_k))
        history_turns = max(1, int(regime.history_turns))
        sub_coords = [a.coord_id for a in active_subspace]

        # Sur-échantillonne légèrement les candidats LanceDB avant re-ranking par S(T)
        pool_k = max(top_k * 3, 8)
        raw_hits = self.memory_store.search_memories(
            session_id=session_id,
            ancestor_ids=list(ancestor_ids),
            query=query,
            top_k=pool_k,
            active_witnesses=active_witnesses,
            exclude_node_ids=list(exclude_node_ids),
            hybrid=False,
        )
        if not raw_hits:
            return EpistemicRecallOutput(
                hits=[],
                applied_top_k=top_k,
                applied_history_turns=history_turns,
                active_subspace_coords=sub_coords,
            )

        # Construit le centroïde vectoriel du sous-espace actif S(T) dans l'espace bge-m3 (1024D CPU)
        sub_phrases = [a.anchor_phrase for a in active_subspace if a.anchor_phrase.strip()]
        if not sub_phrases:
            sub_phrases = [ax.anchor_phrase for ax in sorted(entity.axes, key=lambda x: -x.weight)[:2]]
        sub_vecs = np.asarray(self.embedder.embed(sub_phrases), dtype=np.float32)
        sub_weights = np.asarray([max(0.1, a.weight) for a in active_subspace[: len(sub_phrases)]], dtype=np.float32)
        if len(sub_weights) != len(sub_vecs):
            sub_weights = np.ones(len(sub_vecs), dtype=np.float32)
        sub_centroid = (sub_vecs * sub_weights[:, None]).sum(axis=0)
        norm = float(np.linalg.norm(sub_centroid))
        if norm > 1e-12:
            sub_centroid = sub_centroid / norm

        mem_texts = [h.summary_text for h in raw_hits]
        mem_vecs = np.asarray(self.embedder.embed(mem_texts), dtype=np.float32)
        dormant_excl = dormant_excluded_ids or set()

        scored: list[EpistemicMemoryHit] = []
        for idx, hit in enumerate(raw_hits):
            if dormant_excl and hit.memory_id in dormant_excl:
                continue
            mvec = mem_vecs[idx]
            mnorm = float(np.linalg.norm(mvec))
            if mnorm > 1e-12:
                mvec = mvec / mnorm
            # Similarité cosinus avec le sous-espace actif S(T), recalée sur [0, 1]
            cos_sub = float(np.dot(mvec, sub_centroid))
            sub_res = float(np.clip(0.5 * (cos_sub + 1.0), 0.0, 1.0))

            # Score de base issu de LanceDB (distance cosinus -> similarité)
            dist = getattr(hit, "distance", 0.5)
            base_sim = float(np.clip(1.0 - float(dist), 0.0, 1.0))
            final = (1.0 - self.subspace_weight) * base_sim + self.subspace_weight * sub_res

            scored.append(
                EpistemicMemoryHit(
                    memory_id=hit.memory_id,
                    node_id=hit.node_id,
                    summary_text=hit.summary_text,
                    base_score=round(base_sim, 4),
                    subspace_resonance=round(sub_res, 4),
                    final_score=round(final, 4),
                    perspective=dict(getattr(hit, "perspective", {}) or {}),
                    wikilinks=list(getattr(hit, "wikilinks", []) or []),
                )
            )

        scored.sort(key=lambda h: (-h.final_score, h.memory_id))
        return EpistemicRecallOutput(
            hits=scored[:top_k],
            applied_top_k=top_k,
            applied_history_turns=history_turns,
            active_subspace_coords=sub_coords,
        )
