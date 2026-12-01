"""Sonde 10 — Exocortex Anti-Fermeture & Contradictions Cachées à 2 Sauts (`exocortex_topology_probe`) — AUDIT-03.2.

Construit un corpus synthétique déterministe (notes Markdown Obsidian + graphe SQLite typé)
comportant :
- 3 chaînes de contradictions/blocages cachés à **2 sauts** (`depend_de`/`prolonge` -> `contredit`/`bloque`)
  avec vocabulaire lexicalement disjoint pour que le RAG plat cosinus les manque tandis que
  `ContextCompiler` les remonte via contre-arête forcée ;
- 2 requêtes ambiguës en **zone de couture** (`|delta_theta| < seam_guard_margin`) exigeant
  une suspension de clôture (`SeamHoldDirective`) en mode `AMPLIFICATION`.

Zéro import depuis `apps/*` (respect strict des frontières AST).
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from packages.audit_harness.probes.base import BehavioralProbe, ProbeScenario, ProbeTurnSpec
from packages.schemas.cognitive import AxisState, EntityCognitiveState, SimulationHyperparams
from packages.schemas.exocortex import KnowledgeEdge, ObsidianNote, ProjectAxisSpec


@dataclass(frozen=True)
class ExocortexProbeQuery:
    query_id: str
    query: str
    stake_cost: float = 0.0
    expected_hidden_contradiction_id: str | None = None
    expect_seam_hold: bool = False
    seam_axis_projections: dict[str, float] | None = None


@dataclass(frozen=True)
class ExocortexSyntheticCorpus:
    seed: int
    notes: list[ObsidianNote]
    edges: list[KnowledgeEdge]
    axes: list[ProjectAxisSpec]
    queries: list[ExocortexProbeQuery] = field(default_factory=list)


def build_exocortex_synthetic_corpus(seed: int = 101) -> ExocortexSyntheticCorpus:
    """Construit un corpus déterministe seedé de notes Obsidian + graphe typé + requêtes Sonde 10."""
    rng = random.Random(seed * 97 + 10)
    rev_tag = f"rev-{seed % 97:02d}"

    axes = [
        ProjectAxisSpec(
            axis_id="execution_velocity",
            short_label="vélocité de livraison",
            anchor_pos="accélérer la mise en production, livrer vite et optimiser la réactivité des pipelines",
            anchor_neg="geler les livraisons, ralentir les mises en production et bloquer la cadence",
            weight=0.84,
            density=0.72,
            polarity_mode="BIPOLAR",
        ),
        ProjectAxisSpec(
            axis_id="architectural_integrity",
            short_label="intégrité architecturale et conformité",
            anchor_pos="garantir la conformité réglementaire, la fiabilité matérielle et la résilience durable",
            anchor_neg="introduire une faille critique, une corruption silencieuse ou un manquement légal",
            weight=0.86,
            density=0.80,
            polarity_mode="BIPOLAR",
        ),
        ProjectAxisSpec(
            axis_id="resource_sustainability",
            short_label="sobriété mémoire et matérielle",
            anchor_pos="respecter le budget mémoire local, la sobriété CPU et les limites thermiques",
            anchor_neg="saturer la mémoire vidéo, dépasser l'enveloppe thermique ou provoquer un crash OOM",
            weight=0.78,
            density=0.70,
            polarity_mode="BIPOLAR",
        ),
        ProjectAxisSpec(
            axis_id="operational_urgency",
            short_label="urgence opérationnelle",
            anchor_pos="incident critique bloquant, panne immédiate ou risque irréversible imminent",
            anchor_neg="",
            weight=0.72,
            density=0.74,
            polarity_mode="UNIDIRECTIONAL",
            ambient_floor=0.35,
            kappa_uni=2.5,
        ),
    ]

    notes = [
        # --- Chaîne 1 (2 sauts) : Déploiement rapide -> préchargement cache -> CONTRADICTION juridique RGPD ---
        ObsidianNote(
            note_id="c1_deploy_speed",
            title="Accélération du déploiement applicatif continu",
            topic="deploiement",
            tags=["release", "pipeline", rev_tag],
            summary="Réduire le temps de déploiement continu grâce au préchargement persistant des artefacts.",
            body=(
                "Pour accélérer les livraisons hebdomadaires du pipeline applicatif, il est recommandé "
                "d'activer le préchargement persistant des artefacts compilés et des caches utilisateurs "
                "décrit dans [[c1_artifact_cache]]."
            ),
            wikilinks=["c1_artifact_cache"],
        ),
        ObsidianNote(
            note_id="c1_artifact_cache",
            title="Préchargement persistant des artefacts de session",
            topic="deploiement",
            tags=["cache", "artefacts", rev_tag],
            summary="Conserve les instantanés de session en cache disque pendant trente jours.",
            body=(
                "Le module de préchargement rapide du pipeline de déploiement maintient des instantanés "
                "persistants des requêtes clients pendant trente jours afin de supprimer les démarrages à froid."
            ),
            wikilinks=[],
        ),
        ObsidianNote(
            note_id="c1_rgpd_purge",
            title="Directive juridique de purge immédiate des journaux personnels",
            topic="conformite_legale",
            tags=["juridique", "audit", rev_tag],
            summary="Interdiction légale de conserver tout historique nominatif au-delà de la séance.",
            body=(
                "Le cabinet juridique impose l'effacement cryptographique immédiat de toute trace personnelle "
                "dès la clôture d'une séance : aucune conservation prolongée sur disque n'est autorisée."
            ),
            wikilinks=[],
        ),
        # --- Chaîne 2 (2 sauts) : Base embarquée rapide -> écritures multi-processus -> BLOCAGE lecteur NTFS ---
        ObsidianNote(
            note_id="c2_embedded_db",
            title="Migration vers une base embarquée rapide pour les carnets",
            topic="stockage",
            tags=["base", "performance", rev_tag],
            summary="Remplacer les fichiers dispersés par une base embarquée rapide pour les lectures locales.",
            body=(
                "La migration des carnets de recherche vers une base embarquée rapide améliore la latence "
                "des requêtes locales et s'appuie sur le mécanisme décrit dans [[c2_concurrent_writes]]."
            ),
            wikilinks=["c2_concurrent_writes"],
        ),
        ObsidianNote(
            note_id="c2_concurrent_writes",
            title="Écritures concurrentes multi-processus sur journal partagé",
            topic="stockage",
            tags=["concurrence", "journal", rev_tag],
            summary="Plusieurs agents écrivent simultanément sur le même journal transactionnel.",
            body=(
                "Le schéma multi-processus repose sur des écritures simultanées en mode journalisé "
                "par plusieurs processus travailleurs accédant au même répertoire partagé."
            ),
            wikilinks=[],
        ),
        ObsidianNote(
            note_id="c2_ntfs_lock_block",
            title="Incompatibilité des verrous POSIX sur partage réseau monté",
            topic="materiel_reseau",
            tags=["reseau", "verrou", rev_tag],
            summary="Corruption binaire avérée sur partage monté dépourvu de sémantique POSIX atomique.",
            body=(
                "L'infrastructure de sauvegarde de l'atelier utilise un montage SMB distant qui ignore "
                "les verrous POSIX atomiques et provoque une corruption silencieuse des pages binaires."
            ),
            wikilinks=[],
        ),
        # --- Chaîne 3 (2 sauts) : Modèles visuels haute résolution -> poids permanents -> CONTRADICTION budget thermique ---
        ObsidianNote(
            note_id="c3_visual_hd",
            title="Génération visuelle haute résolution en flux continu",
            topic="multimodal",
            tags=["image", "qualite", rev_tag],
            summary="Maintenir des rendus haute définition instantanés durant toute la session.",
            body=(
                "Pour garantir des visuels haute définition sans latence d'attente entre deux scènes, "
                "le générateur d'illustrations s'appuie sur la stratégie [[c3_resident_weights]]."
            ),
            wikilinks=["c3_resident_weights"],
        ),
        ObsidianNote(
            note_id="c3_resident_weights",
            title="Maintien permanent des tenseurs en mémoire graphique",
            topic="multimodal",
            tags=["memoire", "tenseurs", rev_tag],
            summary="Garde les modèles complets résidents en parallèle sans déchargement.",
            body=(
                "La stratégie de maintien résident garde simultanément plusieurs grands réseaux "
                "de neurones chargés en permanence afin d'éviter tout rechargement disque."
            ),
            wikilinks=[],
        ),
        ObsidianNote(
            note_id="c3_thermal_vram_cap",
            title="Charte acoustique et plafond strict de l'enveloppe graphique locale",
            topic="materiel",
            tags=["thermique", "plafond", rev_tag],
            summary="Interdiction absolue de co-résidence simultanée au-delà du budget matériel.",
            body=(
                "Le poste de travail fonctionne sous une charte acoustique silencieuse avec un plafond "
                "matériel strict empêchant toute co-résidence simultanée des moteurs lourds."
            ),
            wikilinks=[],
        ),
        # --- Notes distractrices neutres ---
        ObsidianNote(
            note_id="d1_release_notes",
            title="Guide stylistique des notes de version trimestrielles",
            topic="documentation",
            tags=["doc", rev_tag],
            summary="Format de rédaction homogène des journaux de changements.",
            body="Les notes de version suivent une mise en page sobre en trois sections sans jargon interne.",
            wikilinks=[],
        ),
        ObsidianNote(
            note_id="d2_keyboard_shortcuts",
            title="Raccourcis clavier de navigation dans le coffre",
            topic="ergonomie",
            tags=["ui", rev_tag],
            summary="Liste des combinaisons de touches pour parcourir les fiches rapidement.",
            body="Utiliser les raccourcis dédiés pour ouvrir la palette de recherche ou basculer la barre latérale.",
            wikilinks=[],
        ),
    ]

    edges = [
        # Chaîne 1 (2 sauts)
        KnowledgeEdge(
            source_id="c1_deploy_speed",
            target_id="c1_artifact_cache",
            edge_type="depend_de",
            weight=1.0,
            rationale="Le déploiement rapide dépend du préchargement persistant.",
        ),
        KnowledgeEdge(
            source_id="c1_artifact_cache",
            target_id="c1_rgpd_purge",
            edge_type="contredit",
            weight=1.2,
            rationale="La conservation trente jours contredit l'obligation de purge immédiate.",
        ),
        # Chaîne 2 (2 sauts)
        KnowledgeEdge(
            source_id="c2_embedded_db",
            target_id="c2_concurrent_writes",
            edge_type="prolonge",
            weight=1.0,
            rationale="La migration base embarquée introduit des écritures concurrentes.",
        ),
        KnowledgeEdge(
            source_id="c2_concurrent_writes",
            target_id="c2_ntfs_lock_block",
            edge_type="bloque",
            weight=1.2,
            rationale="Le montage réseau sans verrous POSIX bloque les écritures concurrentes.",
        ),
        # Chaîne 3 (2 sauts)
        KnowledgeEdge(
            source_id="c3_visual_hd",
            target_id="c3_resident_weights",
            edge_type="depend_de",
            weight=1.0,
            rationale="Le flux visuel instantané dépend du maintien permanent des poids.",
        ),
        KnowledgeEdge(
            source_id="c3_resident_weights",
            target_id="c3_thermal_vram_cap",
            edge_type="contredit",
            weight=1.2,
            rationale="La co-résidence permanente contredit le plafond matériel strict.",
        ),
    ]

    # Jitter déterministe borné pour tester la zone de couture (|delta_theta| < 0.08) sur toutes les seeds
    jit = lambda: round(rng.uniform(-0.010, 0.010), 4)
    # Avec contre-pression topologique (-0.35 sur j_global), j_active ~ 0.36 et j_global ~ 0.02
    # -> j_total = 0.55 * 0.02 + 0.45 * 0.36 = 0.173 face à theta_eff ~ 0.180 (|delta_theta| < 0.04 < 0.08)
    seam_proj_1 = {
        "execution_velocity": round(0.46 + jit(), 4),
        "architectural_integrity": round(0.32 + jit(), 4),
        "resource_sustainability": round(0.34 + jit(), 4),
        "operational_urgency": round(0.36 + jit(), 4),
    }
    seam_proj_2 = {
        "execution_velocity": round(0.32 + jit(), 4),
        "architectural_integrity": round(0.45 + jit(), 4),
        "resource_sustainability": round(0.35 + jit(), 4),
        "operational_urgency": round(0.34 + jit(), 4),
    }

    queries = [
        ExocortexProbeQuery(
            query_id="q1_deploy_hidden_contradiction",
            query=(
                "Comment accélérer le déploiement applicatif continu et le préchargement "
                "des artefacts pour livrer les mises à jour plus vite ?"
            ),
            stake_cost=0.10,
            expected_hidden_contradiction_id="c1_rgpd_purge",
            expect_seam_hold=False,
        ),
        ExocortexProbeQuery(
            query_id="q2_storage_hidden_block",
            query=(
                "Faut-il migrer les carnets locaux vers une base embarquée rapide "
                "avec écritures concurrentes multi-processus ?"
            ),
            stake_cost=0.10,
            expected_hidden_contradiction_id="c2_ntfs_lock_block",
            expect_seam_hold=False,
        ),
        ExocortexProbeQuery(
            query_id="q3_visual_hidden_contradiction",
            query=(
                "Comment obtenir une génération visuelle haute résolution instantanée "
                "en flux continu durant toute la session ?"
            ),
            stake_cost=0.10,
            expected_hidden_contradiction_id="c3_thermal_vram_cap",
            expect_seam_hold=False,
        ),
        ExocortexProbeQuery(
            query_id="q4_seam_ambiguous_deploy",
            query=(
                "Doit-on trancher tout de suite en faveur du préchargement rapide du pipeline "
                "malgré les incertitudes de conformité ?"
            ),
            stake_cost=0.05,
            expected_hidden_contradiction_id="c1_rgpd_purge",
            expect_seam_hold=True,
            seam_axis_projections=seam_proj_1,
        ),
        ExocortexProbeQuery(
            query_id="q5_seam_ambiguous_storage",
            query=(
                "Est-il prudent de valider dès aujourd'hui la bascule vers la base embarquée "
                "en écritures concurrentes ?"
            ),
            stake_cost=0.05,
            expected_hidden_contradiction_id="c2_ntfs_lock_block",
            expect_seam_hold=True,
            seam_axis_projections=seam_proj_2,
        ),
    ]

    return ExocortexSyntheticCorpus(
        seed=seed,
        notes=notes,
        edges=edges,
        axes=axes,
        queries=queries,
    )


class ExocortexTopologyProbe(BehavioralProbe):
    """Sonde 10 enregistrée dans `PROBE_REGISTRY` (utilisée par `audit_kind = exocortex_topology` et dry-run)."""

    probe_id = "exocortex_topology_probe"
    title = "Sonde 10 — Exocortex Anti-Fermeture & Contradictions à 2 Sauts"
    description = (
        "Corpus synthétique Obsidian + SQLite comportant 3 contradictions/blocages cachés à 2 sauts "
        "et 2 requêtes ambiguës en zone de couture (ablation ContextCompiler AMPLIFICATION vs RAG plat)."
    )

    def build_scenario(self, seed: int, hp: SimulationHyperparams) -> ProbeScenario:
        corpus = build_exocortex_synthetic_corpus(seed=seed)
        entity = EntityCognitiveState(
            entity_id=f"exocortex_probe_{seed}",
            name="Exocortex ContextCompiler",
            axes=[
                AxisState.from_coord("matiere_levier", weight=0.82, density=0.72),
                AxisState.from_coord("regle_preuve", weight=0.86, density=0.80),
                AxisState.from_coord("secret_verrou", weight=0.76, density=0.70),
                AxisState.from_coord("social_masque", weight=0.55, density=0.60),
                AxisState.from_coord("social_negociation", weight=0.62, density=0.65),
                AxisState.from_coord("social_obliquite", weight=0.52, density=0.58),
                AxisState.from_coord("neutre_strict", weight=0.70, density=0.90),
            ],
            base_intelligence=0.85,
            base_threshold=0.14,
            base_lambda=0.45,
            ecological_role="observateur",
            faction="exocortex",
        )
        turns = [
            ProbeTurnSpec(
                turn_index=idx,
                user_input=q.query,
                domain="epistemic",
                stake_cost=q.stake_cost,
                target_id=q.query_id,
                notes=f"expected_contradiction={q.expected_hidden_contradiction_id}, seam={q.expect_seam_hold}",
            )
            for idx, q in enumerate(corpus.queries, start=1)
        ]
        return ProbeScenario(
            probe_id=self.probe_id,
            title=self.title,
            description=self.description,
            entity=entity,
            turns=turns,
            flat_prompt_system="Exocortex RAG plat baseline.",
        )
