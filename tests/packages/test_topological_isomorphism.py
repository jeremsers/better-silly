"""Tests unitaires COG-01.3 — Signature Topologique & Transfert par Isomorphisme (Plafond Halford K <= 3)."""

from __future__ import annotations

from packages.cognitive_core.embedding_interface import MockEmbeddingProvider
from packages.cognitive_core.isomorphism import (
    HALFORD_MAX_K,
    build_topological_signature,
    compute_isomorphism_similarity,
    enforce_halford_k,
)
from packages.cognitive_core.turn_engine import CognitiveTurnEngine
from packages.schemas.cognitive import (
    AxisState,
    EntityCognitiveState,
    SimulationHyperparams,
    TopologicalSignature,
)


def _entity_medieval_diplomacy() -> EntityCognitiveState:
    return EntityCognitiveState(
        entity_id="rpg_intendant",
        name="Intendante Maren",
        axes=[
            AxisState.from_coord(
                "matiere_levier",
                weight=0.82,
                density=0.70,
                anchor_phrase="remplir les greniers de blé avant l'hiver",
                anchor_neg="laisser la famine ravager la citadelle",
            ),
            AxisState.from_coord(
                "regle_preuve",
                weight=0.78,
                density=0.75,
                anchor_phrase="contrôler les sceaux royaux sur les chariots",
                anchor_neg="accepter des cargaisons sans parchemin ni sceau",
            ),
            AxisState.from_coord(
                "secret_verrou",
                weight=0.72,
                density=0.72,
                anchor_phrase="protéger la garnison des espions étrangers",
                anchor_neg="ouvrir les remparts à des inconnus masqués",
            ),
            AxisState.from_coord("social_masque", weight=0.55, density=0.60),
            AxisState.from_coord("social_pacte", weight=0.60, density=0.65),
            AxisState.from_coord("social_resonance", weight=0.50, density=0.55),
            AxisState.from_coord("loyal_bon", weight=0.70, density=0.90),
        ],
        base_intelligence=0.60,
        base_threshold=0.15,
        base_lambda=0.45,
        ecological_role="pilier",
    )


def _entity_exocortex_architecture() -> EntityCognitiveState:
    """Entité issue d'un domaine lexical totalement disjoint (architecture logicielle / sécurité cloud)."""
    return EntityCognitiveState(
        entity_id="exo_architect",
        name="Architecte Systèmes",
        axes=[
            AxisState.from_coord(
                "matiere_rupture",
                weight=0.82,
                density=0.70,
                anchor_phrase="accélérer le déploiement Kubernetes de la release trimestrielle",
                anchor_neg="bloquer le pipeline CI/CD pendant des semaines",
            ),
            AxisState.from_coord(
                "regle_tradition",
                weight=0.78,
                density=0.75,
                anchor_phrase="exiger un audit cryptographique SBOM complet avant fusion",
                anchor_neg="déployer une dépendance binaire non signée en production",
            ),
            AxisState.from_coord(
                "secret_piste",
                weight=0.72,
                density=0.72,
                anchor_phrase="tracer toute vulnérabilité CVE dans les conteneurs",
                anchor_neg="ignorer les alertes de sécurité noyau",
            ),
            AxisState.from_coord("social_bastion", weight=0.55, density=0.60),
            AxisState.from_coord("social_negociation", weight=0.60, density=0.65),
            AxisState.from_coord("social_obliquite", weight=0.50, density=0.55),
            AxisState.from_coord("neutre_strict", weight=0.70, density=0.90),
        ],
        base_intelligence=0.60,
        base_threshold=0.15,
        base_lambda=0.45,
        ecological_role="observateur",
    )


def test_halford_ceiling_enforced_strictly() -> None:
    """Le plafond relationnel de Halford K <= 3 est strictement borné."""
    assert HALFORD_MAX_K == 3
    assert enforce_halford_k(0) == 1
    assert enforce_halford_k(1) == 1
    assert enforce_halford_k(2) == 2
    assert enforce_halford_k(3) == 3
    assert enforce_halford_k(9) == 3


def test_isomorphism_above_0_85_on_disjoint_lexical_domains() -> None:
    """Deux situations structurellement analogues sans recouvrement lexical obtiennent un score > 0.85."""
    hp = SimulationHyperparams(perceptual_noise_sigma=0.0)
    engine = CognitiveTurnEngine(MockEmbeddingProvider(), hyperparams=hp)

    rpg_state = _entity_medieval_diplomacy()
    exo_state = _entity_exocortex_architecture()

    # Aucun mot commun entre les deux textes ni entre les deux jeux d'ancres principales
    rpg_proj = {
        "matiere_levier": 0.78,
        "regle_preuve": -0.74,
        "secret_verrou": -0.30,
        "social_masque": 0.05,
        "social_pacte": 0.15,
        "social_resonance": 0.05,
        "loyal_bon": -0.10,
    }
    exo_proj = {
        "matiere_rupture": 0.80,
        "regle_tradition": -0.72,
        "secret_piste": -0.28,
        "social_bastion": 0.04,
        "social_negociation": 0.14,
        "social_obliquite": 0.04,
        "neutre_strict": -0.11,
    }

    _, trace_rpg = engine.process_turn(
        rpg_state,
        "Un marchand propose du blé bon marché sans sceau royal.",
        seed=11,
        domain="epistemic",
        precomputed_projections=rpg_proj,
    )
    _, trace_exo = engine.process_turn(
        exo_state,
        "Un fournisseur pousse un conteneur accéléré sans audit cryptographique.",
        seed=22,
        domain="epistemic",
        precomputed_projections=exo_proj,
    )

    sig_rpg = trace_rpg.topological_signature
    sig_exo = trace_exo.topological_signature
    assert sig_rpg is not None and sig_exo is not None
    assert 1 <= sig_rpg.k_active <= 3
    assert 1 <= sig_exo.k_active <= 3
    assert len(sig_rpg.polarities) <= 3
    assert len(sig_exo.polarities) <= 3

    # Sérialisation JSON sans perte
    restored = TopologicalSignature.model_validate_json(sig_rpg.model_dump_json())
    assert restored == sig_rpg

    # Score d'isomorphisme > 0.85 entre deux domaines lexicaux disjoints mais structurellement analogues
    sim_analog = compute_isomorphism_similarity(sig_rpg, sig_exo)
    assert sim_analog > 0.85

    # Contrôle négatif : une situation structurellement opposée (tunnel K=1, polarité inversée, dissonance à chaud)
    sig_opposite = TopologicalSignature(
        k_active=1,
        polarities=["-"],
        dissonance_product_sign=-1,
        hot_dissonance=True,
        delta_parallax=0.85,
        delta_theta=0.75,
        in_seam_zone=True,
    )
    sim_diff = compute_isomorphism_similarity(sig_rpg, sig_opposite)
    assert sim_diff < 0.35
    assert sim_analog > sim_diff + 0.55
