"""LAZY-01.2 & LAZY-01.3 — `LazyHydrator` (Hydratation Niveau 1 par Mention & Niveau 2 Matérialisation).

- **Niveau 1 (`resolve_indirect_mentions`) :** 0 appel LLM, 0 ms latence LLM.
  Détecte les entités dormantes / non matérialisées mentionnées dans un texte, lit leurs vrais poids
  post-simulation et leurs cicatrices historiques, et produit des encarts bornés `<= 40 tokens`
  sans décimales brutes via `LatentTransmissionProjector.format_dormant_resonance()`.
- **Niveau 2 (`materialize_entity`) :** déclenché sur `stage_cue: enter`, interpellation directe ou
  invocation manuelle.
  Exécute au plus 1 appel LLM Slot 1 + GBNF (`LAZY_MATERIALIZATION_GBNF`) pour habiller les 7 coordonnées
  figées en `anchor_phrase` incarnées (+ courte description physique), calcule les 7 vecteurs `bge-m3` CPU,
  exécute le rattrapage paresseux (`wake_with_lazy_catchup`) si l'entité était `dormant`, préserve
  strictement tous les poids/densités/`I_0`/`theta_base`/`lambda_0`, et renvoie un nouvel état immuable (`P53`).
"""

from __future__ import annotations

import json
import time
from typing import Any, Sequence

from pydantic import BaseModel, ConfigDict, Field

from packages.memory_topology.embedding_bridge import EmbeddingProvider
from packages.schemas.cognitive import (
    AxisState,
    CognitiveRegime,
    EntityCognitiveState,
    SimulationHyperparams,
)
from packages.schemas.taxonomy import get_coordinate
from packages.cognitive_core.transmission import (
    LatentTransmissionProjector,
    contains_technical_leak,
    estimate_tokens,
    sanitize_no_leaks,
)
from packages.memory_topology.latent_population import (
    LatentPopulationRegistry,
    LazyCatchUpReport,
)
from packages.memory_topology.mention_detector import DetectedMention, MentionDetector

LAZY_MATERIALIZATION_GBNF = r"""
root ::= "{" ws "\"physical_description\"" ws ":" ws string ws "," ws "\"anchors\"" ws ":" ws anchors ws "}" ws
anchors ::= "[" ws anchor ("," ws anchor){6} ws "]"
anchor ::= "{" ws "\"coord_id\"" ws ":" ws string ws "," ws "\"anchor_phrase\"" ws ":" ws string ws "}"
string ::= "\"" ( [^"\\] | "\\" ["\\/bfnrt] )* "\""
ws ::= [ \t\n\r]*
"""


class IndirectMentionEncart(BaseModel):
    """Encart Niveau 1 prêt à injecter dans `PromptBuilder` (<= 40 tokens, 0 appel LLM)."""

    model_config = ConfigDict(extra="forbid")

    entity_id: str
    entity_name: str
    mention_kind: str
    encart_text: str
    approx_tokens: int


class MaterializationResult(BaseModel):
    """Résultat complet d'une promotion Niveau 2 (`stage_cue: enter` / invocation manuelle)."""

    model_config = ConfigDict(extra="forbid")

    entity: EntityCognitiveState
    physical_description: str
    embedded_axis_count: int
    llm_calls_used: int
    elapsed_ms: float
    catchup_report: LazyCatchUpReport | None = None


class LazyHydrator:
    """Orchestrateur d'hydratation paresseuse Niveau 1 (mention) et Niveau 2 (matérialisation `P53`)."""

    def __init__(self, projector: LatentTransmissionProjector | None = None):
        self.projector = projector or LatentTransmissionProjector()

    def resolve_indirect_mentions(
        self,
        text: str,
        *,
        registry_entities: Sequence[EntityCognitiveState],
        active_regime: CognitiveRegime | None = None,
        max_mentions: int | None = None,
    ) -> list[IndirectMentionEncart]:
        """LAZY-01.2 — Hydratation Niveau 1 : 0 appel LLM, encarts <= 40 tokens, zéro mutation d'état."""
        dormant_pool = [e for e in registry_entities if not e.is_materialized]
        if not dormant_pool or not text.strip():
            return []

        detector = MentionDetector(dormant_pool)
        mentions: list[DetectedMention] = detector.detect(text)
        by_id = {e.entity_id: e for e in dormant_pool}

        cap = max_mentions if max_mentions is not None else (active_regime.k if active_regime is not None else 2)
        cap = max(1, min(3, cap))

        encarts: list[IndirectMentionEncart] = []
        for m in mentions:
            ent = by_id.get(m.entity_id)
            if ent is None:
                continue
            # Tronque proprement nom/faction/cicatrice avant formatage pour garantir <= 40 tokens
            # même avec des noms de factions ou lieux très longs.
            short_name = " ".join(ent.name.split()[:4])
            short_faction = " ".join(ent.faction.split()[:3])
            short_scars = [" ".join(s.split()[:7]) for s in ent.historical_scars[:1]]
            compact_ent = ent.model_copy(
                update={
                    "name": short_name or ent.name[:28],
                    "faction": short_faction or ent.faction[:24],
                    "historical_scars": short_scars,
                }
            )
            raw_encart = self.projector.format_dormant_resonance(compact_ent)
            words = raw_encart.split()
            while estimate_tokens(" ".join(words)) > 39 and len(words) > 4:
                words.pop()
            candidate = " ".join(words).rstrip(" ;,:-")
            if not candidate.endswith("."):
                candidate += "."
            final_text = sanitize_no_leaks(candidate)
            while estimate_tokens(final_text) > 40 and len(final_text.split()) > 3:
                w = final_text.split()[:-1]
                final_text = " ".join(w).rstrip(" ;,:-") + "."
            if contains_technical_leak(final_text):
                final_text = f"[ENTITÉ DU MONDE — {short_name}] Marqué par sa faction."

            encarts.append(
                IndirectMentionEncart(
                    entity_id=ent.entity_id,
                    entity_name=ent.name,
                    mention_kind=m.mention_kind,
                    encart_text=final_text,
                    approx_tokens=estimate_tokens(final_text),
                )
            )
            if len(encarts) >= cap:
                break
        return encarts

    async def materialize_entity(
        self,
        entity: EntityCognitiveState,
        *,
        embedder: EmbeddingProvider,
        llm_connector: Any | None = None,
        population_registry: LatentPopulationRegistry | None = None,
        current_turn: int = 1,
        hp: SimulationHyperparams | None = None,
        seed: int = 42,
    ) -> tuple[MaterializationResult, LatentPopulationRegistry | None]:
        """LAZY-01.3 — Hydratation Niveau 2 : promeut un PNJ dormant en entité matérialisée (`P53`).

        Préserve strictement les 7 `coord_id`, `weight`, `density`, `base_intelligence`,
        `base_threshold`, `base_lambda`, `faction`, `lineage` et `historical_scars`.
        """
        t0 = time.perf_counter()
        target_entity = entity
        next_pop = population_registry
        catchup_report: LazyCatchUpReport | None = None

        # Si l'entité vit dans le registre de population latente et est `dormant`, exécute le rattrapage au réveil
        if population_registry is not None and entity.entity_id in population_registry.records:
            rec = population_registry.records[entity.entity_id]
            if rec.status == "dormant":
                next_pop, woke_rec, catchup_report = population_registry.wake_with_lazy_catchup(
                    entity.entity_id,
                    current_turn=current_turn,
                    hp=hp,
                    seed=seed,
                )
                target_entity = woke_rec.entity
            else:
                target_entity = rec.entity

        llm_calls = 0
        dressed_phrases: dict[str, str] = {}
        physical_desc = (
            f"Silhouette marquée par sa faction ({target_entity.faction}) et son rôle de {target_entity.ecological_role}"
            + (f", portant la trace de : {target_entity.historical_scars[-1]}." if target_entity.historical_scars else ".")
        )

        # 1 appel LLM ciblé Slot 1 + GBNF si un connecteur est fourni (sinon habillage CPU déterministe)
        if llm_connector is not None:
            llm_calls = 1
            coords_summary = ", ".join(f"{a.coord_id} ({get_coordinate(a.coord_id).default_short_label})" for a in target_entity.axes)
            prompt = (
                f"Habille le personnage {target_entity.name} (faction: {target_entity.faction}, rôle: {target_entity.ecological_role}). "
                f"Cicatrices: {', '.join(target_entity.historical_scars) or 'aucune'}. "
                f"Coordonnées figées: {coords_summary}. "
                "Réponds en JSON strict avec physical_description et 7 anchors incarnées en français."
            )
            try:
                raw_resp = await llm_connector.complete(
                    prompt=prompt,
                    grammar=LAZY_MATERIALIZATION_GBNF,
                    slot_id=1,
                    max_tokens=260,
                    temperature=0.55,
                )
                text_resp = raw_resp.text if hasattr(raw_resp, "text") else str(raw_resp)
                parsed = json.loads(text_resp)
                if isinstance(parsed.get("physical_description"), str) and parsed["physical_description"].strip():
                    physical_desc = sanitize_no_leaks(parsed["physical_description"].strip())
                for item in parsed.get("anchors") or []:
                    cid = str(item.get("coord_id") or "")
                    phr = str(item.get("anchor_phrase") or "").strip()
                    if cid and phr:
                        dressed_phrases[cid] = sanitize_no_leaks(phr)
            except Exception:
                # Repli silencieux déterministe : préserve 100 % des invariants mathématiques
                pass

        # Habillage des 7 axes en préservant STRICTEMENT coord_id, weight, density, baseline_weight
        new_axes: list[AxisState] = []
        scar_hint = f" (marqué par {target_entity.historical_scars[-1]})" if target_entity.historical_scars else ""
        for ax in target_entity.axes:
            spec = get_coordinate(ax.coord_id)
            if ax.coord_id in dressed_phrases:
                phrase = dressed_phrases[ax.coord_id]
            elif ax.anchor_phrase and ax.anchor_phrase != spec.default_anchor:
                phrase = ax.anchor_phrase
            else:
                phrase = f"{spec.default_short_label} au sein de {target_entity.faction}{scar_hint}"
            new_axes.append(ax.model_copy(update={"anchor_phrase": sanitize_no_leaks(phrase)}))

        # Calcule les 7 vecteurs d_k in R^1024 sur CPU (bge-m3 ou Mock) pour réchauffer le cache
        vectors = embedder.embed([a.anchor_phrase for a in new_axes])
        assert len(vectors) == 7

        promoted = target_entity.model_copy(
            update={
                "axes": new_axes,
                "is_materialized": True,
            }
        )

        # Synchronise le registre de population latente de manière immuable (P53)
        if next_pop is not None and promoted.entity_id in next_pop.records:
            old_rec = next_pop.records[promoted.entity_id]
            next_pop = next_pop.model_copy(
                update={
                    "records": {
                        **next_pop.records,
                        promoted.entity_id: old_rec.model_copy(update={"status": "active", "entity": promoted}),
                    }
                }
            )

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        return (
            MaterializationResult(
                entity=promoted,
                physical_description=physical_desc,
                embedded_axis_count=len(vectors),
                llm_calls_used=llm_calls,
                elapsed_ms=elapsed_ms,
                catchup_report=catchup_report,
            ),
            next_pop,
        )


def materialize_into_world_state(
    world_state: dict[str, Any],
    promoted_entity: EntityCognitiveState,
) -> dict[str, Any]:
    """Retourne un NOUVEAU `world_state` (immuabilité DAG `P53`) avec l'entité promue sur le nœud courant.

    Le `world_state` parent n'est JAMAIS muté en place : un retour arrière DAG retrouve l'entité dormante.
    """
    next_ws = json.loads(json.dumps(world_state, ensure_ascii=False))
    reg = list(next_ws.get("civilization_registry") or [])
    updated_reg: list[dict[str, Any]] = []
    found = False
    for entry in reg:
        if isinstance(entry, dict) and entry.get("entity_id") == promoted_entity.entity_id:
            updated_reg.append(promoted_entity.model_dump(mode="json"))
            found = True
        else:
            updated_reg.append(entry)
    if not found:
        updated_reg.append(promoted_entity.model_dump(mode="json"))
    next_ws["civilization_registry"] = updated_reg

    active_cast = list(next_ws.get("active_cast") or [])
    if promoted_entity.entity_id not in active_cast:
        active_cast.append(promoted_entity.entity_id)
    next_ws["active_cast"] = active_cast
    return next_ws
