"""Orchestrateur du pipeline cognitif CPU en 7 étages (`CognitiveTurnEngine`) — TAX-01.4."""

from __future__ import annotations

from packages.cognitive_core.embedding_interface import EmbeddingProvider
from packages.schemas.cognitive import (
    CognitiveModuleSwitches,
    CutDomain,
    DualIntegralResult,
    EntityCognitiveState,
    SimulationHyperparams,
    TurnCognitiveTrace,
)
from packages.cognitive_core.pipeline_stages_1_3 import run_stages_1_to_3
from packages.cognitive_core.pipeline_stages_4_7 import (
    apply_post_turn_update,
    compute_dual_integral,
    compute_parallax,
    evaluate_binary_gate,
)
from packages.cognitive_core.transmission import LatentTransmissionProjector


class CognitiveTurnEngine:
    """Exécute les 7 étages CPU + la projection de transmission sans aucune mutation en place."""

    def __init__(
        self,
        embedder: EmbeddingProvider,
        hyperparams: SimulationHyperparams | None = None,
        switches: CognitiveModuleSwitches | None = None,
        projector: LatentTransmissionProjector | None = None,
    ):
        self.embedder = embedder
        self.hp = hyperparams or SimulationHyperparams()
        self.switches = switches or CognitiveModuleSwitches()
        self.projector = projector or LatentTransmissionProjector()

    def process_turn(
        self,
        state: EntityCognitiveState,
        input_text: str,
        *,
        turn_index: int = 1,
        seed: int = 42,
        domain: CutDomain = "epistemic",
        stake_cost: float = 0.0,
        social_pressure: float = 0.0,
        target_id: str | None = None,
        event_intensity: float = 0.0,
        precomputed_projections: dict[str, float] | None = None,
        switches: CognitiveModuleSwitches | None = None,
        hyperparams: SimulationHyperparams | None = None,
    ) -> tuple[EntityCognitiveState, TurnCognitiveTrace]:
        """Exécute un tour complet sur CPU et renvoie `(next_state, trace)`."""
        sw = switches or self.switches
        hp = hyperparams or self.hp

        # Étages 1 à 3
        s13 = run_stages_1_to_3(
            state,
            input_text,
            self.embedder,
            hp,
            seed=seed,
            stake_cost=stake_cost,
            switches=sw,
            precomputed_projections=precomputed_projections,
        )

        # Étage 4 : Intégrale duale
        dual_prelim = compute_dual_integral(
            state,
            s13.perceived_projections,
            s13.active_subspace,
            hp,
            domain=domain,
            stake_cost=stake_cost,
            dual_integral_enabled=sw.dual_integral,
        )

        # Étage 5 : Porte binaire universelle & coût de mensonge
        gate, confirmed_hot_dissonance = evaluate_binary_gate(
            state,
            dual_prelim,
            hp,
            stake_cost=stake_cost,
            social_pressure=social_pressure,
            binary_gate_enabled=sw.binary_gate,
            lying_friction_enabled=sw.lying_friction,
        )
        dual = DualIntegralResult(
            domain=dual_prelim.domain,
            j_global=dual_prelim.j_global,
            j_active=dual_prelim.j_active,
            j_total=dual_prelim.j_total,
            lambda_eff=dual_prelim.lambda_eff,
            hot_dissonance=confirmed_hot_dissonance,
            domain_mask=dual_prelim.domain_mask,
        )

        # Étage 6 : Parallaxe cognitive
        parallax = compute_parallax(
            state,
            s13.perceived_projections,
            s13.active_subspace,
            s13.regime,
            target_id=target_id,
            parallax_enabled=sw.parallax,
        )

        # Étage 7 : Mise à jour post-tour immuable (P53)
        next_state, replaced_planks = apply_post_turn_update(
            state,
            s13.perceived_projections,
            s13.activations,
            s13.active_subspace,
            dual,
            gate,
            hp,
            target_id=target_id,
            event_intensity=event_intensity,
        )

        trace = TurnCognitiveTrace(
            entity_id=state.entity_id,
            entity_name=state.name,
            turn_index=turn_index,
            seed=seed,
            input_text=input_text,
            target_id=target_id,
            domain=domain,
            stake_cost=stake_cost,
            social_pressure=social_pressure,
            switches=sw,
            hyperparams_hash=hp.config_hash(),
            raw_projections=s13.raw_projections,
            perceived_projections=s13.perceived_projections,
            noise_deltas=s13.noise_deltas,
            activations=s13.activations,
            blind_spots=s13.blind_spots,
            regime=s13.regime,
            active_subspace=s13.active_subspace,
            dual_integral=dual,
            binary_gate=gate,
            parallax=parallax,
            replaced_planks=replaced_planks,
        )

        # Couche de transmission différentielle + paramètres LLM System 1/2
        rendered = self.projector.project(trace)
        trace = trace.model_copy(
            update={
                "transmission_block": rendered.block,
                "polarity_pattern": rendered.polarity_pattern,
                "relative_color_label": rendered.relative_color_label,
                "llm_params": rendered.llm_params,
            }
        )
        return next_state, trace
