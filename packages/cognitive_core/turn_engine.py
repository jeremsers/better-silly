"""Orchestrateur du pipeline cognitif CPU en 7 étages (`CognitiveTurnEngine`) — TAX-01.4."""

from __future__ import annotations

from packages.cognitive_core.embedding_interface import EmbeddingProvider
from packages.cognitive_core.isomorphism import build_topological_signature
from packages.cognitive_core.pipeline_stages_1_3 import (
    compute_situated_intelligence,
    extract_active_subspace,
    run_stages_1_to_3,
)
from packages.cognitive_core.pipeline_stages_4_7 import (
    apply_post_turn_update_detailed,
    compute_dual_integral,
    compute_parallax,
    evaluate_binary_gate,
    evaluate_update_delta,
)
from packages.cognitive_core.transmission import LatentTransmissionProjector
from packages.schemas.cognitive import (
    CognitiveModuleSwitches,
    CutDomain,
    DualIntegralResult,
    EntityCognitiveState,
    SimulationHyperparams,
    TurnCognitiveTrace,
)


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
        regime = s13.regime
        activations = s13.activations
        blind_spots = s13.blind_spots
        active_subspace = s13.active_subspace

        # Étage 4 : Intégrale duale & dérivée d'actualisation émotionnelle (PSY-01.1)
        dual_prelim = compute_dual_integral(
            state,
            s13.perceived_projections,
            active_subspace,
            hp,
            domain=domain,
            stake_cost=stake_cost,
            dual_integral_enabled=sw.dual_integral,
        )
        update_delta = evaluate_update_delta(state, dual_prelim, hp, target_id=target_id)
        if update_delta.shock_kind == "negative_shock":
            regime = compute_situated_intelligence(
                state,
                s13.raw_projections,
                hp,
                stake_cost=stake_cost,
                extra_cognitive_charge=update_delta.charge_spike,
                situated_intelligence_enabled=sw.situated_intelligence,
            )
            activations, blind_spots, active_subspace = extract_active_subspace(
                state,
                s13.raw_projections,
                s13.perceived_projections,
                s13.noise_deltas,
                regime,
            )
            dual_prelim = compute_dual_integral(
                state,
                s13.perceived_projections,
                active_subspace,
                hp,
                domain=domain,
                stake_cost=stake_cost,
                extra_lambda_boost=update_delta.lambda_boost,
                dual_integral_enabled=sw.dual_integral,
            )

        # Étage 5 : Porte binaire universelle, coût de mensonge & anti-fermeture (COG-01.1)
        gate, confirmed_hot_dissonance = evaluate_binary_gate(
            state,
            dual_prelim,
            hp,
            stake_cost=stake_cost,
            social_pressure=social_pressure,
            theta_relief=update_delta.theta_relief,
            active_subspace=active_subspace,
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

        # Étage 6 : Parallaxe cognitive & signature topologique agnostique (COG-01.3)
        parallax = compute_parallax(
            state,
            s13.perceived_projections,
            active_subspace,
            regime,
            target_id=target_id,
            parallax_enabled=sw.parallax,
        )
        topological_signature = build_topological_signature(
            active_subspace,
            regime,
            dual,
            gate,
            parallax,
        )

        # Étage 7 : Mise à jour post-tour immuable (P53) + inhibition de satiété par douleur épistémique (PSY-01.2)
        next_state, replaced_planks, epistemic_pain_by_axis, effective_satiety_impulse = (
            apply_post_turn_update_detailed(
                state,
                s13.perceived_projections,
                activations,
                active_subspace,
                dual,
                gate,
                hp,
                target_id=target_id,
                event_intensity=event_intensity,
                update_delta=update_delta,
            )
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
            activations=activations,
            blind_spots=blind_spots,
            regime=regime,
            active_subspace=active_subspace,
            dual_integral=dual,
            binary_gate=gate,
            parallax=parallax,
            replaced_planks=replaced_planks,
            cognitive_mode=hp.cognitive_mode,
            topological_signature=topological_signature,
            update_delta=update_delta,
            epistemic_pain_by_axis=epistemic_pain_by_axis,
            effective_satiety_impulse=effective_satiety_impulse,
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
