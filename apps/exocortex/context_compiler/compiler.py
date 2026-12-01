"""Compilateur de Contexte Topologique (`ContextCompiler`) en mode `AMPLIFICATION` — EXO-01.2.

Remplace le RAG plat par une instance du noyau cognitif `packages/cognitive_core` configurée en
`CognitiveMode = "AMPLIFICATION"` (sigma_I = 0, plafond Halford strict K <= 3, anti-fermeture
sémantique `SeamHoldDirective`) couplée à `packages/memory_topology` (LanceDB `bge-m3` CPU +
`SQLiteKnowledgeGraph` à 1–2 sauts avec contre-arête forcée `contredit` / `bloque`).

Invariants :
- `0 Mo` VRAM (100 % CPU).
- Latence CPU `< 50 ms` sur cache `bge-m3` chaud.
- Plafond Halford strict `K <= 3`.
- Zéro décimale brute et zéro fuite d'identifiant technique dans `[Contexte compilé]`.
"""

from __future__ import annotations

import time
from typing import Literal, Sequence

import numpy as np

from packages.cognitive_core.bipolar_projection import (
    project_axis_bipolar,
    project_axis_unidirectional,
)
from packages.cognitive_core.embedding_interface import EmbeddingProvider
from packages.cognitive_core.isomorphism import enforce_halford_k
from packages.cognitive_core.transmission import contains_technical_leak, sanitize_no_leaks
from packages.memory_topology.lancedb_store import LanceNoteStore
from packages.memory_topology.sqlite_graph import SQLiteKnowledgeGraph
from packages.schemas.cognitive import (
    SeamHoldDirective,
    SimulationHyperparams,
    TopologicalSignature,
)
from packages.schemas.exocortex import (
    CompiledContextItem,
    CompiledContextResult,
    GraphNeighbor,
    ObsidianNote,
    ProjectAxisSpec,
)


def default_exocortex_axes() -> list[ProjectAxisSpec]:
    """Jeu d'axes analytiques par défaut combinant `BIPOLAR` et `UNIDIRECTIONAL` (intensité pure)."""
    return [
        ProjectAxisSpec(
            axis_id="execution_velocity",
            short_label="vélocité de livraison",
            anchor_pos="accélérer la mise en production, livrer rapidement et réduire la latence de déploiement",
            anchor_neg="geler les livraisons, reporter la mise en production et suspendre le déploiement",
            weight=0.82,
            density=0.72,
            polarity_mode="BIPOLAR",
        ),
        ProjectAxisSpec(
            axis_id="architectural_integrity",
            short_label="intégrité architecturale et conformité",
            anchor_pos="garantir la conformité sécurité, la traçabilité complète et la résilience architecturale",
            anchor_neg="contourner les audits, introduire une régression critique ou violer les contraintes système",
            weight=0.86,
            density=0.80,
            polarity_mode="BIPOLAR",
        ),
        ProjectAxisSpec(
            axis_id="resource_sustainability",
            short_label="sobriété mémoire et coût",
            anchor_pos="maîtriser la consommation mémoire, la sobriété CPU et les coûts d'exploitation",
            anchor_neg="saturer la mémoire VRAM, exploser les coûts cloud ou surcharger le matériel local",
            weight=0.76,
            density=0.68,
            polarity_mode="BIPOLAR",
        ),
        ProjectAxisSpec(
            axis_id="operational_urgency",
            short_label="urgence opérationnelle",
            anchor_pos="incident critique imminent, blocage de production ou risque de perte irréversible",
            anchor_neg="",
            weight=0.74,
            density=0.74,
            polarity_mode="UNIDIRECTIONAL",
            ambient_floor=0.35,
            kappa_uni=2.5,
        ),
    ]


def _sign_literal(value: float, eps: float = 1e-6) -> Literal[-1, 0, 1]:
    if value > eps:
        return 1
    if value < -eps:
        return -1
    return 0


def _axis_polarity_lit(value: float, threshold: float) -> Literal["+", "-", "0"]:
    if abs(value) < threshold:
        return "0"
    return "+" if value > 0.0 else "-"


class FlatRagBaseline:
    """Baseline RAG plat (cosinus LanceDB uniquement, sans graphe SQLite ni anti-fermeture) pour ablation Sonde 10."""

    def __init__(self, store: LanceNoteStore) -> None:
        self.store = store

    def compile(self, query: str, *, top_k: int = 3, session_id: str = "flat") -> CompiledContextResult:
        t0 = time.perf_counter()
        hits = self.store.search_similar(query, top_k=enforce_halford_k(top_k))
        items = [
            CompiledContextItem(
                note_id=note.note_id,
                title=note.title,
                similarity=sim,
                source="vector_lancedb",
                hops=0,
                edge_type=None,
                excerpt=(note.summary or note.body[:140]).strip(),
            )
            for note, sim in hits
        ]
        titles = ", ".join(item.title for item in items) if items else "aucune note pertinente"
        block = sanitize_no_leaks(f"[Contexte RAG plat] Notes retenues : {titles}.")
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        return CompiledContextResult(
            query=query,
            session_id=session_id,
            cognitive_mode="EMULATION",
            k_active=enforce_halford_k(max(1, len(items))),
            active_axes=[],
            axis_projections={},
            selected_notes=items,
            forced_counter_edges=[],
            consensus_score=round(sum(max(0.0, i.similarity) for i in items) / max(1, len(items)), 6),
            hot_dissonance=False,
            delta_parallax=0.0,
            delta_theta=0.0,
            in_seam_zone=False,
            seam_hold=None,
            topological_signature=None,
            compiled_block=block,
            latency_ms=elapsed_ms,
        )


class ContextCompiler:
    """Compilateur de Contexte Topologique Exocortex en mode `AMPLIFICATION` (plafond Halford K <= 3)."""

    def __init__(
        self,
        embedder: EmbeddingProvider,
        store: LanceNoteStore,
        graph: SQLiteKnowledgeGraph,
        *,
        axes: Sequence[ProjectAxisSpec] | None = None,
        hyperparams: SimulationHyperparams | None = None,
        consensus_threshold: float = 0.40,
        base_threshold: float = 0.12,
    ) -> None:
        self.embedder = embedder
        self.store = store
        self.graph = graph
        self.axes: list[ProjectAxisSpec] = list(axes) if axes is not None else default_exocortex_axes()
        base_hp = hyperparams or SimulationHyperparams()
        # Mode AMPLIFICATION forcé : sigma_I = 0 et anti-fermeture active en zone de couture
        self.hp = base_hp.model_copy(
            update={
                "cognitive_mode": "AMPLIFICATION",
                "perceptual_noise_sigma": 0.0,
            }
        )
        self.consensus_threshold = float(consensus_threshold)
        self.base_threshold = float(base_threshold)

        # Pré-cache des vecteurs d'ancres (0 recalcul sur les appels `compile` suivants -> latence < 50 ms)
        self._axis_pos_vecs: dict[str, np.ndarray] = {}
        self._axis_neg_vecs: dict[str, np.ndarray] = {}
        self._warm_axis_anchors()

        # Historique par session pour le calcul de parallaxe inter-sessions (Delta P)
        self._session_history: dict[str, tuple[list[str], dict[str, float]]] = {}

    def _warm_axis_anchors(self) -> None:
        texts: list[str] = []
        keys: list[tuple[str, str]] = []
        for ax in self.axes:
            texts.append(ax.anchor_pos)
            keys.append((ax.axis_id, "pos"))
            if ax.polarity_mode == "BIPOLAR":
                texts.append(ax.anchor_neg or f"opposé à {ax.anchor_pos}")
                keys.append((ax.axis_id, "neg"))
        if not texts:
            return
        vecs = np.asarray(self.embedder.embed(texts), dtype=np.float32)
        norms = np.clip(np.linalg.norm(vecs, axis=1, keepdims=True), 1e-12, None)
        vecs = vecs / norms
        for (aid, pole), vec in zip(keys, vecs, strict=True):
            if pole == "pos":
                self._axis_pos_vecs[aid] = vec
            else:
                self._axis_neg_vecs[aid] = vec

    def _project_query_on_axes(
        self,
        q_vec: np.ndarray,
        precomputed: dict[str, float] | None = None,
    ) -> dict[str, float]:
        projections: dict[str, float] = {}
        for ax in self.axes:
            if precomputed is not None and ax.axis_id in precomputed:
                val = float(precomputed[ax.axis_id])
                low = 0.0 if ax.polarity_mode == "UNIDIRECTIONAL" else -1.0
                projections[ax.axis_id] = round(float(np.clip(val, low, 1.0)), 6)
                continue

            cos_pos = float(np.dot(q_vec, self._axis_pos_vecs[ax.axis_id]))
            if ax.polarity_mode == "UNIDIRECTIONAL":
                s_k = project_axis_unidirectional(
                    cos_pos,
                    ambient_floor=ax.ambient_floor,
                    kappa_uni=ax.kappa_uni,
                )
            else:
                cos_neg = float(np.dot(q_vec, self._axis_neg_vecs[ax.axis_id]))
                s_k = project_axis_bipolar(
                    cos_pos,
                    cos_neg,
                    bipolar_gain_kappa=self.hp.bipolar_gain_kappa,
                )
            projections[ax.axis_id] = round(s_k, 6)
        return projections

    def _compute_cluster_consensus(self, hits: list[tuple[ObsidianNote, float]]) -> float:
        if not hits:
            return 0.0
        if len(hits) == 1:
            return round(float(np.clip(hits[0][1], 0.0, 1.0)), 6)
        vecs = [self.store.get_vector(n.note_id) for n, _ in hits]
        valid = [v for v in vecs if v is not None]
        if len(valid) < 2:
            mean_sim = sum(max(0.0, s) for _, s in hits) / len(hits)
            return round(float(np.clip(mean_sim, 0.0, 1.0)), 6)
        sims: list[float] = []
        for i in range(len(valid)):
            for j in range(i + 1, len(valid)):
                sims.append(float(np.dot(valid[i], valid[j])))
        mean_pair = sum(sims) / len(sims)
        # Combine cohésion inter-notes et similarité moyenne à la requête
        mean_q = sum(max(0.0, s) for _, s in hits) / len(hits)
        consensus = 0.5 * max(0.0, mean_pair) + 0.5 * mean_q
        return round(float(np.clip(consensus, 0.0, 1.0)), 6)

    def _build_compiled_block(
        self,
        *,
        active_specs: list[ProjectAxisSpec],
        selected_notes: list[CompiledContextItem],
        forced_counters: list[GraphNeighbor],
        hot_dissonance: bool,
        delta_parallax: float,
        seam_hold: SeamHoldDirective | None,
    ) -> str:
        axis_labels = ", ".join(ax.short_label for ax in active_specs) if active_specs else "axes généraux"
        note_titles = ", ".join(item.title for item in selected_notes[:3]) if selected_notes else "aucune note"

        segments: list[str] = [
            f"[Contexte compilé] Axes actifs : {axis_labels}.",
            f"Repères retenus : {note_titles}.",
        ]
        if forced_counters:
            first_c = forced_counters[0]
            counter_note = self.store.get_note(first_c.note_id)
            counter_title = counter_note.title if counter_note is not None else first_c.note_id
            rel_word = "contradiction" if first_c.edge_type == "contredit" else "blocage"
            segments.append(f"Contre-signal topologique ({rel_word}) : {counter_title}.")
        if hot_dissonance:
            segments.append("Dissonance à chaud détectée entre les repères dominants et le contre-signal.")
        if delta_parallax >= 0.15:
            segments.append("Rotation d'angle inter-sessions marquée par rapport à la session précédente.")
        if seam_hold is not None and seam_hold.active:
            cond = seam_hold.flip_conditions[0] if seam_hold.flip_conditions else "lever l'ambiguïté factuelle"
            segments.append(f"[Suspension de clôture] Clôture suspendue en zone de couture ; condition : {cond}.")

        clean = sanitize_no_leaks(" ".join(segments))
        leaks = contains_technical_leak(clean)
        if leaks:
            raise RuntimeError(f"Technical leak persisted in [Contexte compilé]: {leaks}")
        return clean

    def compile(
        self,
        query: str,
        *,
        session_id: str = "default",
        top_k: int = 3,
        max_hops: int = 2,
        stake_cost: float = 0.0,
        precomputed_axis_projections: dict[str, float] | None = None,
    ) -> CompiledContextResult:
        """Exécute la compilation topologique CPU (< 50 ms cache chaud, 0 Mo VRAM)."""
        t0 = time.perf_counter()
        k_cap = enforce_halford_k(min(top_k, max(1, len(self.axes))))

        # 1. Embedding requête unique (bge-m3 CPU, cache chaud)
        q_vec = np.asarray(self.embedder.embed([query])[0], dtype=np.float32)
        q_norm = float(np.linalg.norm(q_vec))
        if q_norm > 1e-12:
            q_vec = q_vec / q_norm

        # 2. Projection typée BIPOLAR / UNIDIRECTIONAL sur les axes de projets (sigma_I = 0 en AMPLIFICATION)
        axis_proj = self._project_query_on_axes(q_vec, precomputed=precomputed_axis_projections)
        ordered_axes = sorted(
            self.axes,
            key=lambda ax: (-(ax.weight * abs(axis_proj[ax.axis_id])), ax.axis_id),
        )
        active_specs = ordered_axes[:k_cap]
        active_axis_ids = [ax.axis_id for ax in active_specs]

        # 3. Retrieval hybride LanceDB + extension 1-2 sauts SQLite + contre-arête forcée
        vector_hits = self.store.search_similar(query, top_k=k_cap, query_vector=q_vec)
        seed_ids = [note.note_id for note, _ in vector_hits]
        consensus = self._compute_cluster_consensus(vector_hits)

        all_neighbors = self.graph.get_neighbors(seed_ids, max_hops=max_hops)
        # Priorise les contre-arêtes rattachées à la note dominante (rang 1), puis aux suivantes du cluster
        counter_candidates: list[GraphNeighbor] = []
        for idx in range(1, len(seed_ids) + 1):
            counter_candidates = self.graph.find_counter_edges(seed_ids[:idx], max_hops=max_hops)
            if counter_candidates:
                break

        selected_items: list[CompiledContextItem] = []
        selected_ids: set[str] = set()

        # Si le cluster dépasse le seuil de consensus et qu'une contre-arête existe (<= 2 sauts), on la force
        forced_counters: list[GraphNeighbor] = []
        if counter_candidates and (consensus >= self.consensus_threshold or len(vector_hits) >= 1):
            forced_counters.append(counter_candidates[0])

        # Réserve 1 créneau sous plafond Halford K <= 3 pour la contre-arête forcée lorsqu'elle existe
        vector_slots = k_cap - (1 if forced_counters and k_cap >= 2 else 0)
        for note, sim in vector_hits[:vector_slots]:
            selected_items.append(
                CompiledContextItem(
                    note_id=note.note_id,
                    title=note.title,
                    similarity=sim,
                    source="vector_lancedb",
                    hops=0,
                    edge_type=None,
                    excerpt=(note.summary or note.body[:140]).strip(),
                )
            )
            selected_ids.add(note.note_id)

        for fc in forced_counters:
            if fc.note_id in selected_ids:
                continue
            note = self.store.get_note(fc.note_id)
            if note is not None:
                c_vec = self.store.get_vector(fc.note_id)
                sim = round(float(np.dot(q_vec, c_vec)), 6) if c_vec is not None else 0.0
                title = note.title
                excerpt = (note.summary or note.body[:140]).strip()
            else:
                sim = 0.0
                title = fc.note_id
                excerpt = fc.rationale
            selected_items.append(
                CompiledContextItem(
                    note_id=fc.note_id,
                    title=title,
                    similarity=sim,
                    source="forced_counter_edge",
                    hops=fc.hops,
                    edge_type=fc.edge_type,
                    excerpt=excerpt,
                )
            )
            selected_ids.add(fc.note_id)

        # Complète jusqu'à k_cap avec des voisins graphe pertinents si des places restent
        for nbr in all_neighbors:
            if len(selected_items) >= k_cap:
                break
            if nbr.note_id in selected_ids:
                continue
            note = self.store.get_note(nbr.note_id)
            if note is None:
                continue
            n_vec = self.store.get_vector(nbr.note_id)
            sim = round(float(np.dot(q_vec, n_vec)), 6) if n_vec is not None else 0.0
            selected_items.append(
                CompiledContextItem(
                    note_id=note.note_id,
                    title=note.title,
                    similarity=sim,
                    source="graph_neighbor",
                    hops=nbr.hops,
                    edge_type=nbr.edge_type,
                    excerpt=(note.summary or note.body[:140]).strip(),
                )
            )
            selected_ids.add(note.note_id)

        # 4. Intégrale duale & détection de dissonance à chaud inter-notes
        g_den = sum(ax.weight * ax.density for ax in self.axes)
        j_global = (
            float(np.clip(sum(ax.weight * ax.density * axis_proj[ax.axis_id] for ax in self.axes) / g_den, -1.0, 1.0))
            if g_den > 1e-12
            else 0.0
        )
        a_den = sum(ax.weight * ax.density for ax in active_specs)
        j_active = (
            float(np.clip(sum(ax.weight * ax.density * axis_proj[ax.axis_id] for ax in active_specs) / a_den, -1.0, 1.0))
            if a_den > 1e-12
            else j_global
        )

        # Contre-pression topologique : une contre-arête `contredit`/`bloque` tire j_global en opposition
        if forced_counters:
            counter_pull = 0.35 * min(1.0, forced_counters[0].weight)
            j_global = float(np.clip(j_global - counter_pull, -1.0, 1.0))

        lambda_eff = float(np.clip(self.hp.working_memory_lambda + self.hp.stress_lambda_boost * max(0.0, stake_cost), 0.0, 0.90))
        j_total = float(np.clip((1.0 - lambda_eff) * j_global + lambda_eff * j_active, -1.0, 1.0))

        mean_rho = sum(ax.density for ax in self.axes) / max(1, len(self.axes))
        theta_eff = round(
            0.5 * self.base_threshold
            + 0.5 * (self.hp.theta_base_scale * mean_rho)
            + self.hp.stake_cost_gamma * max(0.0, stake_cost),
            6,
        )
        delta_theta = round(j_total - theta_eff, 6)

        hot_dissonance = (
            (j_active * j_global < 0.0 and abs(j_active - j_global) >= 0.12)
            or (bool(forced_counters) and consensus >= self.consensus_threshold)
        )

        # Anti-fermeture sémantique (COG-01.1, mode AMPLIFICATION)
        in_seam_zone = abs(delta_theta) < self.hp.seam_guard_margin
        seam_hold: SeamHoldDirective | None = None
        if in_seam_zone:
            conditions: list[str] = []
            if forced_counters:
                fc_note = self.store.get_note(forced_counters[0].note_id)
                fc_title = fc_note.title if fc_note is not None else forced_counters[0].note_id
                conditions.append(f"arbitrer explicitement le contre-signal autour de : {fc_title}")
            if active_specs:
                conditions.append(f"clarifier la priorité sur l'axe : {active_specs[0].short_label}")
            if len(conditions) < 2:
                conditions.append("apporter une preuve factuelle supplémentaire avant clôture")
            seam_hold = SeamHoldDirective(
                active=True,
                margin=round(abs(delta_theta), 6),
                seam_guard_margin=round(self.hp.seam_guard_margin, 6),
                blocking_reason="Zone de couture en mode AMPLIFICATION : clôture suspendue",
                flip_conditions=conditions[:2],
            )

        # 5. Parallaxe inter-sessions (Delta P)
        delta_parallax = 0.0
        prev_entry = self._session_history.get(session_id)
        if prev_entry is not None:
            prev_axes, prev_proj = prev_entry
            if prev_axes != active_axis_ids or prev_proj != axis_proj:
                prev_vals = [prev_proj[aid] for aid in prev_axes if aid in prev_proj]
                curr_vals = [axis_proj[aid] for aid in active_axis_ids if aid in axis_proj]
                if prev_vals and curr_vals:
                    delta_parallax = round(abs((sum(curr_vals) / len(curr_vals)) - (sum(prev_vals) / len(prev_vals))), 6)
        self._session_history[session_id] = (list(active_axis_ids), dict(axis_proj))

        # 6. Signature topologique agnostique (COG-01.3, K <= 3)
        signature = TopologicalSignature(
            k_active=k_cap,
            polarities=[_axis_polarity_lit(axis_proj[ax.axis_id], self.hp.projection_threshold) for ax in active_specs],
            dissonance_product_sign=_sign_literal(j_active * j_global),
            hot_dissonance=hot_dissonance,
            delta_parallax=delta_parallax,
            delta_theta=delta_theta,
            in_seam_zone=in_seam_zone,
        )

        # 7. Bloc `[Contexte compilé]` compact, sans décimale ni fuite technique
        compiled_block = self._build_compiled_block(
            active_specs=active_specs,
            selected_notes=selected_items,
            forced_counters=forced_counters,
            hot_dissonance=hot_dissonance,
            delta_parallax=delta_parallax,
            seam_hold=seam_hold,
        )

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        return CompiledContextResult(
            query=query,
            session_id=session_id,
            cognitive_mode="AMPLIFICATION",
            k_active=k_cap,
            active_axes=active_axis_ids,
            axis_projections=axis_proj,
            selected_notes=selected_items,
            forced_counter_edges=forced_counters,
            consensus_score=consensus,
            hot_dissonance=hot_dissonance,
            delta_parallax=delta_parallax,
            delta_theta=delta_theta,
            in_seam_zone=in_seam_zone,
            seam_hold=seam_hold,
            topological_signature=signature,
            compiled_block=compiled_block,
            latency_ms=elapsed_ms,
        )
